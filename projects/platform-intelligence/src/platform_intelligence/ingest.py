"""Catalog-driven ingestion planner and execution engine."""

from __future__ import annotations

import hashlib
import json
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from platform_intelligence.bronze import BronzeStore, atomic_write_text
from platform_intelligence.catalog_execution import load_executable_catalog, load_profile, load_rate_limits
from platform_intelligence.catalog_runtime import CatalogRuntime
from platform_intelligence.checkpoints import Checkpoint, CheckpointStore
from platform_intelligence.clock import Clock, Sleeper
from platform_intelligence.completeness import STATUSES, classify_http
from platform_intelligence.logbook import ExecutionLog
from platform_intelligence.models import ApiRequest, request_context_from_response
from platform_intelligence.rate_limit import RateLimiter
from platform_intelligence.retry import RetryPolicy, TransportError
from platform_intelligence.report_definition_capabilities import load_report_definition_capabilities
from platform_intelligence.report_definition_evidence import content_fingerprint, inspect_definition, response_checksum
from platform_intelligence.semantic_model_definition_capabilities import load_semantic_model_definition_capabilities
from platform_intelligence.scanner_capabilities import load_scanner_capabilities
from platform_intelligence.scanner_completeness import assess_scan_payload, merge_assessments
from platform_intelligence.source_contracts import ContractError

FANOUT_PARENT = {
    "per_workspace": ("fabric.admin_workspaces", "powerbi.modified_workspaces"),
    "per_dataset": ("powerbi.admin_datasets",),
    "per_report": ("powerbi.admin_reports",),
    "per_group": ("graph.groups",),
    "per_group_direct": ("graph.groups",),
    "per_group_transitive": ("graph.groups",),
    "per_user": ("graph.users",),
}
DISCOVERY_SOURCES = {
    "powerbi.modified_workspaces",
    "fabric.admin_workspaces",
    "graph.groups",
    "graph.users",
    "powerbi.admin_datasets",
    "powerbi.admin_reports",
    "powerbi.capacities",
}
COMPLETE_STATUSES = {"complete", "complete_empty", "duplicate"}


@dataclass
class Task:
    logical_id: str
    source_id: str
    resource_id: str = ""
    window: str = ""
    mode: str = "full"
    status: str = "planned"
    parent_status: str = ""
    detail: str = ""
    requests: int = 0
    retries: int = 0
    throttles: int = 0
    artifacts: list[dict] = field(default_factory=list)
    checkpoint_before: str | None = None
    checkpoint_after: str | None = None
    optional: bool = False
    attempt_id: str = ""
    limitations: list[str] = field(default_factory=list)


@dataclass
class RunResult:
    run_id: str
    status: str
    tasks: list[Task]
    summary: dict


def logical_task_id(
    source_id: str,
    resource_id: str,
    window: str,
    mode: str,
    catalog_version: str,
    profile: str,
    observation: str,
) -> str:
    raw = "|".join([source_id, resource_id, window, mode, catalog_version, profile, observation])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _ids(payload) -> list[str]:
    rows = payload
    if isinstance(payload, dict):
        for key in ("value", "workspaces", "activityEventEntities", "itemEntities", "unusedArtifactEntities", "tenantSettings"):
            if isinstance(payload.get(key), list):
                rows = payload[key]
                break
        else:
            return []
    if not isinstance(rows, list):
        return []
    found = []
    for item in rows:
        if isinstance(item, dict):
            value = item.get("id") or item.get("Id") or item.get("workspaceId") or item.get("settingName")
            if value:
                found.append(str(value))
    return found


def _workspace_ids(payload) -> list[str]:
    if isinstance(payload, list):
        return [str(item["id"]) for item in payload if isinstance(item, dict) and item.get("id")]
    if isinstance(payload, dict) and isinstance(payload.get("workspaces"), list):
        return [str(item["id"]) for item in payload["workspaces"] if isinstance(item, dict) and item.get("id")]
    return _ids(payload)


class IngestionEngine:
    def __init__(
        self,
        project_root: Path,
        runtime_root: Path,
        client,
        *,
        profile: str = "core",
        clock: Clock | None = None,
        sleeper: Sleeper | None = None,
        workers: int = 1,
        batch_size: int | None = None,
        evaluation_time: datetime | None = None,
        run_id: str | None = None,
        scanner_capabilities: dict | None = None,
        report_definitions: dict | None = None,
        semantic_model_definitions: dict | None = None,
    ):
        self.project_root = project_root
        self.runtime_root = runtime_root
        self.client = client
        self.profile_id = profile
        self.profile = load_profile(project_root, profile)
        self.scanner_capabilities = load_scanner_capabilities(project_root, self.profile)
        if scanner_capabilities is not None:
            from platform_intelligence.scanner_capabilities import capability_fingerprint, query_pairs, validate_capability_combination, _require_bool_map

            resolved = _require_bool_map(scanner_capabilities, "scanner_capabilities")
            validate_capability_combination(resolved)
            self.scanner_capabilities = {
                **self.scanner_capabilities,
                "source": "runtime_override",
                "capabilities": resolved,
                "fingerprint": capability_fingerprint(resolved),
                "query": query_pairs(resolved),
            }
        self.report_definitions = load_report_definition_capabilities(project_root, self.profile, report_definitions)
        self.semantic_model_definitions = load_semantic_model_definition_capabilities(project_root, self.profile, semantic_model_definitions)
        self.catalog = load_executable_catalog(project_root)
        preview = set(self.profile.get("preview_sources_enabled") or [])
        self.runtime = CatalogRuntime(self.catalog, preview_enabled=preview)
        self.client.catalog = self.runtime
        self.clock = clock or Clock()
        self.sleeper = sleeper or Sleeper()
        self.workers = max(1, workers)
        self.batch_size = batch_size
        self.evaluation_time = evaluation_time or self.clock.now()
        if self.evaluation_time.tzinfo is None:
            self.evaluation_time = self.evaluation_time.replace(tzinfo=timezone.utc)
        policies = load_rate_limits(project_root)["policies"]
        self.limiter = RateLimiter(policies, self.clock, self.sleeper)
        self.store = BronzeStore(runtime_root)
        self.checkpoints = CheckpointStore(runtime_root)
        self.policy = RetryPolicy(3, 0, 30)
        self.sources = {item["id"]: item for item in self.catalog["sources"]}
        self.run_id = run_id or (self.clock.now().strftime("%Y%m%dT%H%M%SZ") + "-ingest")
        self._execution_seq = 0
        self.acquisition_execution_id = self.run_id
        self.log = ExecutionLog(runtime_root, self.run_id, self.clock, origin=getattr(client, "origin", "simulated_api"))
        self.discovered: dict[str, list[str]] = {}
        self.discovery_status: dict[str, str] = {}
        self.dataset_workspace: dict[str, str] = {}
        self.scan_jobs: dict[str, dict] = {}
        self.definition_operations: dict[str, dict] = {}
        self.report_inventory: dict[str, dict] = self._load_report_inventory()
        self.model_inventory: dict[str, dict] = self._load_model_inventory()
        self.interrupt_after_definition_accept = False
        self.interrupt_after_pages: int | None = None
        self.interrupt_after_scanner_submit = False
        self.interrupt_before_checkpoint = False
        self._pages_seen = 0
        self._lock = threading.Lock()
        self.observation = self.evaluation_time.strftime("%Y-%m-%dT%H:%M:%SZ")

    def plan(self, *, mode: str = "full", source_ids: list[str] | None = None, window: tuple[date, date] | None = None) -> dict:
        selected = self._selected(source_ids)
        tasks = []
        for source in selected:
            execution = source["execution"]
            eligibility = self._eligibility(source)
            if eligibility != "ready":
                tasks.append({"source_id": source["id"], "status": eligibility, "resource_ids": [], "strategy": execution["strategy"]})
                continue
            if execution["discovery_role"] == "dependent":
                tasks.append(
                    {
                        "source_id": source["id"],
                        "status": "pending_discovery",
                        "resource_ids": [],
                        "strategy": execution["strategy"],
                        "depends_on": list((source.get("dependencies") or {}).get("depends_on") or []),
                        "note": "Resource identifiers are not known until parent discovery completes.",
                    }
                )
            else:
                tasks.append(
                    {
                        "source_id": source["id"],
                        "status": "ready",
                        "resource_ids": [],
                        "strategy": execution["strategy"],
                        "window": self._window_text(source, window, mode),
                    }
                )
        return {
            "mode": mode,
            "profile": self.profile_id,
            "catalog_version": self.catalog["catalog_version"],
            "evaluation_time": self.observation,
            "tasks": tasks,
            "uses_legacy_registry": False,
        }

    def execute(
        self,
        *,
        mode: str = "full",
        source_ids: list[str] | None = None,
        resource_ids: list[str] | None = None,
        window: tuple[date, date] | None = None,
        dry_run: bool = False,
    ) -> RunResult:
        plan = self.plan(mode=mode, source_ids=source_ids, window=window)
        if dry_run:
            return RunResult(self.run_id, "planned", [], plan)
        self.scan_jobs = {}
        self.definition_operations = {}
        self._execution_seq += 1
        self.acquisition_execution_id = f"{self.run_id}-{self._execution_seq}"
        self._persist_state({"status": "running", "run_id": self.run_id, "acquisition_execution_id": self.acquisition_execution_id, "plan": plan, "tasks": [], "scan_jobs": {}, "definition_operations": {}})
        selected = self._selected(source_ids)
        roots = [item for item in selected if item["execution"]["discovery_role"] != "dependent"]
        dependents = [item for item in selected if item["execution"]["discovery_role"] == "dependent"]
        tasks = self._execute_many(roots, mode, window, resource_ids)
        tasks.extend(self._execute_many(dependents, mode, window, resource_ids))
        status = self._run_status(tasks)
        summary = self._summary(status, tasks, mode)
        self._persist_state(
            {
                "status": status,
                "run_id": self.run_id,
                "acquisition_execution_id": self.acquisition_execution_id,
                "summary": summary,
                "tasks": [asdict(task) for task in tasks],
                "scan_jobs": self.scan_jobs,
                "definition_operations": self.definition_operations,
                "discovered": self.discovered,
                "discovery_status": self.discovery_status,
            }
        )
        self.store.write_bytes(("runs", self.run_id, "summary.json"), json.dumps(summary, indent=2, sort_keys=True).encode("utf-8"))
        self.store.evidence.write_run_manifest(
            self.acquisition_execution_id,
            {
                "status": status,
                "complete": status == "complete",
                "run_id": self.run_id,
                "acquisition_execution_id": self.acquisition_execution_id,
                "summary": summary,
                "task_ids": [task.logical_id for task in tasks],
            },
        )
        return RunResult(self.run_id, status, tasks, summary)

    def resume(self) -> RunResult:
        state = self._load_state()
        self.run_id = state.get("run_id") or self.run_id
        self.acquisition_execution_id = state.get("acquisition_execution_id") or self.acquisition_execution_id
        self.scan_jobs = dict(state.get("scan_jobs") or {})
        self.definition_operations = dict(state.get("definition_operations") or {})
        self.discovered = {key: list(value) for key, value in (state.get("discovered") or {}).items()}
        self.discovery_status = dict(state.get("discovery_status") or {})
        transport = getattr(self.client, "transport", None)
        if transport is not None and hasattr(transport, "scan_jobs"):
            for job in self.scan_jobs.values():
                transport.scan_jobs.setdefault(
                    job["id"],
                    {
                        "id": job["id"],
                        "workspaces": list(job.get("workspaces") or []),
                        "status": "NotStarted",
                        "polls": 0,
                        "failed": False,
                        "query": dict(job.get("query") or {}),
                    },
                )
            for pending in self.definition_operations.values():
                transport.scan_jobs.setdefault(
                    pending["id"],
                    {
                        "id": pending["id"],
                        "kind": pending.get("kind") or "report_definition",
                        "status": pending.get("status") or "NotStarted",
                        "polls": 1,
                        "failed": False,
                        "result": None,
                        "report_id": pending.get("report_id"),
                        "semantic_model_id": pending.get("semantic_model_id"),
                        "workspace_id": pending.get("workspace_id"),
                    },
                )
        pending_checkpoint = state.get("pending_checkpoint")
        tasks: list[Task] = []
        if pending_checkpoint:
            tasks.append(self._reconcile_checkpoint(pending_checkpoint))
        for job in list(self.scan_jobs.values()):
            if job.get("status") not in {"Succeeded", "Failed", "complete"}:
                resumed = self._resume_scan(job)
                tasks.append(resumed)
                if resumed.status in COMPLETE_STATUSES:
                    job["status"] = "complete"
        for pending in list(self.definition_operations.values()):
            source_id = pending.get("source_id") or "fabric.report_definition"
            source = self.sources.get(source_id)
            if source is None or pending.get("status") in {"Succeeded", "Failed", "complete"}:
                continue
            resource_id = pending.get("resource_id") or pending.get("report_id") or pending.get("semantic_model_id")
            task = Task(pending["id"], source["id"], resource_id, "", "resume")
            resumed = self._resume_definition(source, pending, task)
            tasks.append(resumed)
            if resumed.status in COMPLETE_STATUSES:
                pending["status"] = "complete"
        if self.scan_jobs and "powerbi.modified_workspaces" in self.discovered:
            source = self.sources["powerbi.workspace_scanner"]
            tasks.append(self._execute_scanner(source, list(self.discovered["powerbi.modified_workspaces"]), "full"))
        pending = [item for item in state.get("tasks", []) if item.get("status") in {"partial", "failed", "running"}]
        for item in pending:
            if item.get("source_id") in {"powerbi.workspace_scanner", "fabric.report_definition", "fabric.semantic_model_definition"}:
                continue
            source = self.sources[item["source_id"]]
            tasks.append(self._execute_source(source, item.get("mode", "full"), None, item.get("resource_id", "")))
        if not tasks:
            mode = (state.get("summary") or {}).get("mode") or "full"
            return self.execute(mode=mode)
        status = self._run_status(tasks)
        summary = self._summary(status, tasks, "resume")
        self._persist_state(
            {
                "status": status,
                "run_id": self.run_id,
                "acquisition_execution_id": self.acquisition_execution_id,
                "summary": summary,
                "tasks": [asdict(task) for task in tasks],
                "scan_jobs": self.scan_jobs,
                "definition_operations": self.definition_operations,
                "discovered": self.discovered,
                "discovery_status": self.discovery_status,
            }
        )
        return RunResult(self.run_id, status, tasks, summary)

    def retry_failed(self) -> RunResult:
        state = self._load_state()
        failed_ids = sorted({item["source_id"] for item in state.get("tasks", []) if item.get("status") in {"failed", "partial", "unavailable", "unauthorized"}})
        if not failed_ids:
            raise ContractError("No failed tasks are available to retry.")
        return self.execute(mode="recovery", source_ids=failed_ids)

    def _selected(self, source_ids: list[str] | None) -> list[dict]:
        chosen = []
        for source in self.catalog["sources"]:
            execution = source["execution"]
            if source_ids and source["id"] not in source_ids:
                if self._is_required_parent(source["id"], [item for item in source_ids if self._eligibility(self.sources[item]) == "ready"]):
                    chosen.append(source)
                continue
            if self.profile_id not in execution.get("profiles", []) and source["classification"] != "supplementary":
                if source["id"] not in (source_ids or []):
                    continue
            if source["classification"] == "supplementary" and not self.profile.get("include_supplementary", True):
                continue
            if source["classification"] == "supplementary" and source.get("lifecycle_status") != "current_executable" and source["id"] not in (source_ids or []):
                continue
            chosen.append(source)
        return chosen

    def _is_required_parent(self, source_id: str, selected: list[str]) -> bool:
        for item_id in selected:
            source = self.sources.get(item_id) or {}
            parents = (source.get("dependencies") or {}).get("depends_on") or []
            if source_id in parents:
                return True
        return False

    def _eligibility(self, source: dict) -> str:
        execution = source["execution"]
        if source["id"] == "fabric.report_definition" and not self.report_definitions["capabilities"]["enabled"]:
            return "disabled"
        if source["id"] == "fabric.semantic_model_definition" and not self.semantic_model_definitions["capabilities"]["enabled"]:
            return "disabled"
        if execution["strategy"] == "unsupported" or source["id"] in {"graph.license_details", "powerbi.gateways"}:
            return "unsupported"
        if source["classification"] == "api":
            status = self.runtime.eligibility(source["id"])
            if status == "preview_disabled":
                return "disabled"
            if status == "unsupported_unattended":
                return "unsupported"
        if execution["strategy"] == "external_intake":
            return "unavailable"
        return "ready"

    def _execute_many(self, sources: list[dict], mode: str, window: tuple[date, date] | None, resource_ids: list[str] | None) -> list[Task]:
        if self.workers == 1 or len(sources) <= 1:
            tasks = []
            for source in sources:
                tasks.extend(self._safe_expand(source, mode, window, resource_ids))
            return tasks
        tasks: list[Task] = []
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            futures = [pool.submit(self._safe_expand, source, mode, window, resource_ids) for source in sources]
            for future in as_completed(futures):
                tasks.extend(future.result())
        return tasks

    def _safe_expand(self, source: dict, mode: str, window: tuple[date, date] | None, resource_ids: list[str] | None) -> list[Task]:
        try:
            return self._expand_and_execute(source, mode, window, resource_ids)
        except Exception as exc:  # noqa: BLE001 - isolate source failures
            return [self._terminal(source, "failed", str(exc))]

    def _expand_and_execute(self, source: dict, mode: str, window: tuple[date, date] | None, resource_ids: list[str] | None) -> list[Task]:
        eligibility = self._eligibility(source)
        if eligibility != "ready":
            optional = eligibility == "disabled" or bool(source["execution"].get("optional"))
            detail = {
                "unsupported": "Unattended acquisition is not supported.",
                "disabled": "The optional capability is disabled.",
                "unavailable": "External telemetry intake is not a live Microsoft API response.",
            }.get(eligibility, eligibility)
            return [self._terminal(source, eligibility, detail, optional=optional)]
        execution = source["execution"]
        if execution["discovery_role"] == "dependent":
            parent_status = self._parent_status(source)
            resources = self._resources_for(source)
            if resource_ids and source["id"] != "powerbi.workspace_scanner":
                resources = [item for item in (resources or []) if item in resource_ids] or list(resource_ids)
            if resources is None:
                return [self._terminal(source, "blocked", "Required parent discovery did not complete.", parent_status=parent_status)]
            if source["id"] == "powerbi.workspace_scanner":
                if not resources:
                    return [self._terminal(source, "complete_empty", "No workspaces were discovered for scanning.")]
                scanner_tasks = [self._execute_scanner(source, resources, mode)]
                self.discovery_status[source["id"]] = scanner_tasks[0].status
                return scanner_tasks
            if source["id"] in {"fabric.report_definition", "fabric.semantic_model_definition"}:
                return self._execute_definitions(source, mode, resource_ids)
            fanout = execution.get("fanout") or "none"
            if fanout in {"none", ""}:
                return [self._execute_source(source, mode, window, "")]
            if not resources:
                if parent_status == "complete_empty":
                    return [self._terminal(source, "complete_empty", "Parent discovery completed with an empty inventory.")]
                return [self._terminal(source, "blocked", "Parent discovery returned no resources. This is not an empty child result.", parent_status=parent_status)]
            ordered = sorted(resources)
            return [self._execute_source(source, mode, window, resource) for resource in ordered]
        return [self._execute_source(source, mode, window, "")]

    def _parent_status(self, source: dict) -> str:
        parents = (source.get("dependencies") or {}).get("depends_on") or []
        if not parents:
            return ""
        return self.discovery_status.get(parents[0], "")

    def _resources_for(self, source: dict) -> list[str] | None:
        if source["id"] == "powerbi.workspace_scanner":
            parent = "powerbi.modified_workspaces"
            if parent not in self.discovered and parent not in self.discovery_status:
                return None
            if self.discovery_status.get(parent) not in COMPLETE_STATUSES | {"partial"}:
                return None
            return list(self.discovered.get(parent) or [])
        if source["id"] == "fabric.report_definition":
            parent = "powerbi.workspace_scanner"
            if parent not in self.discovery_status and not self.report_inventory:
                return None
            if parent in self.discovery_status and self.discovery_status.get(parent) not in COMPLETE_STATUSES | {"partial"}:
                return None
            return [item["reportId"] for item in self.report_inventory.values()]
        if source["id"] == "fabric.semantic_model_definition":
            parent = "powerbi.workspace_scanner"
            if parent not in self.discovery_status and not self.model_inventory:
                return None
            if parent in self.discovery_status and self.discovery_status.get(parent) not in COMPLETE_STATUSES | {"partial"}:
                return None
            return [item["semanticModelId"] for item in self.model_inventory.values()]
        fanout = source["execution"].get("fanout") or "none"
        if fanout in {"none", ""}:
            parents = (source.get("dependencies") or {}).get("depends_on") or []
            if not parents:
                return []
            parent = parents[0]
            if parent not in self.discovery_status:
                return None
            if self.discovery_status[parent] not in COMPLETE_STATUSES | {"partial"}:
                return None
            return list(self.discovered.get(parent) or [])
        parents = FANOUT_PARENT.get(fanout)
        if not parents:
            depends = (source.get("dependencies") or {}).get("depends_on") or []
            parents = tuple(depends)
        for parent in parents:
            if parent in self.discovered or parent in self.discovery_status:
                if self.discovery_status.get(parent) not in COMPLETE_STATUSES | {"partial"}:
                    return None
                return list(self.discovered.get(parent) or [])
        return None

    def _execute_source(self, source: dict, mode: str, window: tuple[date, date] | None, resource_id: str) -> Task:
        window_text = self._window_text(source, window, mode)
        logical = logical_task_id(source["id"], resource_id, window_text, mode, self.catalog["catalog_version"], self.profile_id, self.observation)
        checkpoint = self._checkpoint(source["id"], resource_id)
        task = Task(
            logical,
            source["id"],
            resource_id,
            window_text,
            mode,
            checkpoint_before=checkpoint.committed_watermark,
            optional=bool(source["execution"].get("optional")),
            attempt_id=hashlib.sha256(f"{logical}:{self.run_id}:{self.clock.now().isoformat()}".encode("utf-8")).hexdigest()[:16],
            limitations=self._limitations(source["id"]),
        )
        existing = self._load_commit(logical)
        if existing and existing.get("status") in COMPLETE_STATUSES:
            task.status = "duplicate"
            task.detail = "The logical acquisition scope is already committed."
            task.checkpoint_after = checkpoint.committed_watermark
            task.artifacts = list(existing.get("artifacts") or [])
            return task
        if existing and existing.get("status") == "pending_checkpoint":
            return self._reconcile_checkpoint({"source_id": source["id"], "resource_id": resource_id, "logical_id": logical})
        if source["execution"]["strategy"] == "supplementary_intake":
            return self._supplementary(source, task)
        try:
            pages = self._collect(source, resource_id, mode, window, task)
        except _Interrupt as exc:
            task.status = "partial"
            task.detail = str(exc)
            task.artifacts = exc.artifacts
            task.requests = exc.requests
            self._persist_state({"status": "interrupted", "run_id": self.run_id, "acquisition_execution_id": self.acquisition_execution_id, "tasks": [asdict(task)], "scan_jobs": self.scan_jobs, "discovered": self.discovered, "discovery_status": self.discovery_status})
            return task
        except (ContractError, TransportError) as exc:
            task.status = "failed"
            task.detail = str(exc)
            return task
        task.requests = pages["requests"]
        task.artifacts = pages["artifacts"]
        task.status = pages["status"]
        task.detail = pages["detail"]
        task.retries = pages.get("retries", 0)
        task.throttles = pages.get("throttles", 0)
        if source["id"] in DISCOVERY_SOURCES:
            with self._lock:
                self.discovery_status[source["id"]] = pages["status"]
                if pages["status"] in COMPLETE_STATUSES | {"partial"}:
                    self.discovered[source["id"]] = pages["ids"]
        if pages["status"] in COMPLETE_STATUSES:
            if self.interrupt_before_checkpoint:
                self._write_commit(logical, {"status": "pending_checkpoint", "source_id": source["id"], "resource_id": resource_id, "artifacts": task.artifacts, "watermark": pages.get("watermark")})
                task.status = "partial"
                task.detail = "Evidence was committed before checkpoint advancement."
                self._persist_state(
                    {
                        "status": "interrupted",
                        "run_id": self.run_id,
                        "tasks": [asdict(task)],
                        "pending_checkpoint": {"source_id": source["id"], "resource_id": resource_id, "logical_id": logical},
                    }
                )
                return task
            self._commit(source["id"], resource_id, logical, task, pages.get("watermark"))
        self._write_manifest(task)
        return task

    def _collect(self, source: dict, resource_id: str, mode: str, window: tuple[date, date] | None, task: Task) -> dict:
        strategy = source["execution"]["strategy"]
        if strategy == "time_window":
            return self._activity(source, mode, window)
        if strategy == "modified_discovery":
            return self._modified(source, mode)
        query = tuple((key, str(value)) for key, value in (source["execution"].get("query") or {}).items())
        path_params = self._path_params(source, resource_id)
        return self._pages(source, path_params, query, None, resource_id=resource_id)

    def _pages(self, source: dict, path_params: dict, query: tuple[tuple[str, str], ...], body: dict | None, resource_id: str = "") -> dict:
        artifacts = []
        requests = 0
        retries = 0
        throttles = 0
        ids: list[str] = []
        response, extra_retries, extra_throttles = self._send(source, path_params, query, body)
        retries += extra_retries
        throttles += extra_throttles
        while response is not None:
            requests += 1
            self._pages_seen += 1
            artifact = self._persist(source, response, requests, resource_id=resource_id)
            artifacts.append(artifact)
            if response.status_code >= 400:
                status = classify_http(response.status_code, False, False)
                return {"status": status, "detail": f"HTTP {response.status_code}", "artifacts": artifacts, "requests": requests, "ids": ids, "retries": retries, "throttles": throttles}
            payload = response.json_body()
            page_ids = _workspace_ids(payload) if isinstance(payload, list) else _ids(payload)
            ids.extend(page_ids)
            if source["id"] == "powerbi.admin_datasets" and isinstance(payload, dict):
                for item in payload.get("value") or []:
                    if isinstance(item, dict) and item.get("id") and item.get("workspaceId"):
                        with self._lock:
                            self.dataset_workspace[str(item["id"])] = str(item["workspaceId"])
            if self.interrupt_after_pages and self._pages_seen >= self.interrupt_after_pages:
                raise _Interrupt("Pagination was interrupted after a committed page.", artifacts, requests)
            nxt = self._next(source, payload)
            if nxt is None:
                return {
                    "status": "complete_empty" if not ids else "complete",
                    "detail": "",
                    "artifacts": artifacts,
                    "requests": requests,
                    "ids": ids,
                    "retries": retries,
                    "throttles": throttles,
                }
            response, extra_retries, extra_throttles = self._send_request(source, nxt)
            retries += extra_retries
            throttles += extra_throttles
        return {"status": "failed", "detail": "No response was produced.", "artifacts": artifacts, "requests": requests, "ids": ids}

    def _activity(self, source: dict, mode: str, window: tuple[date, date] | None) -> dict:
        end = window[1] if window else self.evaluation_time.date()
        start = window[0] if window else end
        if mode in {"incremental", "reconciliation"} and not window:
            checkpoint = self._checkpoint(source["id"], "")
            if checkpoint.committed_watermark:
                previous = date.fromisoformat(checkpoint.committed_watermark[:10])
                overlap = max(1, int(source["execution"].get("overlap_days", 1)))
                start = previous - timedelta(days=overlap - 1)
        artifacts = []
        requests = 0
        ids: list[str] = []
        day = start
        retention = int(source["execution"].get("retention_days", 28))
        while day <= end:
            if (self.evaluation_time.date() - day).days > retention or day > self.evaluation_time.date():
                return {
                    "status": "unavailable",
                    "detail": f"{day.isoformat()} is outside the documented activity retention window.",
                    "artifacts": artifacts,
                    "requests": requests,
                    "ids": ids,
                }
            query = (("startDateTime", f"'{day.isoformat()}T00:00:00Z'"), ("endDateTime", f"'{day.isoformat()}T23:59:59Z'"))
            page = self._pages(source, {}, query, None)
            artifacts.extend(page["artifacts"])
            requests += page["requests"]
            ids.extend(page["ids"])
            if page["status"] not in COMPLETE_STATUSES:
                return {**page, "artifacts": artifacts, "requests": requests, "ids": ids}
            day += timedelta(days=1)
        return {"status": "complete_empty" if not ids else "complete", "detail": "", "artifacts": artifacts, "requests": requests, "ids": ids, "watermark": end.isoformat()}

    def _modified(self, source: dict, mode: str) -> dict:
        query: tuple[tuple[str, str], ...] = ()
        checkpoint = self._checkpoint(source["id"], "")
        watermark = None
        if self._scanner_capability_changed():
            mode = "full"
        if mode in {"incremental", "reconciliation"}:
            watermark = checkpoint.committed_watermark
            if mode == "reconciliation" or not watermark:
                query = ()
            else:
                since = datetime.fromisoformat(watermark.replace("Z", "+00:00"))
                minimum = self.evaluation_time - timedelta(minutes=int(source["execution"].get("modified_since_min_minutes", 30)))
                maximum_age = timedelta(days=int(source["execution"].get("modified_since_max_days", 30)))
                if self.evaluation_time - since > maximum_age:
                    query = ()
                else:
                    if since > minimum:
                        since = minimum
                    query = (("modifiedSince", since.strftime("%Y-%m-%dT%H:%M:%SZ")),)
        result = self._pages(source, {}, query, None)
        result["watermark"] = self.evaluation_time.strftime("%Y-%m-%dT%H:%M:%SZ")
        return result

    def _execute_scanner(self, source: dict, workspace_ids: list[str], mode: str) -> Task:
        logical = logical_task_id(
            source["id"],
            ",".join(sorted(workspace_ids)),
            mode,
            mode,
            self.catalog["catalog_version"],
            self.profile_id,
            f"{self.observation}:{self.scanner_capabilities['fingerprint']}",
        )
        existing = self._load_commit(logical)
        task = Task(logical, source["id"], "", mode, mode, limitations=self._limitations(source["id"]))
        if existing and existing.get("status") in COMPLETE_STATUSES:
            task.status = "duplicate"
            task.detail = "The logical scanner scope is already committed."
            return task
        limit = int(self.batch_size or source["execution"].get("batch_size") or 100)
        documented = int(source["execution"].get("documented_batch_limit") or 100)
        if limit < 1:
            limit = 1
        if limit > documented:
            limit = documented
        requested: list[str] = []
        returned: list[str] = []
        artifacts = []
        requests = 0
        ordered = sorted(workspace_ids)
        for offset in range(0, len(ordered), limit):
            batch = ordered[offset : offset + limit]
            requested.extend(batch)
            pending = next((job for job in self.scan_jobs.values() if job.get("workspaces") == batch and job.get("status") != "Failed"), None)
            if pending:
                scan_id = pending["id"]
                if pending.get("capability_fingerprint") and pending.get("capability_fingerprint") != self.scanner_capabilities["fingerprint"]:
                    task.limitations.append(
                        "Existing scan was submitted under a different Scanner capability configuration. Resume retrieves the original scan and does not apply the new flags."
                    )
            else:
                try:
                    submitted, _, _ = self._send(source, {}, self.scanner_capabilities["query"], {"workspaces": batch})
                except TransportError as exc:
                    task.status = "failed"
                    task.detail = "Ambiguous scanner submission outcome. The scan was not resubmitted."
                    task.artifacts = artifacts
                    return task
                requests += 1
                artifacts.append(self._persist(source, submitted, requests, query=self.scanner_capabilities["query"]))
                if submitted.status_code != 202:
                    task.status = classify_http(submitted.status_code, False, False)
                    task.detail = f"Scanner submission returned HTTP {submitted.status_code}."
                    task.artifacts = artifacts
                    task.requests = requests
                    return task
                scan_id = submitted.json_body()["id"]
                pending = {
                    "id": scan_id,
                    "workspaces": batch,
                    "status": "Submitted",
                    "query": {key: value for key, value in self.scanner_capabilities["query"]},
                    "capability_fingerprint": self.scanner_capabilities["fingerprint"],
                    "capabilities": dict(self.scanner_capabilities["capabilities"]),
                }
                self.scan_jobs[scan_id] = pending
                self._persist_state({"status": "running", "run_id": self.run_id, "acquisition_execution_id": self.acquisition_execution_id, "scan_jobs": self.scan_jobs, "tasks": [], "discovered": self.discovered})
            if self.interrupt_after_scanner_submit:
                task.status = "partial"
                task.detail = f"Interrupted after scan submission {scan_id}."
                task.artifacts = artifacts
                task.requests = requests
                self._persist_state({"status": "interrupted", "run_id": self.run_id, "acquisition_execution_id": self.acquisition_execution_id, "scan_jobs": self.scan_jobs, "tasks": [asdict(task)], "discovered": self.discovered})
                return task
            if pending.get("status") == "complete" and pending.get("returned"):
                returned.extend(pending.get("returned") or [])
                continue
            resumed = self._resume_scan(pending)
            artifacts.extend(resumed.artifacts)
            requests += resumed.requests
            if resumed.status not in COMPLETE_STATUSES:
                task.status = resumed.status
                task.detail = resumed.detail
                task.artifacts = artifacts
                task.requests = requests
                return task
            pending["status"] = "complete"
            pending["returned"] = []
            for artifact in resumed.artifacts:
                if artifact.get("kind") == "result":
                    pending["returned"].extend(artifact.get("workspace_ids") or [])
            for artifact in resumed.artifacts:
                if artifact.get("kind") == "result":
                    returned.extend(artifact.get("workspace_ids", []))
        missing = sorted(set(requested) - set(returned))
        task.artifacts = artifacts
        task.requests = requests
        task.status = "partial" if missing else "complete"
        task.detail = f"missing={missing}" if missing else ""
        coverage = self._scanner_coverage(artifacts, requested)
        task.limitations.append("Scanner acquisition success is distinct from detailed metadata completeness.")
        if task.status == "complete":
            self._commit(source["id"], "", logical, task, self.evaluation_time.strftime("%Y-%m-%dT%H:%M:%SZ"))
            checkpoint = self._checkpoint(source["id"], "")
            if checkpoint.commits:
                checkpoint.commits[-1]["capability_fingerprint"] = self.scanner_capabilities["fingerprint"]
                checkpoint.commits[-1]["scanner_capabilities"] = dict(self.scanner_capabilities["capabilities"])
                self.checkpoints.save(checkpoint)
        self._write_manifest(task)
        self.store.write_bytes(
            ("manifests", f"{task.logical_id}-scanner-coverage.json"),
            json.dumps(coverage, indent=2, sort_keys=True).encode("utf-8"),
        )
        self._harvest_reports(artifacts)
        self._harvest_models(artifacts)
        return task

    def _load_report_inventory(self) -> dict[str, dict]:
        path = self.runtime_root / "report-inventory.json"
        if not path.is_file():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def _save_report_inventory(self) -> None:
        path = self.runtime_root / "report-inventory.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(path, json.dumps(self.report_inventory, indent=2, sort_keys=True) + "\n")

    def _harvest_reports(self, artifacts: list[dict]) -> None:
        for artifact in artifacts:
            if artifact.get("kind") != "result":
                continue
            path = self.runtime_root / artifact["path"]
            if not path.is_file():
                continue
            payload = json.loads(path.read_text(encoding="utf-8"))
            for workspace in payload.get("workspaces") or []:
                if not isinstance(workspace, dict):
                    continue
                for report in workspace.get("reports") or []:
                    if not isinstance(report, dict) or not report.get("id"):
                        continue
                    key = f"{workspace.get('id')}|{report.get('id')}"
                    self.report_inventory[key] = {
                        "workspaceId": workspace.get("id"),
                        "reportId": report.get("id"),
                        "name": report.get("name"),
                        "reportType": report.get("reportType"),
                        "datasetId": report.get("datasetId"),
                        "datasetWorkspaceId": report.get("datasetWorkspaceId"),
                        "discovery_source": "powerbi.workspace_scanner",
                        "modifiedDateTime": report.get("modifiedDateTime"),
                    }
        self._save_report_inventory()

    def _load_model_inventory(self) -> dict[str, dict]:
        path = self.runtime_root / "model-inventory.json"
        if not path.is_file():
            return {}
        return json.loads(path.read_text(encoding="utf-8"))

    def _save_model_inventory(self) -> None:
        path = self.runtime_root / "model-inventory.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(path, json.dumps(self.model_inventory, indent=2, sort_keys=True) + "\n")

    def _harvest_models(self, artifacts: list[dict]) -> None:
        for artifact in artifacts:
            if artifact.get("kind") != "result":
                continue
            path = self.runtime_root / artifact["path"]
            if not path.is_file():
                continue
            payload = json.loads(path.read_text(encoding="utf-8"))
            for workspace in payload.get("workspaces") or []:
                if not isinstance(workspace, dict):
                    continue
                for dataset in workspace.get("datasets") or []:
                    if not isinstance(dataset, dict) or not dataset.get("id"):
                        continue
                    key = f"{workspace.get('id')}|{dataset.get('id')}"
                    self.model_inventory[key] = {
                        "workspaceId": workspace.get("id"),
                        "semanticModelId": dataset.get("id"),
                        "name": dataset.get("name"),
                        "contentProviderType": dataset.get("contentProviderType"),
                        "description": dataset.get("description"),
                        "discovery_source": "powerbi.workspace_scanner",
                        "modifiedDateTime": dataset.get("modifiedDateTime") or workspace.get("modifiedDateTime"),
                    }
        self._save_model_inventory()

    def _definition_context(self, source_id: str) -> dict:
        if source_id == "fabric.semantic_model_definition":
            return {
                "capabilities": self.semantic_model_definitions,
                "inventory": self.model_inventory,
                "id_field": "semanticModelId",
                "allowlist": "semantic_model_allowlist",
                "noun": "semantic model",
                "kind": "semantic_model_definition",
                "coverage": "semantic-model-definition-coverage.json",
                "path_params": lambda candidate: {"workspaceId": candidate["workspaceId"], "semanticModelId": candidate["semanticModelId"]},
                "unsupported": lambda candidate: str(candidate.get("contentProviderType") or "") == "RealTime",
                "unsupported_detail": "RealTime or otherwise unsupported semantic model types are not definition-acquisition candidates.",
                "limitation": "Semantic model definition retrieval requires read and write permission and does not modify the model.",
                "operation_key": lambda resource_id: f"semantic_model:{resource_id}",
            }
        return {
            "capabilities": self.report_definitions,
            "inventory": self.report_inventory,
            "id_field": "reportId",
            "allowlist": "report_allowlist",
            "noun": "report",
            "kind": "report_definition",
            "coverage": "report-definition-coverage.json",
            "path_params": lambda candidate: {"workspaceId": candidate["workspaceId"], "reportId": candidate["reportId"]},
            "unsupported": lambda candidate: str(candidate.get("reportType") or "") == "PaginatedReport",
            "unsupported_detail": "Paginated or otherwise unsupported report types are not definition-acquisition candidates.",
            "limitation": "Report definition retrieval requires read and write permission and does not modify the report.",
            "operation_key": lambda resource_id: resource_id,
        }

    def _definition_due(self, source: dict, candidate: dict, mode: str, targeted: list[str] | None) -> str:
        context = self._definition_context(source["id"])
        config = context["capabilities"]["capabilities"]
        resource_id = candidate[context["id_field"]]
        if targeted or mode == "targeted" or config["acquisition_mode"] == "targeted":
            selected = targeted or []
            return "targeted" if resource_id in selected or f"{candidate['workspaceId']}|{resource_id}" in selected else "out_of_scope"
        if candidate["workspaceId"] and config["workspace_allowlist"] and candidate["workspaceId"] not in config["workspace_allowlist"]:
            return "out_of_scope"
        if config[context["allowlist"]] and resource_id not in config[context["allowlist"]]:
            return "out_of_scope"
        if context["unsupported"](candidate):
            return "unsupported_type"
        checkpoint = self._checkpoint(source["id"], resource_id)
        prior = checkpoint.commits[-1] if checkpoint.commits else {}
        acquisition_mode = mode if mode in {"initial", "incremental", "reconciliation", "targeted"} else config["acquisition_mode"]
        if mode == "full" and acquisition_mode == "incremental" and not prior:
            acquisition_mode = "initial"
        if acquisition_mode in {"initial", "reconciliation"} or mode in {"full", "initial", "reconciliation"}:
            if prior.get("status") == "unsupported":
                return "unsupported_type"
            return "due"
        if prior.get("capability_fingerprint") != context["capabilities"]["fingerprint"]:
            return "due"
        if not prior or prior.get("status") not in COMPLETE_STATUSES | {"unsupported"}:
            return "due"
        if prior.get("status") == "unsupported":
            return "unsupported_type"
        if candidate.get("workspaceId") in set(self.discovered.get("powerbi.modified_workspaces") or []):
            return "due"
        return "not_due"

    def _execute_definitions(self, source: dict, mode: str, resource_ids: list[str] | None) -> list[Task]:
        context = self._definition_context(source["id"])
        inventory = context["inventory"]
        if not inventory and "powerbi.workspace_scanner" not in self.discovery_status:
            return [self._terminal(source, "blocked", f"Required {context['noun']} inventory did not complete.", optional=True)]
        tasks = []
        coverage = {
            "discovered": len(inventory),
            "eligible": 0,
            "out_of_scope": 0,
            "not_due": 0,
            "attempted": 0,
            "complete": 0,
            "unauthorized": 0,
            "unsupported": 0,
            "failed": 0,
            "pending": 0,
            "unchanged": 0,
            "changed": 0,
        }
        id_field = context["id_field"]
        for candidate in sorted(inventory.values(), key=lambda item: (item["workspaceId"], item[id_field])):
            decision = self._definition_due(source, candidate, mode, resource_ids)
            if decision == "out_of_scope":
                coverage["out_of_scope"] += 1
                continue
            if decision == "not_due":
                coverage["not_due"] += 1
                continue
            if decision == "unsupported_type":
                coverage["unsupported"] = coverage.get("unsupported", 0) + 1
                tasks.append(self._terminal(source, "unsupported", context["unsupported_detail"], optional=True))
                tasks[-1].resource_id = candidate[id_field]
                continue
            coverage["eligible"] += 1
            coverage["attempted"] += 1
            task = self._execute_one_definition(source, candidate, mode)
            coverage[task.status] = coverage.get(task.status, 0) + 1
            if self.interrupt_after_definition_accept and task.status == "partial":
                tasks.append(task)
                break
            if "comparison=unchanged" in task.detail:
                coverage["unchanged"] += 1
            if "comparison=changed" in task.detail:
                coverage["changed"] += 1
            tasks.append(task)
        self.store.write_bytes(("manifests", context["coverage"]), json.dumps(coverage, indent=2, sort_keys=True).encode("utf-8"))
        if not tasks:
            tasks.append(self._terminal(source, "complete_empty" if not inventory else "not_due", f"No {context['noun']} definitions were due.", optional=True))
        return tasks

    def _execute_report_definitions(self, source: dict, mode: str, resource_ids: list[str] | None) -> list[Task]:
        return self._execute_definitions(source, mode, resource_ids)

    def _execute_one_definition(self, source: dict, candidate: dict, mode: str) -> Task:
        context = self._definition_context(source["id"])
        capabilities = context["capabilities"]
        resource_id = candidate[context["id_field"]]
        workspace_id = candidate["workspaceId"]
        logical = logical_task_id(source["id"], resource_id, mode, mode, self.catalog["catalog_version"], self.profile_id, f"{self.observation}:{capabilities['fingerprint']}")
        task = Task(logical, source["id"], resource_id, mode, mode, limitations=[context["limitation"]])
        operation_key = context["operation_key"](resource_id)
        pending = self.definition_operations.get(operation_key)
        query = ()
        requested = capabilities["capabilities"].get("requested_format")
        if requested:
            query = (("format", requested),)
        if pending and pending.get("status") not in {"Succeeded", "Failed", "complete"}:
            if pending.get("fingerprint") != capabilities["fingerprint"]:
                task.limitations.append("The existing operation keeps its original configuration. The new configuration is not applied.")
            return self._resume_definition(source, pending, task)
        try:
            response, _, _ = self._send(source, context["path_params"](candidate), query, None)
        except TransportError:
            task.status = "failed"
            task.detail = f"Ambiguous {context['noun']} definition submission outcome. The request was not retried."
            return task
        if response.status_code in {500, 502, 503, 504}:
            task.status = "failed"
            task.detail = f"Ambiguous {context['noun']} definition submission outcome. The POST was not retried."
            task.requests += 1
            task.artifacts.append(self._persist(source, response, task.requests, query=query, resource_id=resource_id))
            return task
        task.requests += 1
        artifact = self._persist(source, response, task.requests, query=query, resource_id=resource_id)
        artifact[context["id_field"]] = resource_id
        artifact["workspace_id"] = workspace_id
        task.artifacts.append(artifact)
        if response.status_code == 202:
            operation_id = response.headers.get("x-ms-operation-id") or response.headers.get("X-Ms-Operation-Id")
            location = response.headers.get("Location") or response.headers.get("location")
            if not self._trusted_operation_location(location, operation_id):
                task.status = "failed"
                task.detail = "Operation location was not a trusted Fabric destination. The authorization token was not forwarded."
                return task
            pending = {
                "id": operation_id,
                "source_id": source["id"],
                "kind": context["kind"],
                "resource_id": resource_id,
                "report_id": resource_id if source["id"] == "fabric.report_definition" else None,
                "semantic_model_id": resource_id if source["id"] == "fabric.semantic_model_definition" else None,
                "workspace_id": workspace_id,
                "status": "accepted",
                "query": list(query),
                "fingerprint": capabilities["fingerprint"],
                "location": location,
                "headers": {
                    "Location": location,
                    "x-ms-operation-id": operation_id,
                    "Retry-After": response.headers.get("Retry-After") or response.headers.get("retry-after"),
                },
                "configuration": dict(capabilities["capabilities"]),
            }
            self.definition_operations[operation_key] = pending
            retry_after = pending["headers"].get("Retry-After")
            if retry_after:
                try:
                    self.sleeper.sleep(float(retry_after))
                except ValueError:
                    pass
            if self.interrupt_after_definition_accept:
                task.status = "partial"
                task.detail = f"Interrupted after operation acceptance {operation_id}."
                self._persist_state({"status": "interrupted", "run_id": self.run_id, "acquisition_execution_id": self.acquisition_execution_id, "definition_operations": self.definition_operations, "tasks": [asdict(task)], "scan_jobs": self.scan_jobs, "discovered": self.discovered, "discovery_status": self.discovery_status})
                return task
            return self._resume_definition(source, pending, task)
        return self._classify_definition_response(source, task, response, resource_id)

    def _trusted_operation_location(self, location: str | None, operation_id: str | None) -> bool:
        if not location or not operation_id:
            return False
        parsed = urlparse(location)
        if (parsed.hostname or "").lower() not in {"api.fabric.microsoft.com"}:
            return False
        return parsed.path.rstrip("/") in {f"/v1/operations/{operation_id}", f"/v1/operations/{operation_id}/result"}

    def _resume_definition(self, source: dict, pending: dict, task: Task) -> Task:
        context = self._definition_context(source["id"])
        operation_id = pending["id"]
        resource_id = pending.get("resource_id") or pending.get("report_id") or pending.get("semantic_model_id")
        status_url = f"https://api.fabric.microsoft.com/v1/operations/{operation_id}"
        for _poll in range(8):
            response, _, _ = self._send_request(source, ApiRequest("GET", status_url, (), None, source["id"], family="fabric"))
            attempts = 1
            while response.status_code in {500, 502, 503, 504} and attempts < self.policy.max_attempts:
                self.sleeper.sleep(0)
                response, _, _ = self._send_request(source, ApiRequest("GET", status_url, (), None, source["id"], family="fabric"))
                attempts += 1
            task.requests += attempts
            task.artifacts.append(self._persist(source, response, task.requests, resource_id=resource_id))
            if response.status_code >= 400:
                task.status = classify_http(response.status_code, False, False)
                task.detail = f"Operation status HTTP {response.status_code}."
                return task
            try:
                status = response.json_body().get("status")
            except Exception:
                task.status = "failed"
                task.detail = "Operation status response could not be parsed."
                return task
            pending["status"] = status
            if status == "Succeeded":
                break
            if status == "Failed":
                task.status = "failed"
                task.detail = f"{context['noun'].capitalize()} definition operation failed."
                return task
            if status not in {"NotStarted", "Running", "Undefined"}:
                task.status = "failed"
                task.detail = f"{context['noun'].capitalize()} definition operation returned an unrecognized status."
                return task
            retry_after = response.headers.get("Retry-After") or response.headers.get("retry-after") or "0"
            try:
                self.sleeper.sleep(float(retry_after))
            except ValueError:
                self.sleeper.sleep(0)
        else:
            task.status = "partial"
            task.detail = f"{context['noun'].capitalize()} definition polling did not reach a terminal state."
            return task
        result_location = response.headers.get("Location") or response.headers.get("location") or f"{status_url}/result"
        if not self._trusted_operation_location(result_location, operation_id):
            task.status = "failed"
            task.detail = "Operation result location was not a trusted Fabric destination. The authorization token was not forwarded."
            return task
        result_request = ApiRequest("GET", f"{status_url}/result", (), None, source["id"], family="fabric")
        result, _, _ = self._send_request(source, result_request)
        attempts = 1
        while result.status_code in {500, 502, 503, 504} and attempts < self.policy.max_attempts:
            self.sleeper.sleep(0)
            result, _, _ = self._send_request(source, result_request)
            attempts += 1
        task.requests += attempts
        return self._classify_definition_response(source, task, result, resource_id)

    def _classify_definition_response(self, source: dict, task: Task, response, resource_id: str) -> Task:
        context = self._definition_context(source["id"])
        artifact = self._persist(source, response, task.requests, resource_id=resource_id)
        artifact["kind"] = "definition"
        artifact[context["id_field"]] = resource_id
        artifact["checksum"] = response_checksum(response.body)
        task.artifacts.append(artifact)
        if response.status_code in {401, 403}:
            task.status = "unauthorized"
            task.detail = f"{context['noun'].capitalize()} definition access is restricted. This is not an empty {context['noun']}."
            return task
        if response.status_code >= 400:
            try:
                error = response.json_body().get("error") or {}
                code = error.get("code") or error.get("errorCode")
            except Exception:
                code = None
            if code == "OperationNotSupportedForItem":
                task.status = "unsupported"
                task.detail = f"{context['noun'].capitalize()} definition retrieval is unsupported for this item."
                self._commit(source["id"], resource_id, task.logical_id, task, artifact["checksum"])
                return task
            task.status = "failed"
            task.detail = f"{context['noun'].capitalize()} definition HTTP {response.status_code}."
            return task
        try:
            payload = response.json_body()
        except Exception:
            task.status = "failed"
            task.detail = f"{context['noun'].capitalize()} definition response could not be parsed. The original payload was preserved."
            return task
        fingerprint = content_fingerprint(payload)
        inspection = inspect_definition(payload)
        prior = self._checkpoint(source["id"], resource_id)
        previous = prior.commits[-1].get("content_fingerprint") if prior.commits else None
        comparison = "no_prior" if not previous else ("unchanged" if previous == fingerprint["fingerprint"] else "changed")
        task.status = "complete"
        requested = context["capabilities"]["capabilities"].get("requested_format")
        selection = "explicit" if requested else "default"
        task.detail = f"comparison={comparison}; format={payload.get('definition', {}).get('format')}; requested={requested or 'default'}; selection={selection}; inspection={inspection['status']}"
        self._commit(source["id"], resource_id, task.logical_id, task, artifact["checksum"])
        checkpoint = self._checkpoint(source["id"], resource_id)
        if checkpoint.commits:
            checkpoint.commits[-1]["content_fingerprint"] = fingerprint["fingerprint"]
            checkpoint.commits[-1]["capability_fingerprint"] = context["capabilities"]["fingerprint"]
            checkpoint.commits[-1]["status"] = "complete"
            checkpoint.commits[-1]["comparison"] = comparison
            self.checkpoints.save(checkpoint)
        self.store.write_bytes(
            ("manifests", f"{resource_id}-definition-inspection.json"),
            json.dumps({"inspection": {"status": inspection["status"], "format": inspection["format"], "limitations": inspection["limitations"]}, "fingerprint": fingerprint, "checksum": artifact["checksum"], "label": "decoded_inspection"}, indent=2, sort_keys=True).encode("utf-8"),
        )
        return task

    def _scanner_capability_changed(self) -> bool:
        checkpoint = self._checkpoint("powerbi.workspace_scanner", "")
        fingerprints = [item.get("capability_fingerprint") for item in checkpoint.commits if item.get("capability_fingerprint")]
        if not fingerprints:
            return False
        return fingerprints[-1] != self.scanner_capabilities["fingerprint"]

    def _scanner_coverage(self, artifacts: list[dict], requested: list[str]) -> dict:
        assessments = []
        for artifact in artifacts:
            if artifact.get("kind") != "result":
                continue
            path = self.runtime_root / artifact["path"]
            if not path.is_file():
                continue
            payload = json.loads(path.read_text(encoding="utf-8"))
            assessments.append(assess_scan_payload(payload, self.scanner_capabilities["capabilities"], artifact.get("workspace_ids")))
        coverage = merge_assessments(assessments, self.scanner_capabilities["capabilities"])
        coverage["effective_flags"] = dict(self.scanner_capabilities["capabilities"])
        coverage["capability_fingerprint"] = self.scanner_capabilities["fingerprint"]
        coverage["config_version"] = self.scanner_capabilities["config_version"]
        coverage["query"] = [{"name": key, "value": value} for key, value in self.scanner_capabilities["query"]]
        coverage["workspaces_requested_ids"] = list(requested)
        return coverage

    def _resume_scan(self, job: dict) -> Task:
        source = self.sources["powerbi.workspace_scanner"]
        task = Task(job["id"], source["id"], job["id"], "", "resume")
        scan_id = job["id"]
        status_url = f"https://api.powerbi.com/v1.0/myorg/admin/workspaces/scanStatus/{scan_id}"
        for _poll in range(8):
            response, _, _ = self._send_request(source, ApiRequest("GET", status_url, (), None, source["id"], family="powerbi"))
            task.requests += 1
            task.artifacts.append(self._persist(source, response, task.requests))
            if response.status_code >= 400:
                task.status = classify_http(response.status_code, False, False)
                task.detail = f"Scan status HTTP {response.status_code}."
                return task
            job["status"] = response.json_body().get("status")
            if job["status"] == "Succeeded":
                break
            if job["status"] == "Failed":
                task.status = "failed"
                task.detail = "Scanner job failed."
                return task
        else:
            task.status = "partial"
            task.detail = "Scanner polling did not reach a terminal state."
            return task
        result_request = ApiRequest("GET", f"https://api.powerbi.com/v1.0/myorg/admin/workspaces/scanResult/{scan_id}", (), None, source["id"], family="powerbi")
        result, _, _ = self._send_request(source, result_request)
        attempts = 1
        while result.status_code in {500, 502, 503, 504} and attempts < self.policy.max_attempts:
            self.sleeper.sleep(0)
            result, _, _ = self._send_request(source, result_request)
            attempts += 1
        task.requests += attempts
        artifact = self._persist(source, result, task.requests)
        workspaces = _workspace_ids(result.json_body()) if result.status_code < 400 else []
        artifact["kind"] = "result"
        artifact["workspace_ids"] = workspaces
        task.artifacts.append(artifact)
        missing = sorted(set(job["workspaces"]) - set(workspaces))
        task.status = "partial" if missing else "complete"
        task.detail = f"missing={missing}" if missing else ""
        return task

    def _supplementary(self, source: dict, task: Task) -> Task:
        relative = source["execution"].get("file")
        if not relative:
            task.status = "unavailable"
            task.detail = "Supplementary evidence file is not configured."
            return task
        path = self.project_root / relative
        if not path.is_file():
            task.status = "unavailable"
            task.detail = "Supplementary evidence file is not available."
            return task
        body = path.read_bytes()
        payload = json.loads(body.decode("utf-8"))
        if payload.get("source_id") != source["id"]:
            task.status = "failed"
            task.detail = "Supplementary source_id does not match the catalog."
            return task
        period = self.evaluation_time.date().isoformat()
        artifact = self.store.write_payload(
            source["id"],
            period,
            f"{self.run_id}-{task.logical_id}",
            1,
            body,
            {"source_id": source["id"], "run_id": self.run_id, "acquisition_execution_id": self.acquisition_execution_id, "origin": "supplementary", "evidence_origin": "supplementary", "simulated": False, "extracted_at": self.observation, "evidence_availability_time": self.observation, "completeness": "complete"},
            None,
            200,
        )
        task.artifacts = [{"path": artifact.relative_path, "sha256": artifact.sha256}]
        task.status = "complete_empty" if not payload.get("records") and not payload.get("document") else "complete"
        task.detail = "Supplementary intake is not a Microsoft API response."
        self._commit(source["id"], "", task.logical_id, task, artifact.sha256)
        self._write_manifest(task)
        return task

    def _send(self, source: dict, path_params: dict, query: tuple[tuple[str, str], ...], body: dict | None):
        policy = source["execution"]["rate_limit_policy"]
        retries = 0
        throttles = 0
        self.limiter.acquire(policy)
        response = self.client.execute_source(source["id"], query=query, body=body, path_params=path_params or None)
        attempts = 1
        method = ((source.get("endpoint") or {}).get("method") or "GET").upper()
        while response.status_code == 429 and attempts < self.policy.max_attempts:
            throttles += 1
            retries += 1
            retry_after = response.headers.get("Retry-After") or response.headers.get("retry-after") or "0"
            try:
                delay = float(retry_after)
            except ValueError:
                delay = 0
            self.limiter.cooldown(policy, delay)
            self.sleeper.sleep(delay)
            self.limiter.acquire(policy)
            response = self.client.execute_source(source["id"], query=query, body=body, path_params=path_params or None)
            attempts += 1
        if response.status_code in {500, 502, 503, 504} and method in {"GET", "HEAD"}:
            while response.status_code in {500, 502, 503, 504} and attempts < self.policy.max_attempts:
                retries += 1
                self.sleeper.sleep(0)
                self.limiter.acquire(policy)
                response = self.client.execute_source(source["id"], query=query, body=body, path_params=path_params or None)
                attempts += 1
        return response, retries, throttles

    def _send_request(self, source: dict, request: ApiRequest):
        policy = "fabric.long_running_operations" if "/operations/" in request.url else source["execution"]["rate_limit_policy"]
        retries = 0
        throttles = 0
        self.limiter.acquire(policy)
        response = self.client.send(request)
        attempts = 1
        while response.status_code == 429 and attempts < self.policy.max_attempts:
            throttles += 1
            retries += 1
            retry_after = response.headers.get("Retry-After") or response.headers.get("retry-after") or "0"
            try:
                delay = float(retry_after)
            except ValueError:
                delay = 0
            self.limiter.cooldown(policy, delay)
            self.sleeper.sleep(delay)
            self.limiter.acquire(policy)
            response = self.client.send(request)
            attempts += 1
        return response, retries, throttles

    def _next(self, source: dict, payload) -> ApiRequest | None:
        if not isinstance(payload, dict):
            return None
        uri = payload.get("continuationUri") or payload.get("@odata.nextLink")
        if uri:
            return ApiRequest("GET", uri, (), None, source["id"], family=source["family"])
        token = payload.get("continuationToken")
        if token:
            base = source.get("endpoint", {}).get("base_url", "").rstrip("/") + source.get("endpoint", {}).get("path", "")
            return ApiRequest("GET", base, (("continuationToken", token),), None, source["id"], family=source["family"])
        return None

    def _path_params(self, source: dict, resource_id: str) -> dict:
        path = (source.get("endpoint") or {}).get("path") or ""
        params = {}
        for name in re.findall(r"\{([^}]+)\}", path):
            if name == "groupId" and resource_id in self.dataset_workspace:
                params[name] = self.dataset_workspace[resource_id]
            elif name == "datasetId":
                params[name] = resource_id
            elif name == "reportId":
                params[name] = resource_id
            else:
                params[name] = resource_id
        return params

    def _persist(self, source: dict, response, sequence: int, query: tuple[tuple[str, str], ...] | None = None, resource_id: str = "") -> dict:
        period = self.evaluation_time.date().isoformat()
        metadata = {
            "source_id": source["id"],
            "run_id": self.run_id,
            "acquisition_execution_id": self.acquisition_execution_id,
            "sequence": sequence,
            "status_code": response.status_code,
            "origin": getattr(response, "origin", "simulated_api"),
            "evidence_origin": getattr(response, "origin", "simulated_api"),
            "simulated": bool(getattr(response, "simulated", True)),
            "extracted_at": self.observation,
            "evidence_availability_time": self.observation,
            "request_context": request_context_from_response(response),
            "response_headers": dict(getattr(response, "headers", {}) or {}),
            "duration_ms": getattr(response, "elapsed_ms", None),
            "tenant_state_version": getattr(getattr(self.client, "transport", None), "tenant_state_version", None) or getattr(getattr(getattr(self.client, "transport", None), "state", None), "version", None),
            "catalog_version": (self.runtime.catalog.get("catalog_version") if getattr(self.runtime, "catalog", None) else None),
        }
        if resource_id:
            metadata["resource_id"] = resource_id
        if source["id"] == "powerbi.workspace_scanner":
            metadata["scanner_capabilities"] = dict(self.scanner_capabilities["capabilities"])
            metadata["capability_fingerprint"] = self.scanner_capabilities["fingerprint"]
            metadata["config_version"] = self.scanner_capabilities["config_version"]
            if query is not None:
                metadata["query"] = [{"name": key, "value": value} for key, value in query]
        if source["id"] in {"fabric.report_definition", "fabric.semantic_model_definition"}:
            resource_token = hashlib.sha256((resource_id or "none").encode("utf-8")).hexdigest()[:8]
            folder = f"{resource_token}-{sequence}-{hashlib.sha256(response.body).hexdigest()[:8]}"
        else:
            folder = f"{self.run_id}-{source['id']}-{sequence}-{hashlib.sha256(response.body).hexdigest()[:8]}"
        if source["id"] == "fabric.report_definition":
            metadata["report_definition_capabilities"] = dict(self.report_definitions["capabilities"])
            metadata["capability_fingerprint"] = self.report_definitions["fingerprint"]
            metadata["config_version"] = self.report_definitions["config_version"]
            metadata["empty_allowlist_policy"] = self.report_definitions["empty_allowlist_policy"]
            if resource_id:
                metadata["report_id"] = resource_id
            if query is not None:
                metadata["query"] = [{"name": key, "value": value} for key, value in query]
        if source["id"] == "fabric.semantic_model_definition":
            metadata["semantic_model_definition_capabilities"] = dict(self.semantic_model_definitions["capabilities"])
            metadata["capability_fingerprint"] = self.semantic_model_definitions["fingerprint"]
            metadata["config_version"] = self.semantic_model_definitions["config_version"]
            metadata["empty_allowlist_policy"] = self.semantic_model_definitions["empty_allowlist_policy"]
            if resource_id:
                metadata["semantic_model_id"] = resource_id
            if query is not None:
                metadata["query"] = [{"name": key, "value": value} for key, value in query]
        artifact = self.store.write_payload(source["id"], period, folder, sequence, response.body, metadata, None, response.status_code)
        return {"path": artifact.relative_path, "sha256": artifact.sha256, "status_code": response.status_code}

    def _checkpoint(self, source_id: str, resource_id: str) -> Checkpoint:
        key = source_id if not resource_id else f"{source_id}__{resource_id}"
        return self.checkpoints.load(key)

    def _commit(self, source_id: str, resource_id: str, logical: str, task: Task, watermark: str | None = None) -> None:
        for artifact in task.artifacts:
            checksum = artifact.get("sha256") if isinstance(artifact, dict) else None
            if checksum and not self.store.evidence.store.payload_exists(checksum):
                raise ContractError("Checkpoint cannot advance before required Bronze evidence is persisted.")
        checkpoint = self._checkpoint(source_id, resource_id)
        checkpoint.committed_watermark = watermark or self.evaluation_time.strftime("%Y-%m-%dT%H:%M:%SZ")
        checkpoint.commits.append(
            {
                "logical_id": logical,
                "observation_start": logical,
                "observation_end": logical,
                "payload_sha256": logical,
                "resource_id": resource_id,
            }
        )
        with self._lock:
            self.checkpoints.save(checkpoint)
        task.checkpoint_after = checkpoint.committed_watermark
        self._write_commit(logical, {"status": task.status, "source_id": source_id, "resource_id": resource_id, "artifacts": task.artifacts, "watermark": checkpoint.committed_watermark})

    def _reconcile_checkpoint(self, pending: dict) -> Task:
        logical = pending["logical_id"]
        record = self._load_commit(logical) or {}
        task = Task(logical, pending["source_id"], pending.get("resource_id", ""), "", "resume")
        artifacts = list(record.get("artifacts") or [])
        missing = [item for item in artifacts if not (self.runtime_root / item["path"]).is_file()]
        if missing or not artifacts:
            task.status = "failed"
            task.detail = "Committed evidence is incomplete and cannot advance the checkpoint."
            return task
        task.artifacts = artifacts
        task.status = record.get("status") if record.get("status") in COMPLETE_STATUSES else "complete"
        self._commit(pending["source_id"], pending.get("resource_id", ""), logical, task, record.get("watermark"))
        task.detail = "Reconciled committed evidence and advanced the checkpoint."
        return task

    def _write_commit(self, logical: str, payload: dict) -> None:
        path = self.runtime_root / "commits" / f"{logical}.json"
        atomic_write_text(path, json.dumps(payload, indent=2, sort_keys=True) + "\n")

    def _load_commit(self, logical: str) -> dict | None:
        path = self.runtime_root / "commits" / f"{logical}.json"
        if not path.is_file():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def _write_manifest(self, task: Task) -> None:
        payload = asdict(task)
        self.store.write_bytes(("manifests", f"{task.logical_id}.json"), json.dumps(payload, indent=2, sort_keys=True, default=str).encode("utf-8"))
        self.store.evidence.store.put_manifest("tasks", task.logical_id, {"immutable": True, "task": payload})

    def _window_text(self, source: dict, window: tuple[date, date] | None, mode: str) -> str:
        if window:
            return f"{window[0].isoformat()}_{window[1].isoformat()}"
        if source["execution"]["strategy"] == "time_window":
            end = self.evaluation_time.date()
            start = end
            if mode in {"incremental", "reconciliation"}:
                checkpoint = self._checkpoint(source["id"], "")
                if checkpoint.committed_watermark:
                    previous = date.fromisoformat(checkpoint.committed_watermark[:10])
                    overlap = max(1, int(source["execution"].get("overlap_days", 1)))
                    start = previous - timedelta(days=overlap - 1)
            return f"{start.isoformat()}_{end.isoformat()}"
        return mode

    def _limitations(self, source_id: str) -> list[str]:
        mapping = {
            "powerbi.gateways": ["Get Gateways is not a tenant-wide unattended gateway inventory."],
            "graph.license_details": ["licenseDetails is not application-authentication-compatible."],
            "powerbi.refreshables": ["Refreshables are not complete individual refresh execution history."],
            "powerbi.refresh_history": ["Workspace-scoped refresh history is not universally accessible."],
            "fabric.items": ["Workspace item inventory is not complete Fabric tenant inventory."],
            "graph.group_members": ["Graph v1.0 direct members omit service principals."],
            "powerbi.admin_unused_artifacts": ["Preview unused artifacts do not replace the consumption-based inactivity methodology."],
        }
        return list(mapping.get(source_id, []))

    def _terminal(self, source: dict, status: str, detail: str, optional: bool = False, parent_status: str = "") -> Task:
        return Task(
            logical_task_id(source["id"], "", status, "full", self.catalog["catalog_version"], self.profile_id, self.observation),
            source["id"],
            "",
            "",
            "full",
            status,
            parent_status=parent_status,
            detail=detail,
            optional=optional or bool(source["execution"].get("optional")),
            limitations=self._limitations(source["id"]),
        )

    def _run_status(self, tasks: list[Task]) -> str:
        relevant = [task for task in tasks if task.status not in {"disabled", "unsupported", "not_due", "duplicate"}]
        if not relevant:
            return "complete"
        failed = [task for task in relevant if task.status in {"failed", "partial", "blocked", "unavailable", "unauthorized"} and not task.optional]
        if not failed:
            return "complete"
        if all(task.status in {"failed"} for task in relevant):
            return "failed"
        return "partial_success"

    def _summary(self, status: str, tasks: list[Task], mode: str) -> dict:
        counts: dict[str, int] = {}
        for task in tasks:
            counts[task.status] = counts.get(task.status, 0) + 1
        return {
            "run_id": self.run_id,
            "status": status,
            "mode": mode,
            "profile": self.profile_id,
            "catalog_version": self.catalog["catalog_version"],
            "evaluation_time": self.observation,
            "uses_legacy_registry": False,
            "scanner_capabilities": dict(self.scanner_capabilities["capabilities"]),
            "scanner_capability_fingerprint": self.scanner_capabilities["fingerprint"],
            "scanner_capability_config_version": self.scanner_capabilities["config_version"],
            "report_definitions_enabled": self.report_definitions["capabilities"]["enabled"],
            "report_definition_fingerprint": self.report_definitions["fingerprint"],
            "semantic_model_definitions_enabled": self.semantic_model_definitions["capabilities"]["enabled"],
            "semantic_model_definition_fingerprint": self.semantic_model_definitions["fingerprint"],
            "requests": sum(task.requests for task in tasks),
            "artifacts": sum(len(task.artifacts) for task in tasks),
            "discovered": {key: len(value) for key, value in self.discovered.items()},
            "status_counts": counts,
            "statuses": STATUSES,
            "rate_limit_waits": self.limiter.waits,
            "workers": self.workers,
            "tasks": [
                {
                    "logical_id": task.logical_id,
                    "source_id": task.source_id,
                    "resource_id": task.resource_id,
                    "status": task.status,
                    "detail": task.detail,
                    "requests": task.requests,
                    "limitations": task.limitations,
                }
                for task in tasks
            ],
        }

    def _persist_state(self, payload: dict) -> None:
        path = self.runtime_root / "execution-state.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_text(path, json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n")

    def _load_state(self) -> dict:
        path = self.runtime_root / "execution-state.json"
        if not path.is_file():
            raise ContractError("No execution state is available to resume.")
        return json.loads(path.read_text(encoding="utf-8"))


class _Interrupt(Exception):
    def __init__(self, detail: str, artifacts: list[dict], requests: int):
        super().__init__(detail)
        self.artifacts = artifacts
        self.requests = requests

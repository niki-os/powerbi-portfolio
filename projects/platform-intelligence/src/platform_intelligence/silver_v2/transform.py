"""Standardized DE-06B entity and observation construction."""

from __future__ import annotations

import re
from datetime import date, datetime

from platform_intelligence.silver_v2.extract import artifact_type, graph_member_type, records, scanner_result, values, workspace_tags
from platform_intelligence.silver_v2.history import completeness_of, envelope
from platform_intelligence.silver_v2.identity import entity_key, lineage_key, observation_key
from platform_intelligence.silver_v2.quality import issue
from platform_intelligence.silver_v2.identity_resolution import reconcile_structural_identity
from platform_intelligence.silver_v2.lineage import DE06D_TABLES, apply_lineage
from platform_intelligence.silver_v2.finalization import DE06F_TABLES, apply_finalization
from platform_intelligence.silver_v2.operational import DE06E_TABLES, apply_operational
from platform_intelligence.silver_v2.structural import DE06C_TABLES, consume_definition, consume_scanner_structure


def _origin(observation: dict) -> str:
    return ((observation.get("provenance") or {}).get("origin") or "unknown")


def _permission_date(value):
    if not value:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _payload_id(observation: dict) -> str | None:
    return (observation.get("response") or {}).get("payload_id")


GROUP_RE = re.compile(r"/groups/([0-9a-fA-F-]{36})")


def _workspace_id_from_request(observation: dict) -> str | None:
    request = observation.get("request") or {}
    text = str(request.get("sanitized_url") or request.get("destination") or "")
    match = GROUP_RE.search(text)
    return match.group(1) if match else None


class Builder:
    def __init__(self, context, selected: list[dict]):
        self.context = context
        self.selected = selected
        self.tables: dict[str, list[dict]] = {
            name: []
            for name in [
                "tenant",
                "capacity",
                "capacity_observation",
                "workspace",
                "workspace_observation",
                "artifact",
                "artifact_observation",
                "directory_principal",
                "directory_principal_observation",
                "group_membership_observation",
                "unresolved_principal",
                "workspace_role_assignment",
                "artifact_permission_assignment",
                "report",
                "report_observation",
                "semantic_model",
                "semantic_model_observation",
                "evidence_lineage",
                "completeness_record",
                "transformation_run",
                "data_quality_issue",
                *DE06C_TABLES,
                *DE06D_TABLES,
                *DE06E_TABLES,
                *DE06F_TABLES,
            ]
        }
        self.seen = {name: set() for name in self.tables}
        self.upn_index: dict[str, str] = {}
        self.id_index: dict[str, str] = {}
        self.lineage_by_observation: dict[str, str] = {}
        self.origins: set[str] = set()
        self.membership_groups_observed: set[str] = set()
        self.observation_by_id: dict[str, dict] = {}
        self.definition_bindings: dict = {}
        self.binding_effective: dict = {}
        self.shared_expression_names: dict = {}
        self.shared_expression_owners: dict = {}

    def add(self, table: str, row: dict, key: tuple) -> None:
        if key in self.seen[table]:
            return
        self.seen[table].add(key)
        self.tables[table].append(row)

    def lineage_for(self, observation: dict) -> str:
        observation_id = observation["observation_id"]
        if observation_id in self.lineage_by_observation:
            return self.lineage_by_observation[observation_id]
        lineage_id = lineage_key(observation_id, _payload_id(observation), self.context.run_id)
        env = envelope(observation, self.context.run_id, lineage_id)
        self.add(
            "evidence_lineage",
            {
                "lineage_id": lineage_id,
                "source_observation_id": observation_id,
                "payload_id": _payload_id(observation),
                "source_id": observation.get("source_id"),
                "definition_part_path": None,
                "origin": _origin(observation),
                **{key: env[key] for key in ("tenant_id", "evidence_availability_at", "acquired_at", "completeness_status", "transformation_run_id")},
            },
            (lineage_id,),
        )
        self.lineage_by_observation[observation_id] = lineage_id
        self.origins.add(_origin(observation))
        return lineage_id

    def completeness(self, observation: dict, scope_kind: str, scope_key: str, status: str | None = None) -> None:
        lineage_id = self.lineage_for(observation)
        env = envelope(observation, self.context.run_id, lineage_id)
        completeness_id = observation_key("completeness", scope_kind, scope_key, observation["observation_id"])
        self.add(
            "completeness_record",
            {
                **env,
                "completeness_id": completeness_id,
                "scope_kind": scope_kind,
                "scope_key": scope_key,
                "completeness_status": status or env["completeness_status"],
            },
            (completeness_id,),
        )

    def tenant_row(self) -> None:
        self.add("tenant", {"tenant_id": self.context.tenant_id, "tenant_display_name": "Kinfield Fictional"}, (self.context.tenant_id,))

    def ensure_workspace(self, workspace_id: str) -> str:
        key = entity_key(self.context.tenant_id, "workspace", workspace_id)
        self.add("workspace", {"workspace_key": key, "tenant_id": self.context.tenant_id, "workspace_id": workspace_id}, (key,))
        return key

    def ensure_capacity(self, capacity_id: str) -> str:
        key = entity_key(self.context.tenant_id, "capacity", capacity_id)
        self.add("capacity", {"capacity_key": key, "tenant_id": self.context.tenant_id, "capacity_id": capacity_id}, (key,))
        return key

    def ensure_artifact(self, native_id: str, kind: str) -> str:
        typed = next((row for row in self.tables["artifact"] if row["artifact_id"] == native_id and row["artifact_type"] != "Unknown"), None)
        if typed and kind == "Unknown":
            return typed["artifact_key"]
        key = entity_key(self.context.tenant_id, kind, native_id)
        self.add("artifact", {"artifact_key": key, "tenant_id": self.context.tenant_id, "artifact_id": native_id, "artifact_type": kind}, (key,))
        if kind == "Report":
            report_key = entity_key(self.context.tenant_id, "report", native_id)
            self.add("report", {"report_key": report_key, "artifact_key": key, "tenant_id": self.context.tenant_id, "report_id": native_id}, (report_key,))
        if kind == "SemanticModel":
            model_key = entity_key(self.context.tenant_id, "semantic_model", native_id)
            self.add("semantic_model", {"model_key": model_key, "artifact_key": key, "tenant_id": self.context.tenant_id, "model_id": native_id}, (model_key,))
        return key

    def ensure_principal(self, principal_id: str, principal_type: str) -> str:
        key = entity_key(self.context.tenant_id, "directory_principal", principal_id)
        existing = next((row for row in self.tables["directory_principal"] if row["principal_key"] == key), None)
        if existing and existing["principal_type"] == "Unknown" and principal_type != "Unknown":
            existing["principal_type"] = principal_type
        self.add(
            "directory_principal",
            {"principal_key": key, "tenant_id": self.context.tenant_id, "principal_id": principal_id, "principal_type": principal_type},
            (key,),
        )
        self.id_index[principal_id.lower()] = key
        return key

    def resolve_principal(self, reference: str | None) -> tuple[str | None, str | None]:
        if not reference:
            return None, None
        lowered = reference.lower()
        if lowered in self.id_index:
            return self.id_index[lowered], reference if reference in {row["principal_id"] for row in self.tables["directory_principal"]} else self._principal_id_for_key(self.id_index[lowered])
        if lowered in self.upn_index:
            key = self.upn_index[lowered]
            return key, self._principal_id_for_key(key)
        return None, reference

    def _principal_id_for_key(self, key: str) -> str | None:
        for row in self.tables["directory_principal"]:
            if row["principal_key"] == key:
                return row["principal_id"]
        return None

    def record_unresolved(self, observation: dict, reference: str) -> None:
        lineage_id = self.lineage_for(observation)
        env = envelope(observation, self.context.run_id, lineage_id)
        unresolved_id = observation_key("unresolved", observation["observation_id"], reference)
        self.add(
            "unresolved_principal",
            {"unresolved_principal_id": unresolved_id, "principal_reference": reference, "resolution_status": "unresolved", **env},
            (unresolved_id,),
        )

    def observe_workspace(self, observation: dict, workspace_id: str, attrs: dict) -> None:
        workspace_key = self.ensure_workspace(workspace_id)
        lineage_id = self.lineage_for(observation)
        env = envelope(observation, self.context.run_id, lineage_id)
        observation_id = observation_key("workspace_observation", workspace_key, observation["observation_id"], observation.get("source_id") or "")
        self.add(
            "workspace_observation",
            {
                "workspace_observation_id": observation_id,
                "workspace_key": workspace_key,
                "workspace_name": attrs.get("workspace_name"),
                "workspace_type": attrs.get("workspace_type"),
                "workspace_state": attrs.get("workspace_state"),
                "capacity_id": attrs.get("capacity_id"),
                "workspace_description": attrs.get("workspace_description"),
                "domain_id": attrs.get("domain_id"),
                "is_on_dedicated_capacity": attrs.get("is_on_dedicated_capacity"),
                "workspace_tags": attrs.get("workspace_tags"),
                "source_id": observation.get("source_id"),
                **env,
            },
            (observation_id,),
        )
        if attrs.get("capacity_id"):
            self.ensure_capacity(attrs["capacity_id"])

    def observe_artifact(self, observation: dict, native_id: str, kind: str, workspace_id: str | None, name: str | None) -> str:
        artifact_key = self.ensure_artifact(native_id, kind)
        workspace_key = self.ensure_workspace(workspace_id) if workspace_id else None
        lineage_id = self.lineage_for(observation)
        env = envelope(observation, self.context.run_id, lineage_id)
        observation_id = observation_key("artifact_observation", artifact_key, observation["observation_id"], observation.get("source_id") or "")
        self.add(
            "artifact_observation",
            {
                "artifact_observation_id": observation_id,
                "artifact_key": artifact_key,
                "workspace_key": workspace_key,
                "artifact_name": name,
                "source_id": observation.get("source_id"),
                **env,
            },
            (observation_id,),
        )
        return artifact_key

    def observe_report(self, observation: dict, report: dict, workspace_id: str | None) -> None:
        report_id = report.get("id")
        if not report_id:
            return
        self.observe_artifact(observation, report_id, "Report", workspace_id, report.get("name") or report.get("displayName"))
        report_key = entity_key(self.context.tenant_id, "report", report_id)
        effective_start = report.get("datasetEffectiveStart") or report.get("effective_start_at")
        effective_end = report.get("datasetEffectiveEnd") or report.get("effective_end_at")
        if effective_start or effective_end:
            self.binding_effective[(report_key, observation["observation_id"])] = {
                "effective_start_at": effective_start,
                "effective_end_at": effective_end,
            }
        workspace_key = self.ensure_workspace(workspace_id) if workspace_id else None
        lineage_id = self.lineage_for(observation)
        env = envelope(observation, self.context.run_id, lineage_id)
        observation_id = observation_key("report_observation", report_key, observation["observation_id"], observation.get("source_id") or "")
        self.add(
            "report_observation",
            {
                "report_observation_id": observation_id,
                "report_key": report_key,
                "workspace_key": workspace_key,
                "report_name": report.get("name") or report.get("displayName"),
                "dataset_id": report.get("datasetId"),
                "dataset_workspace_id": report.get("datasetWorkspaceId"),
                "report_format": report.get("format"),
                "report_type": report.get("reportType"),
                "endorsement": (report.get("endorsementDetails") or {}).get("endorsement") if isinstance(report.get("endorsementDetails"), dict) else report.get("endorsement"),
                "created_by": report.get("createdBy"),
                "created_at": report.get("createdDateTime"),
                "modified_by": report.get("modifiedBy"),
                "sensitivity_label": (report.get("sensitivityLabel") or {}).get("labelId") if isinstance(report.get("sensitivityLabel"), dict) else report.get("sensitivityLabel"),
                "web_url": report.get("webUrl"),
                **env,
            },
            (observation_id,),
        )
        for user in report.get("users") or []:
            self.observe_artifact_permission(observation, report_id, "Report", user, observation.get("source_id") or "powerbi.workspace_scanner")

    def observe_model(self, observation: dict, model: dict, workspace_id: str | None) -> None:
        model_id = model.get("id")
        if not model_id:
            return
        self.observe_artifact(observation, model_id, "SemanticModel", workspace_id, model.get("name") or model.get("displayName"))
        model_key = entity_key(self.context.tenant_id, "semantic_model", model_id)
        workspace_key = self.ensure_workspace(workspace_id) if workspace_id else None
        lineage_id = self.lineage_for(observation)
        env = envelope(observation, self.context.run_id, lineage_id)
        observation_id = observation_key("model_observation", model_key, observation["observation_id"], observation.get("source_id") or "")
        self.add(
            "semantic_model_observation",
            {
                "model_observation_id": observation_id,
                "model_key": model_key,
                "workspace_key": workspace_key,
                "model_name": model.get("name") or model.get("displayName"),
                "model_description": model.get("description"),
                "configured_by": model.get("configuredBy"),
                "target_storage_mode": model.get("targetStorageMode"),
                "schema_retrieval_error": model.get("schemaRetrievalError"),
                "schema_may_not_be_up_to_date": model.get("schemaMayNotBeUpToDate"),
                "is_refreshable": model.get("isRefreshable"),
                **env,
            },
            (observation_id,),
        )
        for user in model.get("users") or []:
            self.observe_artifact_permission(observation, model_id, "SemanticModel", user, observation.get("source_id") or "powerbi.workspace_scanner")

    def observe_artifact_permission(self, observation: dict, artifact_id: str, kind: str, user: dict, evidence_source: str) -> None:
        artifact_key = self.ensure_artifact(artifact_id, kind)
        principal_ref = user.get("graphId") or user.get("identifier") or user.get("principal_id")
        principal_key, principal_id = self.resolve_principal(principal_ref)
        if principal_ref and principal_key is None:
            self.record_unresolved(observation, str(principal_ref))
        access_right = user.get("reportUserAccessRight") or user.get("datasetUserAccessRight") or user.get("permission") or user.get("accessRight")
        lineage_id = self.lineage_for(observation)
        env = envelope(observation, self.context.run_id, lineage_id)
        assignment_id = observation_key("permission", artifact_key, str(principal_id or principal_ref or ""), str(access_right or ""), observation["observation_id"], evidence_source)
        self.add(
            "artifact_permission_assignment",
            {
                "permission_assignment_id": assignment_id,
                "artifact_key": artifact_key,
                "principal_id": principal_id or principal_ref,
                "access_right": access_right,
                "evidence_source": evidence_source,
                "workspace_id": user.get("workspace_id"),
                "effective_from": _permission_date(user.get("effective_from")),
                "effective_to": _permission_date(user.get("effective_to")),
                "observation_kind": user.get("observation_kind"),
                **env,
            },
            (assignment_id,),
        )

    def observe_principal(self, observation: dict, item: dict, principal_type: str) -> None:
        principal_id = item.get("id")
        if not principal_id:
            return
        principal_key = self.ensure_principal(principal_id, principal_type)
        if item.get("userPrincipalName"):
            self.upn_index[str(item["userPrincipalName"]).lower()] = principal_key
        if item.get("mail"):
            self.upn_index.setdefault(str(item["mail"]).lower(), principal_key)
        lineage_id = self.lineage_for(observation)
        env = envelope(observation, self.context.run_id, lineage_id)
        observation_id = observation_key("principal_observation", principal_key, observation["observation_id"])
        user_type = item.get("userType")
        if principal_type == "Group":
            user_type = "security" if item.get("securityEnabled") else ("mail" if item.get("mailEnabled") else user_type)
        if principal_type == "ServicePrincipal":
            user_type = item.get("servicePrincipalType")
        self.add(
            "directory_principal_observation",
            {
                "principal_observation_id": observation_id,
                "principal_key": principal_key,
                "display_name": item.get("displayName"),
                "user_principal_name": item.get("userPrincipalName"),
                "account_enabled": item.get("accountEnabled"),
                "user_type": user_type,
                **env,
            },
            (observation_id,),
        )

    def build(self) -> dict[str, list[dict]]:
        self.tenant_row()
        directory_sources = {"graph.users", "graph.groups", "graph.service_principals"}
        inventory_sources = {
            "powerbi.capacities",
            "fabric.admin_workspaces",
            "fabric.items",
            "fabric.admin_items",
            "powerbi.workspace_scanner",
            "powerbi.admin_reports",
            "powerbi.admin_datasets",
        }
        directory_first = [item for item in self.selected if item["observation"].get("source_id") in directory_sources]
        inventory_next = [item for item in self.selected if item["observation"].get("source_id") in inventory_sources]
        remainder = [item for item in self.selected if item["observation"].get("source_id") not in directory_sources | inventory_sources]
        for item in directory_first + inventory_next + remainder:
            self.consume(item["observation"], item["payload"])
        reconcile_structural_identity(self)
        apply_lineage(self)
        apply_operational(self)
        apply_finalization(self)
        self.finalize_quality()
        first = self.selected[0]["observation"] if self.selected else None
        available = ((first or {}).get("timing") or {}).get("evidence_availability_time") or self.context.cutoff or "2026-12-15T12:00:00Z"
        lineage_id = self.lineage_for(first) if first else observation_key("lineage", self.context.run_id)
        self.add(
            "transformation_run",
            {
                "transformation_run_id": self.context.run_id,
                "schema_version": self.context.schema_version,
                "started_at": self.context.started_at or available,
                "completed_at": available,
                "run_status": "complete",
                "tenant_id": self.context.tenant_id,
                "source_observation_id": (first or {}).get("observation_id") or "none",
                "evidence_availability_at": available,
                "acquired_at": available,
                "completeness_status": "complete" if self.selected else "missing",
                "lineage_id": lineage_id,
            },
            (self.context.run_id,),
        )
        return self.tables

    def finalize_quality(self) -> None:
        dummy = self.selected[0]["observation"] if self.selected else None
        if dummy is None:
            return
        access_workspaces = {row["workspace_key"] for row in self.tables["workspace_role_assignment"]}
        access_observations = [item["observation"] for item in self.selected if item["observation"].get("source_id") in {"powerbi.workspace_access", "powerbi.workspace_scanner"}]
        access_observation = access_observations[-1] if access_observations else dummy
        for workspace in self.tables["workspace"]:
            if workspace["workspace_key"] not in access_workspaces:
                self.completeness(access_observation, "relationship", workspace["workspace_key"], "missing")
        definition_observation = next((item["observation"] for item in self.selected if item["observation"].get("source_id") in {"fabric.report_definition", "fabric.semantic_model_definition"}), dummy)
        report_definitions = {row["report_key"]: row for row in self.tables["report_definition_observation"]}
        model_definitions = {row["model_key"]: row for row in self.tables["semantic_model_definition_observation"]}
        for report in self.tables["report"]:
            related = report_definitions.get(report["report_key"])
            source_observation = self.observation_by_id.get((related or {}).get("source_observation_id"), definition_observation)
            status = "not_evaluated" if related is None else related.get("completeness_status")
            if related and related.get("parser_status") == "parsed":
                status = "complete"
            elif related and related.get("parser_status") == "partial":
                status = "partial"
            elif related and related.get("parser_status") in {"unauthorized", "unsupported", "failed", "incomplete"}:
                status = related.get("parser_status") if related.get("parser_status") != "failed" else "parse_failure"
            self.completeness(source_observation, "attribute", report["report_key"], status)
        for model in self.tables["semantic_model"]:
            related = model_definitions.get(model["model_key"])
            source_observation = self.observation_by_id.get((related or {}).get("source_observation_id"), definition_observation)
            status = "not_evaluated" if related is None else related.get("completeness_status")
            if related and related.get("parser_status") == "parsed":
                status = "complete"
            elif related and related.get("parser_status") == "partial":
                status = "partial"
            elif related and related.get("parser_status") in {"unauthorized", "unsupported", "failed", "incomplete"}:
                status = related.get("parser_status") if related.get("parser_status") != "failed" else "parse_failure"
            self.completeness(source_observation, "attribute", model["model_key"], status)
        for row in self.tables["workspace_observation"]:
            if row.get("source_id") == "fabric.admin_workspaces" and not row.get("capacity_id"):
                source_observation = self.observation_by_id.get(row["source_observation_id"], dummy)
                self.completeness(source_observation, "attribute", row["workspace_key"] + ":capacity_id", "missing")
        for group in self.tables["directory_principal"]:
            if group.get("principal_type") != "Group":
                continue
            if group["principal_id"] not in self.membership_groups_observed:
                group_observation = next((item["observation"] for item in self.selected if item["observation"].get("source_id") == "graph.groups"), dummy)
                self.completeness(group_observation, "relationship", group["principal_id"], "missing")
        for unresolved in self.tables["unresolved_principal"]:
            source_observation = self.observation_by_id.get(unresolved["source_observation_id"], dummy)
            self.completeness(source_observation, "entity", unresolved["principal_reference"], "unresolved_reference")
            quality_row = issue(
                self.context.run_id,
                "unresolved_principal",
                "unresolved_reference",
                "warning",
                f"Principal reference {unresolved['principal_reference']} could not be resolved",
                self.context.tenant_id,
                unresolved["source_observation_id"],
                unresolved["evidence_availability_at"],
                unresolved["lineage_id"],
            )
            self.add("data_quality_issue", quality_row, (quality_row["issue_id"],))
        permission_observation = next((item["observation"] for item in self.selected if item["observation"].get("source_id") == "supplementary.item_permissions"), dummy)
        for artifact in self.tables["artifact"]:
            if artifact["artifact_type"] == "Unknown":
                lineage_id = self.lineage_for(permission_observation)
                quality_row = issue(
                    self.context.run_id,
                    "artifact",
                    "unresolved_reference",
                    "warning",
                    f"Artifact {artifact['artifact_id']} was referenced without inventory type evidence",
                    self.context.tenant_id,
                    permission_observation["observation_id"],
                    ((permission_observation.get("timing") or {}).get("evidence_availability_time") or "2026-12-15T12:00:00Z"),
                    lineage_id,
                )
                self.add("data_quality_issue", quality_row, (quality_row["issue_id"],))

    def consume(self, observation: dict, payload: object) -> None:
        source_id = observation.get("source_id")
        status = completeness_of(observation)
        self.observation_by_id[observation["observation_id"]] = observation
        self.lineage_for(observation)
        self.completeness(observation, "source", source_id or "unknown", status)
        if observation.get("tenant_id") and observation.get("tenant_id") != self.context.tenant_id:
            quality_row = issue(
                self.context.run_id,
                "tenant",
                "baseline_isolation",
                "fatal",
                f"Observation tenant {observation.get('tenant_id')} does not match {self.context.tenant_id}",
                self.context.tenant_id,
                observation["observation_id"],
                ((observation.get("timing") or {}).get("evidence_availability_time") or "2026-12-15T12:00:00Z"),
                self.lineage_for(observation),
            )
            self.add("data_quality_issue", quality_row, (quality_row["issue_id"],))
            return
        if source_id in {"fabric.report_definition", "fabric.semantic_model_definition"}:
            consume_definition(self, observation, payload)
            return
        if status in {"unauthorized", "failed", "pending"}:
            if source_id in {"graph.group_members", "graph.group_transitive_members"}:
                group_id = observation.get("resource_id") or source_id
                self.membership_groups_observed.add(group_id)
                self.completeness(observation, "relationship", group_id, status)
            return
        if status == "partial":
            if source_id in {"graph.group_members", "graph.group_transitive_members"}:
                group_id = observation.get("resource_id") or source_id
                self.membership_groups_observed.add(group_id)
                self.completeness(observation, "relationship", group_id, "partial")
                if payload is not None:
                    self._consume_membership(observation, payload, source_id)
                return
            if payload is None:
                return
        elif status != "complete" or payload is None:
            return
        if source_id == "powerbi.workspace_scanner":
            result = scanner_result(payload)
            if result is None:
                return
            for workspace in result.get("workspaces") or []:
                workspace_id = workspace.get("id")
                if not workspace_id:
                    continue
                self.observe_workspace(
                    observation,
                    workspace_id,
                    {
                        "workspace_name": workspace.get("name") or workspace.get("displayName"),
                        "workspace_type": workspace.get("type"),
                        "workspace_state": workspace.get("state"),
                        "capacity_id": workspace.get("capacityId"),
                        "workspace_description": workspace.get("description"),
                        "domain_id": workspace.get("domainId"),
                        "is_on_dedicated_capacity": workspace.get("isOnDedicatedCapacity"),
                        "workspace_tags": workspace_tags(workspace),
                    },
                )
                for report in workspace.get("reports") or []:
                    self.observe_report(observation, report, workspace_id)
                for model in workspace.get("datasets") or []:
                    self.observe_model(observation, model, workspace_id)
                for dashboard in workspace.get("dashboards") or []:
                    if dashboard.get("id"):
                        self.observe_artifact(observation, dashboard["id"], "Dashboard", workspace_id, dashboard.get("displayName") or dashboard.get("name"))
                for dataflow in workspace.get("dataflows") or []:
                    native = dataflow.get("objectId") or dataflow.get("id")
                    if native:
                        self.observe_artifact(observation, native, "Dataflow", workspace_id, dataflow.get("name"))
                for user in workspace.get("users") or []:
                    self.observe_workspace_role(observation, workspace_id, user, "powerbi.workspace_scanner")
            consume_scanner_structure(self, observation, payload)
            return
        if source_id == "fabric.admin_workspaces":
            for workspace in values(payload):
                workspace_id = workspace.get("id")
                if not workspace_id:
                    continue
                self.observe_workspace(
                    observation,
                    workspace_id,
                    {
                        "workspace_name": workspace.get("displayName") or workspace.get("name"),
                        "workspace_type": workspace.get("type"),
                        "workspace_state": workspace.get("state"),
                        "capacity_id": workspace.get("capacityId"),
                        "workspace_description": workspace.get("description"),
                        "domain_id": workspace.get("domainId"),
                        "is_on_dedicated_capacity": workspace.get("isOnDedicatedCapacity"),
                        "workspace_tags": workspace_tags(workspace),
                    },
                )
            return
        if source_id in {"fabric.items", "fabric.admin_items"}:
            workspace_id = observation.get("resource_id") or observation.get("workspace_id")
            for item in values(payload):
                native = item.get("id")
                if not native:
                    continue
                kind = artifact_type(item.get("type"))
                item_workspace = item.get("workspaceId") or workspace_id
                self.observe_artifact(observation, native, kind, item_workspace, item.get("displayName") or item.get("name"))
                if kind == "Report":
                    self.observe_report(observation, {"id": native, "name": item.get("displayName") or item.get("name"), "datasetId": item.get("datasetId")}, item_workspace)
                if kind == "SemanticModel":
                    self.observe_model(observation, {"id": native, "name": item.get("displayName") or item.get("name"), "description": item.get("description")}, item_workspace)
            return
        if source_id == "powerbi.capacities":
            for item in values(payload):
                capacity_id = item.get("id")
                if not capacity_id:
                    continue
                capacity_key = self.ensure_capacity(capacity_id)
                lineage_id = self.lineage_for(observation)
                env = envelope(observation, self.context.run_id, lineage_id)
                observation_id = observation_key("capacity_observation", capacity_key, observation["observation_id"])
                self.add(
                    "capacity_observation",
                    {
                        "capacity_observation_id": observation_id,
                        "capacity_key": capacity_key,
                        "capacity_name": item.get("displayName"),
                        "sku_name": item.get("sku"),
                        "capacity_state": item.get("state"),
                        "region_name": item.get("region"),
                        **env,
                    },
                    (observation_id,),
                )
            return
        if source_id == "powerbi.admin_reports":
            for report in values(payload):
                self.observe_report(observation, report, report.get("workspaceId"))
            return
        if source_id == "powerbi.admin_datasets":
            for model in values(payload):
                self.observe_model(observation, model, model.get("workspaceId"))
            return
        if source_id == "powerbi.workspace_access":
            workspace_id = observation.get("resource_id") or observation.get("workspace_id") or _workspace_id_from_request(observation)
            if not workspace_id:
                return
            rows = values(payload)
            if not rows:
                self.completeness(observation, "resource", workspace_id, "complete_empty")
            for user in rows:
                self.observe_workspace_role(observation, workspace_id, user, "powerbi.workspace_access")
            return
        if source_id == "graph.users":
            for item in values(payload):
                self.observe_principal(observation, item, "User")
            return
        if source_id == "graph.groups":
            for item in values(payload):
                self.observe_principal(observation, item, "Group")
            return
        if source_id == "graph.service_principals":
            for item in values(payload):
                self.observe_principal(observation, item, "ServicePrincipal")
            return
        if source_id in {"graph.group_members", "graph.group_transitive_members"}:
            self._consume_membership(observation, payload, source_id)
            return
        if source_id == "supplementary.item_permissions":
            rows = records(payload)
            if not rows:
                self.completeness(observation, "source", source_id, "complete_empty")
            for record in rows:
                item_id = record.get("item_id")
                if not item_id:
                    continue
                kind = "Unknown"
                existing = next((row for row in self.tables["artifact"] if row["artifact_id"] == item_id), None)
                if existing:
                    kind = existing["artifact_type"]
                self.observe_artifact_permission(observation, item_id, kind, record, source_id)
            return

    def _consume_membership(self, observation: dict, payload: object, source_id: str) -> None:
        group_id = observation.get("resource_id")
        if not group_id:
            return
        self.membership_groups_observed.add(group_id)
        group_key = self.ensure_principal(group_id, "Group")
        members = values(payload)
        kind = "direct" if source_id == "graph.group_members" else "transitive_source"
        status = completeness_of(observation)
        if not members and status == "complete":
            self.completeness(observation, "relationship", group_id, "complete_empty")
        elif status == "complete":
            self.completeness(observation, "relationship", group_id, "complete")
        for member in members:
            member_id = member.get("id")
            member_type = graph_member_type(member)
            member_key = self.ensure_principal(member_id, member_type) if member_id else None
            if not member_id:
                self.record_unresolved(observation, member.get("displayName") or "missing-member-id")
            lineage_id = self.lineage_for(observation)
            env = envelope(observation, self.context.run_id, lineage_id)
            membership_id = observation_key("membership", group_key, member_key or "", kind, observation["observation_id"], member_id or "")
            self.add(
                "group_membership_observation",
                {
                    "membership_observation_id": membership_id,
                    "group_principal_key": group_key,
                    "member_principal_key": member_key,
                    "member_principal_id": member_id,
                    "membership_kind": kind,
                    **env,
                },
                (membership_id,),
            )

    def observe_workspace_role(self, observation: dict, workspace_id: str, user: dict, source_id: str) -> None:
        workspace_key = self.ensure_workspace(workspace_id)
        reference = user.get("graphId") or user.get("identifier") or user.get("principal_id")
        principal_key, principal_id = self.resolve_principal(reference)
        if reference and principal_key is None:
            self.record_unresolved(observation, str(reference))
        role = user.get("groupUserAccessRight") or user.get("workspaceRole")
        lineage_id = self.lineage_for(observation)
        env = envelope(observation, self.context.run_id, lineage_id)
        assignment_id = observation_key("role", workspace_key, str(principal_key or reference or ""), str(role or ""), observation["observation_id"], source_id)
        self.add(
            "workspace_role_assignment",
            {
                "role_assignment_id": assignment_id,
                "workspace_key": workspace_key,
                "principal_key": principal_key,
                "principal_id": principal_id or reference,
                "principal_type": user.get("principalType"),
                "workspace_role": role,
                **env,
            },
            (assignment_id,),
        )

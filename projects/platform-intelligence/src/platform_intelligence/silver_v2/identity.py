"""Deterministic Silver identity helpers."""

from __future__ import annotations

import hashlib


def entity_key(tenant_id: str, resource_type: str, native_id: str) -> str:
    if not tenant_id or not resource_type or not native_id:
        raise ValueError("Identity requires tenant, resource type, and native identifier.")
    material = f"{tenant_id}|{resource_type}|{native_id}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def observation_key(*parts: str) -> str:
    material = "|".join("" if part is None else str(part) for part in parts)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def lineage_key(observation_id: str, payload_id: str | None, run_id: str) -> str:
    return observation_key("lineage", observation_id, payload_id or "", run_id)

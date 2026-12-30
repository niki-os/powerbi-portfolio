"""Silver transformation state, separate from acquisition checkpoints."""

from __future__ import annotations

import json
from pathlib import Path


def state_path(output_root: Path, baseline_id: str, schema_version: str) -> Path:
    return output_root / baseline_id / schema_version / "state.json"


def load_state(path: Path) -> dict | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def compatible(state: dict | None, *, schema_version: str, transform_version: str, identity_version: str, authority_version: str) -> bool:
    if not state:
        return False
    return (
        state.get("schema_version") == schema_version
        and state.get("transform_version") == transform_version
        and state.get("identity_version") == identity_version
        and state.get("authority_version") == authority_version
        and state.get("run_status") == "complete"
    )

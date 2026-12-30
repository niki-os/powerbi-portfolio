"""Silver-facing Bronze reader. Consumers do not need physical storage paths."""

from __future__ import annotations

from pathlib import Path

from platform_intelligence.bronze_layer import BronzeEvidenceLayer
from platform_intelligence.bronze_observations import sanitized_observation


class BronzeEvidenceReader:
    def __init__(self, runtime_root: Path):
        self.layer = BronzeEvidenceLayer(runtime_root)

    def enumerate(self, **selection) -> list[dict]:
        return [sanitized_observation(item) for item in self.layer.select(**selection)["observations"]]

    def get_observation(self, observation_id: str) -> dict:
        return sanitized_observation(self.layer.store.get_observation(observation_id))

    def get_payload(self, observation_id: str) -> bytes:
        observation = self.layer.store.get_observation(observation_id)
        payload_id = (observation.get("response") or {}).get("payload_id")
        if not payload_id:
            raise FileNotFoundError("Observation has no successful payload.")
        return self.layer.store.get_payload(payload_id)

    def verify(self) -> dict:
        return self.layer.verify()

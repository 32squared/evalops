from __future__ import annotations

import json
from pathlib import Path

from .schemas import RubricDefinition


class RubricLoader:
    def __init__(self, rubric_dir: str | Path = "configs/rubric") -> None:
        self.rubric_dir = Path(rubric_dir)

    def list_versions(self) -> list[str]:
        return sorted(path.stem for path in self.rubric_dir.glob("*.json"))

    def load(self, version: str) -> RubricDefinition:
        path = self.rubric_dir / f"{version}.json"
        if not path.exists():
            raise FileNotFoundError(f"Rubric version '{version}' not found in {self.rubric_dir}")
        with path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return RubricDefinition.from_path(path, payload)

    def load_latest(self) -> RubricDefinition:
        versions = self.list_versions()
        if not versions:
            raise FileNotFoundError(f"No rubric versions found in {self.rubric_dir}")
        return self.load(versions[-1])

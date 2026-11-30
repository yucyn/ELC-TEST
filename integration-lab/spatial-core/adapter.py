"""Spatial Core worker boundary. Implementations are registered by capability."""
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

Capability = Literal["convert_cad", "parse_cad", "recognize", "build_model",
                     "simulate_lighting", "import_reference"]


@dataclass(frozen=True)
class Artifact:
    role: str
    path: Path
    sha256: str
    media_type: str


@dataclass(frozen=True)
class Request:
    run_id: str
    scene: Artifact | None
    inputs: tuple[Artifact, ...]
    parameters: Artifact
    output_dir: Path
    timeout_seconds: float


@dataclass(frozen=True)
class Result:
    status: Literal["succeeded", "failed", "blocked"]
    artifacts: tuple[Artifact, ...]
    manifest: Artifact
    diagnostics: tuple[str, ...]


class Adapter(Protocol):
    engine_id: str
    engine_version: str
    capabilities: tuple[Capability, ...]

    def run(self, capability: Capability, request: Request) -> Result: ...

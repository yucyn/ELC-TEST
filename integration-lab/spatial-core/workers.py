"""Windows workers using the existing portable Blender and Radiance commands."""
from datetime import datetime, timezone
import json
from math import atan2, degrees
from pathlib import Path

from adapter import Artifact, Result
from candidate import build_blender, command, simulate_radiance
from prepare import sha256
from validate import require, validate


def artifact(role, path, media_type="application/octet-stream"):
    return Artifact(role, path, sha256(path), media_type)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


class Worker:
    def __init__(self, engine, engines):
        self.engine_id = engine
        self.engines = engines

    def run(self, capability, request):
        require(capability in self.capabilities, f"{self.engine_id} cannot run {capability}")
        all_inputs = (request.scene, request.parameters, *request.inputs)
        require(all(item and sha256(item.path) == item.sha256 for item in all_inputs), "Input artifact changed")
        scene = json.loads(request.scene.path.read_text(encoding="utf-8"))
        validate(scene)
        settings = json.loads(request.parameters.path.read_text(encoding="utf-8"))
        require(settings in ({"profile": "bishop-overland-garage-v1"},
                             {"profile": "bishop-overland-garage-dual-v1"}), "Unknown worker parameters")
        out = request.output_dir
        out.mkdir()
        started = datetime.now(timezone.utc).isoformat()
        commands = []

        def execute(argv, cwd, log, **kwargs):
            executable = Path(argv[0])
            commands.append({"argv": [str(a) for a in argv], "executable_sha256": sha256(executable),
                             "stderr": log})
            return command(argv, cwd, log, timeout=request.timeout_seconds, **kwargs)

        mesh = [(f["id"], f["material_id"], f["vertices_m"]) for f in scene["spaces"][0]["surfaces"]]
        primary, version = self.compute(request, scene, mesh, execute)
        logs = sorted(p for p in out.glob("*.err") if p.stat().st_size)
        outputs = [artifact(p.name, p) for p in sorted(out.iterdir()) if p.is_file()]
        manifest = out / "manifest.json"
        write_json(manifest, {
            "run_id": request.run_id, "status": "succeeded", "engine_id": self.engine_id,
            "engine_pin": self.engine_version, "engine_version": version,
            "capability": capability, "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(),
            "inputs": {item.role: item.sha256 for item in all_inputs},
            "measurement_set_id": scene["calculation"]["measurement_set_id"],
            "commands": commands, "outputs_sha256": {item.role: item.sha256 for item in outputs},
            "warning_files": [p.name for p in logs],
        })
        return Result("succeeded", (artifact(primary.name, primary),),
                      artifact("manifest", manifest, "application/json"), tuple(p.name for p in logs))


class BlenderAdapter(Worker):
    engine_version = "4.5.17 LTS"
    capabilities = ("build_model",)

    def __init__(self, engines):
        super().__init__("blender", engines)

    def compute(self, request, scene, mesh, execute):
        output = request.output_dir
        version = build_blender(self.engines, output, mesh, request.scene.path, execute)
        blend_path = output / "garage.blend"
        require(blend_path.is_file() and blend_path.stat().st_size > 0, "Blender produced no model")
        return blend_path, version


class RadianceAdapter(Worker):
    engine_version = "rad6R0P3 / 84f888ec"
    capabilities = ("simulate_lighting",)

    def __init__(self, engines):
        super().__init__("radiance", engines)

    def compute(self, request, scene, mesh, execute):
        ies, = (item for item in request.inputs if item.role == "ies")
        placements = []
        for fixture in scene["luminaires"]:
            require(ies.sha256 == scene["assets"][fixture["ies_asset_id"]]["sha256"],
                    f"IES hash differs from scene for {fixture['id']}")
            w, _, _, z = fixture["orientation_wxyz"]
            placements.append({"rotation_deg_z": degrees(2 * atan2(z, w)),
                               "xyz_m": fixture["photometric_center_m"]})
        points = [{"id": p["id"], "xyz_m": p["position_m"], "normal": p["normal"]}
                  for p in scene["calculation"]["points"]]
        reflectance = {m["id"]: m["diffuse_reflectance"] for m in scene["materials"]}
        version, _ = simulate_radiance(self.engines, request.output_dir, mesh, reflectance,
                                       placements, points, ies.path, execute)
        return request.output_dir / "radiance.csv", version

"""Migrate, validate, run both engines, and gate a locked DIALux garage benchmark."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from uuid import uuid4

from adapter import Request
from gate import evaluate
from migrate import migrate
from validate import require, validate
from workers import BlenderAdapter, RadianceAdapter, artifact, write_json

LAB = Path(__file__).resolve().parent.parent
BENCHMARK = LAB / "benchmark"
LOCKED = BENCHMARK / "locked"


def run(cad, ies, engines, output, *, dual=False):
    require(not output.exists(), f"Output already exists: {output}")
    profile_path = BENCHMARK / ("garage-dual-profile.json" if dual else "garage-profile.json")
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    locked_scene = (Path(__file__).with_name("garage-dual.scene.json") if dual
                    else LOCKED / "scene-v0.1.json")
    reference = LOCKED / ("dialux-dual.csv" if dual else "dialux.csv")
    require(artifact("locked_scene", locked_scene).sha256 == profile["scene_sha256"], "Benchmark scene hash changed")
    reference_asset = artifact("dialux_reference", reference)
    require(reference_asset.sha256 == profile["reference_csv_sha256"], "DIALux reference hash changed")
    scene = json.loads(locked_scene.read_text(encoding="utf-8")) if dual else migrate(locked_scene, profile)
    validate(scene)
    cad_asset, ies_asset = artifact("cad", cad), artifact("ies", ies)
    require(cad_asset.sha256 == scene["assets"]["cad"]["sha256"], "CAD input hash changed")
    require(ies_asset.sha256 == scene["assets"]["ies"]["sha256"], "IES input hash changed")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix="spatial-core-") as scratch:
        run_dir = Path(scratch) / "run"
        run_dir.mkdir()
        scene_path = run_dir / "scene.json"
        write_json(scene_path, scene)
        settings = run_dir / "parameters.json"
        write_json(settings, {"profile": profile["profile_id"]})
        request = Request(uuid4().hex, artifact("scene", scene_path), (cad_asset, ies_asset),
                          artifact("parameters", settings), run_dir / "blender", 180)
        try:
            blender = BlenderAdapter(engines).run("build_model", request)
            radiance = RadianceAdapter(engines).run(
                "simulate_lighting", replace(request, output_dir=run_dir / "radiance"),
            )
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            write_json(run_dir / "failure.json", {"run_id": request.run_id, "status": "failed",
                                                  "scene_sha256": request.scene.sha256,
                                                  "error_type": type(error).__name__, "detail": str(error)})
            shutil.move(str(run_dir), output)
            raise
        gate = evaluate(profile, locked_scene, reference, radiance.artifacts[0].path)
        gate["scene_1_0_sha256"] = request.scene.sha256
        write_json(run_dir / "benchmark.json", gate)
        write_json(run_dir / "run.json", {
            "run_id": request.run_id, "status": gate["status"], "scene_sha256": request.scene.sha256,
            **({"locked_scene_sha256": profile["scene_sha256"]} if dual else
               {"legacy_scene_sha256": profile["scene_sha256"]}), "dialux_reference_sha256": reference_asset.sha256,
            "dialux_source_dxf_sha256": profile["source_chart_sha256"],
            "benchmark_profile_sha256": artifact("profile", profile_path).sha256,
            "implementation_sha256": {
                str(path.relative_to(LAB)).replace("\\", "/"): artifact("source", path).sha256
                for path in (Path(__file__), Path(__file__).with_name("workers.py"),
                             Path(__file__).with_name("migrate.py"), Path(__file__).with_name("validate.py"),
                             BENCHMARK / "candidate.py", BENCHMARK / "model.py", BENCHMARK / "gate.py")
            },
            "manifests": {"blender/manifest.json": blender.manifest.sha256,
                          "radiance/manifest.json": radiance.manifest.sha256},
            "benchmark_sha256": artifact("benchmark", run_dir / "benchmark.json").sha256,
        })
        shutil.move(str(run_dir), output)
    return gate


def main():
    parser = argparse.ArgumentParser()
    for option in ("cad", "ies", "engines", "out"):
        parser.add_argument(f"--{option}", required=True, type=Path)
    parser.add_argument("--dual", action="store_true", help="Run the locked two-luminaire benchmark")
    args = parser.parse_args()
    result = run(*(getattr(args, key).resolve() for key in ("cad", "ies", "engines", "out")), dual=args.dual)
    print(json.dumps({k: result[k] for k in ("status", "bias_lux", "aggregate_checks")}, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())

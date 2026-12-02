"""Run a closed-room Blender and Radiance candidate on the reviewed CAD scene."""
import argparse
import csv
import json
from math import isfinite
import os
from pathlib import Path
import subprocess
import sys

from prepare import sha256

HERE = Path(__file__).resolve().parent


def surfaces(room):
    floor = [(*xy, 0) for xy in room["footprint_m"]]
    ceiling = [(*xy, room["height_m"]) for xy in room["footprint_m"]]
    return [
        ("floor", "floor", floor),
        ("ceiling", "ceiling", ceiling[::-1]),
        *[(f"wall_{i+1}", "wall", [floor[i], ceiling[i], ceiling[j], floor[j]])
          for i, j in enumerate((*range(1, len(floor)), 0))],
    ]


def command(argv, cwd, log, *, env=None, input_bytes=None, output=None, timeout=180):
    with (cwd / log).open("wb") as err:
        result = subprocess.run(
            [str(a) for a in argv], cwd=cwd, env=env, input=input_bytes,
            stdout=output if output is not None else subprocess.PIPE,
            stderr=err, check=True, timeout=timeout,
        )
    return result.stdout


def build_blender(engines, out, mesh, scene_path, execute=command):
    (out / "mesh.json").write_text(json.dumps(mesh, indent=2))
    blend = next((engines / "blender").rglob("blender.exe"))
    version = execute([blend, "--version"], out, "blender-version.err").decode().splitlines()[0]
    if "4.5.17" not in version:
        raise ValueError(version)
    with (out / "blender.log").open("wb") as log:
        execute([blend, "-b", "-Y", "--python-exit-code", "1", "-P", HERE / "model.py", "--",
                 out / "mesh.json", scene_path, out / "garage.blend"],
                out, "blender.err", output=log)

    return version


def simulate_radiance(engines, out, mesh, reflectance, fixtures, points, ies, execute=command):
    radiance = engines / "radiance"
    binary = radiance / "bin"
    env = os.environ | {"RAYPATH": os.pathsep.join((".", str(radiance / "lib")))}
    rad_version = execute([binary / "rtrace.exe", "-version"], out, "radiance-version.err", env=env).decode().strip()
    if "84f888ec" not in rad_version:
        raise ValueError(rad_version)
    with (out / "placed.rad").open("wb") as stream:
        for index, fixture in enumerate(fixtures, start=1):
            suffix = f"-{index}" if len(fixtures) > 1 else ""
            name = f"luminaire{suffix}"
            execute([binary / "ies2rad.exe", "-o", name, ies], out, f"ies2rad{suffix}.err", env=env)
            command_args = [binary / "xform.exe", "-rz", fixture["rotation_deg_z"],
                            "-t", *fixture["xyz_m"], f"{name}.rad"]
            execute(command_args, out, f"xform{suffix}.err", env=env, output=stream)
    with (out / "room.rad").open("w", encoding="ascii") as stream:
        for name, rho in reflectance.items():
            stream.write(f"void plastic {name}\n0\n0\n5 {rho} {rho} {rho} 0 0\n\n")
        for name, kind, vertices in mesh:
            xyz = " ".join(str(v) for vertex in vertices for v in vertex)
            stream.write(f"{kind} polygon {name}\n0\n0\n{3 * len(vertices)} {xyz}\n\n")
    with (out / "room.oct").open("wb") as stream:
        execute([binary / "oconv.exe", "room.rad", "placed.rad"], out, "oconv.err", env=env, output=stream)
    ray_input = "".join(" ".join(map(str, [*p["xyz_m"], *p["normal"]])) + "\n" for p in points)
    (out / "points.pts").write_text(ray_input, encoding="ascii")
    trace_args = ["-I+", "-h", "-ab", "5", "-ad", "4096", "-as", "1024", "-aa", "0",
                  "-dj", "0", "room.oct"]
    raw = execute([binary / "rtrace.exe", *trace_args], out, "rtrace.err", env=env, input_bytes=ray_input.encode())
    (out / "radiance-rgb.txt").write_bytes(raw)
    rows = [line.split() for line in raw.decode().splitlines() if line.strip()]
    data = []
    for p, (r, g, b) in zip(points, rows, strict=True):
        lux = 179 * (0.265 * float(r) + 0.670 * float(g) + 0.065 * float(b))
        if not isfinite(lux) or lux <= 0:
            raise ValueError(f"Invalid computed illuminance for {p['id']}")
        data.append((p["id"], *p["xyz_m"], *p["normal"], lux))
    with (out / "radiance.csv").open("w", newline="") as stream:
        csv.writer(stream).writerows([("id", "x_m", "y_m", "z_m", "nx", "ny", "nz", "lux"), *data])
    return rad_version, trace_args


def main():
    parser = argparse.ArgumentParser()
    for item in ("scene", "ies", "engines", "out"):
        parser.add_argument(item, type=Path)
    args = parser.parse_args()
    scene = json.loads(args.scene.read_text(encoding="utf-8"))
    ies = args.ies.resolve()
    if sha256(ies) != scene["sources"]["ies"]["sha256"]:
        raise ValueError("Photometry hash differs from scene")
    out, engines = args.out.resolve(), args.engines.resolve()
    out.mkdir(parents=True)
    room = scene["room"]
    mesh = surfaces(room)
    version = build_blender(engines, out, mesh, args.scene.resolve())
    rad_version, trace_args = simulate_radiance(
        engines, out, mesh, room["reflectance"], [scene["luminaire"]], scene["calculation"]["points"], ies,
    )
    files = ("garage.blend", "room.rad", "placed.rad", "radiance.csv", "radiance-rgb.txt", "points.pts")
    (out / "run.json").write_text(json.dumps({
        "status": "radiance_candidate_only",
        "scene_sha256": sha256(args.scene), "ies_sha256": sha256(ies),
        "python_version": sys.version.split()[0], "blender_version": version, "radiance_version": rad_version,
        "rtrace_args": trace_args, "lux_conversion": "179 * (0.265R + 0.670G + 0.065B)",
        "outputs_sha256": {name: sha256(out / name) for name in files}
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()

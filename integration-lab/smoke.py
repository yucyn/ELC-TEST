"""Independent engine checks. No ELC services or cross-engine pipeline."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


def checked(condition, message):
    if not condition:
        raise AssertionError(message)


def fixture(name, destination=None):
    path = ENGINES / name
    with path.open("rb") as stream:
        checked(hashlib.file_digest(stream, "sha256").hexdigest() == FIXTURES[name]["sha256"], name)
    if destination:
        return Path(shutil.copyfile(path, destination / name))
    return path


def run(args, cwd, *, stdin=None, output=None, env=None):
    command = [str(arg) for arg in args]
    with subprocess.Popen(
        command, cwd=cwd, env=env, stdin=subprocess.PIPE,
        stdout=output if output is not None else subprocess.PIPE, stderr=subprocess.PIPE,
    ) as process:
        try:
            raw, error = process.communicate(stdin, timeout=120)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise
    diagnostic = error.decode(errors="replace").strip()
    if diagnostic:
        print(f"{Path(command[0]).name}: {diagnostic}", flush=True)
    checked(process.returncode == 0, f"{command}: exit {process.returncode}: {raw!r}")
    return raw.decode(errors="replace") if raw is not None else ""


class EngineTests(unittest.TestCase):
    def test_radiance(self):
        root = ENGINES / "radiance"
        binary = root / "bin"
        env = os.environ | {
            "RAYPATH": os.pathsep.join((".", str(root / "lib"))),
            "PATH": os.pathsep.join((str(binary), os.environ.get("PATH", ""))),
        }
        with tempfile.TemporaryDirectory(dir=EVIDENCE) as directory:
            cwd = Path(directory)
            fixture("examp1.ies", cwd)
            version = run([binary / "rtrace.exe", "-version"], cwd, env=env)
            self.assertIn("84f888ec", version)
            run([binary / "ies2rad.exe", "-o", "fixture", "examp1.ies"], cwd, env=env)
            octree = cwd / "fixture.oct"
            with octree.open("wb") as out:
                run([binary / "oconv.exe", "fixture.rad"], cwd, output=out, env=env)
            positions = [(0, 0, -5), (0, 0, -10), (0, 0, -20)]
            points = "".join(f"{x} {y} {z} 0 0 1\n" for x, y, z in positions)
            raw = run(
                [binary / "rtrace.exe", "-I+", "-h", "-ab", "0", "-dj", "0", octree.name],
                cwd, stdin=points.encode(), env=env,
            )
            rgb = [tuple(map(float, line.split())) for line in raw.splitlines() if line.strip()]
            self.assertEqual(len(rgb), len(positions))
            lux = []
            for r, g, b in rgb:
                value = 179 * (0.265 * r + 0.670 * g + 0.065 * b)
                self.assertTrue(math.isfinite(value) and value > 0)
                lux.append(value)
            # On-axis, far-field illuminance approaches inverse-square behavior.
            for near, far in zip(lux, lux[1:]):
                self.assertLess(abs(near / far - 4), 0.24)
            with (EVIDENCE / "radiance-points.csv").open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(("x_m", "y_m", "z_m", "nx", "ny", "nz", "r", "g", "b", "lux"))
                for (x, y, z), values, value in zip(positions, rgb, lux, strict=True):
                    writer.writerow((x, y, z, 0, 0, 1, *values, value))
            print(version.strip(), flush=True)

    def test_libredwg(self):
        with tempfile.TemporaryDirectory(dir=EVIDENCE) as directory:
            cwd = Path(directory)
            source = fixture("sample.dwg")
            tool = ENGINES / "libredwg" / "dwg2dxf.exe"
            self.assertIn("0.15", run([tool, "--version"], cwd))
            out = cwd / "sample.dxf"
            run([tool, "--as", "r2013", "-o", out, source], cwd)
            data = out.read_bytes()
            self.assertIn(b"AC1027", data)
            self.assertIn(b"ENTITIES", data)
            self.assertTrue(data.strip().endswith(b"EOF"))
            print(f"LibreDWG DXF bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()}", flush=True)

    def test_ezdxf(self):
        from collections import Counter
        import ezdxf

        self.assertEqual(ezdxf.__version__, "1.4.3")
        source = fixture("sample.dxf")
        doc = ezdxf.readfile(source)
        self.assertEqual(doc.dxfversion, "AC1027")
        entities = list(doc.modelspace())
        self.assertTrue(entities)
        self.assertTrue(all(entity.dxf.handle and entity.dxf.layer for entity in entities))
        print(json.dumps({"dxf_version": doc.dxfversion, "insunits": doc.units,
                          "entities": Counter(entity.dxftype() for entity in entities)}), flush=True)

    def test_shapely(self):
        import shapely
        from shapely.geometry import LineString

        self.assertEqual(shapely.__version__, "2.1.2")
        edges = [LineString([a, b]) for a, b in [
            ((0, 0), (4, 0)), ((4, 0), (4, 3)), ((4, 3), (0, 3)), ((0, 3), (0, 0)),
        ]]
        faces, cuts, dangles, invalid = shapely.polygonize_full(edges)
        self.assertEqual(faces.area, 12)
        self.assertTrue(cuts.is_empty and dangles.is_empty and invalid.is_empty)
        print(f"GEOS={shapely.geos_version_string}; analytic rectangle={faces.area} m^2", flush=True)

    def test_numpy(self):
        import numpy as np

        self.assertEqual(np.__version__, "2.3.2")
        rms = np.sqrt(np.mean(np.square(np.array([-3, 0, 3], dtype=float))))
        self.assertAlmostEqual(rms, math.sqrt(6))

    def test_scipy(self):
        import scipy
        from scipy.spatial import cKDTree

        self.assertEqual(scipy.__version__, "1.16.3")
        distance, index = cKDTree([(0, 0, 0), (5, 0, 0)]).query((2, 0, 0))
        self.assertEqual((distance, index), (2, 0))

    def test_blender(self):
        binary = ENGINES / "blender" / "blender-4.5.17-windows-x64" / "blender.exe"
        with tempfile.TemporaryDirectory(dir=EVIDENCE) as directory:
            cwd = Path(directory)
            if not binary.exists():
                binary = next((ENGINES / "blender").rglob("blender.exe"), binary)
            self.assertIn("Blender 4.5.17", run([binary, "--version"], cwd))
            cmd = [binary, "-b", "-Y", "--python-exit-code", "1"]
            print(run([*cmd, "-t", "1", "-P", HERE / "blender_probe.py", "--", EVIDENCE / "blender-probe.blend"], cwd))
            print(run([*cmd, EVIDENCE / "blender-probe.blend", "-P", HERE / "blender_probe.py"], cwd))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--engines", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("tests", nargs="*")
    args = parser.parse_args()
    ENGINES, EVIDENCE = args.engines.resolve(), args.evidence.resolve()
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    FIXTURES = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))
    unittest.main(argv=[__file__, "-v", *args.tests])

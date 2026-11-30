"""Prepare verified portable engines and upstream fixtures in a local directory."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from urllib.request import urlopen
import zipfile

HERE = Path(__file__).resolve().parent


def download(asset, destination):
    with urlopen(asset["url"], timeout=60) as response, destination.open("wb") as stream:
        shutil.copyfileobj(response, stream)
    with destination.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != asset["sha256"]:
        raise ValueError(f"{asset['url']} SHA-256 mismatch: {digest}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--engines", type=Path, required=True)
    root = parser.parse_args().engines.resolve()
    if root.exists():
        parser.error("Choose a new output directory")
    root.parent.mkdir(parents=True, exist_ok=True)
    registry = json.loads((HERE / "registry.json").read_text(encoding="utf-8"))
    fixtures = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(dir=root.parent) as temp:
        scratch = Path(temp)
        staged = scratch / "engines"
        staged.mkdir()
        for name, asset in registry.items():
            if asset["install"] == "windows_archive":
                print(f"Downloading {name} {asset['pin']}", flush=True)
                archive_path = scratch / f"{name}.zip"
                download(asset, archive_path)
                with zipfile.ZipFile(archive_path) as archive:
                    archive.extractall(staged / name)
        for name, asset in fixtures.items():
            download(asset, staged / name)
        staged.rename(root)


if __name__ == "__main__":
    main()

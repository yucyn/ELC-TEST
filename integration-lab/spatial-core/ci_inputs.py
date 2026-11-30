"""Prepare locked source artifacts on an authorized Windows CI runner."""
import argparse
from base64 import b64decode
import json
import os
from pathlib import Path
from urllib.request import urlopen

from prepare import sha256

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    out = parser.parse_args().out
    sources = json.loads((ROOT / "benchmark/sources.json").read_text(encoding="utf-8"))
    value = os.environ.get("ELC_GARAGE_IES_BASE64")
    if not value:
        parser.error("Explicit CI input ELC_GARAGE_IES_BASE64 is required for the original manufacturer IES")
    out.mkdir()
    ies = out / "panel.ies"
    ies.write_bytes(b64decode(value, validate=True))
    if sha256(ies) != sources["ies"]["sha256"]:
        parser.error("Supplied IES does not match the locked hash")
    source = sources["cad"]["source"]
    download = source.replace("https://github.com/", "https://raw.githubusercontent.com/", 1).replace("/blob/", "/", 1)
    with urlopen(download, timeout=45) as response:
        cad = out / "garage.dxf"
        cad.write_bytes(response.read())
    if sha256(cad) != sources["cad"]["sha256"]:
        parser.error("Retrieved CAD does not match the locked hash")


if __name__ == "__main__":
    main()

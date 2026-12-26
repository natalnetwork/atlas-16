#!/usr/bin/env python3
"""Host service regression with mock HPS bridge and scratch regular image."""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FLAGS = ["-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]

def main():
    with tempfile.TemporaryDirectory(prefix="atlas-sector-svc-") as directory:
        work = Path(directory)
        subprocess.run(["gcc", *FLAGS, "-c", str(ROOT / "Software/tools/atlas_sector_service.c"),
                        "-o", str(work / "production.o")], check=True)
        executable = work / "fixture"
        subprocess.run(["gcc", *FLAGS, str(ROOT / "Tools/test_sector_service.c"),
                        str(ROOT / "Software/tools/atlas_disk_image.c"), "-o", str(executable)], check=True)
        subprocess.run([str(executable), str(work)], check=True)

if __name__ == "__main__":
    main()

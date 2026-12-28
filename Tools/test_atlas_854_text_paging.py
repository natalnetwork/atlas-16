#!/usr/bin/env python3
"""Actual text-profile guest with maximum 256-file directory."""
from pathlib import Path
import tempfile,subprocess
from build_atlas_os_boot import build_boot
from atlasfs import build_image
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
 p=Path(td);build_boot(p,text854=True);image=p/'max.img';image.write_bytes(build_image({f'F{i:03}':b'' for i in range(256)}))
 subprocess.run(['node',str(ROOT/'Software/simulator/test_text854_paging.cjs'),str(p/'atlas_boot.hex'),str(image)],check=True)

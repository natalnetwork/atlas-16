#!/usr/bin/env python3
"""Build a real guest ROM / original demo image and exercise functional core."""
import tempfile,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Tools"))
from build_atlas_os_boot import build_boot
from atlasfs import build_image

def main():
    with tempfile.TemporaryDirectory() as td:
        td=Path(td);build_boot(td,shell_dir=True)
        image=td/"demo.img"
        image.write_bytes(build_image({"A":b"Hello\nWorld",**{f"F{i:03}":b"" for i in range(16)}}))
        subprocess.run(["node",str(Path(__file__).with_name("test_plus_core.cjs")),str(td/"atlas_boot.hex"),str(image)],check=True)

if __name__=="__main__":main()

#!/usr/bin/env python3
"""Build standalone Atlas OS functional HTML from the tested ROM."""
import argparse,base64,json,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Tools"))
from build_atlas_os_boot import build_boot
from atlasfs import build_image

def build():
    here=Path(__file__).parent
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,shell_dir=True)
        words=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
    demo=build_image({"A.TXT":b"Hello from native Atlas OS!\n",**{f"F{i:03}":b"" for i in range(16)}})
    template=(here/"plus_template.html").read_text()
    return template.replace("{{CORE}}",(here/"plus_core.js").read_text()).replace("{{ROM}}",json.dumps(words,separators=(",",":"))).replace("{{DEMO}}",base64.b64encode(demo).decode("ascii"))

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--check",action="store_true");args=cli.parse_args()
    out=Path(__file__).with_name("Atlas-16-OS-Runtime-0.2.html")
    rendered=build()
    if args.check:
        if not out.exists() or out.read_text()!=rendered:raise SystemExit("Generated HTML differs")
    else:out.write_text(rendered)

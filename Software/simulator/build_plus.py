#!/usr/bin/env python3
"""Build standalone Atlas OS functional HTML from the tested ROM."""
import argparse,base64,json,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"Tools"))
from build_atlas_os_boot import build_boot
from atlasfs import build_image

def atx_demo(instructions):
    import struct
    return struct.pack("<4s6H",b"ATX1",1,16,len(instructions),0,4096,0)+b"".join(struct.pack("<HH",*i) for i in instructions)

def build(run=False,api=False):
    run=run or api
    here=Path(__file__).parent
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,shell_dir=True,shell_run=run,api=api)
        words=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
    files={"A.TXT":b"Hello from native Atlas OS!\n",**{f"F{i:03}":b"" for i in range(16)}}
    if run:
        hello=[ins for ch in b"HELLO FROM ATLAS-16!\n" for ins in [(1,ch),(17,0)]]+[(1,42),(0,0)]
        countdown=[(1,5),(16,0),(15,0),(1,48),(5,0),(17,0),(1,32),(17,0),(15,0),(1,1),(6,0),(3,0),(16,0),(14,15),(13,2),(1,10),(17,0),(1,0),(0,0)]
        files.update({"HELLO.ATX":atx_demo(hello),"COUNT.ATX":atx_demo(countdown)})
    if api:
        sys.path.insert(0,str(ROOT/'Software/sdk'))
        from atlas_python import compile_source
        files["API.ATX"]=compile_source((ROOT/'Software/sdk/HELLO.py').read_text())
    demo=build_image(files)
    template=(here/"plus_template.html").read_text()
    if run:
        template=template.replace("<h1>Native OS Runtime</h1>","<h1>Native OS Runtime 0.3</h1>")
        template=template.replace("Befehl: MOUNT, DIR, TYPE A.TXT","Befehl: RUN HELLO.ATX")
        template=template.replace('<dt>Befehle</dt>','<dt>ATX-Programm</dt><dd id="atx">—</dd><dt>Befehle</dt>')
        template=template.replace("TYPE A.TXT\nHELP","TYPE A.TXT\nRUN HELLO.ATX\nRUN COUNT.ATX\nHELP")
        template=template.replace("eine kurze Original-Textdatei und 16 leere Dateien","eine Original-Textdatei, zwei native ATX1-Demoprogramme und 16 leere Dateien")
        template=template.replace('$("commands").textContent=String(cpu.mem[187]);','$("commands").textContent=String(cpu.mem[187]);$("atx").textContent=cpu.mem[9217]===1?"HALT · 0x"+hx(cpu.mem[9218]):cpu.mem[9217]===0?"—":"Fehler "+cpu.mem[9217];')
    if api:
        template=template.replace('Native OS Runtime 0.3','AtlasOS API Runtime 0.4')
        template=template.replace('Befehl: RUN HELLO.ATX','AtlasPython: RUN API.ATX')
        template=template.replace('RUN COUNT.ATX\nHELP','RUN COUNT.ATX\nRUN API.ATX\nHELP')
        template=template.replace('zwei native ATX1-Demoprogramme','zwei ATX1-Demoprogramme und ein kompiliertes AtlasPython-Programm (ATX2)')
    return template.replace("{{CORE}}",(here/"plus_core.js").read_text()).replace("{{ROM}}",json.dumps(words,separators=(",",":"))).replace("{{DEMO}}",base64.b64encode(demo).decode("ascii"))

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument("--check",action="store_true");cli.add_argument("--run",action="store_true");cli.add_argument("--api",action="store_true");args=cli.parse_args()
    out=Path(__file__).with_name("Atlas-16-OS-Runtime-0.4.html" if args.api else "Atlas-16-OS-Runtime-0.3.html" if args.run else "Atlas-16-OS-Runtime-0.2.html")
    rendered=build(args.run,args.api)
    if args.check:
        if not out.exists() or out.read_text()!=rendered:raise SystemExit("Generated HTML differs")
    else:out.write_text(rendered)

"""Exact Writer union ROM, actual guarded one-shot seed for identity 2."""
import subprocess,tempfile,shutil
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass
ROOT=Path(__file__).resolve().parents[1]
def main():
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);meta=build_boot(p,desktop_font=font,desktop_pointer=True,desktop_cursor=True,
            desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
            sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True,
            native_basic_division=True,shell_key_match=True,native_basic_compact=True,native_editor_open=True,
            rom_tail_merge=True,native_basic_for=True,native_basic_text=True,native_writer=True)
        assert meta["rom_words"]==32728
        labels=first_pass((p/"atlas_boot.asm").read_text().splitlines())
        rom=[int(w,16) for w in (p/"atlas_boot.hex").read_text().splitlines()]
        rom[:3]=[13,0xfc20,0xea87]
        (p/"fixture_rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
        cases=[(b"A\r\nB\n",b"A\nB\n",0,0),(b"",b"",0,0),(b"Z"*1024,b"Z"*1024,0,0),
               (b"BAD\rX",b"",1,0),(b"\t",b"",1,0),(b"A\x00",b"",1,0),
               (b"ABC",b"",1,1),(b"ABC",b"",2,2),(b"TEST",b"TEST",0,3)]
        with (p/"vectors").open("w") as out:
            out.write(f"{len(cases)}\n")
            for raw,want,result,inject in cases:out.write(f"{len(raw)} {len(want)} {result} {inject}\n"+" ".join(f"{b:04x}" for b in raw)+"\n"+" ".join(f"{b:04x}" for b in want)+"\n")
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vv=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        params={"normal":"EDITOR_OPEN_NORMALIZE","seed_pc":"EDITOR_SEED","manifest":"EDITOR_NEW_MANIFEST_LOOKUP","readerr":"SHELL_READ_ERROR","quarantine":"SHELL_APP_QUARANTINE","done_pc":"A3E_SYS_KIND_DONE","format_pc":"A3E_FORMAT"}
        for ident in (1,2):
            subprocess.run(cc+["-g2012","-s","tb_native_editor_open",f"-Ptb_native_editor_open.IDENTITY={ident}","-o",str(p/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_native_editor_open.sv")],check=True)
            print(f"Testing exact Writer union ROM SYS41 identity {ident}",flush=True)
            subprocess.run(vv+[str(p/"tb"),f"+rom={p/'fixture_rom.hex'}",f"+fixture={p/'vectors'}",*[f"+{k}={labels[v]}" for k,v in params.items()]],check=True,timeout=300)
if __name__=="__main__":main()

#!/usr/bin/env python3
"""Real linked AtlasOS ROM + HPS mailbox + guarded DDR + 720p TEXT."""
from pathlib import Path
import tempfile,struct,shutil,subprocess,argparse
from atlas_app import AppMachine,TEXT
from atlas_edit_app import editor_image
from test_atlas_basic_app import COUNTER,compile_app
from test_atlas_program import image
from test_atx3_text_render import expected
from test_atx3_gui_render import raster
from atlas_atx3_gui_font import encode_font
from atlas_graphics_font import import_font
from atlas_app import GUI
from atlasfs import build_image,parse_image
from build_atlas_os_boot import build_boot
from hackasm import first_pass
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);p.add_argument("--font",required=True,type=Path);p.add_argument("--gui",action="store_true");p.add_argument("--native-basic",action="store_true");p.add_argument("--editor-union",action="store_true");p.add_argument("--native-basic-division",action="store_true");p.add_argument("--shell-key",action="store_true");p.add_argument("--native-basic-compact",action="store_true");p.add_argument("--native-editor-open",action="store_true");p.add_argument("--rom-tail-merge",action="store_true");p.add_argument("--native-basic-for",action="store_true");p.add_argument("--native-basic-text",action="store_true");a=p.parse_args()
    d=a.output.resolve();d.mkdir(parents=True,exist_ok=False)
    edit=editor_image();basic=compile_app(COUNTER)
    font=import_font(a.font,size=14,codepoints=range(32,127))
    disk=build_image({"ATLAS.FNT":encode_font(font),"COUNTER.ATX":basic} if a.gui else {"EDIT.ATX":edit,"COUNTER.ATX":basic,"BAD.ATX":edit[:-1],"LEGACY.ATX":image([(1,42),(0,0)])})
    if a.native_basic:
        source=b"A=0\nWHILE A<3\nPRINT A\nA=A+1\nWEND\nPRINT -32768\nEXIT 42"
        if a.native_basic_for:source=b"FOR A=0 TO 2\nPRINT A\nNEXT A\nPRINT -32768\nEXIT 42"
        if a.native_basic_division:source=source.replace(b"PRINT -32768",b"PRINT -32768/1")
        if a.native_basic_text:source=source.replace(b"PRINT -32768/1",b'PRINT "-32768"').replace(b"PRINT -32768",b'PRINT "-32768"')
        data={"COUNT.BAS":source,"BAD.BAS":b"PRINT 7\nLET A=Z","COUNTER.ATX":basic,"LEGACY.ATX":image([(1,42),(0,0)])}
        if a.gui:data["ATLAS.FNT"]=encode_font(font)
        disk=build_image(data)
    entries={e.name:e for e in parse_image(disk).entries}
    def words(path,data):path.write_text("".join(f"{w:04x}\n" for w in data))
    words(d/"app-disk.hex",struct.unpack(f"<{len(disk)//2}H",disk))
    cells=[];frame_count=0
    for raw,keys in ((edit,[65,10,66,256]),(basic,[43,45])):
        m=AppMachine(raw,TEXT);cells.extend(expected(m.frame));frame_count+=1
        for key in keys:m.key(key);cells.extend(expected(m.frame));frame_count+=1
    if a.gui:
        m=AppMachine(basic,GUI);pixels=raster(m.frame,font);m.action(1);pixels+=raster(m.frame,font);frame_count=2
        words(d/"app-gui.hex",[(pixels[i]<<8)|pixels[i+1] for i in range(0,len(pixels),2)])
    elif a.native_basic:
        cells=expected(AppMachine(basic,TEXT).frame);frame_count=1
        words(d/"app-cells.hex",cells)
    else:words(d/"app-cells.hex",cells)
    meta=build_boot(d,desktop_font=a.font,desktop_pointer=True,desktop_cursor=True,desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,sound_test=True,monitor_import=True,app_text=True,app_gui=a.gui,native_basic=a.native_basic,native_editor_services=a.editor_union,native_basic_division=a.native_basic_division,shell_key_match=a.shell_key,native_basic_compact=a.native_basic_compact,native_editor_open=a.native_editor_open,rom_tail_merge=a.rom_tail_merge,native_basic_for=a.native_basic_for,native_basic_text=a.native_basic_text)
    (d/"app-rom.hex").write_bytes((d/"atlas_boot.hex").read_bytes())
    print(f"Full linked app ROM {meta['rom_words']} words, {len(disk)//512} sectors, {frame_count} expected frames",flush=True)
    tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
    cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
    vm=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
    if not cc[0] or not vm[0]:raise SystemExit("Install Icarus Verilog")
    hw=ROOT/"Hardware";exp=hw/"experimental";top="tb_atlas_native_text_app_shell"
    src=[*sorted(x for x in hw.glob("*.sv") if not x.name.startswith("tb_")),*sorted(exp.glob("atlas_*.sv")),exp/(top+".sv")]
    params=dict(ROM_WORDS=meta["rom_words"],KEY_POLL_PC=first_pass((d/"atlas_boot.asm").read_text().splitlines())["KEY_POLL"],FONT_FILE=f'"{exp/"atlas_native12x21.hex"}"',SECTOR_COUNT=len(disk)//512,FRAME_COUNT=frame_count,
        BASIC_LBA=entries["COUNTER.ATX"].first_lba,BASIC_N=entries["COUNTER.ATX"].sectors,GUI_TEST=int(a.gui),NATIVE_BASIC_TEST=int(a.native_basic))
    if a.gui:params.update(FONT_LBA=entries["ATLAS.FNT"].first_lba,FONT_N=entries["ATLAS.FNT"].sectors)
    if a.native_basic:params.update(SOURCE_LBA=entries["COUNT.BAS"].first_lba,SOURCE_N=entries["COUNT.BAS"].sectors,FAIL_LBA=entries["BAD.BAS"].first_lba,FAIL_N=entries["BAD.BAS"].sectors,LEGACY_LBA=entries["LEGACY.ATX"].first_lba)
    elif not a.gui:params.update(EDIT_LBA=entries["EDIT.ATX"].first_lba,EDIT_N=entries["EDIT.ATX"].sectors,BAD_LBA=entries["BAD.ATX"].first_lba,BAD_N=entries["BAD.ATX"].sectors,LEGACY_LBA=entries["LEGACY.ATX"].first_lba)
    exe=d/"app-shell.vvp"
    subprocess.run(cc+["-g2012","-I",str(hw),"-s",top]+[f"-P{top}.{k}={v}" for k,v in params.items()]+["-o",str(exe),*map(str,src)],check=True)
    subprocess.run(vm+[str(exe)],cwd=d,check=True,timeout=3600)
if __name__=="__main__":main()

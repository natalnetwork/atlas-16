"""Exact SDK0.13 logical native TEXT/BASIC or GUI/PSG RTL, optional typed loader."""
import argparse,subprocess,tempfile,struct,sys,json,hashlib
from pathlib import Path
from atlas_instruction_image import verify_image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image
SDK13_DESKTOP_FONT_SHA="0b602f2825b30f9faa772c2ca25b1ce05b6255c9bf02dd8ca088ae51f9f737bb"
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("candidate",type=Path);a.add_argument("--typed-loader",action="store_true");a.add_argument("--register-cdc",action="store_true");a.add_argument("--slices",action="store_true");a.add_argument("--compare",action="store_true");a.add_argument("--input",action="store_true");a.add_argument("--prompt",action="store_true");a.add_argument("--mod",action="store_true");a.add_argument("--string-input",action="store_true");a.add_argument("--val",action="store_true");a.add_argument("--str",action="store_true");a.add_argument("--concat",action="store_true");a.add_argument("--chr",action="store_true");a.add_argument("--app-preview",action="store_true");a.add_argument("--app-strings",action="store_true");a.add_argument("--app-slices",action="store_true");a.add_argument("--app-conversion",action="store_true");a.add_argument("--app-compare",action="store_true");a.add_argument("--app-concat",action="store_true");a.add_argument("--app-mod",action="store_true");a.add_argument("--app-case",action="store_true");a.add_argument("--gui-audio",action="store_true");a.add_argument("--desktop-font",type=Path);a.add_argument("--expected-sha256");a.add_argument("--verilator",type=Path,required=True);opt=a.parse_args()
    if opt.app_case and not opt.app_mod:raise ValueError("APP case requires APP MOD profile")
    if opt.app_mod and not opt.app_concat:raise ValueError("APP MOD requires APP concat profile")
    if opt.app_concat and not opt.app_compare:raise ValueError("APP concatenation requires APP compare profile")
    if opt.app_compare and not opt.app_conversion:raise ValueError("APP compare requires APP conversion profile")
    if opt.app_conversion and not opt.app_slices:raise ValueError("APP conversion requires APP slices")
    if opt.app_slices and not opt.app_strings:raise ValueError("APP slices requires APP strings")
    if opt.app_strings and not opt.app_preview:raise ValueError("APP strings requires APP preview test profile")
    if opt.register_cdc and not (opt.typed_loader and opt.app_preview):raise ValueError("relative CDC requires typed SDK24 APP profile")
    if opt.chr and not opt.concat:raise ValueError("CHR$ requires concat profile")
    if opt.concat and not opt.str:raise ValueError("concat requires STR$ profile")
    if opt.str and not opt.val:raise ValueError("STR$ requires VAL profile")
    if opt.val and not opt.string_input:raise ValueError("VAL requires native string INPUT")
    if opt.string_input and not opt.mod:raise ValueError("string INPUT test requires MOD profile")
    if opt.mod and not opt.prompt:raise ValueError("MOD test requires literal prompt profile")
    if opt.prompt and not opt.input:raise ValueError("literal prompt test requires INPUT profile")
    if opt.input and not opt.compare:raise ValueError("INPUT test requires comparison profile")
    if opt.compare and not opt.slices:raise ValueError("comparison test requires slice profile")
    if opt.gui_audio and (opt.desktop_font is None or hashlib.sha256(opt.desktop_font.read_bytes()).hexdigest()!=SDK13_DESKTOP_FONT_SHA):
        raise ValueError("exact SDK0.13 GUI oracle requires the original pinned FreeSans.ttf (SHA-256 "+SDK13_DESKTOP_FONT_SHA+")")
    if opt.typed_loader and not opt.expected_sha256:raise ValueError("externally pinned exact SHA-256 required")
    c=opt.candidate;raw=(c/"instruction_store.rom16le").read_bytes()
    m=json.loads((c/"manifest.json").read_text());verify_image(raw,m,opt.expected_sha256 or m["image_sha256"])
    disk=(c/("APPS32.IMG" if opt.app_case else "APPS31.IMG" if opt.app_mod else "APPS30.IMG" if opt.app_concat else "APPS29.IMG" if opt.app_compare else "APPS28.IMG" if opt.app_conversion else "APPS27.IMG" if opt.app_slices else "APPS25.IMG" if opt.app_strings else "APPS24.IMG" if opt.app_preview else "APPS23.IMG" if opt.chr else "APPS22.IMG" if opt.concat else "APPS21.IMG" if opt.str else "APPS20.IMG" if opt.val else "APPS19.IMG" if opt.string_input else "APPS18.IMG" if opt.mod else "APPS17.IMG" if opt.prompt else "APPS16.IMG" if opt.input else "APPS15.IMG" if opt.compare else "APPS14.IMG" if opt.slices else "APPS13.IMG")).read_bytes();vol=parse_image(disk);hw=ROOT/"Hardware";exp=hw/"experimental"
    targets={"ARRAY":"ARRAY.BAS","ARRERR":"ARRERR.BAS","STRING":"STRINGS.BAS","STRERR":"STRERR.BAS","FONT":"ATLAS.FNT"}
    if opt.slices:targets.update({"SLICE":"SLICE.BAS","SLERR":"SLERR.BAS"})
    if opt.compare:targets.update({"CMP":"CMP.BAS","CMPERR":"CMPERR.BAS"})
    if opt.input:targets.update({"INPUT":"INPUT.BAS","INERR":"INERR.BAS"})
    if opt.prompt:targets.update({"PROMPT":"PROMPT.BAS","PRMERR":"PRMERR.BAS"})
    if opt.mod:targets.update({"MOD":"MOD.BAS","MODERR":"MODERR.BAS"})
    if opt.string_input:targets.update({"STRIN":"STRIN.BAS","SIEMPTY":"SIEMPTY.BAS"})
    if opt.val:targets.update({"VAL":"VAL.BAS","VALERR":"VALERR.BAS"})
    if opt.str:targets.update({"STR":"STR.BAS","STRCAP":"STRCAP.BAS"})
    if opt.concat:targets.update({"CONCAT":"CONCAT.BAS","CONCAP":"CONCAP.BAS"})
    if opt.chr:targets.update({"CHR":"CHR.BAS","CHRERR":"CHRERR.BAS"})
    if opt.app_preview:targets.update({"COUNTER":"CASECHK.ATX" if opt.app_case else "CYCLE.ATX" if opt.app_mod else "GREET.ATX" if opt.app_concat else "MATCH.ATX" if opt.app_compare else "NUMFIELD.ATX" if opt.app_conversion else "LINEEDIT.ATX" if opt.app_slices else "TEXTIN.ATX" if opt.app_strings else "COUNTER.ATX"})
    labels=json.loads((c/"labels.json").read_text())
    assert labels["KEY_POLL"][0] is None
    params=[f"-GTYPED_LOADER={int(opt.typed_loader)}",f"-GREGISTER_CDC_TEST={int(opt.register_cdc)}",f"-GSLICES_TEST={int(opt.slices)}",f"-GCOMPARE_TEST={int(opt.compare)}",f"-GINPUT_TEST={int(opt.input)}",f"-GPROMPT_TEST={int(opt.prompt)}",f"-GMOD_TEST={int(opt.mod)}",f"-GSTRING_INPUT_TEST={int(opt.string_input)}",f"-GVAL_TEST={int(opt.val)}",f"-GSTR_TEST={int(opt.str)}",f"-GCONCAT_TEST={int(opt.concat)}",f"-GCHR_TEST={int(opt.chr)}",f"-GAPP_PREVIEW_TEST={int(opt.app_preview)}",f"-GAPP_STRING_TEST={int(opt.app_strings)}",f"-GAPP_SLICE_TEST={int(opt.app_slices)}",f"-GAPP_CONVERT_TEST={int(opt.app_conversion)}",f"-GAPP_MATCH_TEST={int(opt.app_compare)}",f"-GAPP_CONCAT_TEST={int(opt.app_concat)}",f"-GAPP_MOD_TEST={int(opt.app_mod)}",f"-GAPP_CASE_TEST={int(opt.app_case)}",f"-GAPP_RENDER_OK_PC={labels['SHELL_APP_RENDER_OK'][1]}",f"-GGUI_AUDIO_TEST={int(opt.gui_audio)}",f"-GKEY_POLL_PC={labels['KEY_POLL'][1]}",f"-GSECTOR_COUNT={len(disk)//512}",f"-GDIR_SECTORS={max(1,(len(vol.entries)+15)//16)}",f'-GFONT_FILE="{exp/"atlas_native12x21.hex"}"']
    for k,n in targets.items():
        i,e=next((i,e) for i,e in enumerate(vol.entries) if e.name==n)
        params.extend([f"-G{k}_DIR={1+i//16}",f"-G{k}_LBA={e.first_lba}"])
        if k=="FONT":params.append(f"-GFONT_N={e.sectors}")
        if k=="COUNTER":params.append(f"-GCOUNTER_N={e.sectors}")
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        for name,content in [("rom",raw),("disk",disk)]:
            (p/(name+".hex")).write_text("".join(f"{w:04x}\n" for w in struct.unpack(f"<{len(content)//2}H",content)))
        extra=[]
        if opt.gui_audio:
            from atlas_desktop_demo import render,scene
            from atlas_graphics_font import import_font
            from atlas_desktop_cursor_asm import cursor_words
            expected=render(scene(import_font(opt.desktop_font,size=14),escape=True,launcher=True))
            (p/"frame.hex").write_text("".join(f"{expected[i]<<8|expected[i+1]:04x}\n" for i in range(0,len(expected),2)))
            (p/"cursor.hex").write_text("".join(f"{w:04x}\n" for w in cursor_words()))
            extra=[f"+FRAME={p/'frame.hex'}",f"+CURSOR={p/'cursor.hex'}"]
        if opt.app_preview:
            if opt.desktop_font is None or hashlib.sha256(opt.desktop_font.read_bytes()).hexdigest()!=SDK13_DESKTOP_FONT_SHA:raise ValueError("pinned font required for actual APP pixel oracle")
            from atlas_app import AppMachine,TEXT,GUI
            from atlas_graphics_font import import_font
            from test_atx3_text_render import expected
            from test_atx3_gui_render import raster
            from test_atlas_basic_app import COUNTER,compile_app
            source=(ROOT/"Software/sdk/CASECHK.BAS").read_text() if opt.app_case else (ROOT/"Software/sdk/CYCLE.BAS").read_text() if opt.app_mod else (ROOT/"Software/sdk/GREET.BAS").read_text() if opt.app_concat else (ROOT/"Software/sdk/MATCH.BAS").read_text() if opt.app_compare else (ROOT/"Software/sdk/NUMFIELD.BAS").read_text() if opt.app_conversion else (ROOT/"Software/sdk/LINEEDIT.BAS").read_text() if opt.app_slices else (ROOT/"Software/sdk/TEXTIN.BAS").read_text() if opt.app_strings else COUNTER
            raw_app=compile_app(source)
            assert next(e.data for e in vol.entries if e.name==("CASECHK.ATX" if opt.app_case else "CYCLE.ATX" if opt.app_mod else "GREET.ATX" if opt.app_concat else "MATCH.ATX" if opt.app_compare else "NUMFIELD.ATX" if opt.app_conversion else "LINEEDIT.ATX" if opt.app_slices else "TEXTIN.ATX" if opt.app_strings else "COUNTER.ATX"))==raw_app
            f=import_font(opt.desktop_font,size=14,codepoints=range(32,127))
            app=AppMachine(raw_app,TEXT)
            def text_frame(name):
                (p/(name+".hex")).write_text("".join(f"{w:04x}\n" for w in expected(app.frame)))
            def gui_frame(name):
                b=raster(app.frame,f)
                (p/(name+".hex")).write_text("".join(f"{b[i]<<8|b[i+1]:04x}\n" for i in range(0,len(b),2)))
            text_frame("text0")
            if opt.app_case:
                app.key(10);text_frame("text1");app.switch(GUI);gui_frame("gui1")
                app.key(8);app.key(83);app.action(1);gui_frame("gui2");app.switch(TEXT);text_frame("text2")
            elif opt.app_mod:
                app.key(43);text_frame("text1");app.switch(GUI);gui_frame("gui1")
                app.action(1);gui_frame("gui2");app.switch(TEXT);text_frame("text2")
            elif opt.app_concat:
                app.key(88);text_frame("text1");app.key(8);app.switch(GUI);gui_frame("gui1")
                app.key(33);app.action(1);gui_frame("gui2");app.switch(TEXT);text_frame("text2")
            elif opt.app_compare:
                app.key(10);text_frame("text1");app.switch(GUI);gui_frame("gui1")
                app.key(8);app.key(115);app.action(1);gui_frame("gui2");app.switch(TEXT);text_frame("text2")
            elif opt.app_conversion:
                app.key(10);text_frame("text1");app.switch(GUI);gui_frame("gui1")
                app.key(8);app.key(53);app.action(1);gui_frame("gui2");app.switch(TEXT);text_frame("text2")
            elif opt.app_slices:
                app.key(256);app.key(256);app.key(88);text_frame("text1")
                app.key(8);app.switch(GUI);gui_frame("gui1")
                app.key(257);app.key(33);gui_frame("gui2");app.switch(TEXT);text_frame("text2")
            else:
                app.key(33 if opt.app_strings else 43);text_frame("text1");app.switch(GUI);gui_frame("gui1");app.action(1);gui_frame("gui2");app.switch(TEXT);text_frame("text2")
            extra.extend([f"+APP_{name.upper()}={p/(name+'.hex')}" for name in ("text0","text1","gui1","gui2","text2")])
        sources=[hw/"hack_cpu.sv",hw/"atlas16_top.sv",exp/"tb_atlas_overlay_guest.sv"]
        if opt.register_cdc:
            from prepare_overlay_qsys import derive,COMPONENT,SOURCE_FILES
            profile=p/"source_profile";derive(profile)
            ip=profile/"ip"/COMPONENT
            for name in SOURCE_FILES:
                assert (ip/name).read_bytes()==(hw/name).read_bytes()
                sources.append(ip/name)

        subprocess.run([str(opt.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atlas_overlay_guest","--Mdir",str(p/"obj"),"-j","2","-I"+str(hw),"-y",str(hw),"-y",str(exp),*params,*map(str,sources)],check=True,timeout=300)
        subprocess.run([str(p/"obj/Vtb_atlas_overlay_guest"),f"+ROM={p/'rom.hex'}",f"+DISK={p/'disk.hex'}",*([f"+PIN={opt.expected_sha256}"] if opt.typed_loader else []),*extra],check=True,timeout=1200 if opt.input or opt.register_cdc else 900 if opt.gui_audio else 600)
if __name__=="__main__":main()

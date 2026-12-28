"""Actual guest editor color renderer versus independent language/raster oracle."""
import hashlib,json,struct,subprocess,tempfile
from pathlib import Path
from atlas_app import AppMachine,TEXT,GUI
from atlas_edit_app import editor_image
from atlas_atx3_gui_font import encode_font
from atlas_graphics_font import import_font
from atlas_editor_setup_pack import encode_bundle
from atlas_native_edit_colors import encode_theme,KINDS
from build_atlas_os_boot import build_boot
from atlasfs import build_image
from test_atx3_gui_render import raster
from test_atx3_text_render import expected
ROOT=Path(__file__).resolve().parents[1]
def main():
    fontpath=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    font=import_font(fontpath,size=14,codepoints=range(32,127));cfg=json.loads((ROOT/"Software/apps/atlas_edit_languages.json").read_text())
    theme=encode_theme(cfg);source="IF A=1 THEN\nPRINT 42"
    def classes(s):
        script="""const fs=require('fs');const L=require(process.argv[1]);const input=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(L.lex(input.text,L.detect(L.validate(input.setup),'sample.bas'))));"""
        labels=json.loads(subprocess.check_output(["node","-e",script,str(ROOT/"Software/apps/atlas_edit_languages.js")],input=json.dumps({"setup":cfg,"text":s}).encode()))
        return [KINDS.index(x) for x in labels]
    def colored_cells(frame,kinds):
        cells=expected(frame);x,y,w,h=frame.viewport
        # The test document fits the viewport without wrapping or scroll.
        row=col=0
        for i,ch in enumerate(frame.view.text):
            if ch=="\n":row+=1;col=0;continue
            px=(y+row)*106+x+col;cells[px]=0x1000+theme[4+kinds[i]]*256+ord(ch);col+=1
        return cells
    app=AppMachine(editor_image(),TEXT)
    for ch in source:app.key(ord(ch))
    text=colored_cells(app.frame,classes(source))
    app.switch(GUI);gui=hashlib.sha256(raster(app.frame,font,view_colors=[theme[12+i] for i in classes(source)])).hexdigest()
    app.key(8);short=source[:-1];gui_after=hashlib.sha256(raster(app.frame,font,view_colors=[theme[12+i] for i in classes(short)])).hexdigest()
    app.switch(TEXT);after=colored_cells(app.frame,classes(short))
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);meta=build_boot(p,desktop_font=fontpath,desktop_pointer=True,desktop_cursor=True,
              desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
              sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True)
        a=encode_bundle(cfg,1)
        (p/"disk.img").write_bytes(build_image({"BASIC.ASP":struct.pack("<"+"H"*len(a),*a),"ATLAS.FNT":encode_font(font),"EDIT.ATX":editor_image(),"OTHER.ATX":editor_image()}))
        (p/"want.json").write_text(json.dumps({"source":source,"text":text,"gui":gui,"gui_after_backspace":gui_after,"text_after_backspace":after}))
        subprocess.run(["node",str(ROOT/"Software/simulator/test_native_editor_syntax.cjs"),str(p/"atlas_boot.hex"),str(p/"disk.img"),str(p/"want.json")],check=True)
        print(f"PASS native renderer syntax profile {meta['rom_words']} ROM words")
if __name__=="__main__":main()

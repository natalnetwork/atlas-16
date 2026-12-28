"""Actual native smart Enter versus the configured independent JS oracle."""
import json,struct,subprocess,tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from atlas_app import AppMachine,TEXT
from atlas_edit_app import editor_image
from atlas_atx3_gui_font import encode_font
from atlas_graphics_font import import_font
from atlas_editor_setup_pack import encode_bundle
from atlasfs import build_image
from test_atlas_editor_indent_app import expected,CONFIG,SCRIPT
ROOT=Path(__file__).resolve().parents[1]
def main():
    fontpath=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    font=import_font(fontpath,size=14,codepoints=range(32,127))
    specs=[
        (1,"BASIC.ASP","x.bas",["IF A=1 THEN","enter","PRINT 42","enter","f1","ELSE","enter","PRINT 7","enter","ENDIF","enter","f1"]),
        (2,"PYTHON.ASP","x.py",["if n:","enter","x=1","enter","else:","enter","pass"]),
        (3,"C.ASP","x.c",["int main(){","enter","printf(\"{\");","enter","}","enter"]),
        (4,"JACK.ASP","x.jack",["class Main {","enter","function void main() {","enter","}","enter"]),
        (5,"HACK.ASP","x.asm",["  D=M","enter","@SCREEN","left","enter"]),
    ]
    cases=[]
    for profile,setup,filename,ops in specs:
        text="";caret=0;steps=[]
        for op in ops:
            if op=="enter":
                plan=json.loads(subprocess.check_output(["node","-e",SCRIPT,str(ROOT/"Software/apps/atlas_edit_languages.js")],input=json.dumps({"setup":CONFIG,"cases":[[filename,text,caret]]}).encode()))[0]
                text,caret=expected(text,caret,plan)
            elif op=="left":caret=max(0,caret-3)
            elif op!="f1":text=text[:caret]+op+text[caret:];caret+=len(op)
            steps.append({"op":op,"n":3,"text":text,"caret":caret})
        cases.append({"setup":setup,"steps":steps})
    data={"ATLAS.FNT":encode_font(font),"EDIT.ATX":editor_image(smart=True)}
    for profile,setup,_,_ in specs:
        b=encode_bundle(CONFIG,profile);data[setup]=struct.pack("<"+"H"*len(b),*b)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);meta=build_boot(p,desktop_font=fontpath,desktop_pointer=True,desktop_cursor=True,
              desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
              sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True)
        (p/"disk.img").write_bytes(build_image(data));(p/"cases.json").write_text(json.dumps(cases))
        subprocess.run(["node",str(ROOT/"Software/simulator/test_native_editor_indent.cjs"),str(p/"atlas_boot.hex"),str(p/"disk.img"),str(p/"cases.json")],check=True)
        print(f"PASS native smart Enter profile {meta['rom_words']} ROM words")
if __name__=="__main__":main()

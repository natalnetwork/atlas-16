#!/usr/bin/env python3
"""Build a read-only AtlasFS app disk from local licensed font and SDK sources."""
from pathlib import Path
import argparse,sys,hashlib
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from atlas_edit_app import editor_image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/sdk"))
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlas_basic_app import compile_app
from atlas_basic import compile_source as basic
from atlas_jack import compile_source as jack
from atlasfs import build_image,parse_image

def files(font,native_basic=False,native_editor_services=False,native_editor_open=False):
    if native_editor_open and not native_editor_services:raise ValueError("OPEN disk requires native editor services")
    if native_editor_services and not native_basic:raise ValueError("editor disk requires native BASIC profile")
    sdk=ROOT/"Software/sdk"
    data={"ATLAS.FNT":encode_font(import_font(font,size=14,codepoints=range(32,127))),"EDIT.ATX":editor_image(smart=native_editor_services,seeded=native_editor_open)}
    for stem in ("COUNTER","BUFFER","ARITH"):
        data[stem+".ATX"]=compile_app((sdk/(stem+".BAS")).read_text())
    for stem in ("HELLO","LOOPDEMO","NUMDEMO"):
        data[stem+".ATX"]=basic((sdk/(stem+".BAS")).read_text())
    data["JACK.ATX"]=jack((sdk/"LOOPDEMO.jack").read_text())
    if native_basic:
        for name in ("COUNT.BAS","BAD.BAS"):data[name]=(sdk/name).read_bytes()
    if native_editor_services:
        import json
        from atlas_editor_setup_pack import build_files
        data.update(build_files(json.loads((ROOT/"Software/apps/atlas_edit_languages.json").read_text()),resident=True))
    return data

def build(font,native_basic=False,native_editor_services=False,native_editor_open=False):
    data=files(font,native_basic,native_editor_services,native_editor_open);disk=build_image(data)
    assert {e.name:e.data for e in parse_image(disk).entries}==data
    return disk
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--font",required=True,type=Path);p.add_argument("output",type=Path);p.add_argument("--native-basic",action="store_true");p.add_argument("--native-editor-services",action="store_true");p.add_argument("--native-editor-open",action="store_true");a=p.parse_args()
    data=build(a.font,a.native_basic,a.native_editor_services,a.native_editor_open)
    with a.output.open("xb") as f:f.write(data)
    print(f"PASS native app disk {len(data)//512} sectors, SHA256 {hashlib.sha256(data).hexdigest()}")
if __name__=="__main__":main()

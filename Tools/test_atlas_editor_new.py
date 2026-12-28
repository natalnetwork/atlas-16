"""Actual guest NEW filename selects verified manifest/profile, never writes disk."""
import json,subprocess,tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from atlas_editor_setup_pack import build_files
from atlas_edit_app import editor_image
from atlasfs import build_image
ROOT=Path(__file__).resolve().parents[1]
def main():
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    cfg=json.loads((ROOT/"Software/apps/atlas_edit_languages.json").read_text())
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);meta=build_boot(p,desktop_font=font,desktop_pointer=True,desktop_cursor=True,
            desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
            sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True)
        data=build_files(cfg,resident=True);data["EDIT.ATX"]=editor_image(smart=True)
        path=ROOT/"Software/simulator/test_native_editor_new.cjs"
        for mode in ("good","bad","manifest","missing"):
            fixture=dict(data)
            if mode=="bad":fixture["L2.ASP"]=data["BASIC.ASP"] # verified file wrong profile ID
            if mode=="manifest":fixture["EDITOR.ASE"]=data["EDITOR.ASE"][:-2] # truncated verified resource
            if mode=="missing":del fixture["L2.ASP"]
            (p/"disk.img").write_bytes(build_image(fixture))
            subprocess.run(["node",str(path),str(p/"atlas_boot.hex"),str(p/"disk.img"),mode],check=True)
        print(f"PASS actual filename selection profile {meta['rom_words']} ROM words")
if __name__=="__main__":main()

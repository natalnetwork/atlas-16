"""Actual full candidate guest editor export regression."""
import subprocess,tempfile,argparse
from pathlib import Path
from build_atlas_os_boot import build_boot
from build_atlas_app_disk import files
from atlasfs import build_image
ROOT=Path(__file__).resolve().parents[1]
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--shell-key",action="store_true");args=ap.parse_args()
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);meta=build_boot(p,desktop_font=font,desktop_pointer=True,desktop_cursor=True,
            desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
            sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True,shell_key_match=args.shell_key,native_basic_division=args.shell_key)
        data=files(font,True,True)
        (p/"disk.img").write_bytes(build_image(data));(p/"editor.atx").write_bytes(data["EDIT.ATX"])
        subprocess.run(["node",str(ROOT/"Software/simulator/test_native_editor_export.cjs"),str(p/"atlas_boot.hex"),str(p/"disk.img"),str(p/"editor.atx")],check=True)
        print(f"PASS editor export profile {meta['rom_words']} ROM words")
if __name__=="__main__":main()

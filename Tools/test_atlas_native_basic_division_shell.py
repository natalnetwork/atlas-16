"""Actual full candidate native BASIC division command; no hardware I/O."""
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
            sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,
            native_editor_services=True,native_basic_division=True,shell_key_match=args.shell_key)
        assert meta["rom_words"]==(32411 if args.shell_key else 32723)
        data=files(font,True,True)
        data.update({"DIV.BAS":b"PRINT 9/2\nPRINT -9/2\nPRINT 9/-2\nPRINT -32768/-1\nPRINT 1+12/3*2\nIF 20/3/2=3 THEN\nEXIT 42\nENDIF\nEXIT 0",
                     "DIV0.BAS":b"PRINT 99\nLET A=1/(2-2)\nEXIT 7","COND0.BAS":b"IF 1/0=0 THEN\nPRINT 7\nENDIF"})
        (p/"disk.img").write_bytes(build_image(data))
        subprocess.run(["node",str(ROOT/"Software/simulator/test_native_basic_division.cjs"),str(p/"atlas_boot.hex"),str(p/"disk.img")],check=True)
        print(f"PASS division candidate {meta['rom_words']} ROM words")
if __name__=="__main__":main()

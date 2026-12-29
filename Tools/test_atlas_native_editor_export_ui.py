"""Generate real native runtime with export adapter, execute exact scripts."""
import subprocess,tempfile,sys,argparse
from pathlib import Path
from build_atlas_app_disk import build
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/simulator"))
from build_desktop_preview import build as runtime
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--open",action="store_true");args=ap.parse_args()
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    license=ROOT.parent/"font-research/extracted/usr/share/doc/fonts-freefont-ttf/copyright"
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);image=p/"APPS06.IMG";image.write_bytes(build(font,True,True,args.open))
        page=p/"runtime.html"
        runtime(font,page,image,license,True,True,True,native_editor_export=True,native_basic_division=args.open,shell_key_match=args.open,native_basic_compact=args.open,native_editor_open=args.open)
        subprocess.run(["node",str(ROOT/"Software/simulator/test_native_editor_export_ui.cjs"),str(page),*([str(p/"MINE.BAS"),str(p/"MYAPP.BAS"),"open"] if args.open else [])],check=True)
if __name__=="__main__":main()

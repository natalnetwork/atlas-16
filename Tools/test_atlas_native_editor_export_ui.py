"""Generate real native runtime with export adapter, execute exact scripts."""
import subprocess,tempfile,sys
from pathlib import Path
from build_atlas_app_disk import build
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/simulator"))
from build_desktop_preview import build as runtime
def main():
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    license=ROOT.parent/"font-research/extracted/usr/share/doc/fonts-freefont-ttf/copyright"
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);image=p/"APPS06.IMG";image.write_bytes(build(font,True,True))
        page=p/"runtime.html"
        runtime(font,page,image,license,True,True,True,native_editor_export=True)
        subprocess.run(["node",str(ROOT/"Software/simulator/test_native_editor_export_ui.cjs"),str(page)],check=True)
if __name__=="__main__":main()

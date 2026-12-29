"""Generate real native runtime with immutable image-copy export."""
import subprocess,tempfile,sys
from pathlib import Path
from build_atlas_app_disk import build
from atlasfs import parse_image,build_image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/simulator"))
from build_desktop_preview import build as runtime
def main():
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    license=ROOT.parent/"font-research/extracted/usr/share/doc/fonts-freefont-ttf/copyright"
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);image=p/"APPS08.IMG";original=build(font,True,True,True);image.write_bytes(original)
        page=p/"runtime.html"
        runtime(font,page,image,license,True,True,True,native_editor_export=True,native_basic_division=True,
            shell_key_match=True,native_basic_compact=True,native_editor_open=True,native_editor_copy=True)
        subprocess.run(["node",str(ROOT/"Software/simulator/test_atlasfs_copy_ui.cjs"),str(page),str(image),str(p/"new.img"),str(p/"replace.img")],check=True)
        files={e.name:e.data for e in parse_image(original).entries}
        assert (p/"new.img").read_bytes()==build_image({**files,"NEW.BAS":b"PRINT 42\n"})
        assert (p/"replace.img").read_bytes()==build_image({**files,"COUNT.BAS":b"PRINT 42\n"})
        assert image.read_bytes()==original
        print("PASS exact immutable image copies match Python reference")
if __name__=="__main__":main()

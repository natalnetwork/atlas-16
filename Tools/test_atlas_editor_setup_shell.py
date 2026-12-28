"""Actual functional guest shell uses its verified AtlasFS load path."""
import json,struct,subprocess,tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from atlas_editor_setup_pack import encode_bundle
from atlasfs import build_image,parse_image
ROOT=Path(__file__).resolve().parents[1]
def main():
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    cfg=json.loads((ROOT/"Software/apps/atlas_edit_languages.json").read_text())
    a=encode_bundle(cfg,1);b=encode_bundle(cfg,2);bad=a.copy();bad[0]=0
    def pack(w):return struct.pack("<"+"H"*len(w),*w)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        meta=build_boot(p,desktop_font=font,desktop_pointer=True,desktop_cursor=True,
              desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
              sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True)
        assert meta["rom_words"]<=32768
        image=bytearray(build_image({"BASIC.ASP":pack(a),"BAD.ASP":pack(bad),"PYTHON.ASP":pack(b),"BADSUM.ASP":pack(a)}))
        entry=next(e for e in parse_image(image).entries if e.name=="BADSUM.ASP")
        image[entry.first_lba*512]^=1
        (p/"disk.img").write_bytes(image)
        subprocess.run(["node",str(ROOT/"Software/simulator/test_native_editor_setup.cjs"),str(p/"atlas_boot.hex"),str(p/"disk.img"),str(len(a)),str(len(b))],check=True)
        print(f"PASS resident shell setup profile {meta['rom_words']} ROM words")
if __name__=="__main__":main()

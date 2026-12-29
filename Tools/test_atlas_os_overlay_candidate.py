"""Exact SDK0.11 source -> banked candidate -> real functional guest tests."""
import argparse,tempfile,subprocess,sys,zipfile
from pathlib import Path
from build_atlas_os_overlay_candidate import build
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sdk",type=Path);p.add_argument("--font",type=Path,required=True);p.add_argument("--chromium",type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/"candidate";info=build(a.sdk,a.font,target)
        assert info["common_original_words"]==24009
        assert info["base_legacy_words"]==32728
        assert info["common_linked_words"]<=24576
        assert info["page0_words"]<8192 and info["page1_words"]<8192
        assert info["published_pages"]==2
        assert info["free_overlay_words"]>6000
        print("PASS partition budget",info,flush=True)
        sim=ROOT/"Software/simulator";html=target/"Overlay-Candidate.html";disk=target/"APPS11.IMG"
        subprocess.run(["node",str(sim/"test_sdk10_native_language.cjs"),str(html),str(disk),"32768"],check=True,timeout=240)
        subprocess.run(["node",str(sim/"test_sdk06_editor_core.cjs"),str(html),str(disk),"sdk08","32768"],check=True,timeout=240)
        subprocess.run(["node",str(sim/"test_sdk07_programs.cjs"),str(html),str(disk),"sample","sdk08","32768"],check=True,timeout=240)
        subprocess.run(["node",str(sim/"test_native_writer.cjs"),str(html),str(disk)],check=True,timeout=240)
        subprocess.run(["node",str(sim/"test_native_writer_ui.cjs"),str(html),str(disk),
                        str(target/"writer.pdf"),str(target/"writer.txt"),str(target/"writer.img")],check=True,timeout=240)
        print("PASS combined banked AtlasOS candidate functional native BASIC, editor, APP, Writer regression",flush=True)
        if a.chromium:
            sys.path.insert(0,str(sim))
            from test_sdk11_programming_browser import verify_sdk,run as run_programming
            from test_sdk11_writer_browser import run as run_writer
            root=target/"browser-test";root.mkdir()
            original=verify_sdk(a.sdk,root)
            (root/"Atlas16-Native-Editor-Runtime-0.17.html").write_bytes(html.read_bytes())
            run_programming(root,a.chromium,original)
            from atlasfs import parse_image
            font=next(e.data for e in parse_image(original).entries if e.name=="ATLAS.FNT")
            run_writer(root,root/"Atlas16-Native-Editor-Runtime-0.17.html",a.chromium,original,font)
            print("PASS banked candidate actual Chromium programming and Writer workflow",flush=True)
if __name__=="__main__":main()

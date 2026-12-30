"""Negative controls: each compiling mutator must be caught by an assertion."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
IMAGE_TEST="test_atlas_instruction_overlay_image2.py"
LINK_TEST="test_atlas_instruction_linker2.py"
IMAGE="atlas_instruction_image.py"
LINK="atlas_instruction_linker.py"
# Each replaces one precise expression rather than disabling the test itself.
MUTATIONS=(
    ("manifest_driven_profile", IMAGE, IMAGE_TEST,
     '    require_profile(profile)\n    require(type(image)',
     '    profile=WIDE_MAX_PAGES if manifest.get("format")=="ATLAS-IR2" else MAX_PAGES\n    require_profile(profile)\n    require(type(image)'),
    ("short_profile_address", IMAGE, IMAGE_TEST,
     "physical_address_bits=17,page_count_bits=4,selector_bits=3",
     "physical_address_bits=16,page_count_bits=4,selector_bits=3"),
    ("source_pin_ignored", IMAGE, IMAGE_TEST,
     'require(sha(data)==digest,"wrong externally pinned overlay digest")',
     'require(True,"wrong externally pinned overlay digest")'),
    ("noncanonical_padding_accepted", IMAGE, IMAGE_TEST,
     "require(rebuilt==image and json.dumps(canonical,sort_keys=True)==json.dumps(manifest,sort_keys=True),",
     "require(json.dumps(canonical,sort_keys=True)==json.dumps({**manifest, \"image_sha256\":sha(rebuilt)},sort_keys=True),"),
    ("far_page_alias", LINK, LINK_TEST,
     'ins=[f"@{n}","D=A",f"@{selector_address}","M=D","D=M",f"@{n}",',
     'ins=[f"@{n&3}","D=A",f"@{selector_address}","M=D","D=M",f"@{n&3}",'),
    ("gate_failure_branch_removed", LINK, LINK_TEST,
     '"D=D-A","@"+fail_label,"D;JNE",f"@{address}","0;JMP"]',
     '"D=D-A","@"+fail_label,("D;JNE" if profile==MAX_PAGES else "D=D"),f"@{address}","0;JMP"]'),
)
def main():
    with tempfile.TemporaryDirectory() as d:
        parent=Path(d);repo=parent/"repo";tools=repo/"Tools";tools.mkdir(parents=True)
        for directory in ("Hardware","Software"):
            (repo/directory).symlink_to(ROOT/directory,target_is_directory=True)
        if (ROOT.parent/"toolchain").exists():
            (parent/"toolchain").symlink_to(ROOT.parent/"toolchain",target_is_directory=True)
        names=(IMAGE,LINK,IMAGE_TEST,LINK_TEST,"test_atlas_instruction_overlay_image.py","test_atlas_instruction_linker.py","atlas_overlay_host.py")
        for name in names:shutil.copyfile(ROOT/"Tools"/name,tools/name)
        for label,module,test,old,new in MUTATIONS:
            src=(ROOT/"Tools"/module).read_text()
            assert src.count(old)==1,label
            changed=src.replace(old,new)
            compile(changed,module,"exec")
            (tools/module).write_text(changed)
            shutil.rmtree(tools/"__pycache__",ignore_errors=True)
            out=subprocess.run([sys.executable,str(tools/test)],capture_output=True,text=True,timeout=180)
            assert out.returncode!=0 and ("AssertionError" in out.stderr or "FATAL:" in out.stdout),(label,out.stdout,out.stderr)
            assert "timeout" not in out.stdout,(label,out.stdout)
            print("PASS rejected",label,flush=True)
            (tools/module).write_text(src)
    print(f"PASS {len(MUTATIONS)} IR2 mutations detected")
if __name__=="__main__":
    main()

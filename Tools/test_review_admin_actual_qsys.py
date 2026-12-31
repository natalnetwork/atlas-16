"""Private vendor-evidence review and fault injection without executing HDL/Tcl.
The actual owner-supplied Quartus tree is a local input, never a public fixture.
"""
import argparse,re,shutil,tempfile
from pathlib import Path
from prepare_file_admin_profile import MODULE
from review_full_file_qsys import review
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path);a=p.parse_args()
    source=a.root.resolve(strict=True)
    expected=review(source,admin=True);assert not expected["physical_access_allowed"]
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)/"candidate";shutil.copytree(source,root,symlinks=True)
        gen=root/MODULE/"synthesis";top=gen/(MODULE+".v");qip=gen/(MODULE+".qip")
        fabric=gen/"submodules"/(MODULE+"_"+expected["fabric"]+".v")
        count=0
        def fail(path,transform,name):
            nonlocal count
            raw=path.read_text();new=transform(raw);assert new!=raw,name
            path.write_text(new)
            try:review(root,admin=True)
            except (ValueError,OSError) as exc:print("REJECTED",name,str(exc),flush=True);count+=1
            else:raise AssertionError(name)
            finally:path.write_text(raw)
        def swap(s,pattern,repl):
            out,n=re.subn(pattern,repl,s,count=1);assert n==1,pattern;return out
        reset="overlay_ingress_reset_sink_reset_bridge_in_reset_reset"
        fail(top,lambda s:swap(s,r"\."+reset+r"\s*\(\s*\w+\s*\)","."+reset+"(1'b0)"),"isolated fabric reset bypass")
        # The generated instance may have a parameter block before its name;
        # only match within that named instance's parenthesized port list.
        for endpoint in ("file_windows_afsb","file_windows_afge","file_admin_window_slave"):
            fail(fabric,lambda s,e=endpoint:swap(s,r"(?s)("+e+r"_agent\s*\(.*?\.reset\s*\(\s*)"+reset+r"(\s*\))",r"\g<1>1'b0\2"),endpoint+" agent reset")
            fail(fabric,lambda s,e=endpoint:swap(s,r"(?s)("+e+r"_translator\s*\(.*?\.av_read\s*\(\s*)"+e+r"_read(\s*\))",r"\g<1>1'b0\2"),endpoint+" translator")
        fail(qip,lambda s:s.replace(f"submodules/{fabric.name}","submodules/absent.v",1),"missing fabric QIP reference")
        fail(qip,lambda s:s+"\nset_global_assignment -name TCL_FILE [file join $::quartus(qip_path) \"submodules/unapproved.tcl\"]\n","unknown vendor Tcl path")
        assert review(root,admin=True)==expected
        print(f"PASS actual evidence restored, {count} injected defects rejected")
if __name__=="__main__":main()

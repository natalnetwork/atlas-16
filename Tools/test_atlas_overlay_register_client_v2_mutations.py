"""Reject semantic Python ATB2 client mutations using boundary fault tests."""
from pathlib import Path
import subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/"Tools/atlas_overlay_register_client_v2.py").read_text()
mutants=[
 ("wrong profile allowed","(bridge,protocol)==(ATB2,CAPABILITY2)","True"),
 ("wide count truncated","(flags>>13)&15,written,verified,","(flags>>13)&15,written&65535,verified,"),
 ("split snapshot comparison omitted","before==middle==after and first==second","before==middle==after"),
 ("wide address truncated","(19,request.address)]","(19,request.address&65535)]"),
 ("identity wrap allowed","(request.epoch<MAX32 if op==HALT else request.sequence<MAX32)","True"),
 ("busy readback allowed","not flags&(STORE_FAULT|VERIFY_PENDING)","not flags&STORE_FAULT"),
 ("undrained visible reply allowed","not f&VERIFY_PENDING","True"),
 ("mandatory word omitted","pairs.append((36,request.word))","pass"),
 ("reply identity omitted","reply_epoch==ep and reply_seq==seq and packed&0xfff0==0","packed&0xfff0==0"),
 ("nonzero response accepted","packed&0xfff0==0 and code==OK","packed&0xfff0==0"),
 ("readback omitted","observed==(request.word if op==CHECK_WORD else 0)","True"),
 ("post-ACK epoch/count omitted","(actual_epoch,actual_seq,mask)==(ep,next_seq,0)","True"),
 ("RUN state ignored","(flags>>9)&15==RUNNING and flags&64 and not flags&(16|32)","True"),
]
runner="""import sys,importlib.util,runpy
path,tools=sys.argv[1:]
sys.path.insert(0,tools)
spec=importlib.util.spec_from_file_location('atlas_overlay_register_client_v2',path)
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
runpy.run_path(tools+'/test_atlas_overlay_register_client_v2_unit.py',run_name='__main__')
"""
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/"mutant.py"
    for name,old,new in mutants:
        assert src.count(old)==1,name
        p.write_text(src.replace(old,new,1))
        r=subprocess.run([sys.executable,"-c",runner,str(p),str(ROOT/"Tools")],capture_output=True,text=True,timeout=10)
        assert r.returncode!=0 and ("AssertionError" in r.stderr or "OverlayLoadError" in r.stderr),(name,r.returncode,r.stdout,r.stderr)
        assert "SyntaxError" not in r.stderr and "NameError" not in r.stderr,(name,r.stderr)
        print("REJECT",name)
print("PASS",len(mutants),"compiling semantic ATB2 host mutations rejected")

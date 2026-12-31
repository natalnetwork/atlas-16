"""Compiling C AFSM defects on the actual RTL endpoint."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument("--iverilog-root",required=True,type=Path);p.add_argument("--font",required=True,type=Path);a=p.parse_args()
    src=ROOT/"Software/tools/atlas_file_admin_client.c";s=src.read_text()
    cases={
        "identity":("id!=0x4d534641u||",""),
        "sequence":("seq!=a->next||",""),
        "both-drains":("const uint32_t required=LOADER_REQ|LEASE|ROM|DRAINS;","const uint32_t required=LOADER_REQ|LEASE|ROM|AFSB_DRAIN;"),
        "premature-run":("if((s&(required|HOLD|MANAGER_REQ|MANAGER|OWNER_REQ|OWNER_LIVE|NATIVE_ACTIVE|PENDING))!=required)return SUP_DENIED;","if((s&((required&~ROM)|MANAGER_REQ|MANAGER|OWNER_REQ|OWNER_LIVE|NATIVE_ACTIVE|PENDING))!=(required&~ROM))return SUP_DENIED;"),
        "retry-ambiguous":("if(!wr(a,CMD,(seq<<8)|opcode))return fault(a);","if(!wr(a,CMD,(seq<<8)|opcode)){(void)wr(a,CMD,(seq<<8)|opcode);return fault(a);}"),
        "lost-fence":("a->fenced=true;a->io.emergency(a->io.context);","a->fenced=true;"),
        "ignore-fence":("if(a->fenced)return SUP_FAULT;","if(a->fenced)return SUP_DENIED;"),
        "ignore-expiry":("(*v&(BOARD|BUS_ARMED|FAULTED))==(BOARD|BUS_ARMED)","(*v&(BOARD|BUS_ARMED))==(BOARD|BUS_ARMED)"),
    }
    cmd=["python","-u",str(ROOT/"Tools/test_atlas_file_admin_client.py"),"--fast","--font",str(a.font.resolve()),"--iverilog-root",str(a.iverilog_root.resolve())]
    with tempfile.TemporaryDirectory() as td:
        for name,(before,after) in cases.items():
            assert s.count(before)==1,(name,s.count(before));p=Path(td)/(name+".c");p.write_text(s.replace(before,after,1))
            r=subprocess.run(cmd,env=dict(os.environ,ATLAS_ADMIN_CLIENT_SOURCE=str(p)),capture_output=True,text=True,timeout=60)
            assert r.returncode and "AssertionError" in r.stderr and "error:" not in r.stderr,(name,r.stdout,r.stderr)
            print("REJECT",name,flush=True)
    print(f"PASS {len(cases)} compiling client defects rejected")
if __name__=="__main__":main()

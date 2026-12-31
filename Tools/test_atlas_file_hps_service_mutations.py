"""Compiling negatives: protected service admission and exact wire edges."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MUTANTS={
 "no-separate":("service","if(!separate(c->journal_path,c->volume_path,j,v))","if(false&&!separate(c->journal_path,c->volume_path,j,v))","test_atlas_file_hps_service_config.py",[],"ATLAS_HPS_SERVICE_SOURCE"),
 "no-startup":("service","if(s->phase!=SERVICE_IDLE||s->release_lease||s->release_fenced||s->owner_plan||atlas_native_doc_job_pending(s->doc))","if(s->release_lease||s->release_fenced||s->owner_plan||atlas_native_doc_job_pending(s->doc))","test_atlas_file_hps_service.py",["--case","startup"],"ATLAS_HPS_SERVICE_SOURCE"),
 "no-wire-guard":("service","if(guarded&&!authority_live(w->service))return -1;","(void)guarded;","test_atlas_atx3_file_stream.py",["--hps-service","--case","mount-loss-after-commit"],"ATLAS_HPS_SERVICE_SOURCE"),
 "no-both-drain":("grant","if(!quiet)return SUP_FAULT;\n return r;","if(r!=SUP_OK)return r;\n return quiet?SUP_OK:SUP_FAULT;","test_atlas_atx3_file_stream.py",["--hps-service","--case","corrupt-commit"],"ATLAS_HPS_GRANT_SOURCE"),
 "no-journal-guard":("journal","return (!j->hook||j->hook(j->hook_context,op,step)==0)&&journal_live(j);","return !j->hook||j->hook(j->hook_context,op,step)==0;","test_atlas_file_journal_guarded.py",[],"ATLAS_JOURNAL_SOURCE"),
}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--font",type=Path,required=True);p.add_argument("--iverilog-root",type=Path,required=True);p.add_argument("--case");a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        for name,(unit,before,after,script,args,envvar) in MUTANTS.items():
            if a.case and a.case!=name:continue
            base="atlas_file_journal.c" if unit=="journal" else "atlas_file_hps_"+unit+".c"
            src=(ROOT/"Software/tools"/base).read_text()
            assert src.count(before)==1,name
            path=Path(td)/(name+".c");path.write_text(src.replace(before,after,1))
            env=os.environ.copy();env[envvar]=str(path)
            cmd=[sys.executable,str(ROOT/"Tools"/script),*args]
            if args:cmd+=["--font",str(a.font.resolve()),"--iverilog-root",str(a.iverilog_root.resolve())]
            r=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=600)
            assert r.returncode!=0 and "AssertionError" in r.stderr,(name,r.stdout[-2000:],r.stderr[-2000:])
            print("REJECT",name,flush=True)
    print("PASS service mutation selection")
if __name__=="__main__":main()

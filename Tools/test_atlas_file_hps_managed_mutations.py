"""Actual native C/RTL managed-owner proposal mutations. A compiling
fault must fail the named actual pinned-ROM/CPU case. No physical board."""
import argparse,os,sys,tempfile
from pathlib import Path
import test_atlas_file_hps_service as service
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/"Software/tools/atlas_file_hps_service.c"
MUTANTS=[
    ("direct-ingress-bypass",[("if(s&&s->managed){","if(s&&s->managed&&0){")],"managed-normal"),
    ("lease-reuse",[("++s->issued_lease,owner","(s->issued_lease=1),owner")],"managed-normal"),
    ("old-durable-boot",[("before.boot,++s->issued_lease,owner","1,++s->issued_lease,owner")],"managed-new-boot"),
    ("release-while-owner-pending",[("return s&&!s->owner_plan&&!atlas_native_doc_job_pending(s->doc)&&native_drain_gate(s);","return s&&!atlas_native_doc_job_pending(s->doc)&&native_drain_gate(s);")],"managed-normal"),
    ("cancel-loses-highwater",[("bool live=exact&&native_drain_gate(s);","bool live=exact&&native_drain_gate(s);if(exact)s->issued_lease--;")],"managed-normal"),
    ("cancel-without-final-gate",[("bool live=exact&&native_drain_gate(s);","bool live=exact;")],"managed-cancel-loss"),
    ("receipt-substitution",[("else if(!same_receipt(&p->witness,&current))*why=FWR_STALE_GENERATION;","else if(!same_receipt(&p->witness,&current)&&0)*why=FWR_STALE_GENERATION;"),("if(expected&&!same_receipt(expected,&r.receipt))","if(expected&&!same_receipt(expected,&r.receipt)&&0)")],"managed-stale-receipt"),
]
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--font",required=True,type=Path);a.add_argument("--iverilog-root",required=True,type=Path);args=a.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);data=service.builds(args.font);sim=service.compile_core(args.iverilog_root.resolve(),d/"rtl",True,False,True,grant=True,witness_labels=data[1])
        service.builds=lambda _:data;service.compile_core=lambda *a,**k:sim.copy()
        for label,modifications,case in MUTANTS:
            text=source.read_text()
            for old,new in modifications:
                assert text.count(old)==1,(label,text.count(old));text=text.replace(old,new,1)
            changed=d/(label+".c");changed.write_text(text)
            old_env=os.environ.copy();old_argv=sys.argv
            try:
                os.environ["ATLAS_HPS_SERVICE_SOURCE"]=str(changed)
                sys.argv=[str(source),"--font",str(args.font),"--iverilog-root",str(args.iverilog_root),"--case",case]
                try:service.main()
                except AssertionError:print("REJECT",label,flush=True)
                else:raise RuntimeError("Surviving compiling mutant: "+label)
            finally:sys.argv=old_argv;os.environ.clear();os.environ.update(old_env)
        print("PASS 7 compiling managed-owner mutations rejected",flush=True)
if __name__=="__main__":main()

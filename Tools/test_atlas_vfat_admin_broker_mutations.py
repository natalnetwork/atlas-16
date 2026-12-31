"""Each intentional defect compiles and fails the named actual C/RTL
case. The pinned ROM and simulated CPU are compiled once and reused;
all privilege/namespace/unmount calls in broker cases remain wrapped.
"""
import argparse,contextlib,io,os,resource,sys,tempfile
from pathlib import Path
import test_atlas_file_hps_service as service
import test_atlas_vfat_admin_broker as broker
ROOT=Path(__file__).resolve().parents[1]
S=ROOT/"Software/tools/atlas_file_hps_service.c"
B=ROOT/"Software/tools/atlas_vfat_admin_broker.c"
MUTANTS=[
    ("initial-native-gate",S,"if(!s||s->release_lease||s->release_fenced||!atlas_file_hps_service_release_gate(s))return SUP_DENIED;","if(!s||s->release_lease||s->release_fenced)return SUP_DENIED;","release-lease"),
    ("new-bind-during-release",S,"||s->release_lease||s->release_fenced||s->owner_plan){*why","||s->release_fenced||s->owner_plan){*why","release-lease"),
    ("finish-during-release",S,"if(s->release_lease||s->owner_plan)return SUP_DENIED;","if((s->release_lease&&0)||s->owner_plan)return SUP_DENIED;","release-lease"),
    ("sticky-native-loss",S,"if(!lease||lease->lost||!lease->service)","if(!lease||!lease->service)","release-lease-loss"),
    ("final-live-check",S,"bool live=verified&&exact&&atlas_file_hps_release_check(lease);","bool live=verified&&exact;","release-lease-end-loss"),
    ("fenced-native-bind",S,"||s->release_fenced||s->owner_plan){*why","||s->owner_plan){*why","release-lease-loss"),
    ("second-gate-at-lease",S,"if(!atlas_file_hps_release_check(lease)){","if(!atlas_file_hps_release_check(lease)&&0){","release-lease-begin-loss"),
    ("root-role",B,"if(getuid()||geteuid()||!single_task())","if(!single_task())","not-root"),
    ("one-thread",B,"if(getuid()||geteuid()||!single_task())","if(getuid()||geteuid()||(!single_task()&&0))","multi-thread"),
    ("distinct-namespace-before-propagation",B,"||same_ns(&old,&pinned)||","||0||","unchanged-ns"),
    ("private-propagation-evidence",B,"atlas_vfat_private_namespace(&b->ns);","(atlas_vfat_private_namespace(&b->ns)||1);","propagating"),
    ("native-gate-before-unmount",B,"||!atlas_file_hps_release_check(g->lease)){","){","pre-unmount-native-loss"),
    ("private-namespace-during-flush",B,"if(!g||!broker_current(g->broker)||!g->broker->busy)return 0;","if(!g||(!broker_current(g->broker)&&0)||!g->broker->busy)return 0;","late-share"),
    ("failed-unmount-release",B,"atlas_file_hps_release_end(&lease,verified);","atlas_file_hps_release_end(&lease,1);","busy"),
]
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--font",required=True,type=Path);a.add_argument("--iverilog-root",required=True,type=Path);a.add_argument("--mutation");args=a.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);data=service.builds(args.font);raw,labels,_=data
        sim=service.compile_core(args.iverilog_root.resolve(),d/"rtl",True,False,True,grant=True,witness_labels=labels)
        for mod in (service,broker):
            mod.builds=lambda _:data
            mod.compile_core=lambda *a,**k:sim.copy()
        for label,source,old,new,case in MUTANTS:
            if args.mutation and args.mutation!=label:continue
            text=source.read_text();assert text.count(old)==1,(label,text.count(old))
            changed=d/(label+".c");changed.write_text(text.replace(old,new,1))
            old_env=os.environ.copy();old_argv=sys.argv
            try:
                os.environ.pop("ATLAS_HPS_CFLAGS",None);os.environ.pop("ATLAS_HPS_SERVICE_SOURCE",None)
                sys.argv=[str(source),"--font",str(args.font),"--iverilog-root",str(args.iverilog_root),"--case",case]
                mod=service if source==S else broker
                if source==S:os.environ["ATLAS_HPS_SERVICE_SOURCE"]=str(changed)
                else:sys.argv+=["--source",str(changed)]
                try:mod.main()
                except AssertionError:print("REJECT",label,flush=True)
                else:raise RuntimeError("Surviving compiling mutant: "+label)
            finally:
                sys.argv=old_argv;os.environ.clear();os.environ.update(old_env)
        print("PASS requested compiling service/broker mutants rejected",flush=True)
if __name__=="__main__":main()

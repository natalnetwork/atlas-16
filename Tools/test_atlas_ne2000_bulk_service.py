"""Portable typed bulk service C fixtures and targeted semantic mutants."""
import argparse,os,subprocess,tempfile
from pathlib import Path
from ne2000_host_test_target import add_target_options,target_flags,test_command
ROOT=Path(__file__).resolve().parents[1]
TOOLS=ROOT/'Software/tools'
SOURCE=TOOLS/'atlas_ne2000_bulk_service.c'
TEST=ROOT/'Tools/test_atlas_ne2000_bulk_service.c'
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sanitize',action='store_true');p.add_argument('--mutations',action='store_true');add_target_options(p);a=p.parse_args();flags=target_flags(p,a)
    with tempfile.TemporaryDirectory(prefix='atlas-ne-bulk-unit-') as td:
        d=Path(td);exe=d/'test'
        base=[a.cc,'-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(TOOLS),*flags]
        def run(src,negative=False):
            subprocess.run([*base,str(TEST),str(src),'-o',str(exe)],check=True)
            r=subprocess.run(test_command(a,exe),capture_output=True,text=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'},cwd=d,timeout=30 if a.qemu_arm else 10)
            if negative:
                assert r.returncode!=0 and 'Assertion' in r.stderr,(src,r.stdout,r.stderr)
            else:
                print(r.stdout,end='');r.check_returncode()
        run(SOURCE)
        if a.mutations:
            text=SOURCE.read_text()
            mutations=[
              ('skip exact response validation','if(!validate(s,q,r))return fault(s,ATLAS_NE_BULK_PROTOCOL);','if(false&&!validate(s,q,r))return fault(s,ATLAS_NE_BULK_PROTOCOL);'),
              ('skip post-offer observation','if(!current(s))return false;\n    *r=(atlas_ne_bulk_reply){0};','if(false&&!current(s))return false;\n    *r=(atlas_ne_bulk_reply){0};'),
              ('skip pre-consume observation','if(!current(s))return false;\n    b=s->provider.consume','if(false&&!current(s))return false;\n    b=s->provider.consume'),
              ('skip post-consume observation','if(!current(s))return false;\n    if(r->status!=0)','if(false&&!current(s))return false;\n    if(r->status!=0)'),
              ('allow launch before stop proof','if(o.stage_stopped)s->state=ATLAS_NE_BULK_RX_LAUNCH;','s->state=ATLAS_NE_BULK_RX_LAUNCH;'),
              ('ignore exact word mask','n&&r->be==(1u<<n)-1&&r->last','n&&r->last'),
              ('ignore exact last flag','&&r->last==((unsigned)q->index*4+n==s->length)',''),
              ('allow reused descriptor ticket','r->descriptor_ticket>s->tx_high&&length_ok','length_ok'),
              ('allow duplicate external handoff','||s->handoff_copied||!out','||!out'),
              ('allow outcome without handoff','||!s->handoff_copied||ticket','||ticket'),
              ('no budget reserve before release','if(!s->remaining){fault(s,ATLAS_NE_BULK_DEADLINE);break;} // reserve','if(false&&!s->remaining){fault(s,ATLAS_NE_BULK_DEADLINE);break;} // reserve'),
              ('allow RX after unresolved local error','||s->rx_stage_blocked||!frame','||!frame'),
              ('allow success with abort transport','&&(r->code!=7||r->transport==0)',''),
              ('accept reserved terminal transport','r->transport<=2','r->transport<=3'),
            ]
            for name,before,after in mutations:
                assert text.count(before)==1,(name,before)
                mutant=d/'mutant.c';mutant.write_text(text.replace(before,after))
                run(mutant,True);print('Rejected:',name)
if __name__=='__main__':main()

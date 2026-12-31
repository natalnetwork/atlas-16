"""Compile the boot-anchor policy and actual protected transport; mutate policy."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DRIVER=ROOT/'Software/driver'
SRC=DRIVER/'atlas_hps_lifetime_core.c'
TEST=ROOT/'Tools/test_atlas_hps_lifetime_core.c'
def run(source,exe,sanitize=False):
    flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic']
    if sanitize: flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
    subprocess.run(['cc',*flags,'-I',str(DRIVER),str(TEST),str(source),
                    str(DRIVER/'atlas_hps_transport_core.c'),str(DRIVER/'atlas_hps_continuity_policy.c'),'-o',str(exe)],check=True)
    return subprocess.run([str(exe)],capture_output=True,text=True,timeout=20)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);r=run(SRC,d/'base',True)
        assert r.returncode==0,r.stderr;print(r.stdout.strip(),flush=True)
        if not a.mutations:return
        src=SRC.read_text()
        cases=[
            ('boot-reinitialize','||a->initialized||zero(boot,16)','||zero(boot,16)'),
            ('zero-boot','||zero(boot,16)',''),
            ('zero-session','||zero(session,16)',''),
            ('zero-image','||zero(image,32)',''),
            ('zero-map','||zero(map,32)',''),
            ('event-wrap','||a->last_event==(__u64)-1',''),
            ('event-reuse','a->receipt.event=++a->last_event','a->receipt.event=1'),
            ('foreign-owner','&&t->owner==a->provider.context',''),
            ('stale-event','t->event==a->receipt.event&&',''),
            ('second-owner','||a->phase!=AL_IDLE||a->last_event','||a->last_event'),
            ('skip-reset-stage','if(a->phase==AL_ASSERTED)flags=ALW_CONFIG','flags=ALW_CONFIG'),
            ('single-stage-sample','i<2;++i','i<1;++i'),
            ('stale-map','!memcmp(e->qsys_map,a->receipt.qsys_map,32)','1'),
            ('wrong-image','return !memcmp(e->bitstream,a->receipt.bitstream,32);','return (void)a,(void)e,1;'),
            ('stage-flags-permissive','e.flags!=flags','(e.flags&flags)!=flags'),
            ('no-emergency-revoke','a->provider.revoke(a->provider.context);',''),
            ('rebind','||a->phase!=AL_LIVE||a->bound','||a->phase!=AL_LIVE'),
            ('no-bind-freshness','if(!exact(a,ALW_LIVE|ALW_VIRGIN))return fail(a,t);','if(!exact(a,ALW_LIVE|ALW_VIRGIN)&&(void*)0)return fail(a,t);'),
            ('unbound-io','&&a->bound==1;',';'),
            ('fresh-resurrection','if(a->nonfresh&&fresh)return fail(a,t);','if(0&&a->nonfresh&&fresh)return fail(a,t);'),
            ('unbounded-live-flags','(e.flags&~ALW_VIRGIN)!=ALW_LIVE','(e.flags&ALW_LIVE)!=ALW_LIVE'),
            ('write-retry','if(a->provider.write32(a->provider.context,port,word,v))return fail(a,t);',
             'if(a->provider.write32(a->provider.context,port,word,v)&&a->provider.write32(a->provider.context,port,word,v))return fail(a,t);'),
            ('retire-bound','||a->bound==1||!exact(a,ALW_WITHDRAW)','||!exact(a,ALW_WITHDRAW)'),
            ('retire-without-drain','!exact(a,ALW_WITHDRAW)','(!exact(a,ALW_WITHDRAW)&&0)'),
            ('detach-live','a->phase!=AL_FENCED||a->bound!=1','a->bound!=1'),
            ('skip-preprogram-guard','if(!exact(a,ALW_RESET))return fail(a,t);','if(!exact(a,ALW_RESET)&&0)return fail(a,t);'),
            ('preprogram-wrong-phase','if(!current(a,t)||a->phase!=AL_ASSERTED)return -1;','if(!current(a,t))return -1;'),
            ('erase-counter','a->bound=0;a->nonfresh=0;a->phase=AL_IDLE','a->last_event=0;a->bound=0;a->nonfresh=0;a->phase=AL_IDLE'),
        ]
        for name,old,new in cases:
            assert src.count(old)==1,(name,src.count(old))
            f=d/(name+'.c');f.write_text(src.replace(old,new,1))
            r=run(f,d/name)
            assert r.returncode==1 and 'FAIL ' in r.stderr,(name,r.returncode,r.stdout,r.stderr)
            print('REJECT',name,flush=True)
        print('PASS',len(cases),'compiled lifetime mutants rejected')
if __name__=='__main__':main()

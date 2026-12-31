"""Compile bridge observation classifier and reject executable defects."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DRIVER=ROOT/'Software/driver'
SRC=DRIVER/'atlas_hps_bridge_readback.c'
TEST=ROOT/'Tools/test_atlas_hps_bridge_readback.c'
def run(source,exe,sanitize=False):
    flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic']
    if sanitize:flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
    subprocess.run(['cc',*flags,'-I',str(DRIVER),str(TEST),str(source),'-o',str(exe)],check=True)
    return subprocess.run([str(exe)],capture_output=True,text=True,timeout=20)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);r=run(SRC,d/'clean',True);assert r.returncode==0,r.stderr;print(r.stdout.strip())
        if not a.mutations:return
        src=SRC.read_text()
        cases=[
            ('zero-handoff','||!pin||','||'),
            ('out-of-range-handoff','||(pin&~AB_F2S_MASK)',''),
            ('wrong-role','||s->role!=AB_F2S',''),
            ('readback-unavailable','s->flags!=(AB_PORT_BITS|AB_HANDOFF)||',''),
            ('wrong-probe-mask','s->handoff_at_probe!=pin||',''),
            ('changed-handoff','s->handoff_now!=pin||',''),
            ('unknown-port-bit','||(s->enabled_ports&~AB_F2S_MASK)',''),
            ('partial-isolated','if(s->enabled_ports==0)','if(s->enabled_ports!=pin)'),
            ('outside-mask-ignored','if(s->enabled_ports==pin)','if((s->enabled_ports&pin)==pin)'),
            ('bad-count','||count!=4','||(count!=4&&count!=3)'),
            ('duplicate-role','r->role!=i+1||',''),
            ('missing-reset-status','(r->flags&~AB_REMAP_SHADOW)!=AB_RESET_RAW','(r->flags&~AB_REMAP_SHADOW)>AB_RESET_RAW'),
            ('bad-reset-polarity','r->reset_status>1||',''),
            ('wrong-remap','r->remap_mask!=remap[i]||',''),
            ('invent-shadow','r->remap_shadow!=0','0'),
            ('outside-remap-shadow','(r->remap_shadow&~remap[i])||',''),
            ('f2h-no-remap','?!remap[i]:','?0:'),
            ('hps-port-fields','||r->enabled_ports',''),
            ('skip-f2s','return atlas_f2s_classify(&s[3],pin)==AB_F2S_INVALID?-1:0;','return (void)pin,0;')
        ]
        for name,old,new in cases:
            assert src.count(old)==1,(name,src.count(old))
            f=d/(name+'.c');f.write_text(src.replace(old,new,1));r=run(f,d/name)
            assert r.returncode==1 and 'FAIL ' in r.stderr,(name,r.returncode,r.stdout,r.stderr)
            print('REJECT',name,flush=True)
        print('PASS',len(cases),'compiled bridge-readback defects rejected')
if __name__=='__main__':main()

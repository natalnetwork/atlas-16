"""Compile one-shot pinned image gate; actual SHA-256, fake manager."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DRIVER=ROOT/'Software/driver'
SRC=DRIVER/'atlas_hps_image_core.c'
TEST=ROOT/'Tools/test_atlas_hps_image_core.c'
def run(source,exe,sanitize=False):
    flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic']
    if sanitize:flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
    subprocess.run(['cc',*flags,'-I',str(DRIVER),str(TEST),str(source),str(DRIVER/'atlas_hps_lifetime_core.c'),'-lcrypto','-o',str(exe)],check=True)
    return subprocess.run([str(exe)],capture_output=True,text=True,timeout=20)
def main():
    p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);r=run(SRC,d/'clean',True);assert r.returncode==0,r.stderr;print(r.stdout.strip(),flush=True)
        if not a.mutations:return
        src=SRC.read_text()
        cases=[
            ('reinitialize','||c->phase||','||'),
            ('zero-size','||!n||','||'),
            ('unbounded','||n>ATLAS_RBF_MAX',''),
            ('unaligned','||n%4',''),
            ('zero-pin','||zero(pin)','||(zero(pin)&&0)'),
            ('length-mismatch','||n!=c->size',''),
            ('wrong-digest','&&!memcmp(digest,c->pin,32)','&&(void*)c'),
            ('no-load','o->program(o->context,b,n)||',''),
            ('retry-load','o->program(o->context,b,n)||','(o->program(o->context,b,n)&&o->program(o->context,b,n))||'),
            ('preload-safety','!exact(c,o,b,n)||o->safe(o->context)!=1||','!exact(c,o,b,n)||'),
            ('postload-safety','o->program(o->context,b,n)||o->safe(o->context)!=1||','o->program(o->context,b,n)||'),
            ('state-not-exact','o->operating(o->context)!=1||!exact','!o->operating(o->context)||!exact'),
            ('post-digest','||!exact(c,o,b,n)||o->operating(o->context)!=1','||o->operating(o->context)!=1'),
            ('second-state','||!exact(c,o,b,n)||o->operating(o->context)!=1){','||!exact(c,o,b,n)){'),
            ('live-state','if(!o||!o->operating||o->operating(o->context)!=1){','if(!o||!o->operating){'),
            ('read-fenced','if(!c||c->phase!=IMAGE_LOADED)return -1;','if(!c||c->phase==IMAGE_EMPTY)return -1;'),
            ('forged-image-flag','(e->flags&ALW_IMAGE)||',''),
            ('forged-image-digest','||!zero(e->bitstream)',''),
            ('no-manager-witness','(include_image&&atlas_image_observe(c,o,e->bitstream))','(include_image&&atlas_image_observe(c,o,e->bitstream)&&0)'),
            ('reload','if(!c||c->phase!=IMAGE_READY)return -1;','if(!c||c->phase==IMAGE_EMPTY)return -1;'),
        ]
        for name,old,new in cases:
            assert src.count(old)==1,(name,src.count(old))
            f=d/(name+'.c');f.write_text(src.replace(old,new,1));r=run(f,d/name)
            assert r.returncode==1 and 'FAIL ' in r.stderr,(name,r.returncode,r.stdout,r.stderr)
            print('REJECT',name,flush=True)
        print('PASS',len(cases),'compiled pinned-image defects rejected')
if __name__=='__main__':main()

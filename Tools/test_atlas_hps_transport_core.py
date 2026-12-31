"""Compile/test the policy core and independently reject plausible defects."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DRIVER=ROOT/'Software/driver'
TEST=ROOT/'Tools/test_atlas_hps_transport_core.c'
SRC=DRIVER/'atlas_hps_transport_core.c'
def compile_run(source,exe,sanitize=False):
 flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic']
 if sanitize:flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
 subprocess.run(['cc',*flags,'-I',str(DRIVER),str(TEST),str(source),str(DRIVER/'atlas_hps_continuity_policy.c'),'-o',str(exe)],check=True)
 return subprocess.run([str(exe)],capture_output=True,text=True,timeout=20)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);base=compile_run(SRC,d/'clean',True);assert base.returncode==0,base.stderr;print(base.stdout.strip(),flush=True)
  if not a.mutations:return
  src=SRC.read_text();cases=[
   ('missing-exclusive','(s->flags&ATLAS_KIO_REQUIRED)==ATLAS_KIO_REQUIRED','(s->flags&(ATLAS_KIO_REQUIRED&~ATLAS_KIO_EXCLUSIVE))==(ATLAS_KIO_REQUIRED&~ATLAS_KIO_EXCLUSIVE)'),
   ('missing-map-pin','!memcmp(r->qsys_map,c->pins.qsys_map,sizeof r->qsys_map)','1'),
   ('missing-image-pin','!memcmp(r->bitstream,c->pins.bitstream,sizeof r->bitstream)','1'),
   ('missing-event','&&r->event&&','&&1&&'),
   ('missing-session','!zero(r->exclusive_session,sizeof r->exclusive_session)','1'),
   ('missing-boot-pin','!memcmp(r->kernel_boot,c->pins.kernel_boot,sizeof r->kernel_boot)','1'),
   ('unknown-flags','!(s->flags&~(ATLAS_KIO_REQUIRED|ATLAS_KIO_FRESH_RESET))','1'),
   ('single-sample','round<2','round<1'),
   ('version-downgrade','||v!=fields[i].value','||(v!=fields[i].value&&!(fields[i].port==ATLAS_KIO_AFSM&&fields[i].word==1))'),
   ('wrong-file','&&c->file_token==token',''),
   ('extra-afge-hole','range(word,8,14)||range(word,16,19)','range(word,8,19)'),
   ('atb2-clear','range(word,16,28)||range(word,33,36)','range(word,16,29)||range(word,33,36)'),
   ('no-post-witness','if(rc||!current(c,&after))','if((void)after,rc)'),
   ('replay-write','if(rc||!current(c,&after))','if(rc&&write)rc=c->backend.write32(c->backend.context,w->port,w->word,value);\n    if(rc||!current(c,&after))'),
   ('fresh-resurrection','(c->seen_nonfresh&&(s->flags&ATLAS_KIO_FRESH_RESET))','0'),
   ('no-revoke','c->backend.revoke(c->backend.context);',''),
   ('reuse-closed','if(c->state!=NEW)return ATLAS_KIO_DENIED;','if(c->state==OPEN)return ATLAS_KIO_DENIED;'),
   ('user-supplied-receipt','zero(&r->receipt,sizeof r->receipt)&&',''),
   ('credential-restoration','if(authorized!=1){(void)lost(c);return ATLAS_KIO_DENIED;}','if(authorized!=1)return ATLAS_KIO_DENIED;'),
   ('copyout-loss-ignored','(void)lost(c);return ATLAS_KIO_USER_FAULT;','return ATLAS_KIO_USER_FAULT;'),
   ('remove-no-revoke','{if(c)(void)lost(c);}','{(void)c;}'),
   ('lost-reply-ignored','void atlas_kio_core_reply_lost(struct atlas_kio_core *c,const void *token)\n{if(same_file(c,token))(void)lost(c);}','void atlas_kio_core_reply_lost(struct atlas_kio_core *c,const void *token)\n{(void)c;(void)token;}'),
  ]
  for name,old,new in cases:
   assert src.count(old)==1,(name,src.count(old));f=d/(name+'.c');f.write_text(src.replace(old,new,1));r=compile_run(f,d/name)
   assert r.returncode==1 and 'FAIL ' in r.stderr,(name,r.returncode,r.stdout,r.stderr);print('REJECT',name,flush=True)
  print('PASS',len(cases),'compiled protected transport defects rejected')
if __name__=='__main__':main()

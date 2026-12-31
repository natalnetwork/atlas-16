"""Compile actual protected policy and device adapter (no physical access)."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DRIVER=ROOT/'Software/driver';TOOLS=ROOT/'Software/tools';SRC=TOOLS/'atlas_hps_device_client.c'
TEST=ROOT/'Tools/test_atlas_hps_device_client.c'
def run(source,exe,sanitize=False):
 flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic']
 if sanitize:flags+=['-fsanitize=undefined','-fno-sanitize-recover=all']
 subprocess.run(['cc',*flags,'-I',str(DRIVER),'-I',str(TOOLS),str(TEST),str(source),str(DRIVER/'atlas_hps_transport_core.c'),str(DRIVER/'atlas_hps_continuity_policy.c'),'-o',str(exe)],check=True)
 return subprocess.run([str(exe)],capture_output=True,text=True,timeout=20)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mutations',action='store_true');a=p.parse_args()
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);base=run(SRC,d/'clean',True);assert base.returncode==0,base.stderr;print(base.stdout.strip(),flush=True)
  if not a.mutations:return
  src=SRC.read_text();cases=[
   ('wrong-bitstream','memcmp(r.receipt.bitstream,c->expected.bitstream,32)||',''),
   ('wrong-pins-map','memcmp(r.receipt.qsys_map,c->expected.qsys_map,32)||',''),
   ('wrong-boot','memcmp(r.receipt.kernel_boot,c->expected.kernel_boot,16)||',''),
   ('session-drift','(c->seen&&memcmp(&c->receipt,&r.receipt,sizeof r.receipt))','0'),
   ('reserved-receipt','!zero(r.reserved,sizeof r.reserved)||',''),
   ('wrong-read-echo','||w.word!=word||\n       !zero(w.reserved,sizeof w.reserved))return lose(c);','||\n       !zero(w.reserved,sizeof w.reserved))return lose(c);'),
   ('no-revoke','(void)c->invoke(c->context,ATLAS_KIO_REVOKE,&ctl,sizeof ctl);','(void)ctl;'),
   ('post-failure-commands','if(!c||c->dead||!valid_port(port)||word>255)return -1;\n    struct atlas_kio_word w={ATLAS_KIO_ABI,port,word,value,{0}};','if(!c||!valid_port(port)||word>255)return -1;\n    struct atlas_kio_word w={ATLAS_KIO_ABI,port,word,value,{0}};'),
   ('post-failure-live','e&&!e->client->dead&&g&&r','e&&g&&r'),
   ('post-failure-code','e&&!e->client->dead&&r&&w','e&&r&&w'),
   ('no-destroy-revoke','if(c){(void)lose(c);memset(c,0,sizeof *c);free(c);}','if(c){memset(c,0,sizeof *c);free(c);}'),
  ]
  for name,old,new in cases:
   assert src.count(old)==1,(name,src.count(old));f=d/(name+'.c')
   # Header contains a relative include which resolves from the actual
   # header directory, unchanged in every compilation.
   f.write_text(src.replace(old,new,1));r=run(f,d/name)
   assert r.returncode==1 and 'FAIL ' in r.stderr,(name,r.returncode,r.stdout,r.stderr);print('REJECT',name,flush=True)
  print('PASS',len(cases),'compiled protected device client defects rejected')
if __name__=='__main__':main()

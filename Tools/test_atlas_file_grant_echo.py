"""Directed and random CPU-domain grant echo checks; no physical access."""
import argparse,random,subprocess,tempfile,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def oracle_vectors(path,n):
 rnd=random.Random(161631);bound=None;history=None;active_reads=installs=revokes=0;session=(1,2,7);epoch=0
 rows=[]
 for _ in range(n):
  rst=rnd.randrange(90)==0;cpu_rst=rnd.randrange(35)==0
  if rnd.randrange(11)==0:
   session=(session[0]+1,rnd.getrandbits(64)|1,rnd.randrange(1,65536));epoch=0
  if rnd.randrange(4)==0:epoch=(epoch+1)&0xffffffff
  t=session;offer=(*t,epoch)
  if rnd.randrange(5)==0:offer=tuple(v^(1<<rnd.randrange(5)) if i==0 else v for i,v in enumerate(offer))
  live=rnd.randrange(9)!=0;armed=rnd.randrange(9)!=0;fenced=rnd.randrange(13)==0;install=rnd.randrange(3)==0
  hack=rnd.randrange(8)!=0;scope=rnd.randrange(5)!=0;irq=rnd.randrange(10)==0;select=rnd.randrange(6)!=0
  read=rnd.randrange(5)!=0;write=rnd.randrange(6)==0;offset=rnd.randrange(8)
  safe=not (rst or cpu_rst or fenced) and live and armed
  def evaluate():
   active=bound is not None and safe and bound[:3]==t
   fresh=history is None or offer[0]!=history[0] or offer[3]>history[1]
   ready=bound is None and safe and offer[:3]==t and all(offer) and fresh
   word=0
   if active and hack and scope and not irq and select and read and not write:
    boot,_,owner,ep=bound;word=[1,owner,*[(boot>>(16*i))&65535 for i in range(4)],ep&65535,ep>>16][offset]
   return int(ready)<<17|int(active)<<16|word,bool(ready),bool(active),word
  pre,ready,active,word=evaluate();active_reads+=bool(word)
  if rst:bound=None;history=None
  elif not safe or bound is not None and bound[:3]!=t:
   revokes+=bound is not None;bound=None
  elif install and ready:
   bound=offer;history=(offer[0],offer[3]);installs+=1
  post,_,_,_=evaluate()
  ctl=0
  for bit in (rst,cpu_rst,live,armed,fenced,install,hack,scope,irq,select,read,write):ctl=(ctl<<1)|bit
  rows.append(' '.join(f'{v:x}' for v in [(ctl<<3)|offset,*t,*offer,pre,post]))
 assert installs>20 and revokes>20 and active_reads>20
 path.write_text(str(n)+'\n'+'\n'.join(rows)+'\n');return dict(edges=n,installs=installs,revocations=revokes,nonzero_pre_reads=active_reads)
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--direct-only',action='store_true');a=p.parse_args()
 iv=a.iverilog_root.resolve();lib=iv/'lib/x86_64-linux-gnu/ivl'
 source=os.environ.get('ATLAS_GRANT_ECHO_SOURCE',str(ROOT/'Hardware/atlas_file_grant_echo.sv'))
 with tempfile.TemporaryDirectory() as td:
  d=Path(td)
  def run(top,args=[]):
   subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,'-o',str(d/'tb'),source,str(ROOT/'Hardware'/(top+'.sv'))],check=True)
   r=subprocess.run([str(iv/'bin/vvp'),'-M',str(lib),str(d/'tb'),*args],capture_output=True,text=True);print(r.stdout,end='');print(r.stderr,end='');r.check_returncode();return r.stdout
  direct=run('tb_atlas_file_grant_echo')
  result={'directed_checks':int(direct.split('checks')[0].split()[-1])}
  if not a.direct_only:
   result.update(oracle_vectors(d/'vectors',4096));random_run=run('tb_atlas_file_grant_echo_random',[f'+vectors={d/"vectors"}'])
   assert 'PASS DOS2v random 4096 edges 8192 checks' in random_run;result['random_checks']=8192
  if a.report:a.report.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()

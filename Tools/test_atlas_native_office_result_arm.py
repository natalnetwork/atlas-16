"""Actual AOR1 RTL and same C client on x86 and QEMU Cortex-A9."""
import argparse,hashlib,os,subprocess,tempfile
from pathlib import Path
from test_atlas_native_doc_witness_client import Window
from test_atlas_native_office_result_client import ROM,BOOT,GEN
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser()
 for k in ('iverilog-root','arm-root','qemu'):p.add_argument('--'+k,required=True,type=Path)
 a=p.parse_args();iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';root=a.arm_root.resolve();hw=ROOT/'Hardware';src=ROOT/'Software/tools'
 flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src)];files=[str(src/'atlas_native_office_result_client.c'),str(ROOT/'Tools/test_atlas_native_office_result_cross.c')]
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);host=d/'host';arm=d/'arm';exe=d/'rtl';top='tb_atlas_native_office_result_window_cosim'
    subprocess.run(['cc',*flags,*files,'-o',str(host)],check=True)
    env={**os.environ,'LD_LIBRARY_PATH':str(root/'lib/x86_64-linux-gnu')}
    subprocess.run([str(root/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(root.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,*files,'-o',str(arm)],check=True,env=env)
    for ratio in ('7:5','3:11','11:3'):
      h,c=ratio.split(':')
      subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,f'-P{top}.H={h}',f'-P{top}.C={c}','-o',str(exe),*[str(hw/x)for x in ('atlas_ne2000_cdc_mailbox.sv','atlas_native_office_result_cdc.sv','atlas_native_office_result_window.sv',top+'.sv')]],check=True)
      for loss in (False,True):
        traces=[]
        for name,cmd in (('host',[str(host)]),('ARM',[str(a.qemu.resolve()),'-cpu','cortex-a9','-L',str(root/'arm-linux-gnueabihf'),str(arm)])):
          w=Window([str(iv/'bin/vvp'),'-M',str(libs),str(exe)])
          proc=subprocess.Popen([*cmd,*(['loss']if loss else [])],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
          trace=[];acks=0;queries=0
          try:
            for line in proc.stdout:
              line=line.rstrip();parts=line.split();kind=parts[0]
              if kind=='D':assert parts[1]=='0';trace.append(line);break
              if kind=='S':
                s,t,save,flags,index,cancel=map(int,parts[1:]);ctx=0x7788+(2<<16)+(2<<24)+(1<<32)+(save<<33)
                for i in (2,3,4):w.op(i,BOOT,GEN,ctx,(s<<32)|t)
                w.op(5,flags,index+(cancel<<9));w.op(7,30);answer='0'
              elif kind=='R':answer=f'0 {w.op(0,int(parts[1]))[0]:x}'
              elif kind=='W':
                i=int(parts[1]);value=int(parts[2],16);w.op(1,i,value)
                if i==12:acks+=1
                answer='-1' if loss and i==12 else '0'
              elif kind=='O':
                assert parts[1]==ROM;answer=f'0 {w.op(9)[0]:x}'
              elif kind=='Q':queries+=1;trace.append(line);continue
              else:raise AssertionError(line)
              trace.append(line+' -> '+answer);proc.stdin.write(answer+'\n');proc.stdin.flush()
            else:raise AssertionError(proc.stderr.read())
            assert proc.wait(timeout=20)==0 and acks==(1 if loss else 5) and queries==(2 if loss else 7)
            w.op(7,20);assert w.op(9)[0]&3==3;traces.append(trace)
            print(name,ratio,'lost ACK' if loss else 'repeat and denial',len(trace),'trace events',flush=True)
          finally:
            if proc.poll() is None:proc.kill();proc.wait()
            w.close()
        assert traces[0]==traces[1]
        print('identical trace SHA',hashlib.sha256('\n'.join(traces[0]).encode()).hexdigest(),flush=True)
if __name__=='__main__':main()

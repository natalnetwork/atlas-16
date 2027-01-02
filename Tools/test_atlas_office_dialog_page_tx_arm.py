"""Host and Cortex-A9 QEMU C producers against independent actual RTL.
No physical ports or storage are accessed.
"""
import argparse,hashlib,os,struct,subprocess,tempfile
from pathlib import Path
from atlas_native_office_dialog_capture_link import build
from test_atlas_native_office_dialog_capture_cosim import PIN
from test_atlas_native_doc_witness_client import Window
from test_atlas_native_office_dialog_page import make_page_fixture
from test_atlas_native_office_intent_client import Notice
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser()
 for k in ('font','iverilog-root','arm-root','arm-crypto','qemu'):p.add_argument('--'+k,required=True,type=Path)
 a=p.parse_args();_,n=build(a.font);raw=n[0];labels=n[2];assert hashlib.sha256(raw).hexdigest()==PIN
 rom=struct.unpack('<90112H',raw);iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';src=ROOT/'Software/tools';top='tb_atlas_native_office_dialog_capture_cosim'
 params={k:labels['ADPC_'+l][1] for k,l in (('ENTRY','ENTRY'),('ZERO_PC','ZERO'),('INDEX_PC','INDEX'),('DATA_PC','DATA'),('STORE_PC','STORE'),('READBACK_PC','READBACK'),('ACK_PC','ACK'),('EXIT_PC','EXIT'),('STOP_PC','STOP'))}
 params.update({k:labels['ADP_'+k][1] for k in ('GUI_ENTRY','GUI_DRAW','GUI_TRAP','GUI_DENIED')})
 root=a.arm_root.resolve();crypto=a.arm_crypto.resolve();lib=crypto/'lib/arm-linux-gnueabihf'
 flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src)]
 files=[str(src/'atlas_office_dialog_page_tx.c'),str(ROOT/'Tools/test_atlas_office_dialog_page_tx_cross.c')]
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);host=d/'host';arm=d/'arm';exe=d/'rtl'
    subprocess.run(['cc',*flags,*files,'-lcrypto','-o',str(host)],check=True)
    env={**os.environ,'LD_LIBRARY_PATH':str(root/'lib/x86_64-linux-gnu')}
    subprocess.run([str(root/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(root.parent),'-mcpu=cortex-a9','-mfloat-abi=hard',*flags,'-I'+str(crypto/'include'),'-I'+str(crypto/'include/arm-linux-gnueabihf'),*files,'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(arm)],check=True,env=env)
    subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,*[f'-P{top}.{k}={v}'for k,v in params.items()],'-o',str(exe),*[str(hw/x)for x in ('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_ne2000_cdc_mailbox.sv','atlas_office_dialog_page_stage.sv','atlas_office_dialog_page_cdc.sv','atlas_office_dialog_page_window.sv','atlas_office_dialog_page_cpu_window.sv',top+'.sv')]],check=True)
    (d/'rom').write_text(''.join(f'{v:04x}\n'for v in rom))
    notice=Notice(77,88,1,8,9,1,2,1,0);page=make_page_fixture(notice,{f'F{i:03}.ASH':b'a' for i in range(4)})
    (d/'page').write_bytes(page);(d/'fixture').write_text('0 1 0 0 4\n'+' '.join(f'{w:04x}'for w in struct.unpack('<104H',page))+'\n')
    args=[str(d/'page'),hashlib.sha256(page).hexdigest()]
    sim=[str(iv/'bin/vvp'),'-M',str(libs),str(exe),f'+rom={d/"rom"}',f'+fixture={d/"fixture"}']
    summaries=[]
    for lose_ack in (False,True):
      (d/'fixture').write_text(f'{4 if lose_ack else 0} 1 0 0 4\n'+' '.join(f'{w:04x}'for w in struct.unpack('<104H',page))+'\n')
      results=[]
      for name,command in (('host',[str(host),*args]),('ARM',[str(a.qemu.resolve()),'-cpu','cortex-a9','-L',str(root/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(arm),*args])):
        w=Window(sim);proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
        trace=[];acks=0
        try:
          for line in proc.stdout:
            line=line.rstrip();parts=line.split();kind=parts[0]
            if kind=='D':
                result=int(parts[1]);trace.append(line);break
            if kind=='W':
                i=int(parts[1]);value=int(parts[2],16);w.op(1,i,value)
                if i==6:acks+=1
                response='-1' if lose_ack and i==6 and acks==7 else '0'
            elif kind=='R':response=f'0 {w.op(0,int(parts[1]))[0]:x}'
            elif kind=='O':
                assert parts[1]==PIN;response=f'0 {w.op(9)[0]:x}'
            else:raise AssertionError(line)
            trace.append(line+' -> '+response);proc.stdin.write(response+'\n');proc.stdin.flush()
          else:raise AssertionError(proc.stderr.read())
          assert proc.wait(timeout=20)==0
          if lose_ack:
            assert result==-1 and acks==7 and not (w.op(9)[0]&128) and w.op(10)[0]==0
          else:
            assert result==0 and acks==210 and w.op(10)[0]==0xc0686868;w.op(11)
          checks=w.op(12)[0]
          results.append((trace,checks))
          print(name,'lost ACK' if lose_ack else 'full native capture',len(trace),'callback events',checks,'RTL checks',flush=True)
        finally:
          if proc.poll() is None:proc.kill();proc.wait()
          w.close()
      assert results[0]==results[1]
      summaries.append(hashlib.sha256('\n'.join(results[0][0]).encode()).hexdigest())
    print('PASS identical host/Cortex-A9 transactions and RTL results',*summaries)
if __name__=='__main__':main()

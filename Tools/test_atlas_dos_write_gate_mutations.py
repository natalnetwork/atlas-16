"""Compiling linked native gate mutations, independently focused oracles."""
import argparse,concurrent.futures,hashlib,struct,subprocess,tempfile,zlib
from pathlib import Path
from types import SimpleNamespace
import atlas_dos_write_gate as W
from atlas_dos_native_check import build
from package_atlas_dir_glob import profile_source
from test_atlas_dos_write_gate import Linked,ARM,RESULT,PAYLOAD,LENGTH
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,req,md,BEGIN,CHUNK,COMMIT
from test_atlas_file_guest_mmio import IDLE
def once(s,a,b):
    if s.count(a)!=1:raise ValueError((a,s.count(a)))
    return s.replace(a,b,1)
def variants(source):
    opts=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,file_gate_candidate=True)
    base=build(source,**opts);rows=[('control',base)]
    mutations=(
        ('BASIC exclusion','common',W.nonzero([9926,W.SAVE_D,W.SAVE_PAGE,W.EVENT,W.GATE_BUSY],W.TRAP),W.nonzero([W.SAVE_D,W.SAVE_PAGE,W.EVENT,W.GATE_BUSY],W.TRAP)),
        ('length cap','builder',W.require_range(LENGTH,512,W.BAD),W.require_range(LENGTH,513,W.BAD)),
        ('odd payload padding','builder','@255\nD=A\n@4519\nM=D&M\n','@255\nD=A\n@4519\nM=M\n'),
        ('request CRC reflection','request_crc','@4505\nA=M\nM=D|M\n','@4505\nA=M\nM=0\n'),
        ('complete payload scrub','page','@4992\nD=D-A\n@DOS2K_SCRUB_PAYLOAD\nD;JLT\n','@4992\nD=D-A\n@DOS2K_SCRUB_PAYLOAD\nD;JEQ\n'),
        ('committed state shape','semantic','@513\nD=D-A\n@DOS2K_COMMITTED\nD;JEQ\n','@1\nD=D-A\n@DOS2K_COMMITTED\nD;JEQ\n'),
        ('result last','common',W.clear(W.SAVE_PAGE,W.EVENT,W.GATE_BUSY)+f'@{W.PENDING}\nD=M\nM=0\n@{W.RESULT}\nM=D\n',f'@{W.PENDING}\nD=M\nM=0\n@{W.RESULT}\nM=D\n'+W.clear(W.SAVE_PAGE,W.EVENT,W.GATE_BUSY))
    )
    for name,fn,a,b in mutations:
        old=getattr(W,fn)
        def mutated(*args,_old=old,_a=a,_b=b,**kw):return once(_old(*args,**kw),_a,_b)
        setattr(W,fn,mutated)
        try:
            image=build(source,**opts);assert image[0]!=base[0];rows.append((name,image))
        finally:setattr(W,fn,old)
    return rows

def run(name,raw,labels,vvp,exe,d,test):
    rom=d/'rom';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
    args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',
              call='DOS2K_CALL',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',crc='DOS2K_REQUEST_CRC',txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC')
    a=Linked([*vvp,str(exe),f'+rom={rom}']+[f'+{k.rstrip("_")}={labels[v][1]}' for k,v in args.items()])
    x=SimpleNamespace(boot=1,lease=1,epoch=1,owner=7)
    try:
        # All mutants still load and publish a real owner before test.
        snapshot=GenerationStore.initialize(d/'store',build_image({'OLD.TXT':b'a'})).read()
        a.owner(snapshot,x.owner);assert a.arm(x.boot,x.lease,x.owner)['armed']
        a.ram(4095,0x1234);a.ram(4992,0xabcd)
        if test=='BASIC exclusion':
            a.ram(ARM,1);a.ram(RESULT,0x55aa);a.ram(PAYLOAD,0xabcd)
            a.op(22,9926,1);base=a.op(10,RESULT);a.op(3);z=a.op(1,1000,3)
            return z['data']==0xdead and a.read(3526)==0 and a.read(RESULT)==0x55aa and a.read(PAYLOAD)==0xabcd and z['cmds']==base['cmds']
        if test=='length cap':
            base=a.op(10,RESULT);z=a.fill_typed(x,CHUNK,txid=1,payload=b'x',mutate=lambda p:p.ram(LENGTH,513))
            return z['result']==2 and z['cmds']==base['cmds'] and not z['req']
        if test in ('complete payload scrub','result last'):
            try:z=a.fill_typed(x,0)
            except AssertionError as e:
                if test=='result last' and 'result published only after restore and scrub' in str(e):return False
                raise
            assert z['result']==2 and not z['req']
            return a.op(21)['data']==1
        if test in ('odd payload padding','request CRC reflection'):
            q=a.fill_typed(x,CHUNK,txid=1,payload=b'x')
            assert q['req']
            actual=a.capture(q)
            return actual==req(CHUNK,boot=x.boot,epoch=x.epoch,owner=x.owner,txid=1,payload=b'x')
        if test=='committed state shape':
            q=a.fill_typed(x,COMMIT,txid=1)
            assert q['req'] and a.capture(q)==req(COMMIT,boot=x.boot,epoch=x.epoch,owner=x.owner,txid=1)
            # Semantically impossible state0/outcome1, valid CRC and echoes.
            raw=struct.pack('<4sBBHQIHBBIIIQI32sIBBH16s16s',b'AFR1',1,COMMIT,0,x.boot,x.epoch,x.owner,1,0,1,0,0,1,2,md(b'image'),0xffffffff,0,0,0,b'F.BIN',b'')
            raw+=struct.pack('<I',zlib.crc32(raw));a.publish(raw)
            z=a.op(1,1000000,2)
            return z['result']==3 and z['fenced'] and all(a.read(4380+i)==0 for i in range(62))
        raise ValueError(test)
    finally:
        if a.p.poll() is None:a.p.kill()
        a.p.wait()

def main():
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
    iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);exe=d/'rtl'
        files=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_transport.sv','atlas_file_guest_mmio.sv','tb_atlas_dos_write_gate.sv')
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_dos_write_gate','-o',str(exe),*[str(ROOT/'Hardware'/n) for n in files]],check=True)
        vvp=[str(iv/'bin/vvp'),'-M',str(ivl)]
        rows=variants(profile_source(a.font,True));base=rows[0][1]
        def case(pair):
            i,(name,model)=pair
            control=d/f'control{i}';control.mkdir();target=d/f'mutant{i}';target.mkdir()
            assert run('control',base[0],base[2],vvp,exe,control,name),('bad control',name)
            assert not run(name,model[0],model[2],vvp,exe,target,name),('mutation survived',name)
            print('PASS rejected compiling linked mutant:',name,flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(case,enumerate(rows[1:])))
        print('PASS',len(rows)-1,'compiled mutants and matching controls')
if __name__=='__main__':main()

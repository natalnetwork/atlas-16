"""Actual linked four-page CPU, interpreter, phase arbitration and LOOKUP gate."""
import argparse,json,struct,subprocess,re,tempfile
from pathlib import Path
from atlas_basic_dos_phase import build
from package_atlas_dir_glob import profile_source
ROOT=Path(__file__).resolve().parents[1]
def main(font,tool,report,combined=False,host_recheck=False):
    src=profile_source(font,True)
    if host_recheck:
        from atlas_dos_native_check import build as checked
        b,_,labels,_,_=checked(src,profile=8,lookup_recheck=True,phase_isolation=True)
    elif combined:
        from atlas_writer_dirty_receipt import build as gfx
        b,_,labels,_,_=gfx(src,phase_isolation=True)
    else:b,_,labels,_,_=build(src)
    pages=8 if combined or host_recheck else 4;lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    n=b'REM X\n'*250;normal=n+b'EXIT 0\n';input_=n+b'INPUT A\nEXIT A\n';if_=b'REM X\n'*177+b'IF 1=1 THEN\nREM X\nENDIF\n'+b'REM X\n'*70+b'INPUT A\nEXIT A\n'
    cases=[(0,normal),(1,n+b'BOGUS\n'),(2,input_),(3,if_),*((k,normal) for k in range(4,9))]
    if host_recheck:cases.extend((k,normal) for k in range(9,16))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);rom=d/'rom.hex';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(b)//2}H',b)))
        fixture=d/'cases';fixture.write_text(str(len(cases))+'\n'+''.join(f'{k} {len(s)}\n'+' '.join(f'{x:04x}' for x in s)+'\n' for k,s in cases))
        names=('hack_cpu.sv','atlas_instruction_overlay.sv','tb_atlas_basic_dos_phase.sv')
        subprocess.run(cc+['-g2012','-s','tb_atlas_basic_dos_phase',f'-Ptb_atlas_basic_dos_phase.PAGE_COUNT={pages}',f'-Ptb_atlas_basic_dos_phase.HOST_RECHECK={int(host_recheck)}','-o',str(d/'tb')]+[str(ROOT/'Hardware'/n) for n in names],check=True)
        args=dict(entry='BP_PHASE_ENTER',release='BP_PHASE_RELEASE',trap='BP_PHASE_TRAP',success='SB_SUCCESS',error='SB_ERROR',suspend='SBI_SUSPENDED',key='KEY_POLL',resume='BASIC_CONTROL_RESUME',cancel='BASIC_CONTROL_CANCEL',fs='FS_STEP',console='CONSOLE_STEP',lookup='DOS1D_CALL_LOOKUP',lookup_ret='DOS1D_AFTER_LOOKUP',timer='TIMER_ISR',acquire='BP_PHASE_ACQUIRE_STORE',release_store='BP_PHASE_RELEASE_STORE',clear='BP_PHASE_CLEAR_STORE')
        p=subprocess.run(vm+[str(d/'tb'),f'+rom={rom}',f'+fixture={fixture}']+[f'+{k}={labels[v][1]}' for k,v in args.items()],capture_output=True,text=True,timeout=500);print(p.stdout,end='');print(p.stderr,end='');p.check_returncode()
        rows=[list(map(int,l.split()[1:])) for l in p.stdout.splitlines() if l.startswith('PHASE ')]
        m=re.search(r'PASS BASIC1PHASE native CPU/store (\d+) cases, (\d+) checks, (\d+) retires, (\d+) reads, (\d+) writes, (\d+) acquired, (\d+) released, (\d+) actual IRQs',p.stdout)
        assert m and len(rows)==int(m[1]);data=dict(zip('cases checks retires reads writes acquired released irqEntries'.split(),map(int,m.groups())));data['rows']=rows
        if report:report.write_text(json.dumps(data,indent=2)+'\n')
        elif host_recheck:assert data==json.loads((ROOT/'Spec/atlas_dos1f4_basic_phase_cycles_v1.json').read_text())['rtl']
        else:assert data==json.loads((ROOT/'Spec/atlas_basic_dos_phase_cycles_v1.json').read_text())['combinedRtl' if combined else 'rtl']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--report',type=Path);g=p.add_mutually_exclusive_group();g.add_argument('--combined',action='store_true');g.add_argument('--host-recheck',action='store_true');a=p.parse_args();main(a.font,a.iverilog_root.resolve(),a.report,a.combined,a.host_recheck)

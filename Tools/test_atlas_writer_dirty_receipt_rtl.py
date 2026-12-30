"""Actual linked IR2 synchronous CPU, protected capture and PRESENT fixture."""
import argparse,json,struct,subprocess,re,tempfile
from pathlib import Path
from atlas_writer_dirty_receipt import build
from package_atlas_dir_glob import profile_source
ROOT=Path(__file__).resolve().parents[1]
def main(font,tool,report,phase_isolation=False):
    b,_,labels,_,_=build(profile_source(font,True),phase_isolation=phase_isolation);lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);rom=d/'rom.hex';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',b)))
        names=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_writer_dirty_receipt.sv')
        subprocess.run(cc+['-g2012','-s','tb_atlas_writer_dirty_receipt','-o',str(d/'tb')]+[str(ROOT/'Hardware'/n) for n in names],check=True)
        args=dict(capture='DC_CALL_CAPTURE',fill='AG_FILL',present='GFX_NATIVE_PRESENT',presented='SHELL_APP_GUI_PRESENTED',gui_ok='SHELL_APP_GUI_OK',error='SHELL_APP_EXIT_ERROR',quarantine='SHELL_APP_QUARANTINE',commit='DC_COMMIT',timer='TIMER_ISR',fail='FAIL',v1='GFX_PRESENT_VBLANK1',v2='GFX_PRESENT_VBLANK2')
        p=subprocess.run(vm+[str(d/'tb'),f'+rom={rom}']+[f'+{k}={labels[v][1]}' for k,v in args.items()],capture_output=True,text=True,timeout=240);print(p.stdout,end='');print(p.stderr,end='');p.check_returncode()
        rows=[list(map(int,l.split()[1:])) for l in p.stdout.splitlines() if l.startswith('RECEIPT ')]
        m=re.search(r'PASS GFX2c actual IR2 CPU/receipt/PRESENT (\d+) cases, (\d+) checks, (\d+) retires, (\d+) protected reads, (\d+) committed receipts, (\d+) actual IRQs, (\d+) data selector writes',p.stdout)
        assert m and len(rows)==int(m[1]);data=dict(zip('cases checks retires reads commits irqEntries selectorWrites'.split(),map(int,m.groups())));data['rows']=rows
        if report:report.write_text(json.dumps(data,indent=2)+'\n')
        else:assert data==json.loads((ROOT/('Spec/atlas_basic_dos_phase_cycles_v1.json' if phase_isolation else 'Spec/atlas_writer_dirty_receipt_cycles_v1.json')).read_text())['combinedGfxRtl' if phase_isolation else 'rtl']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--report',type=Path);p.add_argument('--phase-isolation',action='store_true');a=p.parse_args();main(a.font,a.iverilog_root.resolve(),a.report,a.phase_isolation)

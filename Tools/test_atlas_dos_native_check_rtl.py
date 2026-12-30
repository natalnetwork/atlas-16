"""Actual CPU/store/bank fixtures: separate preflight and denied query."""
import argparse,struct,subprocess,tempfile,json,re
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build
from atlasfs import build_image
from test_atlas_dos_snapshot_reader_rtl import parser_vectors
ROOT=Path(__file__).resolve().parents[1]
def main(font,tool,profile=4,lookup_recheck=False):
    raw,_,l,_,_=build(profile_source(font,True),profile=profile,lookup_recheck=lookup_recheck)
    tiny=build_image({'AA':b'A','LARGE':bytes(65537),'ZZ':b''})
    medium=build_image({f'F{i:03}.BAS':bytes(i) for i in range(20)})
    rows=[(tiny,s,0) for s in range(4)]+[(medium,1,0),(build_image({}),3,0)]+[(tiny,1,i) for i in (1,2,3,4,5,7)]
    lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(raw)//2}H',raw)))
        with (d/'vectors').open('w') as f:parser_vectors(f,rows)
        names=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_dos_snapshot_integration.sv')
        subprocess.run(cc+['-g2012','-I',str(ROOT/'Hardware'),'-s','tb_atlas_dos_snapshot_integration','-Ptb_atlas_dos_snapshot_integration.STAGING_ONLY=1','-Ptb_atlas_dos_snapshot_integration.CHECK_PREFLIGHT=1',f'-Ptb_atlas_dos_snapshot_integration.WIDE_CHECK={int(profile==8)}',f'-Ptb_atlas_dos_snapshot_integration.LOOKUP_RECHECK={int(lookup_recheck)}','-o',str(d/'tb')]+[str(ROOT/'Hardware'/n) for n in names],check=True)
        args={'dir':'DIR_BEGIN','wait':'DIR_WAIT','lookup':'LOOKUP_BEGIN','header':'FS_HEADER_BEGIN','console':'CONSOLE_STEP','fail':'FAIL','fatal':'DOS1D_FATAL','trap':'DOS1D_TRAP','timer':'TIMER_ISR','cold_done':'DOS1D_COLD_DONE','qentry':'DOS1D_CALL_QUERY','qreturn':'DOS1D_AFTER_QUERY','check_boundary':'DOS1D_CHECK_BOUNDARY','key_poll':'KEY_POLL'}
        if lookup_recheck:args["lookup_boundary"]="DOS1D_LOOKUP_BOUNDARY"
        result=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}']+[f'+{a}={l[b][1]}' for a,b in args.items()],capture_output=True,text=True,timeout=420)
        print(result.stdout,end='');print(result.stderr,end='')
        result.check_returncode()
        if lookup_recheck:
            m=re.search(r'PASS DOS1f4b1 native recheck: (\d+) cases, (\d+) recheck reads, (\d+) retires, (\d+) checks, (\d+) total writes, (\d+) total reads, (\d+) IRQs, (\d+) bank4 IRQs, (\d+) bank4 retires, (\d+) cold selector requests',result.stdout)
            keys='recheckCases protectedRecheckReads retires checks writes reads irqEntries page4Irqs page4Retires coldSelectorRequests'.split()
            expected=json.loads((ROOT/'Spec/atlas_dos_native_lookup_recheck_cycles_v1.json').read_text())['rtl']
            assert m and dict(zip(keys,map(int,m.groups())))==expected,'lookup recheck RTL ledger drift'
        if profile==8 and not lookup_recheck:
            m=re.search(r'PASS ROMBANK9h real CPU/overlay/adapter: (\d+) parser cases, (\d+) checked gates, (\d+) protected check reads, (\d+) retires, (\d+) checks, (\d+) writes, (\d+) total reads, (\d+) actual IRQs, (\d+) page4 IRQs, (\d+) page4 retires, (\d+) cold selector requests',result.stdout)
            keys='parserCases checkedGates protectedCheckReads retires checks writes reads irqEntries page4Irqs page4Retires coldSelectorRequests'.split()
            expected=json.loads((ROOT/'Spec/atlas_dos_native_check8_cycles_v1.json').read_text())['rtl']
            assert m and dict(zip(keys,map(int,m.groups())))==expected,'explicit IR2 RTL ledger drift'

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--profile',type=int,choices=(4,8),default=4);p.add_argument('--lookup-recheck',action='store_true');a=p.parse_args();main(a.font,a.iverilog_root.resolve(),a.profile,a.lookup_recheck)

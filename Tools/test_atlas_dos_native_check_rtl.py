"""Actual CPU/store/bank fixtures: separate preflight and denied query."""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build
from atlasfs import build_image
from test_atlas_dos_snapshot_reader_rtl import parser_vectors
ROOT=Path(__file__).resolve().parents[1]
def main(font,tool):
    raw,_,l,_,_=build(profile_source(font,True))
    tiny=build_image({'AA':b'A','LARGE':bytes(65537),'ZZ':b''})
    medium=build_image({f'F{i:03}.BAS':bytes(i) for i in range(20)})
    rows=[(tiny,s,0) for s in range(4)]+[(medium,1,0),(build_image({}),3,0)]+[(tiny,1,i) for i in (1,2,3,4,5,7)]
    lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(raw)//2}H',raw)))
        with (d/'vectors').open('w') as f:parser_vectors(f,rows)
        names=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_dos_snapshot_integration.sv')
        subprocess.run(cc+['-g2012','-I',str(ROOT/'Hardware'),'-s','tb_atlas_dos_snapshot_integration','-Ptb_atlas_dos_snapshot_integration.STAGING_ONLY=1','-Ptb_atlas_dos_snapshot_integration.CHECK_PREFLIGHT=1','-o',str(d/'tb')]+[str(ROOT/'Hardware'/n) for n in names],check=True)
        args={'dir':'DIR_BEGIN','wait':'DIR_WAIT','lookup':'LOOKUP_BEGIN','header':'FS_HEADER_BEGIN','console':'CONSOLE_STEP','fail':'FAIL','fatal':'DOS1D_FATAL','trap':'DOS1D_TRAP','timer':'TIMER_ISR','cold_done':'DOS1D_COLD_DONE','qentry':'DOS1D_CALL_QUERY','qreturn':'DOS1D_AFTER_QUERY','check_boundary':'DOS1D_CHECK_BOUNDARY','key_poll':'KEY_POLL'}
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}']+[f'+{a}={l[b][1]}' for a,b in args.items()],check=True,timeout=420)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path,required=True);a=p.parse_args();main(a.font,a.iverilog_root.resolve())

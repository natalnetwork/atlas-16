"""Actual RTL retests the exact SDK32/0.39 source-only candidate."""
import argparse,struct,subprocess,tempfile,shutil
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_snapshot_integration import build
from atlasfs import build_image,parse_image
from test_atlas_dos_snapshot import record
from test_atlas_dos_metadata import packed,header
ROOT=Path(__file__).resolve().parents[1]
def main(font,tool):
    raw,_,l,_,_=build(profile_source(font,True))
    tiny=build_image({'AA':b'A','LARGE':bytes(65537),'ZZ':b''})
    medium=build_image({f'F{i:03}.BAS':bytes(i) for i in range(20)})
    rows=[(tiny,s,0) for s in range(4)]+[(medium,1,0),(build_image({}),3,0)]+[(tiny,1,i) for i in range(1,6)]
    def hx(x):return ' '.join(f'{v:04x}' for v in x)+'\n'
    if tool:
        lib=tool/'lib/x86_64-linux-gnu/ivl'
        cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(raw)//2}H',raw)))
        with (d/'vectors').open('w') as f:
            f.write(f'{len(rows)}\n')
            for disk,sel,mode in rows:
                es=parse_image(disk).entries;h=header(disk);f.write(f'{sel} {mode} {h[1]} {len(es)}\n')
                f.write(hx(h));f.write(hx(struct.unpack_from(f'<{h[1]*256}H',disk,512)))
                f.write(hx([w for i,e in enumerate(es) for w in record(e,i)]))
                e=es[-1] if es else None
                f.write(hx(packed(e.name) if e else [0]*9))
                f.write(hx([e.first_lba,e.sectors,e.size_bytes&65535,e.size_bytes>>16,e.checksum] if e else [0]*5))
        names=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_dos_snapshot_integration.sv')
        subprocess.run(cc+['-g2012','-I',str(ROOT/'Hardware'),'-s','tb_atlas_dos_snapshot_integration','-o',str(d/'tb')]+[str(ROOT/'Hardware'/n) for n in names],check=True)
        args={'dir':'DIR_BEGIN','wait':'DIR_WAIT','lookup':'LOOKUP_BEGIN','header':'FS_HEADER_BEGIN','console':'CONSOLE_STEP','fail':'FAIL','fatal':'DOS1D_FATAL','trap':'DOS1D_TRAP','timer':'TIMER_ISR','cold_done':'DOS1D_COLD_DONE'}
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}']+[f'+{a}={l[b][1]}' for a,b in args.items()],check=True,timeout=300)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path);a=p.parse_args()
    main(a.font,a.iverilog_root.resolve() if a.iverilog_root else None)

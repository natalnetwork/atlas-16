#!/usr/bin/env python3
"""Actual synchronous Hack CPU optional CRC candidate; faults use software."""
import argparse,hashlib,json,statistics,subprocess,tempfile
from pathlib import Path
from hackasm import first_pass,second_pass
from atlas_crc32_optional import optional_crc_routine
from atlas_dos_snapshot import crc_routine
from test_atlas_codesign_crc import ROOT,HW,EXP,vectors,oracle
def main(args):
    tool=args.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    regions=json.loads((ROOT/'Spec/memory_map.json').read_text())['regions']
    covering=[r for r in regions if r['start']<=0x6600 and r['end']>=0x6607]
    assert len(covering)==1 and covering[0]['name']=='reserved', 'candidate aperture no longer reserved'
    src=optional_crc_routine();lines=(src+'(DONE)\n@DONE\n0;JMP\n').splitlines()
    labels=first_pass(lines);n=len(labels)
    words=[int(w,2) for w in second_pass(lines,labels)]
    assert len(labels)==n and labels['SNAP_CRC']==0
    data=vectors()
    cases=list(range(6))
    report={'schema':'atlas-crc32-optional-driver-v1','boundary':'actual synchronous CPU, isolated ROM routine with candidate 0x6600 aperture, prefilled buffer and complete end/error fallback, no production map or board','source_sha256':hashlib.sha256(src.encode()).hexdigest(),'inputs':data,'profiles':[]}
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in words))
        (d/'vectors').write_text(str(len(data))+'\n'+''.join(' '.join(f'{v:04x}' for v in x)+f' {oracle(x):08x}\n' for x in data))
        for mode in cases:
            exe=d/'bench'
            cp=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_crc32_driver',f'-Ptb_atlas_crc32_driver.MODE={mode}','-o',str(exe),str(HW/'hack_cpu.sv'),str(EXP/'atlas_crc32_experiment.sv'),str(EXP/'atlas_crc32_mmio.sv'),str(EXP/'tb_atlas_crc32_driver.sv')],capture_output=True,text=True)
            if cp.returncode:raise RuntimeError(cp.stderr)
            p=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+stop={labels["DONE"]}',f'+software={labels["SNAP_CRC_SOFTWARE"]}',f'+words={len(words)}'],capture_output=True,text=True,timeout=180)
            if p.returncode:raise RuntimeError(p.stdout+p.stderr)
            rows=[]
            for line in p.stdout.splitlines():
                if line.startswith('RESULT '):
                    v=list(map(int,line.split()[1:]));assert v[0]==len(rows);rows.append(v[1:])
            assert len(rows)==len(data) and 'PASS' in p.stdout
            clocks=[r[0] for r in rows];profile={'mode':mode,'rows':rows,'median_clocks':statistics.median(clocks),'max_clocks':max(clocks)}
            report['profiles'].append(profile);print('PASS mode',mode,len(rows),profile['median_clocks'],flush=True)
    if args.report:args.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--report',type=Path);main(p.parse_args())

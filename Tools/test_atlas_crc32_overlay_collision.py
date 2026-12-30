#!/usr/bin/env python3
"""Actual extended top: CRC opt-in cannot alias overlay selector."""
import argparse, json, subprocess, tempfile
from pathlib import Path
from test_atlas_codesign_crc import ROOT,HW,EXP
from test_hps_loader import TOP_FILES

def main(args):
    tool=args.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    report={'schema':'atlas-crc32-overlay-collision-v1','boundary':'actual top configuration; invalid/held overlay cannot expose CRC or retire; no board','rows':[]}
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        cases=[(1,a) for a in range(0x65ff,0x6609)]+[(0,0x6600),(0,0x6607)]
        if args.collision_only:cases=[(1,0x6600)]
        for enabled,addr in cases:
            top='tb_atlas_crc32_overlay_collision';exe=d/'bench'
            srcs=[HW/n for n in TOP_FILES if not n.startswith('hps_extended/') and not n.startswith('tb_')]+[HW/'atlas_instruction_overlay.sv']
            if args.top_source:srcs=[args.top_source.resolve() if x.name=='atlas16_top.sv' else x for x in srcs]
            if enabled:srcs += [EXP/'atlas_crc32_experiment.sv',EXP/'atlas_crc32_mmio.sv']
            cp=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,f'-P{top}.ENABLE_CRC={enabled}',f'-P{top}.ADDR={addr}','-o',str(exe),*map(str,srcs),str(EXP/(top+'.sv'))],capture_output=True,text=True)
            if cp.returncode:raise RuntimeError(cp.stderr[-6000:])
            p=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe)],capture_output=True,text=True,timeout=60)
            if p.returncode:raise RuntimeError(p.stdout[-8000:]+p.stderr)
            row=next(l for l in p.stdout.splitlines() if l.startswith('PASS CRC selector aperture'))
            report['rows'].append({'enabled':enabled,'address':addr,'conflict':bool(enabled and 0x6600<=addr<=0x6607),'test_summary':row})
            print(row,flush=True)
    if args.report:args.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--report',type=Path);p.add_argument('--top-source',type=Path);p.add_argument('--collision-only',action='store_true');main(p.parse_args())

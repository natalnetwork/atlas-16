#!/usr/bin/env python3
"""Actual HPS-loaded top CRC opt-in plus Classic/fallback/IRQ/reset profiles."""
import argparse, hashlib, json, statistics, subprocess, tempfile
from pathlib import Path
from hackasm import first_pass, second_pass
from atlas_crc32_optional import optional_crc_routine
from test_atlas_codesign_crc import ROOT, HW, EXP, vectors, oracle
from test_hps_loader import TOP_FILES

def put(addr, v):
    assert 0<=v<=65535
    return (f"@{v}\nD=A\n" if v<32768 else f"@{65535-v}\nD=!A\n")+f"@{addr}\nM=D\n"
def read(addr,dst):
    return f"@{addr}\nD=M\n@{dst}\nM=D\n"
def fixture(data):
    s="@24576\nD=M\nD=D-1\n@PARTIAL\nD;JEQ\n"
    s+="".join(read(a,b) for a,b in [(0x6600,16),(0x6602,17),(0x6604,27),(0x6605,28)])
    s+=put(0x659f,123)+put(0x6608,234)+read(0x659f,18)+read(0x6608,19)
    s+=put(0x6601,1)+read(0x6602,20)+"@26115\nM=M+1\n"+read(0x6602,21)
    s+=put(0x6601,0)+put(0x6607,1)+read(0x6602,22)+put(0x6601,0)
    s+=read(0x6602,23)+read(0x6604,24)+read(0x6605,29)
    s+=put(0x6430,0x4001)+read(0x6430,25)+put(0x6430,0)+put(0x4000,0x1234)+read(0x4000,26)
    s+=put(31,0)+put(30,0)
    s+="@24576\nD=M\n@3\nD=D-A\n@RUN_CASES\nD;JNE\n"
    s+="@TIMER_HANDLER\nD=A\n@25722\nM=D\n"+put(25713,4)+put(25633,1000)+put(25634,1)+put(25712,1)
    s+="(WARM)\n@31\nD=M\n@WARM\nD;JEQ\n"
    s+="(RUN_CASES)\n"
    for i,words in enumerate(data):
        s+="".join(put(450+j,w) for j,w in enumerate(words))
        s+=put(279,0x5a5a)+put(300,0xa5a5)
        s+=f"@RETURN{i}\nD=A\n@299\nM=D\n@SNAP_CRC\n0;JMP\n(RETURN{i})\n"
    # Stop accepting new interrupts before final marker. Ack outstanding timer.
    s+=put(25712,0)+put(25634,0)+put(25635,1)+put(25715,4)
    s+=read(0x6600,32)+read(0x6602,33)+put(30,1)+"(STOP)\n@STOP\n0;JMP\n"
    s+="(PARTIAL)\n"+put(0x6601,0)+put(0x6601,1)+put(0x6603,0x1234)+"(PARTIAL_LOOP)\n@PARTIAL_LOOP\n0;JMP\n"
    s+="(TIMER_HANDLER)\n@31\nM=M+1\n"+read(0x6600,34)+put(0x6601,0)+put(25635,1)+put(25715,4)+put(25717,1)+"(ISR_TRAP)\n@ISR_TRAP\n0;JMP\n"
    s+=optional_crc_routine()
    lines=s.splitlines();lab=first_pass(lines);count=len(lab)
    rom=[int(w,2) for w in second_pass(lines,lab)]
    assert len(lab)==count
    return s,lab,rom

def main(args):
    tool=args.iverilog_root.resolve();lib=tool/'lib/x86_64-linux-gnu/ivl'
    regions=json.loads((ROOT/'Spec/memory_map.json').read_text())['regions']
    assert [r['name'] for r in regions if r['start']<=0x6600 and r['end']>=0x6607]==['reserved']
    data=[vectors()[j] for j in (0,1,2,3,4,8,15,31)]
    src,labels,words=fixture(data)
    report={'schema':'atlas-crc32-optional-top-v1','boundary':'actual HPS-loaded atlas16_top, true synchronous RAM+ROM, logical opt-in candidate, no physical board','fixture_sha256':hashlib.sha256(src.encode()).hexdigest(),'inputs':data,'profiles':[]}
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in words))
        (d/'vectors').write_text(str(len(data))+'\n'+''.join(f'{labels[f"RETURN{i}"]} {oracle(x):08x} '+' '.join(f'{v:04x}' for v in x)+'\n' for i,x in enumerate(data)))
        cases=[(1,1,0),(0,1,0),(1,0,0),(1,1,1)]
        if args.profile is not None:cases=[cases[args.profile]]
        for enable,plus,irq in cases:
            exe=d/'bench';top='tb_atlas_crc32_top'
            srcs=[HW/n for n in TOP_FILES if not n.startswith('hps_extended/') and not n.startswith('tb_')]
            if args.top_source:srcs=[args.top_source.resolve() if x.name=='atlas16_top.sv' else x for x in srcs]
            if enable:srcs += [EXP/'atlas_crc32_experiment.sv',EXP/'atlas_crc32_mmio.sv']
            cp=subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s',top,f'-P{top}.ENABLE_CRC={enable}',f'-P{top}.PLUS={plus}',f'-P{top}.IRQ={irq}','-o',str(exe),*map(str,srcs),str(EXP/(top+'.sv'))],capture_output=True,text=True)
            if cp.returncode:raise RuntimeError(cp.stderr[-6000:])
            p=subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(exe),f'+rom={d/"rom"}',f'+vectors={d/"vectors"}',f'+words={len(words)}',f'+start={labels["SNAP_CRC"]}',f'+software={labels["SNAP_CRC_SOFTWARE"]}',f'+stop={labels["STOP"]}'],capture_output=True,text=True,timeout=240)
            if p.returncode:raise RuntimeError(p.stdout[-8000:]+p.stderr)
            rows=[]
            for line in p.stdout.splitlines():
                if line.startswith('RESULT '):
                    v=list(map(int,line.split()[1:]));assert v[0]==len(rows);rows.append(v[1:])
            assert len(rows)==len(data) and 'PASS real CRC top' in p.stdout
            last=next(l for l in p.stdout.splitlines() if l.startswith('PASS real CRC top'))
            summary={'enable':enable,'plus':plus,'irq':irq,'rows':rows,'median_clocks':statistics.median(r[0] for r in rows),'test_summary':last}
            report['profiles'].append(summary);print(last,summary['median_clocks'],flush=True)
    if args.report:args.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--report',type=Path);p.add_argument('--profile',type=int,choices=range(4));p.add_argument('--top-source',type=Path);main(p.parse_args())

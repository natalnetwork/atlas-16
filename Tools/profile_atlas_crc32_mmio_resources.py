#!/usr/bin/env python3
"""Cyclone-V technology mapping and exact isolated CRC endpoint netlist test."""
import argparse,collections,hashlib,json,os,subprocess,tempfile
from pathlib import Path
from test_atlas_codesign_crc import ROOT,EXP
def main(args):
    tool=args.yosys_root.resolve();iv=args.iverilog_root.resolve()
    exe=tool/'bin/yosys';lib=tool/'share/yosys/intel_alm/common';ivlib=iv/'lib/x86_64-linux-gnu/ivl'
    env={**os.environ,'PATH':str(tool/'bin')+os.pathsep+os.environ.get('PATH','')}
    ver=subprocess.check_output([str(exe),'-V'],text=True,env=env).strip();assert ver.startswith('Yosys 0.52 ')
    sources=[EXP/'atlas_crc32_experiment.sv',EXP/'atlas_crc32_mmio.sv']
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);net=d/'mapped.v';mapped=d/'net.json'
        commands='read_verilog -sv '+' '.join(str(s.relative_to(ROOT)) for s in sources)+f'; synth_intel_alm -family cyclonev -top atlas_crc32_mmio -noiopad -noclkbuf; check -assert; stat; write_verilog -noattr {net}; write_json {mapped}'
        p=subprocess.run([str(exe),'-Q','-T','-p',commands],cwd=ROOT,env=env,capture_output=True,text=True,timeout=60)
        if p.returncode or not mapped.exists():raise RuntimeError(p.stdout[-4000:]+p.stderr[-4000:])
        counts=dict(sorted(collections.Counter(cell['type'] for cell in json.loads(mapped.read_text())['modules']['atlas_crc32_mmio']['cells'].values()).items()))
        assert set(counts)<=set(['$scopeinfo','MISTRAL_ALUT2','MISTRAL_ALUT3','MISTRAL_ALUT4','MISTRAL_ALUT5','MISTRAL_ALUT6','MISTRAL_ALUT_ARITH','MISTRAL_FF','MISTRAL_NOT'])
        out=d/'bench';cp=subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivlib),'-g2012','-s','tb_atlas_crc32_mmio','-o',str(out),str(net),*[str(lib/f) for f in ('alm_sim.v','dff_sim.v','misc_sim.v')],str(EXP/'tb_atlas_crc32_mmio.sv')],capture_output=True,text=True)
        if cp.returncode:raise RuntimeError(cp.stderr)
        p=subprocess.run([str(iv/'bin/vvp'),'-M',str(ivlib),str(out)],capture_output=True,text=True,timeout=60)
        assert not p.returncode and 'PASS isolated CRC MMIO 13470 checks, 36 complete transactions' in p.stdout,p.stdout
        print(p.stdout.strip())
    report=dict(schema='atlas-crc32-optional-mmio-mapped-v1',measurement='Cyclone V primitive mapping incl isolated MMIO endpoint, no fitter packing/placement/STA/top decoder',yosys=ver,sources={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},cells=counts,alut_cells=sum(n for k,n in counts.items() if k.startswith('MISTRAL_ALUT')),flip_flops=counts['MISTRAL_FF'],m10k_cells=0,dsp_cells=0,netlist_checks=13470,transactions=36)
    args.report.write_text(json.dumps(report,indent=2)+'\n')
    print(report)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--yosys-root',type=Path,default=ROOT.parent/'toolchain/yosys/usr');p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--report',type=Path,required=True);main(p.parse_args())

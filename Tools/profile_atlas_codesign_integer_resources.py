#!/usr/bin/env python3
"""Cyclone-V technology mapping of the isolated integer math datapath."""
import argparse,collections,hashlib,json,os,subprocess,tempfile
from pathlib import Path
from test_atlas_codesign_integer import ROOT,EXP,run,vectors
def main(args):
    tool=args.yosys_root.resolve();iv=args.iverilog_root.resolve()
    exe=tool/'bin/yosys';lib=tool/'share/yosys/intel_alm/common'
    env={**os.environ,'PATH':str(tool/'bin')+os.pathsep+os.environ.get('PATH','')}
    ver=subprocess.check_output([str(exe),'-V'],text=True,env=env).strip();assert ver.startswith('Yosys 0.52 ')
    baseline=json.loads(args.cycles.read_text());data=vectors()
    assert baseline['inputs']==[list(x) for x in data]
    src=EXP/'atlas_integer_math_experiment.sv'
    output={'schema':'atlas-codesign-integer-mapped-v1','measurement':'Yosys synth_intel_alm cyclonev primitive-cell counts, no ALM packing/route/STA or device fit; actual zero-delay mapped netlist simulations paired with RTL','yosys':ver,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest()}
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);net=d/'mapped.v';mapped=d/'net.json'
        commands=f'read_verilog -sv {src.relative_to(ROOT)}; synth_intel_alm -family cyclonev -top atlas_integer_math_experiment -noiopad -noclkbuf; check -assert; stat; write_verilog -noattr {net}; write_json {mapped}'
        proc=subprocess.run([str(exe),'-Q','-T','-p',commands],cwd=ROOT,env=env,capture_output=True,text=True,timeout=60)
        if proc.returncode or not mapped.exists():raise RuntimeError(proc.stdout[-4000:]+proc.stderr[-4000:])
        counts=dict(sorted(collections.Counter(cell['type'] for cell in json.loads(mapped.read_text())['modules']['atlas_integer_math_experiment']['cells'].values()).items()))
        assert set(counts)<=set(['MISTRAL_ALUT2','MISTRAL_ALUT3','MISTRAL_ALUT4','MISTRAL_ALUT5','MISTRAL_ALUT6','MISTRAL_ALUT_ARITH','MISTRAL_FF','MISTRAL_MUL18X18'])
        checks=[]
        for wait in (0,1,3):
            rows=run(iv,d,net,1,wait,data,mapped_lib=lib)
            expected=next(p['rows'] for p in baseline['profiles'] if p['mode']==1 and p['wait']==wait)
            assert rows==expected,('mapped/RTL difference',wait)
            checks.append({'wait':wait,'cases':len(rows),'exact_cycle_rows':True})
            print('PASS mapped integer',wait,len(rows),flush=True)
        output.update(cells=counts,alut_cells=sum(n for k,n in counts.items() if k.startswith('MISTRAL_ALUT')),flip_flops=counts['MISTRAL_FF'],mult18x18_cells=counts['MISTRAL_MUL18X18'],m10k_cells=0,checks=checks)
    args.report.write_text(json.dumps(output,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--yosys-root',type=Path,default=ROOT.parent/'toolchain/yosys/usr');p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--cycles',type=Path,default=ROOT/'Spec/atlas_codesign_integer_experiment_v1.json');p.add_argument('--report',type=Path,required=True);main(p.parse_args())

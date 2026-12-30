#!/usr/bin/env python3
"""Cyclone-V technology mapping and exact mapped-netlist CRC regression.
No actual Quartus packing, placement, timing or ALM utilization claim.
"""
import argparse,collections,hashlib,json,os,subprocess,tempfile
from pathlib import Path
from test_atlas_codesign_crc import ROOT,EXP,execute,vectors
def main(args):
    tool=args.yosys_root.resolve();iv=args.iverilog_root.resolve()
    exe=tool/'bin/yosys';lib=tool/'share/yosys/intel_alm/common'
    env={**os.environ,'PATH':str(tool/'bin')+os.pathsep+os.environ.get('PATH','')}
    ver=subprocess.check_output([str(exe),'-V'],text=True,env=env).strip()
    assert ver.startswith('Yosys 0.52 '),ver
    baseline=json.loads(args.cycles.read_text())
    data=vectors();assert baseline['inputs']==data
    source=EXP/'atlas_crc32_experiment.sv'
    output={'schema':'atlas-codesign-crc-mapped-v1','measurement':'Yosys synth_intel_alm cyclonev primitive-cell counts, no ALM packing/route/STA or device fit; actual zero-delay mapped netlist simulation paired with RTL', 'yosys':ver, 'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'profiles':[]}
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for parallel in (0,1):
            net=d/'mapped.v';mapped=d/'net.json'
            commands=f'read_verilog -sv {source.relative_to(ROOT)}; chparam -set PARALLEL {parallel} atlas_crc32_experiment; synth_intel_alm -family cyclonev -top atlas_crc32_experiment -noiopad -noclkbuf; check -assert; stat; write_verilog -noattr {net}; write_json {mapped}'
            proc=subprocess.run([str(exe),'-Q','-T','-p',commands],cwd=ROOT,env=env,capture_output=True,text=True,timeout=60)
            if proc.returncode or not mapped.exists():raise RuntimeError(proc.stdout[-4000:]+proc.stderr[-4000:])
            cells=json.loads(mapped.read_text())['modules']['atlas_crc32_experiment']['cells']
            counts=dict(sorted(collections.Counter(cell['type'] for cell in cells.values()).items()))
            assert set(counts)<=set(['MISTRAL_ALUT2','MISTRAL_ALUT3','MISTRAL_ALUT4','MISTRAL_ALUT5','MISTRAL_ALUT6','MISTRAL_ALUT_ARITH','MISTRAL_FF','MISTRAL_NOT'])
            checks=[]
            for w in (0,1,3):
                rows=execute(iv,d,net,parallel+1,w,w,data,mapped_lib=lib)
                expected=next(p['rows'] for p in baseline['profiles'] if p['mode']==parallel+1 and p['ram_wait']==w and p['io_wait']==w)
                assert rows==expected,('mapped/RTL difference',parallel,w)
                checks.append({'ram_wait':w,'io_wait':w,'cases':len(rows),'exact_cycle_rows':True})
            profile={'parallel':parallel,'cells':counts,'alut_cells':sum(n for k,n in counts.items() if k.startswith('MISTRAL_ALUT')),'flip_flops':counts['MISTRAL_FF'],'checks':checks,'dsp_cells':0,'m10k_cells':0}
            output['profiles'].append(profile);print('PASS mapped',profile,flush=True)
    args.report.write_text(json.dumps(output,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--yosys-root',type=Path,default=ROOT.parent/'toolchain/yosys/usr');p.add_argument('--iverilog-root',type=Path,default=ROOT.parent/'toolchain/iverilog/usr');p.add_argument('--cycles',type=Path,default=ROOT/'Spec/atlas_codesign_crc_experiment_v1.json');p.add_argument('--report',type=Path,required=True);main(p.parse_args())

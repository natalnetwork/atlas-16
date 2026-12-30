#!/usr/bin/env python3
"""Actual distinct wide register bridge, ATO2 and eight-page instruction memory."""
import argparse,hashlib,struct,subprocess,tempfile,re,json,collections
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
TOP='tb_atlas_overlay_register_bridge_v2'
def main(a):
    raw=struct.pack("<90112H",*((i*73^0x4a11^(i>>3))&65535 for i in range(90112)))
    pin=hashlib.sha256(raw).hexdigest()
    def simulate(src=None):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);p=base/"obj";files=[]
            if src is not None:
                mutant=base/"atlas_overlay_register_bridge_v2.sv";mutant.write_text(src);files=[str(mutant)]
            r=subprocess.run([str(a.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module",TOP,"--Mdir",str(p),"-j","2","-y",str(HW),*files,str(HW/(TOP+".sv"))],capture_output=True,text=True,timeout=240)
            if r.returncode:print(r.stdout,r.stderr);r.check_returncode()
            return subprocess.run([str(p/("V"+TOP)),f"+PIN={pin}"],capture_output=True,text=True,timeout=120,cwd=base)
    r=simulate();print(r.stdout,r.stderr);r.check_returncode()
    m=re.search(r'PASS ATB2 relative register bridge: (\d+) checks, (\d+) typed replies, (\d+) reads/(\d+) writes, (\d+) cycles',r.stdout)
    assert m,r.stdout
    checks,replies,reads,writes,cycles=map(int,m.groups())
    ledger=dict(schema='atlas-overlay-register-bridge-v2-rtl-v1',measurement='same-clock simulated actual ATB2 + ATO2 + synchronous eight-page store; no physical bus or CDC',
        pattern_sha256=pin,image_words=90112,full_images=2,checks=checks,typed_replies=replies,relative_reads=reads,relative_writes=writes,logical_cycles=cycles)
    print(json.dumps(ledger,indent=2))
    if not a.measure:
        assert ledger==json.loads((ROOT/'Spec/atlas_overlay_register_bridge_v2_budget.json').read_text()),'ATB2 fixed regression ledger drift'
    if a.report:a.report.write_text(json.dumps(ledger,indent=2)+'\n')
    if a.yosys:
        with tempfile.TemporaryDirectory() as td:
            rows=[]
            for name in ('atlas_overlay_register_bridge','atlas_overlay_register_bridge_v2'):
                raw=Path(td)/'shape.json'
                cmd=f'read_verilog -sv {HW/(name+".sv")}; hierarchy -check -top {name}; proc; opt; check -assert; scc -expect 0; write_json {raw}'
                subprocess.run([str(a.yosys.resolve()),'-Q','-T','-q','-p',cmd],check=True,timeout=60)
                module=json.loads(raw.read_text())['modules'][name]
                kinds=collections.Counter(cell['type'] for cell in module['cells'].values())
                assert not any('latch' in typ for typ in kinds),name
                ff=sum(int(cell['parameters']['WIDTH'],2) for cell in module['cells'].values() if 'dff' in cell['type'])
                rows.append((len(module['cells']),ff))
            assert rows==[(258,440),(277,443)],rows
            print('PASS Yosys generic relative bridge shape: ATB1 258 cells/440 FF bits, ATB2 277 cells/443 FF bits; no latches or SCC')
    if a.mutations:
        source=(HW/'atlas_overlay_register_bridge_v2.sv').read_text()
        variants=[
            ('address high bit truncated','req_address<=avs_writedata[16:0]','req_address<={1\'b0,avs_writedata[15:0]}','response payload'),
            ('eighth-page request truncated','req_pages<=avs_writedata[7:4]','req_pages<={1\'b0,avs_writedata[6:4]}','response payload'),
            ('word completeness omitted',"stage_mask==13'h1fff","stage_mask==13'h0fff",'incomplete 13-field submit denied'),
            ('count high bit truncated',"5:avs_readdata={15'b0,written_words};","5:avs_readdata={16'b0,written_words[15:0]};",'wide written boundary through register'),
            ('wrong profile allowed','profile_ok=capability==ATO2','profile_ok=1\'b1','wrong typed profile cannot submit'),
            ('write word discarded','req_word<=avs_writedata[15:0]','req_word<=0','response payload'),
            ('ACK identity ignored','ack_epoch==rsp_epoch&&ack_sequence==rsp_sequence',"1'b1",'wrong ack cannot consume reply'),
        ]
        def mutant(item):
            name,old,new,expected=item
            assert source.count(old)==1,(name,old)
            bad=simulate(source.replace(old,new,1))
            output=bad.stdout+bad.stderr
            assert bad.returncode!=0 and 'Assertion failed' in output and expected in output,(name,bad.returncode,output)
            return name
        with ThreadPoolExecutor(max_workers=2) as pool:
            names=list(pool.map(mutant,variants))
        print('PASS rejected compiling mutants:',', '.join(names))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--verilator",type=Path,required=True)
    p.add_argument('--yosys',type=Path);p.add_argument('--report',type=Path);p.add_argument('--measure',action='store_true');p.add_argument('--mutations',action='store_true');main(p.parse_args())

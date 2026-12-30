#!/usr/bin/env python3
"""Actual distinct ATB2 crossed bus and eight-bank native CPU, offline."""
import argparse,hashlib,struct,subprocess,tempfile,re,json
from pathlib import Path
from test_atlas_overlay_host2 import fixture
ROOT=Path(__file__).resolve().parents[1]
TOP='tb_atlas_overlay_register_cdc_v2'
def main(a):
    if a.ratio and tuple(a.ratio) not in ((7,11),(13,5)):raise ValueError('unsupported regression ratio')
    if a.mutation and not(a.mutations or a.mutations_only):raise ValueError('mutation requires mutation mode')
    image,manifest,_=fixture();pin=hashlib.sha256(image).hexdigest()
    assert len(image)==180224 and pin=='d9a27d02282eb56eaceb7eafb229b5a760512b3baaa0ebe3ef1bf96ea61eff31'
    hw=ROOT/'Hardware';exp=hw/'experimental';v=str(a.verilator.resolve())
    def simulate(h,d,mutant=None):
        with tempfile.TemporaryDirectory() as work:
            p=Path(work);obj=p/'obj';hexfile=p/'rom.hex'
            hexfile.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',image)))
            rtl=[str(hw/(s+'.sv')) for s in ('atlas_overlay_register_cdc','atlas_overlay_register_bridge_v2','atlas_overlay_transport','atlas_sha256_block','atlas_instruction_overlay','atlas_ne2000_cdc_mailbox','hack_cpu')]
            if mutant is not None:
                source=hw/(mutant[0]+'.sv');text=source.read_text()
                assert text.count(mutant[1])==1
                changed=p/source.name;changed.write_text(text.replace(mutant[1],mutant[2],1))
                rtl[rtl.index(str(source))]=str(changed)
            r=subprocess.run([v,'--binary','--timing','-Wno-fatal','--top-module',TOP,
                f'-GH_HALF={h}',f'-GD_HALF={d}','--Mdir',str(obj),'-j','2','-I'+str(hw),
                *rtl,str(exp/'atlas_overlay2_cosim_top.sv'),str(hw/(TOP+'.sv'))],
                capture_output=True,text=True,timeout=240)
            if r.returncode:print(r.stdout,r.stderr);r.check_returncode()
            return subprocess.run([str(obj/('V'+TOP)),f'+PIN={pin}',f'+IMAGE={hexfile}'],
                     capture_output=True,text=True,timeout=480,cwd=p)
    results=[]
    for h,d in (() if a.mutations_only else ((7,11),(13,5))):
        if a.ratio and tuple(a.ratio)!=(h,d):continue
        print(f"START clock ratio {h}/{d}",flush=True);r=simulate(h,d);print(r.stdout,r.stderr,flush=True);r.check_returncode()
        m=re.search(r'PASS ATB2 async native register path (\d+) checks, (\d+) typed replies, (\d+) host reads/(\d+) writes, (\d+) target reads/(\d+) writes, (\d+) stalled cycles, (\d+) device cycles',r.stdout)
        n=re.search(r'native signatures retires=(\d+) switches=(\d+) masks=(\d+)/(\d+)',r.stdout)
        t=re.search(r'exact payload audit: (\d+) source/(\d+) target',r.stdout)
        q=re.search(r'abandoned accesses reset-write=(\d+) malformed-original-write=(\d+) running-reset-read=(\d+)',r.stdout)
        assert m and n and t and q,r.stdout
        keys=('checks','typed_replies','host_reads','host_writes','target_reads','target_writes','stalled_cycles','device_cycles')
        results.append(dict(h_half=h,d_half=d,**dict(zip(keys,map(int,m.groups()))),native_retires=int(n[1]),bank_switches=int(n[2]),signature_masks=[int(n[3]),int(n[4])],audit_source=int(t[1]),audit_target=int(t[2]),abandoned_reset_writes=int(q[1]),abandoned_fault_writes=int(q[2]),abandoned_running_reads=int(q[3])))
    ledger=dict(schema='atlas-overlay-register-cdc-v2-rtl-v1',measurement='unrelated logical clocks, real ATB2/ATO2/CPU; no physical timing',fixture_sha256=pin,image_words=90112,full_images_per_ratio=2,ratios=results)
    if a.report and not a.mutations_only:a.report.write_text(json.dumps(ledger,indent=2)+'\n')
    if not a.measure and not a.mutations_only:
        expected=json.loads((ROOT/'Spec/atlas_overlay_register_cdc_v2_budget.json').read_text())
        if a.ratio:expected['ratios']=[r for r in expected['ratios'] if [r['h_half'],r['d_half']]==a.ratio]
        assert ledger==expected,'ATB2 async ledger drift'
    # Actual compiled faults on the new composition; no hardware interaction.
    if a.mutations or a.mutations_only:
        variants=[
          ('missing dedicated word field','atlas_overlay_register_bridge_v2',"stage_mask==13'h1fff","stage_mask==13'h0fff",'incomplete 13-field submit denied'),
          ('CDC drops wide address high bit','atlas_overlay_register_cdc','d_avs_writedata=d_req_payload[31:0]',"d_avs_writedata=d_req_payload[31:0] & (d_avs_address==19 ? 32'hfffeffff : 32'hffffffff)",'exact 44-bit payload at destination acceptance'),
          ('lease drop ignored','atlas_overlay_register_cdc','target_lease_valid=lease_active&&lease_request&&d_session_ready','target_lease_valid=lease_active&&d_session_ready','lease loss overrides exact CDC-arrived RUN ACK'),
        ]
        for name,module,old,new,expected in variants:
            if a.mutation and name!=a.mutation:continue
            r=simulate(7,11,(module,old,new));output=r.stdout+r.stderr
            assert r.returncode!=0 and 'Assertion failed' in output and expected in output,(name,r.returncode,output)
            print('PASS rejected compiling mutant:',name,flush=True)
    if not a.mutations_only:print(json.dumps(ledger,indent=2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verilator',type=Path,required=True);p.add_argument('--report',type=Path);p.add_argument('--measure',action='store_true');p.add_argument('--ratio',type=int,nargs=2);p.add_argument('--mutations',action='store_true');p.add_argument('--mutations-only',action='store_true');p.add_argument('--mutation',choices=('missing dedicated word field','CDC drops wide address high bit','lease drop ignored'));main(p.parse_args())

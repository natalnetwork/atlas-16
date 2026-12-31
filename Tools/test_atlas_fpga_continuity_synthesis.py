"""Generic synthesis shape, NOT Cyclone V mapping, CDC or timing proof."""
import argparse,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    q=argparse.ArgumentParser();q.add_argument('--yosys',default='yosys');a=q.parse_args()
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/'netlist.json'
        script=f'read_verilog -sv {ROOT/"Hardware/atlas_fpga_continuity_guard.sv"}; hierarchy -top atlas_fpga_continuity_guard; proc; opt; check -assert; scc -expect 0; stat; write_json {out}'
        subprocess.run([a.yosys,'-Q','-p',script],check=True,capture_output=True,text=True)
        j=json.loads(out.read_text())['modules']['atlas_fpga_continuity_guard'];cells=list(j['cells'].values())
        assert not any('latch' in c['type'] for c in cells),'unexpected level-sensitive storage'
        # Exact compatibility condition exposed by actual Quartus Map R1:
        # async reset value must equal configuration initial value.
        n=j['netnames']['continuity_ok'];assert n['attributes'].get('init')=='0'
        drivers=[c for c in cells if c['connections'].get('Q')==n['bits']]
        assert len(drivers)==1
        c=drivers[0]
        assert c['type'] in ('$adff','$adffe') and int(c['parameters']['ARST_VALUE'],2)==0 and int(c['parameters']['ARST_POLARITY'],2)==1
        assert c['connections']['ARST']==j['netnames']['loss_async']['bits']
        async_cells=[c for c in cells if c['type'] in ('$adff','$adffe')]
        assert len(async_cells)==1,'unexpected asynchronous preset/reset'
        for net in ('host_seen_raw','cpu_seen_raw'):
            n=j['netnames'][net];assert n['attributes'].get('init')=='0'
            drivers=[c for c in cells if c['connections'].get('Q')==n['bits']]
            assert len(drivers)==1 and drivers[0]['type'] in ('$dff','$dffe','$sdff','$sdffe')
        result={'generic_cells':len(cells),'async_clear_registers':1,'async_init_conflicts':0,'latches':0,'comb_scc':0,'physical_fit':False}
        print(json.dumps(result,indent=2))
if __name__=='__main__':main()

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
        for net,raw in (('host_seen_raw','host_reset_async'),('cpu_seen_raw','cpu_reset_async'),('sticky_loss','loss_async')):
            n=j['netnames'][net];assert n['attributes'].get('init')=='0',(net,n)
            drivers=[c for c in cells if c['connections'].get('Q')==n['bits']]
            assert len(drivers)==1,(net,drivers)
            c=drivers[0]
            assert c['type'] in ('$adff','$adffe') and int(c['parameters']['ARST_VALUE'],2)==1 and int(c['parameters']['ARST_POLARITY'],2)==1,(net,c)
            assert c['connections']['ARST']==j['netnames'][raw]['bits'],(net,c)
        result={'generic_cells':len(cells),'async_preset_registers':3,'latches':0,'comb_scc':0,'physical_fit':False}
        print(json.dumps(result,indent=2))
if __name__=='__main__':main()

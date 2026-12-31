"""Generic synthesis shape only; not Cyclone V fit/timing or physical authorization."""
import argparse,json,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser();p.add_argument('--yosys',default='yosys');p.add_argument('--report',type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/'netlist.json'
        script=f'read_verilog -sv {ROOT/"Hardware/atlas_file_transport.sv"}; hierarchy -top atlas_file_transport; proc; opt; memory_dff; memory_collect; opt_clean; check -assert; scc -expect 0; stat; write_json {out}'
        subprocess.run([a.yosys,'-Q','-p',script],check=True,capture_output=True,text=True)
        j=json.loads(out.read_text())['modules']['atlas_file_transport'];cells=list(j['cells'].values())
        mem=[c for c in cells if c['type']=='$mem_v2'];assert len(mem)==1
        shape={k:int(v,2) for k,v in mem[0]['parameters'].items() if k in ['WIDTH','SIZE','ABITS','RD_PORTS','WR_PORTS','RD_CLK_ENABLE','WR_CLK_ENABLE']}
        assert shape=={'ABITS':9,'RD_CLK_ENABLE':1,'RD_PORTS':1,'SIZE':282,'WIDTH':16,'WR_CLK_ENABLE':1,'WR_PORTS':1},shape
        assert not any('latch' in c['type'] for c in cells)
        result=dict(memory=shape,memory_bits=282*16,logic_register_bits=sum(int(c['parameters']['WIDTH'],2) for c in cells if 'dff' in c['type']),generic_cells=len(cells),no_comb_scc=True,physical_fit=False)
        print(json.dumps(result,indent=2))
        if a.report:a.report.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()

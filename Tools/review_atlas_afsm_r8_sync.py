#!/usr/bin/env python3
"""Review the specifically identified FPGA synchronizers, not physical IO signoff."""
import argparse,json,re
from pathlib import Path
from package_atlas_afsm_timing_fix_r7 import NODES
from review_atlas_afsm_timing_fix import review,get_rows
from review_atlas_afsm_cdc_details import details
from review_atlas_afsm_fit_evidence import require,sha
KIT_SHA='ed16feb507aaa41435e035241feada13eb8e7766a7d33281cacca9d9da53dbcc'
VENDOR={f'atlas_file_admin_hps:hps_sys|altera_reset_controller:rst_controller_{i}|altera_reset_synchronizer:alt_rst_sync_uq1|altera_reset_synchronizer_int_chain[1]' for i in ('001','002')}
CHAIN={n:[n,n[:-1]+'2'] if n.endswith('rx1') else [n[:-2]+f'{i}]' for i in range(l)] for n,l in NODES}
EXPECTED_INPUT={('GPIO_1_MIDI_RX',NODES[1][0]),('GPIO_1_UART_RX',NODES[2][0]),('HDMI_I2C_SCL',NODES[3][0]),('HDMI_I2C_SDA',NODES[4][0]),('SW[0]',NODES[0][0])}|{('KEY[0]',n) for n in CHAIN[NODES[5][0]]}

def validate(fit,cdc,reports):
    require(fit['reported_timing_nonnegative'] and fit['clock_periods_match'] and fit['pins_match'] and fit['hps_margin_table_complete'] and fit['hps_negative_margin_count']==0,'timing/pins/HPS margin gate')
    for name in ('atlas_afsm_map.map.rpt','atlas_afsm_map.fit.rpt','atlas_afsm_map.sta.rpt'):
        t=reports[name].decode('latin1')
        require(not re.search(r'Ignored assignment (?:ADV_NETLIST_OPT_METASTABLE_REGS|ANALYZE_METASTABILITY)|\(136021\)',t),'ignored synchronization target in '+name)
    require(set(cdc['corners'])=={'slow_cold','slow_hot','fast_cold','fast_hot'},'missing PVT corner')
    minimum={}
    for corner,r in cdc['corners'].items():
        require(r['count']==9 and len(r['chains'])==9 and not r['not_calculated'],'chain count or calculation')
        by_node={c['Synchronization Node']:c for c in r['chains']}
        require(set(by_node)==set(CHAIN)|VENDOR,'unexpected/missing chain')
        for n,chain in CHAIN.items():
            c=by_node[n]
            require(c['Method of Synchronizer Identification']=='User Specified' and c['Included in Design MTBF']=='Yes' and c['registers']==chain,'incorrect specified chain: '+n)
            require(c['Worst-Case MTBF (years)']=='Greater than 1 Billion' and c['Typical MTBF (years)']=='Greater than 1 Billion','missing MTBF: '+n)
            require(float(c['Available Settling Time (ns)'])>0,'nonpositive settling')
        for n in VENDOR:
            c=by_node[n]
            require(c['Method of Synchronizer Identification']=='Automatic' and c['Included in Design MTBF']=='No' and c['Worst-Case MTBF (years)']=='Not Calculated','vendor chain not independently specified')
        minimum[corner]=min(float(by_node[n]['Available Settling Time (ns)']) for n in CHAIN)
    require(all(not r['hps_unexpected_paths'] for r in cdc['paths'].values()),'unexpected HPS boundary path')
    inputs=cdc['paths']['input']['fpga_paths']
    require({(a,b) for a,b,_ in inputs}==EXPECTED_INPUT and len(inputs)==len(EXPECTED_INPUT) and all(c=='sys_clk' for _,_,c in inputs),'FPGA input not correctly qualified')
    return {'verified_fpga_specified_chains':7,'pvt_corners':4,'specified_min_settling_ns':minimum,'vendor_auto_uncomputed_chains':2,'hps_peripheral_review_required':True,'driver_review_required':True,'physical_access_allowed':False,'worst_setup_slack_ns':fit['worst_setup_slack_ns'],'worst_hold_slack_ns':fit['worst_hold_slack_ns'],'unconstrained_paths':{k:v['categories'] for k,v in cdc['paths'].items()}}
def run(fit,kit,cdc):
    require(sha(kit.read_bytes())==KIT_SHA,'not the exact R8 kit')
    return validate(review(fit,kit),details(fit,kit,cdc),get_rows(fit))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('fit','kit','cdc'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(run(a.fit,a.kit,a.cdc),indent=2,sort_keys=True))

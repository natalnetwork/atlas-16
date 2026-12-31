#!/usr/bin/env python3
"""Read-only R8 HPS hard peripheral pin/board review; never a timing waiver."""
import argparse,collections,json,re,subprocess
from pathlib import Path
from audit_hps_ddr_fit import pinrows
from review_atlas_afsm_r8_sync import run
from review_atlas_afsm_cdc_details import details
from review_atlas_afsm_timing_fix import get_rows
from review_atlas_afsm_fit_evidence import require,sha
ROOT=Path(__file__).resolve().parents[1]
BOARD_MANUAL_SHA='d04eebe56a3a8996d547271ca8bd2c0eb23c676eabb4e30fd900eed7ab31fae7'
GROUPS={'input':{'SD':45,'USB':23,'ENET':7,'I2C0':1,'I2C1':1,'SPIM':1,'UART':1},'output':{'SD':86,'USB':30,'ENET':9,'I2C0':2,'I2C1':2,'SPIM':3,'UART':1}}
EXTERNAL_CLOCKS={'HPS_I2C0_SCLK','HPS_I2C1_SCLK','HPS_USB_CLKOUT'}
def validate(cdc,pins,manual_text):
    groups={};names=set()
    for direction,r in cdc['paths'].items():
        require(not r['hps_unexpected_paths'],'unexpected HPS boundary path')
        c=collections.Counter()
        for n,count in r['counts'].items():
            if n.startswith('HPS_'):names.add(n);c[n.split('_')[1]]+=count
        groups[direction]=dict(c)
    require(groups==GROUPS and len(names)==41,'HPS peripheral path counts')
    require({c['target'] for c in cdc['tables']['clocks']}==EXTERNAL_CLOCKS,'unreviewed HPS clock')
    matched={}
    for n in sorted(names):
        rows=re.findall(r'^\s*'+re.escape(n)+r'\s+PIN_(\w+)\s+.*?\s+3\.3V\s*$',manual_text,re.M)
        require(len(set(rows))==1 and rows,'board reference pin missing/ambiguous: '+n)
        require(n in pins and pins[n][0]==rows[0] and pins[n][2]=='3.3-V LVTTL','incorrect actual board pin/standard: '+n)
        matched[n]=rows[0]
    require(pins['HPS_USB_CLKOUT'][1]=='input' and all(pins[n][1]=='bidir' for n in EXTERNAL_CLOCKS-{'HPS_USB_CLKOUT'}),'wrong hard clock direction')
    return {'matched_hard_peripheral_pins':len(matched),'path_groups':groups,'unconstrained_external_clocks':sorted(EXTERNAL_CLOCKS),'pins':matched,'vendor_io_timing_review_required':True,'physical_access_allowed':False}
def review(fit,kit,cdc,manual=ROOT/'Doc/DE10-Nano_User_manual.pdf'):
    run(fit,kit,cdc);d=details(fit,kit,cdc);r=get_rows(fit)
    require(sha(manual.read_bytes())==BOARD_MANUAL_SHA,'unexpected manual edition')
    text=subprocess.run(['pdftotext','-layout',str(manual),'-'],capture_output=True,check=True).stdout.decode()
    pins={n:(b,d,io) for n,b,d,io in pinrows(r['atlas_afsm_map.pin'].decode())}
    return validate(d,pins,text)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('fit','kit','cdc'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(review(a.fit,a.kit,a.cdc),indent=2,sort_keys=True))

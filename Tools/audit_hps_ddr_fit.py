#!/usr/bin/env python3
"""Read-only pre-JTAG critical report review (no physical access permission)."""
from pathlib import Path
import argparse,zipfile,math,re,json,sys,hashlib,csv
from io import StringIO
ROOT=Path(__file__).resolve().parents[1]
BOARD=ROOT/'Hardware/hps_ddr_selftest/hps_ddr_diag.qsf'
REFERENCE=ROOT/'Hardware/stage_a/output_files/hack.pin'
REV='hps_ddr_diag';TOP='atlas_hps_ddr_board_diag_top'
CORNERS=('Slow 1100mV 100C','Slow 1100mV -40C','Fast 1100mV 100C','Fast 1100mV -40C')
CHECKS=('Address Command','Bus Turnaround Time','Core','Core Recovery/Removal','DQS vs CK','Postamble','Read Capture','Write')

def req(ok,msg):
    if not ok:raise ValueError(msg)

def finite_nonnegative(x):
    value=float(x);req(math.isfinite(value) and value>=0,f'negative/invalid margin {x}');return value

def pinrows(text):
    for line in text.splitlines():
        x=[v.strip() for v in line.split(':')]
        if len(x)>4 and x[2] and x[3]:yield x[:4]

def review(archive,external_margin=None):
    reference={n:(ball,d,io.casefold()) for n,ball,d,io in pinrows(REFERENCE.read_text()) if n.startswith('HPS_')}
    fpga={n:(ball,'input' if n in ('CLOCK_50','KEY[0]') else 'bidir' if n.startswith('HDMI_I2C_') else 'output','3.3-v lvttl') for ball,n in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',BOARD.read_text(),re.M) if not n.startswith('HPS_')}
    req(len(reference)==120 and len(fpga)==38,'invalid board reference')
    expected={**reference,**fpga};req(len({x[0] for x in expected.values()})==158,'reference duplicate balls')
    with zipfile.ZipFile(archive) as z:
        folder=None
        def item(name,limit=40_000_000,co_located=True):
            nonlocal folder
            found=[x for x in z.infolist() if not x.is_dir() and Path(x.filename).name==name]
            req(len(found)==1,f'missing/ambiguous {name}')
            info=found[0];req(0<info.file_size<=limit,f'invalid size {name}')
            if co_located:
                current=Path(info.filename).parent;req(folder is None or folder==current,f'mixed output directories {name}');folder=current
            return info
        def report(suffix):return z.read(item(REV+'.'+suffix)).decode('utf-8',errors='strict')
        def field(text,name):
            v=re.findall(rf'^{re.escape(name)}\s*:\s*(.*?)\s*$',text,re.M);req(len(v)==1,f'missing/ambiguous {name}');return v[0]
        for suffix,key in [('map.summary','Analysis & Synthesis Status'),('fit.summary','Fitter Status')]:
            t=report(suffix);req(field(t,key).startswith('Successful'),f'{key} failed');req(field(t,'Revision Name')==REV and field(t,'Top-level Entity Name')==TOP,'wrong revision/top')
            if suffix=='fit.summary':req(field(t,'Device')=='5CSEBA6U23I7' and field(t,'Timing Models')=='Final','wrong device/nonfinal model')
        asm=report('asm.rpt');req(re.search(r'^;\s*Assembler Status\s*;\s*Successful\b',asm,re.M),'assembler failed');req(re.search(rf'^;\s*Revision Name\s*;\s*{REV}\s*;',asm,re.M),'wrong assembler revision')
        sof=item(REV+'.sof')
        actual={}
        for name,ball,d,io in pinrows(report('pin')):
            if name in expected:
                req(name not in actual,f'duplicate pin {name}');x=ball,d,io.casefold();req(x==expected[name],f'pin/standard/direction mismatch {name}: {x} expected {expected[name]}');actual[name]=x
        req(actual==expected,'missing physical pin(s)')
        clocks={}
        for l in report('sta.rpt').splitlines():
            x=[t.strip() for t in l.split(';')]
            if len(x)<6 or x[1] not in ('sys_clk','clk_25','hdmi_fwd') or x[2] not in ('Base','Generated'):continue
            n,k,period,hz=x[1:5];req(n not in clocks,'ambiguous clock '+n);rate=50 if n=='sys_clk' else 25
            req(float(period)==1000/rate and re.fullmatch(rf'{rate}(?:\.0+)? MHz',hz),'incorrect clock rate '+n);clocks[n]=rate
        req(set(clocks)=={'sys_clk','clk_25','hdmi_fwd'},'missing system/HDMI clocks')
        timing=report('sta.summary')
        rows=re.findall(r"^Type\s*:\s*(.*?) Model (Setup|Hold|Recovery|Removal|Minimum Pulse Width) '([^']+)'\s*\nSlack\s*:\s*(\S+)\s*\nTNS\s*:\s*(\S+)",timing,re.M)
        req(len(rows)==len(re.findall(r'^Type\s*:',timing,re.M)),'unparsed timing entries')
        values={}
        required={(c,k,n) for c in CORNERS for k,domains in [('Setup',tuple(clocks)),('Hold',tuple(clocks)),('Recovery',('sys_clk','clk_25')),('Removal',('sys_clk','clk_25')),('Minimum Pulse Width',('sys_clk','clk_25'))] for n in domains}
        for corner,kind,domain,slack,tns in rows:
            key=corner,kind,domain;req(key not in values,'duplicate timing entry');values[key]=finite_nonnegative(slack);req(float(tns)==0,'nonzero TNS '+str(key))
        req(required<=set(values),'incomplete FPGA timing corners')
        if external_margin is not None:margin=Path(external_margin).read_text()
        else:margin=z.read(item('hps_sdram_p0_summary.csv',co_located=False)).decode('utf-8',errors='strict')
        req(margin.splitlines()[0].startswith('Core: hps_sdram_p0 - Instance: hps_sys|hps_0|'),'wrong HPS DDR timing instance')
        rdr=csv.DictReader(StringIO('\n'.join(margin.splitlines()[1:])),skipinitialspace=True);req(rdr.fieldnames==['Path','Setup Margin','Hold Margin'],'bad HPS timing header')
        hps={}
        for row in rdr:
            path=row['Path'];m=re.fullmatch(r'(.*?) \((.*?) Model\)',path);req(m is not None,'bad HPS timing row')
            kind,corner=m.groups();req((corner,kind) not in hps,'duplicate HPS timing row');setup=finite_nonnegative(row['Setup Margin']);hold=row['Hold Margin']
            req(hold!='--' or kind=='Bus Turnaround Time','unexpected missing HPS hold margin');hps[corner,kind]=(setup,None if hold=='--' else finite_nonnegative(hold))
        req(set(hps)=={(c,k) for c in CORNERS for k in CHECKS},'incomplete HPS SDRAM timing margins')
        result={'status':'critical_report_review_only','revision':REV,'fpga_pins':38,'hps_pins':120,'timing_checks':len(values),'hps_margin_rows':len(hps),'min_hps_setup_ns':min(x[0] for x in hps.values()),'min_hps_hold_ns':min(x[1] for x in hps.values() if x[1] is not None),'min_fpga_setup_ns':min(v for (_,k,d),v in values.items() if k=='Setup' and d in clocks),'min_fpga_hold_ns':min(v for (_,k,d),v in values.items() if k=='Hold' and d in clocks),'sof_sha256':hashlib.sha256(z.read(sof)).hexdigest(),'physical_access_allowed':False,'requires_ignored_assignments_and_unconstrained_paths_review':True}
        return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('report_zip',type=Path);p.add_argument('--hps-margin',type=Path);a=p.parse_args()
    try:print(json.dumps(review(a.report_zip,a.hps_margin),indent=2))
    except (ValueError,TypeError,KeyError,IndexError,OSError,zipfile.BadZipFile,RuntimeError) as e:sys.exit(f'FAIL: {e}')

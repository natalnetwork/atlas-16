#!/usr/bin/env python3
"""Read-only pre-JTAG review of FULL/FULL-25 Quartus output archive.

Checks revision, declared clock periods, exact reviewed FPGA pins,
compilation status and timing corners. Does not verify the bitstream
against the source or establish actual electrical/SDRAM correctness.
Do not confuse a successful review with a physical memory PASS.
"""
from pathlib import Path
import argparse,hashlib,json,re,sys,zipfile,math
ROOT=Path(__file__).resolve().parents[1]
QSF=ROOT/'Hardware/sdram_selftest/xsd_full_diag.qsf'
CORNERS=('Slow 1100mV 100C','Slow 1100mV -40C','Fast 1100mV 100C','Fast 1100mV -40C')
CLOCKS=('sys_clk','clk_25','sdram_clk','hdmi_fwd')
TOP='atlas_xsd_full_diag_top'

def require(condition,message):
    if not condition:raise ValueError(message)

def review(path:Path,mhz:int):
    rev='xsd_full_diag_25' if mhz==25 else 'xsd_full_diag'
    expected={name:pin for pin,name in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',QSF.read_text(),re.M)}
    require(len(expected)==74 and len(set(expected.values()))==74,'reference pin manifest invalid')
    with zipfile.ZipFile(path) as z:
        parent=None
        def item(suffix,limit=8_000_000):
            nonlocal parent
            name=rev+'.'+suffix
            matches=[x for x in z.infolist() if not x.is_dir() and Path(x.filename).name==name]
            require(len(matches)==1,f'missing/ambiguous {name}; check exact project revision')
            require(0<matches[0].file_size<=limit,f'invalid size for {name}')
            directory=Path(matches[0].filename).parent
            require(parent is None or parent==directory,f'mixed output directories for {name}')
            parent=directory
            return matches[0]
        def report(suffix):return z.read(item(suffix)).decode('utf-8',errors='strict')
        def field(text,name):
            v=re.findall(rf'^{re.escape(name)}\s*:\s*(.*?)\s*$',text,re.M)
            require(len(v)==1,f'missing/ambiguous {name}')
            return v[0]
        fit=report('fit.summary');mapping=report('map.summary')
        for source,label in [(fit,'Fitter Status'),(mapping,'Analysis & Synthesis Status')]:
            require(field(source,label).startswith('Successful'),f'{label} not successful')
            require(field(source,'Revision Name')==rev,'wrong compilation revision')
            require(field(source,'Top-level Entity Name')==TOP,'wrong top-level entity')
            require(re.match(r'^74(?:\s|$)',field(source,'Total pins')),'wrong pin count')
        require(field(fit,'Device')=='5CSEBA6U23I7' and field(fit,'Timing Models')=='Final','wrong device or nonfinal timing model')
        asm=report('asm.rpt')
        require(re.search(r'^;\s*Assembler Status\s*;\s*Successful\b',asm,re.M),'assembler did not pass')
        require(re.search(rf'^;\s*Revision Name\s*;\s*{rev}\s*;',asm,re.M),'wrong assembler revision')
        sof=item('sof',limit=30_000_000)
        pin_rows={}
        for line in report('pin').splitlines():
            fields=[s.strip() for s in line.split(':')]
            if len(fields)<4 or fields[0] not in expected:continue
            name,pin,direction,io=fields[:4]
            require(name not in pin_rows,f'duplicate pin {name}')
            want='bidir' if name.startswith(('SDRAM_DQ[','HDMI_I2C_')) else 'input' if name in ('CLOCK_50','KEY[0]') else 'output'
            require((pin,direction,io)==(expected[name],want,'3.3-V LVTTL'),f'wrong physical pin/direction/IO standard: {name}')
            pin_rows[name]=pin
        require(pin_rows==expected,'missing physical pin(s)')
        clocks={}
        for line in report('sta.rpt').splitlines():
            f=[s.strip() for s in line.split(';')]
            if len(f)<6 or f[1] not in CLOCKS or f[2] not in ('Base','Generated'):continue
            name,kind,period,freq=f[1:5]
            require(name not in clocks,f'ambiguous clock {name}')
            rate=50 if name=='sys_clk' else mhz if name=='sdram_clk' else 25
            require(kind==('Base' if name=='sys_clk' else 'Generated') and float(period)==1000/rate and re.fullmatch(rf'{rate}(?:\.0+)? MHz',freq),f'wrong clock rate: {name} ({freq})')
            clocks[name]=rate
        require(set(clocks)==set(CLOCKS),'missing required clocks')
        timing=report('sta.summary')
        rows=re.findall(r"^Type\s*:\s*(.*?) Model (Setup|Hold|Recovery|Removal|Minimum Pulse Width) '([^']+)'\s*\nSlack\s*:\s*(\S+)\s*\nTNS\s*:\s*(\S+)",timing,re.M)
        require(len(rows)==len(re.findall(r'^Type\s*:',timing,re.M)),'unparsed timing entries')
        checks={}
        required={(c,k,d) for c in CORNERS for k,domains in [('Setup',CLOCKS),('Hold',CLOCKS),('Recovery',CLOCKS[:2]),('Removal',CLOCKS[:2]),('Minimum Pulse Width',CLOCKS[:2])] for d in domains}
        for corner,kind,domain,slack,tns in rows:
            key=corner,kind,domain
            s=float(slack);t=float(tns)
            require(key not in checks,f'duplicate timing check {key}')
            require(math.isfinite(s) and math.isfinite(t) and s>=0 and t==0,f'negative/invalid timing or nonzero TNS {key}: {s}/{t}')
            checks[key]=s
        require(required<=set(checks),'missing required timing corner/domain checks')
        sof_hash=hashlib.sha256(z.read(sof)).hexdigest()
    return {'status':'report_review_only','revision':rev,'clock_mhz':mhz,'pins':len(pin_rows),'timing_checks':len(checks),'min_setup_ns':min(s for (_,k,_),s in checks.items() if k=='Setup'),'min_hold_ns':min(s for (_,k,_),s in checks.items() if k=='Hold'),'sof_sha256':sof_hash,'physical_ram_pass':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('report_zip',type=Path);p.add_argument('--mhz',type=int,choices=(25,50),required=True);a=p.parse_args()
    try:print(json.dumps(review(a.report_zip,a.mhz),indent=2))
    except (ValueError,OSError,zipfile.BadZipFile,RuntimeError) as e:sys.exit(f'FAIL: {e}')

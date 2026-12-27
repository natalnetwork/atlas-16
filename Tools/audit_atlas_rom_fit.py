#!/usr/bin/env python3
"""Read-only critical review of standalone AtlasOS ROM fit reports."""
import argparse,hashlib,json,math,re,sys,zipfile
from pathlib import Path
from audit_hps_ddr_fit import pinrows,finite_nonnegative,req,CORNERS
ROOT=Path(__file__).resolve().parents[1]
QSF=ROOT/'Hardware/rom_selftest/atlas_rom_diag.qsf'
REV='atlas_rom_diag';TOP='atlas_rom_diag_top'
RATES={'clk_50':50,'clk_25':25,'hdmi_fwd':25}
def review(path):
    expected={n:(ball,'input' if n in ('CLOCK_50','KEY[0]','KEY[1]','SW[0]') else 'bidir' if n.startswith('HDMI_I2C_') else 'output','3.3-v lvttl') for ball,n in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',QSF.read_text(),re.M)}
    req(len(expected)==40 and len({v[0] for v in expected.values()})==40,'invalid standalone pin map')
    with zipfile.ZipFile(path) as z:
        folder=None
        def item(name,limit=40_000_000):
            nonlocal folder
            found=[i for i in z.infolist() if not i.is_dir() and Path(i.filename).name==REV+'.'+name]
            req(len(found)==1,f'missing/ambiguous {name}')
            i=found[0];req(0<i.file_size<=limit,f'invalid size {name}')
            f=Path(i.filename).parent;req(folder is None or folder==f,'mixed report folders');folder=f
            return i
        def report(suffix):return z.read(item(suffix,limit=120_000_000 if suffix=='sta.rpt' else 40_000_000)).decode('latin-1')
        def field(text,name):
            v=re.findall(rf'^{re.escape(name)}\s*:\s*(.*?)\s*$',text,re.M);req(len(v)==1,f'missing/ambiguous {name}');return v[0]
        for suffix,key in [('map.summary','Analysis & Synthesis Status'),('fit.summary','Fitter Status')]:
            t=report(suffix);req(field(t,key).startswith('Successful'),f'{key} failed');req(field(t,'Revision Name')==REV and field(t,'Top-level Entity Name')==TOP,'wrong revision/top')
            if suffix=='fit.summary':req(field(t,'Device')=='5CSEBA6U23I7' and field(t,'Timing Models')=='Final','wrong device/nonfinal model')
        # Evidence of the initialized instruction memory, not proof of its
        # exact contents in hardware. The test image remains a separate build.
        map_report=report('map.rpt')
        req(re.search(r'^;\s*rom_test\.hex\s*;\s*yes\s*;',map_report,re.M),'ROM hex not found')
        mifs=re.findall(r'^;\s*(db/atlas_rom_diag\.ram0_hack_rom_[^;\s]+\.hdl\.mif)\s*;\s*yes\s*;',map_report,re.M)
        req(len(mifs)==1,'missing/ambiguous generated ROM MIF')
        fit_report=report('fit.rpt')
        rom_rows=[line for line in fit_report.splitlines() if line.startswith(';') and 'hack_rom:rom_inst|' in line and '; ROM ' in line and mifs[0] in line]
        req(len(rom_rows)==1,'missing/ambiguous fitted initialized ROM')
        rom=[v.strip() for v in rom_rows[0].split(';')]
        req(rom[3:7]==['ROM','Single Clock','32768','16'] and rom[13]=='524288' and rom[21]==mifs[0],'wrong fitted ROM geometry or MIF')
        asm=report('asm.rpt');req(re.search(r'^;\s*Assembler Status\s*;\s*Successful\b',asm,re.M),'assembler failed')
        req(re.search(rf'^;\s*Revision Name\s*;\s*{REV}\s*;',asm,re.M),'wrong assembler revision')
        sof=item('sof');actual={}
        for name,ball,d,io in pinrows(report('pin')):
            x=ball,d,io.casefold()
            if name in expected:
                req(name not in actual,'duplicate project pin');req(x==expected[name],f'pin/standard/direction mismatch {name}: {x} expected {expected[name]}')
                actual[name]=x
            elif d.casefold() in ('input','output','bidir','inout'):
                req(False,'unexpected active pin '+name)
        req(actual==expected,'missing physical pin(s)')
        clocks={}
        sta=report('sta.rpt')
        for line in sta.splitlines():
            x=[t.strip() for t in line.split(';')]
            if len(x)<6 or x[2] not in ('Base','Generated'):continue
            n,k,period,hz=x[1:5]
            if n not in RATES:continue
            req(n not in clocks,'ambiguous clock '+n)
            rate=RATES[n];m=re.fullmatch(r'(\d+(?:\.\d+)?) MHz',hz)
            req(k==('Base' if n=='clk_50' else 'Generated') and float(period)==1000/rate and m and float(m[1])==rate,'bad clock '+n);clocks[n]=rate
        req(clocks==RATES,'missing or incorrect clock')
        # Explicitly account for unconstrained external interfaces. No
        # unconstrained clock or HDMI pixel data/control output is accepted.
        for label in ('Illegal Clocks','Unconstrained Clocks'):
            matches=re.findall(rf'^;\s*{label}\s*;\s*(\d+)\s*;\s*(\d+)\s*;',sta,re.M)
            req(matches==[('0','0')],f'{label} missing/nonzero')
        external={'Input':{'HDMI_I2C_SCL','HDMI_I2C_SDA','KEY[0]','KEY[1]','SW[0]'},
                  'Output':{'HDMI_I2C_SCL','HDMI_I2C_SDA',*(f'LED[{i}]' for i in range(6))}}
        for direction,names in external.items():
            blocks=re.split(rf'^;\s*Unconstrained {direction} Ports\s*;\s*$',sta,flags=re.M)[1:]
            req(len(blocks)==2,f'missing/ambiguous unconstrained {direction} tables')
            for block in blocks:
                table=block.split('\n\n',1)[0]
                seen=re.findall(rf'^;\s*([^;]+?)\s*;\s*No {direction.lower()} delay,',table,re.M)
                req(len(seen)==len(names) and set(seen)==names,f'unexpected unconstrained {direction} ports: {seen}')
        timing=report('sta.summary')
        rows=re.findall(r"^Type\s*:\s*(.*?) Model (Setup|Hold|Recovery|Removal|Minimum Pulse Width) '([^']+)'\s*\nSlack\s*:\s*(\S+)\s*\nTNS\s*:\s*(\S+)",timing,re.M)
        req(len(rows)==len(re.findall(r'^Type\s*:',timing,re.M)),'unparsed timing checks')
        values={}
        # For this exact standalone topology, clk_50 async recovery and
        # removal are only from external KEY0; unconstrained by design.
        # The internal pixel-reset path MUST have both checks in every
        # corner. All additional reported checks must also pass.
        required={(c,k,n) for c in CORNERS for k,domains in [('Setup',tuple(RATES)),('Hold',tuple(RATES)),('Recovery',('clk_25',)),('Removal',('clk_25',)),('Minimum Pulse Width',('clk_50','clk_25'))] for n in domains}
        for c,k,n,s,t in rows:
            key=c,k,n;req(key not in values,'duplicate timing entry');values[key]=finite_nonnegative(s);req(math.isfinite(float(t)) and float(t)==0,'nonzero TNS '+str(key))
        req(required<=set(values),'incomplete FPGA timing corners')
        return dict(status='critical_report_review_only',revision=REV,fpga_pins=len(actual),clocks=clocks,timing_checks=len(values),
                    min_setup_ns=min(v for (_,k,_),v in values.items() if k=='Setup'),min_hold_ns=min(v for (_,k,_),v in values.items() if k=='Hold'),
                    sof_sha256=hashlib.sha256(z.read(sof)).hexdigest(),physical_access_allowed=False,
                    initialized_rom_words=32768,unconstrained_clock_count=0,
                    requires_ignored_assignments_unconstrained_paths_and_memory_init_review=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('report_zip',type=Path);a=p.parse_args()
    try:print(json.dumps(review(a.report_zip),indent=2))
    except (ValueError,TypeError,KeyError,IndexError,OSError,zipfile.BadZipFile,RuntimeError) as e:sys.exit(f'FAIL: {e}')

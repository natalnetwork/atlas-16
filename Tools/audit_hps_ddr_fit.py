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

def hps_rows_from_sta(text):
    """Read the real TimeQuest hard-memory PVT summary, not raw pre-removal slack."""
    instance='hps_sys|hps_0|hps_io|border|hps_sdram_inst'
    header=re.compile(r'^;\s*Path\s*;\s*Operating Condition\s*;\s*Setup Slack\s*;\s*Hold Slack\s*;$',re.M)
    row=re.compile(r'^;\s*(.*?) \((.*?) Model\)\s*;\s*(.*?) Model\s*;\s*(\S+)\s*;\s*(\S+)\s*;$',re.M)
    result=[]
    for match in header.finditer(text):
        # The instance title must be in the immediately preceding table header.
        lead=text[max(0,match.start()-400):match.start()].splitlines()
        if not any(l.strip().strip(';').strip()==instance for l in lead):continue
        lines=text[match.end():].splitlines()
        started=False
        for line in lines:
            m=row.fullmatch(line)
            if m:
                started=True
                kind,corner,oper,setup,hold=m.groups()
                req(corner==oper,'inconsistent HPS operating condition')
                result.append((f'{kind} ({corner} Model)',setup,hold))
            elif started:break
            elif line.strip() and not line.startswith('+'):break
    return result

def validate_hps_rows(rows):
    hps={}
    for path,setup,hold in rows:
        m=re.fullmatch(r'(.*?) \((.*?) Model\)',path);req(m is not None,'bad HPS timing row')
        kind,corner=m.groups();req((corner,kind) not in hps,'duplicate HPS timing row')
        setup=finite_nonnegative(setup)
        req(hold!='--' or kind=='Bus Turnaround Time','unexpected missing HPS hold margin')
        hps[corner,kind]=(setup,None if hold=='--' else finite_nonnegative(hold))
    req(set(hps)=={(c,k) for c in CORNERS for k in CHECKS},'incomplete HPS SDRAM timing margins')
    return hps

def hps_rows_from_csv(margin):
    req(margin.splitlines()[0].startswith('Core: hps_sdram_p0 - Instance: hps_sys|hps_0|hps_io|border|hps_sdram_inst'),'wrong HPS DDR timing instance')
    rdr=csv.DictReader(StringIO('\n'.join(margin.splitlines()[1:])),skipinitialspace=True)
    req(rdr.fieldnames==['Path','Setup Margin','Hold Margin'],'bad HPS timing header')
    return [(r['Path'],r['Setup Margin'],r['Hold Margin']) for r in rdr]

def review(archive,external_margin=None,full=False,wide=False):
    full=full or wide
    reference={n:(ball,d,io.casefold()) for n,ball,d,io in pinrows(REFERENCE.read_text()) if n.startswith('HPS_')}
    if full:
        rev,top=('atlas_hps_wide_fit' if wide else 'atlas_hps_full_fit'),'atlas_hps_ddr_board_top'
        with (ROOT/'Hardware/hps_ddr_board/full_board_fpga_pin_manifest.csv').open() as f:
            fpga={r['port']:(r['pin'].removeprefix('PIN_'),'bidir' if r['direction']=='inout' else r['direction'],r['io_standard'].casefold()) for r in csv.DictReader(f)}
        count=52
    else:
        rev,top=REV,TOP
        fpga={n:(ball,'input' if n in ('CLOCK_50','KEY[0]') else 'bidir' if n.startswith('HDMI_I2C_') else 'output','3.3-v lvttl') for ball,n in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',BOARD.read_text(),re.M) if not n.startswith('HPS_')}
        count=38
    req(len(reference)==120 and len(fpga)==count,'invalid board reference')
    expected={**reference,**fpga};req(len({x[0] for x in expected.values()})==120+count,'reference duplicate balls')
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
        def report(suffix):return z.read(item(rev+'.'+suffix,limit=120_000_000 if full and suffix=='sta.rpt' else 40_000_000)).decode('utf-8',errors='strict')
        def field(text,name):
            v=re.findall(rf'^{re.escape(name)}\s*:\s*(.*?)\s*$',text,re.M);req(len(v)==1,f'missing/ambiguous {name}');return v[0]
        for suffix,key in [('map.summary','Analysis & Synthesis Status'),('fit.summary','Fitter Status')]:
            t=report(suffix);req(field(t,key).startswith('Successful'),f'{key} failed');req(field(t,'Revision Name')==rev and field(t,'Top-level Entity Name')==top,'wrong revision/top')
            if suffix=='fit.summary':req(field(t,'Device')=='5CSEBA6U23I7' and field(t,'Timing Models')=='Final','wrong device/nonfinal model')
        asm=report('asm.rpt');req(re.search(r'^;\s*Assembler Status\s*;\s*Successful\b',asm,re.M),'assembler failed');req(re.search(rf'^;\s*Revision Name\s*;\s*{rev}\s*;',asm,re.M),'wrong assembler revision')
        sof=item(rev+'.sof')
        actual={}
        for name,ball,d,io in pinrows(report('pin')):
            if name in expected:
                req(name not in actual,f'duplicate pin {name}');x=ball,d,io.casefold();req(x==expected[name],f'pin/standard/direction mismatch {name}: {x} expected {expected[name]}');actual[name]=x
        req(actual==expected,'missing physical pin(s)')
        clocks={}
        sta=report('sta.rpt')
        pixel_names=[]
        for l in sta.splitlines():
            x=[t.strip() for t in l.split(';')]
            if len(x)<6 or x[2] not in ('Base','Generated'):continue
            n,k,period,hz=x[1:5]
            is_pixel=('wide_pixel' in n and 'pll' in n) if wide else n=='clk_25'
            if n not in ('sys_clk','hdmi_fwd') and not is_pixel:continue
            req(n not in clocks,'ambiguous clock '+n)
            rate=50 if n=='sys_clk' else (27 if wide else 25)
            m=re.fullmatch(r'(\d+(?:\.\d+)?) MHz',hz)
            req(k==('Base' if n=='sys_clk' else 'Generated'),'unexpected clock derivation '+n)
            if wide:
                req(m is not None and abs(float(m[1])-rate)<=0.01 and abs(float(period)-1000/rate)<=0.010,'incorrect clock rate '+n)
            else:
                req(float(period)==1000/rate and m is not None and float(m[1])==rate,'incorrect clock rate '+n)
            clocks[n]=rate
            if is_pixel:pixel_names.append(n)
        req(len(pixel_names)==1,'missing or ambiguous pixel PLL/divider clock')
        pixel=pixel_names[0]
        req(set(clocks)=={'sys_clk',pixel,'hdmi_fwd'},'missing system/HDMI clocks')
        timing=report('sta.summary')
        rows=re.findall(r"^Type\s*:\s*(.*?) Model (Setup|Hold|Recovery|Removal|Minimum Pulse Width) '([^']+)'\s*\nSlack\s*:\s*(\S+)\s*\nTNS\s*:\s*(\S+)",timing,re.M)
        req(len(rows)==len(re.findall(r'^Type\s*:',timing,re.M)),'unparsed timing entries')
        values={}
        required={(c,k,n) for c in CORNERS for k,domains in [('Setup',tuple(clocks)),('Hold',tuple(clocks)),('Recovery',('sys_clk',pixel)),('Removal',('sys_clk',pixel)),('Minimum Pulse Width',('sys_clk',pixel))] for n in domains}
        for corner,kind,domain,slack,tns in rows:
            key=corner,kind,domain;req(key not in values,'duplicate timing entry');values[key]=finite_nonnegative(slack);req(float(tns)==0,'nonzero TNS '+str(key))
        req(required<=set(values),'incomplete FPGA timing corners')
        native=hps_rows_from_sta(sta)
        hps=validate_hps_rows(native) if native else None
        margin=None
        if external_margin is not None:margin=Path(external_margin).read_text()
        elif any(Path(x.filename).name=='hps_sdram_p0_summary.csv' for x in z.infolist()):
            margin=z.read(item('hps_sdram_p0_summary.csv',co_located=False)).decode('utf-8',errors='strict')
        if margin is not None:
            csv_hps=validate_hps_rows(hps_rows_from_csv(margin))
            req(hps is None or hps==csv_hps,'HPS CSV conflicts with same-build STA summary')
            if hps is None:hps=csv_hps
        req(hps is not None,'missing HPS SDRAM timing margins in report or CSV')
        result={'status':'critical_report_review_only','revision':rev,'pixel_clock_name':pixel,'pixel_clock_mhz':clocks[pixel],'fpga_pins':count,'hps_pins':120,'timing_checks':len(values),'hps_margin_rows':len(hps),'hps_margin_source':'same-build sta.rpt' if native else 'CSV','min_hps_setup_ns':min(x[0] for x in hps.values()),'min_hps_hold_ns':min(x[1] for x in hps.values() if x[1] is not None),'min_fpga_setup_ns':min(v for (_,k,d),v in values.items() if k=='Setup' and d in clocks),'min_fpga_hold_ns':min(v for (_,k,d),v in values.items() if k=='Hold' and d in clocks),'sof_sha256':hashlib.sha256(z.read(sof)).hexdigest(),'physical_access_allowed':False,'requires_ignored_assignments_and_unconstrained_paths_review':True}
        return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('report_zip',type=Path);p.add_argument('--hps-margin',type=Path);g=p.add_mutually_exclusive_group();g.add_argument('--full',action='store_true',help='video-first full-board profile; never diagnostic approval');g.add_argument('--wide',action='store_true',help='720x480 video-first fit-only profile');a=p.parse_args()
    try:print(json.dumps(review(a.report_zip,a.hps_margin,a.full,a.wide),indent=2))
    except (ValueError,TypeError,KeyError,IndexError,OSError,zipfile.BadZipFile,RuntimeError) as e:sys.exit(f'FAIL: {e}')

#!/usr/bin/env python3
"""Read-only preliminary gate for standalone text720 fit, never program approval."""
import argparse,hashlib,json,math,re,sys,zipfile
from pathlib import Path
from audit_hps_ddr_fit import pinrows,finite_nonnegative,req,CORNERS
ROOT=Path(__file__).resolve().parents[1]
QSF=ROOT/'Hardware/text720_selftest/atlas_text720_diag.qsf'
REV='atlas_text720_diag';TOP='atlas_text720_diag_top'
def review(path,*,native=False):
    qsf=ROOT/'Hardware/text720_native_selftest/atlas_text720_diag.qsf' if native else QSF
    expected={n:(ball,'input' if n in ('CLOCK_50','KEY0') else 'bidir' if n.startswith('HDMI_I2C_') else 'output','3.3-v lvttl') for ball,n in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',qsf.read_text(),re.M)}
    req(len(expected)==38 and len({v[0] for v in expected.values()})==38,'invalid reference pins')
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
        qips=[i for i in z.infolist() if not i.is_dir() and Path(i.filename).name=='atlas_text_pixel_pll.qip']
        req(len(qips)==1 and 0<qips[0].file_size<1000000,'missing/ambiguous vendor QIP')
        map_report=report('map.rpt')
        for f in ('rom_test.hex','atlas_native12x21.hex' if native else 'atlas_text8x14.hex'):
            req(re.search(rf'^;\s*{re.escape(f)}\s*;\s*yes\s*;',map_report,re.M),f'{f} not reported')
        # Must inspect actual fitted ROM, two text banks, glyph ROM and
        # initialization files manually before any physical programming.
        fit_report=report('fit.rpt');req('hack_rom' in fit_report,'missing fitted ROM evidence')
        asm=report('asm.rpt');req(re.search(r'^;\s*Assembler Status\s*;\s*Successful\b',asm,re.M),'assembler failed')
        req(re.search(rf'^;\s*Revision Name\s*;\s*{REV}\s*;',asm,re.M),'wrong assembler revision')
        sof=item('sof');actual={}
        for name,ball,d,io in pinrows(report('pin')):
            x=ball,d,io.casefold()
            if name in expected:
                req(name not in actual,'duplicate project pin');req(x==expected[name],f'pin/standard/direction mismatch {name}: {x} expected {expected[name]}')
                actual[name]=x
            elif d.casefold() in ('input','output','bidir','inout'):req(False,'unexpected active pin '+name)
        req(actual==expected,'missing physical pin(s)')
        clocks={};clock_rows={};sta=report('sta.rpt')
        for line in sta.splitlines():
            x=[t.strip() for t in line.split(';')]
            if len(x)<6 or x[2] not in ('Base','Generated'):continue
            n,k,period,hz=x[1:5]
            req(n not in clocks,'ambiguous clock '+n)
            m=re.fullmatch(r'(\d+(?:\.\d+)?) MHz',hz)
            req(m and float(period)>0 and math.isfinite(float(period)),'invalid clock '+n)
            req(k==('Base' if n=='sys_clk' else 'Generated'),'bad clock type '+n)
            clocks[n]=float(m[1]);clock_rows[n]=x
        pixel=[n for n in clocks if n.endswith('~PLL_OUTPUT_COUNTER|divclk')]
        vcos=[n for n in clocks if n.endswith('~FRACTIONAL_PLL|vcoph[0]')]
        req(len(pixel)==len(vcos)==1 and set(clocks)=={'sys_clk','hdmi_fwd',pixel[0],vcos[0]},'missing/ambiguous derived PLL clock')
        pix=pixel[0];vco=vcos[0]
        for n,rate in [('sys_clk',50),('hdmi_fwd',74.25),(pix,74.25)]:
            req(abs(clocks[n]-rate)<=0.011 and abs(float(clock_rows[n][3])-1000/rate)<=0.002,'bad clock '+n)
        # Actual vendor integer-N chain: VCO is an internal clock, not a
        # second 74.25 MHz pixel clock. Require the exact reported chain,
        # and distinguish the rounded printed MHz from the period.
        vr,pr,fr=clock_rows[vco],clock_rows[pix],clock_rows['hdmi_fwd']
        req(all(len(row)>=18 for row in (vr,pr,fr)),'missing PLL waveform/master evidence')
        req(vr[15]=='sys_clk' and pr[15]==vco and fr[15]==pix,'wrong clock master chain')
        req(vr[14]=='false' and pr[14]=='false' and fr[14]=='true','wrong clock inversion')
        req(vr[8:10]==['6','98'] and pr[8:10]==['11','1'] and fr[8:10]==['1','1'],'unexpected PLL ratio')
        req(abs(float(vr[3])-20*3/49)<=0.001 and abs(clocks[vco]-1000/float(vr[3]))<=0.02,'bad VCO period/frequency')
        req(abs(float(pr[5]))<=0.1 and abs(float(pr[6])-float(pr[3])/2)<=0.1 and abs(float(pr[7])-50)<=0.1,'bad pixel waveform')
        req(abs(float(fr[5])-float(pr[3])/2)<=0.1 and abs(float(fr[6])-float(pr[3]))<=0.1,'bad forwarded waveform')
        for label in ('Illegal Clocks','Unconstrained Clocks'):
            matches=re.findall(rf'^;\s*{label}\s*;\s*(\d+)\s*;\s*(\d+)\s*;',sta,re.M)
            req(matches==[('0','0')],f'{label} missing/nonzero')
        external={'Input':{'HDMI_I2C_SCL','HDMI_I2C_SDA','KEY0'},'Output':{'HDMI_I2C_SCL','HDMI_I2C_SDA',*(f'LED[{i}]' for i in range(6))}}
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
        required={(c,k,n) for c in CORNERS for k,domains in [('Setup',('sys_clk',pix,'hdmi_fwd')),('Hold',('sys_clk',pix,'hdmi_fwd')),('Recovery',(pix,)),('Removal',(pix,)),('Minimum Pulse Width',('sys_clk',pix,vco))] for n in domains}
        values={}
        for c,k,n,s,t in rows:
            key=c,k,n;req(key not in values,'duplicate timing entry');values[key]=finite_nonnegative(s);req(math.isfinite(float(t)) and float(t)==0,'nonzero TNS '+str(key))
        req(required<=set(values),'incomplete FPGA timing corners')
        return dict(status='preliminary_critical_report_review_only',revision=REV,profile='native720' if native else 'scaled854',fpga_pins=len(actual),clocks=clocks,pixel_clock_name=pix,pixel_clock_mhz=clocks[pix],timing_checks=len(values),
                    min_setup_ns=min(v for (_,k,_),v in values.items() if k=='Setup'),min_hold_ns=min(v for (_,k,_),v in values.items() if k=='Hold'),
                    sof_sha256=hashlib.sha256(z.read(sof)).hexdigest(),physical_access_allowed=False,
                    requires_manual_PLL_mode_phase_duty_memory_packing_init_CDC_and_unconstrained_paths_review=True)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('report_zip',type=Path);p.add_argument('--native',action='store_true');a=p.parse_args()
    try:print(json.dumps(review(a.report_zip,native=a.native),indent=2))
    except (ValueError,TypeError,KeyError,IndexError,OSError,zipfile.BadZipFile,RuntimeError) as e:sys.exit(f'FAIL: {e}')

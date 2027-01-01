#!/usr/bin/env python3
"""Read-only review of the isolated ROM720 fit; never programming approval."""
import argparse,hashlib,json,math,re,tarfile,zipfile
from pathlib import Path,PurePosixPath
from audit_hps_ddr_fit import pinrows,CORNERS
from package_atlas_rom720 import NAME
from package_atlas_rom720_cold_r2 import NAME as R2_NAME,PLL_PINS
REV='atlas_rom720';TOP='atlas_rom720_top';OUT='output_files_ROM720'
def req(ok,why):
    if not ok:raise ValueError(why)
def review(archive,kit,*,profile=NAME):
    req(profile in (NAME,R2_NAME),'unknown profile')
    req(archive.is_file() and not archive.is_symlink() and archive.stat().st_size<=128_000_000,'archive bound')
    rows={};names=set();total=0
    with tarfile.open(archive,'r|gz') as t:
        for i,m in enumerate(t):
            p=PurePosixPath(m.name);n=str(p)
            req(i<3000 and not p.is_absolute() and '..' not in p.parts and n not in names and not m.issym() and not m.islnk(),'unsafe archive')
            names.add(n)
            if m.isdir():continue
            req(m.isfile() and m.size<=120_000_000,'invalid member')
            total+=m.size;req(total<=256_000_000,'expanded archive bound')
            if n.startswith('pll/') or n in ('SOURCE-SHA256SUMS',REV+'.qsf','map.log','map.exit-code','fit.log','fit.exit-code','sta.log','sta.exit-code') or n.startswith(OUT+'/'+REV+'.'):
                req(not n.endswith(('.sof','.rbf','.jic','.pof')),'unexpected programming file')
                f=t.extractfile(m);req(f is not None,'missing member')
                rows[n]=f.read(m.size+1);req(len(rows[n])==m.size,'truncated')
    with zipfile.ZipFile(kit) as z:
        prefix=profile+'/'
        req(rows['SOURCE-SHA256SUMS']==z.read(prefix+'SOURCE-SHA256SUMS'),'manifest mismatch')
        qsf=z.read(prefix+REV+'.qsf')
        observed=rows[REV+'.qsf']
        allowed=qsf+b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"'
        req(observed in (qsf,allowed,allowed+b'\n'),'QSF changed')
    req('pll/atlas_text_pixel_pll.qip' in rows,'missing real PLL QIP')
    if profile==R2_NAME:
        for n,h in PLL_PINS.items():
            req(n in rows and hashlib.sha256(rows[n]).hexdigest()==h,'changed verified PLL '+n)
    def code(k):
        x=rows.get(k+'.exit-code',b'not-run').strip()
        req(x==b'not-run' or re.fullmatch(rb'[0-9]{1,3}',x),'invalid exit code')
        return None if x==b'not-run' else int(x)
    mc,fc,sc=map(code,('map','fit','sta'))
    result=dict(map_exit=mc,fit_exit=fc,sta_exit=sc,physical_access_allowed=False,boot_qualified=False)
    req(mc is not None and (fc is not None)==(mc==0) and (sc is not None)==(fc==0),'incorrect build sequencing')
    if (mc,fc,sc)!=(0,0,0):return result
    def report(s):return rows[OUT+'/'+REV+'.'+s].decode('latin-1')
    def field(text,name):
        vals=re.findall(rf'^{re.escape(name)}\s*:\s*(.*?)\s*$',text,re.M)
        req(len(vals)==1,'missing field '+name);return vals[0]
    for suffix,key in [('map.summary','Analysis & Synthesis Status'),('fit.summary','Fitter Status')]:
        text=report(suffix);req(field(text,key).startswith('Successful') and field(text,'Revision Name')==REV and field(text,'Top-level Entity Name')==TOP,'wrong fitted project')
        if suffix=='fit.summary':req(field(text,'Device')=='5CSEBA6U23I7' and field(text,'Timing Models')=='Final','wrong device/model')
    expected={n:(ball,'input' if n in ('CLOCK_50','KEY0','KEY1','SW0') else 'bidir' if n.startswith('HDMI_I2C_') else 'output','3.3-v lvttl') for ball,n in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',qsf.decode(),re.M)}
    req(len(expected)==40 and len(set(v[0] for v in expected.values()))==40,'invalid pins')
    actual={}
    for name,ball,d,io in pinrows(report('pin')):
        if name in expected:
            req(name not in actual and (ball,d,io.casefold())==expected[name],'pin mismatch '+name);actual[name]=expected[name]
        elif d.casefold() in ('input','output','bidir','inout'):raise ValueError('unexpected active pin '+name)
    req(actual==expected,'missing pins')
    map_report=report('map.rpt');fit_report=report('fit.rpt');sta=report('sta.rpt')
    for f in ('rom_test.hex','atlas_native12x21.hex'):
        req(re.search(rf'^;\s*{re.escape(f)}\s*;\s*yes\s*;',map_report,re.M),'missing init '+f)
    req('hack_rom' in fit_report and 'atlas_720_text_mode' in fit_report,'missing fitted ROM/text')
    clocks={}
    for line in sta.splitlines():
        x=[v.strip() for v in line.split(';')]
        if len(x)<6 or x[2] not in ('Base','Generated'):continue
        n,k,period,hz=x[1:5];m=re.fullmatch(r'(\d+(?:\.\d+)?) MHz',hz)
        req(n not in clocks and m is not None and math.isfinite(float(period)) and float(period)>0,'invalid clock')
        clocks[n]=(float(m[1]),float(period))
    pixel=[n for n in clocks if n.endswith('~PLL_OUTPUT_COUNTER|divclk')]
    vco=[n for n in clocks if n.endswith('~FRACTIONAL_PLL|vcoph[0]')]
    req(len(pixel)==len(vco)==1 and set(clocks)=={'sys_clk','hdmi_fwd',pixel[0],vco[0]},'clock inventory')
    for n,rate in [('sys_clk',50),('hdmi_fwd',74.25),(pixel[0],74.25)]:
        req(abs(clocks[n][0]-rate)<=0.011 and abs(clocks[n][1]-1000/rate)<=0.002,'bad clock '+n)
    for label in ('Illegal Clocks','Unconstrained Clocks'):
        req(re.findall(rf'^;\s*{label}\s*;\s*(\d+)\s*;\s*(\d+)\s*;',sta,re.M)==[('0','0')],label)
    allowed_external={'Input':{'HDMI_I2C_SCL','HDMI_I2C_SDA','KEY0','KEY1','SW0'},'Output':{'HDMI_I2C_SCL','HDMI_I2C_SDA',*(f'LED[{i}]' for i in range(6))}}
    for direction,names in allowed_external.items():
        blocks=re.split(rf'^;\s*Unconstrained {direction} Ports\s*;\s*$',sta,flags=re.M)[1:]
        req(len(blocks)==2,'missing unconstrained port tables')
        for b in blocks:
            seen=re.findall(rf'^;\s*([^;]+?)\s*;\s*No {direction.lower()} delay,',b.split('\n\n',1)[0],re.M)
            req(len(seen)==len(set(seen)) and set(seen)<=names,'unexpected unconstrained '+direction+' '+str(seen))
    text=report('sta.summary')
    found=re.findall(r"^Type\s*:\s*(.*?) Model (Setup|Hold|Recovery|Removal|Minimum Pulse Width) '([^']+)'\s*\nSlack\s*:\s*(\S+)\s*\nTNS\s*:\s*(\S+)",text,re.M)
    req(len(found)==len(re.findall(r'^Type\s*:',text,re.M)),'unparsed timing')
    timing={}
    for c,k,n,s,t in found:
        req((c,k,n) not in timing and math.isfinite(float(s)) and math.isfinite(float(t)),'invalid timing row')
        timing[c,k,n]=(float(s),float(t))
    need={(c,k,n) for c in CORNERS for k,domains in [('Setup',('sys_clk',pixel[0],'hdmi_fwd')),('Hold',('sys_clk',pixel[0],'hdmi_fwd')),('Recovery',(pixel[0],)),('Removal',(pixel[0],)),('Minimum Pulse Width',('sys_clk',pixel[0],vco[0]))] for n in domains}
    req(need<=set(timing),'incomplete PVT timing')
    bad=[dict(corner=c,kind=k,clock=n,slack=s,tns=t) for (c,k,n),(s,t) in timing.items() if s<0 or t!=0]
    result.update(pins=len(actual),clocks=clocks,timing_checks=len(timing),negative_timing=bad,minimum_setup_ns=min(v[0] for (_,k,_),v in timing.items() if k=='Setup'),minimum_hold_ns=min(v[0] for (_,k,_),v in timing.items() if k=='Hold'),reported_timing_nonnegative=not bad,requires_manual_pll_memory_init_cdc_review=True)
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);p.add_argument('--profile',choices=(NAME,R2_NAME),default=NAME);a=p.parse_args()
    print(json.dumps(review(a.archive,a.kit,profile=a.profile),indent=2,sort_keys=True))

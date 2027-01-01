#!/usr/bin/env python3
"""Synthetic report-only tests; not actual Quartus or board evidence."""
import json,struct,tempfile,zipfile
from pathlib import Path
from atlas_hps_lifetime_map import PORTS,canon
from audit_hps_ddr_fit import CORNERS,CHECKS
from review_atlas_afsm_fit_evidence import expected_pins
from review_atlas_document45_hid_fit import NAME,REV,OUTPUT,TOP,HID_BOOT_PIN,sha,review
from test_review_atlas_afsm_fit_evidence import make_tar
SYS='system_pll|pll|PLL_OUTPUT_COUNTER|divclk'
PIX='native_pixel|pll|PLL_OUTPUT_COUNTER|divclk'
def report(name):return OUTPUT+'/'+REV+'.'+name

def fixture(kit):
    shell=b'synthetic source-only test fixture\n'
    qr={'generated_profile_metadata_reviewed':True,'physical_access_allowed':False}
    pr={'system_pll_source_checked':True,'physical_access_allowed':False}
    q=b'QMR3\x03\x05\x05\0'+struct.pack('<II',0xff200000,0x200000)
    for port,name,endpoint,offset,size in PORTS:
        q+=struct.pack('<IIII',port,offset,0xff200000+offset,size)
    q+=bytes.fromhex(sha(canon(qr)))+bytes.fromhex(sha(shell))
    meta=dict(revision=REV,top=TOP[:-3],profile=5,status='fit_only_source_pinned',
              system_mhz=45,pixel_mhz=74.242424,physical_access_allowed=False,boot_qualified=False,
              qmr3_sha256=sha(q),qsys_review=qr,pll_review=pr)
    profile=dict(admin_profile=5,rom_sha256=HID_BOOT_PIN,hid_source_only=True,
                 physical_access_allowed=False,full_hps_boot_qualified=False,board_shell_sha256=sha(shell))
    inputs={REV+'.qsf':b'synthetic qsf\n','source-profile.json':canon(profile),
            'map-review.json':canon(meta),'qmr3.bin':q,'rtl/'+TOP:shell}
    manifest=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(inputs.items())).encode()
    inputs['SOURCE-SHA256SUMS']=manifest
    with zipfile.ZipFile(kit,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in inputs.items():z.writestr(NAME+'/'+n,b)
    rows={n:b for n,b in inputs.items() if not n.startswith('rtl/')}
    check=b'PASS exact source manifest (canonical version metadata only) 5\n'
    rows.update({'map.log':b'Info: Quartus Prime Analysis & Synthesis was successful. 0 errors, 2 warnings\n',
        'map.exit-code':b'0\n','post-map-source.log':check,'post-map-source.exit-code':b'0\n',
        'final-source.log':check,'final-source.exit-code':b'0\n','retention.exit-code':b'0\n',
        'fit.log':b'Info: Quartus Prime Fitter was successful. 0 errors, 3 warnings\n','fit.exit-code':b'0\n',
        'sta.log':b'Info: Quartus Prime Timing Analyzer was successful. 0 errors, 4 warnings\n','sta.exit-code':b'0\n',
        'retention.json':canon({'structural_retention_ok':True,'physical_access_allowed':False,
                               'entities':{'overlay':[1,1441792],'cpu':[9,0],'bridge':[5,0]}})})
    rows[report('map.summary')]=(f'Analysis & Synthesis Status : Successful - fixture\nRevision Name : {REV}\nTop-level Entity Name : {TOP[:-3]}\n').encode()
    rows[report('map.rpt')]=b'''; |atlas_instruction_overlay:instruction_overlay_candidate.store| ; logic ; 1 (1) ; 1,441,792 ; a ; b ;
; |hack_cpu:cpu_inst| ; logic ; 9 (9) ; 0 ; a ; b ;
; |atlas_overlay_register_bridge_v2:bridge| ; logic ; 5 (5) ; 0 ; a ; b ;
; |atlas_hid_mmio:typed_hid.hid| ; 11 (11) ; 15 (15) ; 0 ; 0 ; 0 ; 0 ; |atlas_file_document_continuity_board_top|atlas_file_supervisor_mmio:authority_provider|atlas_hid_mmio:typed_hid.hid ; atlas_hid_mmio ;
; |atlas_hid_gate:input_gate| ; 6 (6) ; 12 (12) ; 0 ; 0 ; 0 ; 0 ; |atlas_file_document_continuity_board_top|atlas_file_supervisor_mmio:authority_provider|atlas_hid_mmio:typed_hid.hid|atlas_hid_gate:input_gate ; atlas_hid_gate ;
'''
    rows[report('fit.summary')]=(f'Fitter Status : Successful - fixture\nQuartus Prime Version : 25.1std.0 fixture\nRevision Name : {REV}\nTop-level Entity Name : {TOP[:-3]}\nFamily : Cyclone V\nDevice : 5CSEBA6U23I7\nTiming Models : Final\nLogic utilization (in ALMs) : 14,500 / 41,910 ( 35 % )\nTotal registers : 19278\nTotal pins : 172 / 288 ( 60 % )\nTotal block memory bits : 1,924,128 / 5,703,680 ( 34 % )\nTotal DSP Blocks : 2 / 112 ( 2 % )\n').encode()
    rows[report('fit.rpt')]=b'Fitter report fixture\n'
    rows[report('pin')]=''.join(f'{n} : {ball} : {direction} : {io_std} : extra\n' for n,(ball,direction,io_std) in expected_pins().items()).encode()
    rows[report('sta.summary')]=''.join(f"Type : {c} Model {k} '{clock}'\nSlack : 0.123\nTNS : 0.000\n" for c in CORNERS for k,clocks in (
        ('Setup',(SYS,PIX,'hdmi_fwd')),('Hold',(SYS,PIX,'hdmi_fwd')),
        ('Recovery',(SYS,PIX)),('Removal',(SYS,PIX)),('Minimum Pulse Width',(SYS,PIX))) for clock in clocks).encode()
    rows[report('sta.rpt')]=(f'; board_ref ; Base ; 20.000 ; 50.000 MHz ;\n; {SYS} ; Generated ; 22.222 ; 45.000 MHz ;\n; {PIX} ; Generated ; 13.469 ; 74.242424 MHz ;\n; hdmi_fwd ; Generated ; 13.469 ; 74.242424 MHz ;\n'
        +f'; Slow 1100mV 100C Model Fmax Summary ;\n; 47.00 MHz ; 47.00 MHz ; {SYS} ; ;\n'
        +'; Unconstrained Paths Summary ;\n; Unconstrained Clocks ; 0 ; 0 ;\n'
        +'; hps_sys|hps_0|hps_io|border|hps_sdram_inst ;\n; Path ; Operating Condition ; Setup Slack ; Hold Slack ;\n'
        +''.join(f'; {k} ({c} Model) ; {c} Model ; 0.234 ; 0.345 ;\n' for c in CORNERS for k in CHECKS)).encode()
    return rows

def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);kit=d/'kit.zip';tar=d/'evidence.tar.gz';rows=fixture(kit)
        count=0
        def test(r):
            nonlocal count
            count+=1;make_tar(tar,r);x=review(tar,kit)
            assert not x['physical_access_allowed'] and not x['boot_qualified'] and not x['provider_qualified']
            return x
        def reject(r):
            try:test(r)
            except ValueError:return
            raise AssertionError('malformed report accepted')
        x=test(rows);assert x['fit_candidate'] and x['pin_matches']==172 and x['clock_periods_match'] and x['hid_structure_observed'] and x['same_clock_fmax_MHz']=={'Slow 1100mV 100C/'+SYS:47.0}
        assert test(dict(rows,**{REV+'.qsf':rows[REV+'.qsf']+b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"\n'}))['fit_candidate']
        for before,after in ((b'22.222',b'20.000'),(b'13.469',b'13.000'),(SYS.encode(),b'unrelated|PLL_OUTPUT_COUNTER|divclk'),(b'22.222',b'nan')):
            got=test(dict(rows,**{report('sta.rpt'):rows[report('sta.rpt')].replace(before,after,1)}))
            assert not got['clock_periods_match'] and not got['fit_candidate']
        bad=dict(rows,**{report('sta.summary'):rows[report('sta.summary')].replace(b'Slack : 0.123',b'Slack : -0.123',1)})
        assert not test(bad)['fit_candidate']
        bad=dict(rows,**{report('sta.summary'):rows[report('sta.summary')].split(b'Type :',2)[2]})
        assert not test(bad)['timing_complete']
        bad=dict(rows,**{report('sta.rpt'):rows[report('sta.rpt')].replace(b'0.234',b'-0.234',1)})
        assert not test(bad)['fit_candidate']
        bad=dict(rows,**{report('map.rpt'):b'\n'.join(l for l in rows[report('map.rpt')].splitlines() if b'atlas_hid_gate:' not in l)})
        assert not test(bad)['hid_structure_observed'] and not test(bad)['fit_candidate']
        bad=dict(rows);bad.pop(report('pin'))
        assert not test(bad)['pins_match']
        bad=dict(rows,**{'final-source.exit-code':b'1\n','final-source.log':b'changed\n'})
        assert not test(bad)['integrity_ok']
        fail={k:v for k,v in rows.items() if not (k.startswith(('fit.','sta.')) or k.startswith(OUTPUT+'/'))}
        fail.update({'map.exit-code':b'1\n','map.log':b'Error: Quartus Prime Analysis & Synthesis was unsuccessful. 1 error, 0 warnings\n'})
        for k in ('post-map-source.log','post-map-source.exit-code','retention.json','retention.exit-code'):fail.pop(k)
        assert not test(fail)['map_success']
        failed_fit={k:v for k,v in rows.items() if not (k.startswith('sta.') or k.startswith(OUTPUT+'/'+REV+'.sta.'))}
        failed_fit.update({'fit.exit-code':b'2\n','fit.log':b'Error: Quartus Prime Fitter was unsuccessful. 1 error, 1 warning\n',report('fit.summary'):rows[report('fit.summary')].replace(b'Successful',b'Failed')})
        assert not test(failed_fit)['fit_success']
        bad=dict(rows);bad.pop(report('map.rpt'));reject(bad)
        bad=dict(rows);bad.pop(report('map.summary'));reject(bad)
        for k,v in ((REV+'.qsf',b'changed'),('SOURCE-SHA256SUMS',b'changed'),('qmr3.bin',b'changed'),('source-profile.json',b'{}'),
                    ('map-review.json',b'{}'),('retention.json',b'{}'),('map.log',b'no completion'),('post-map-source.log',b'wrong'),
                    ('sta.log',b'no completion'),('fit.exit-code',b'9\n'),('file.sof',b'never'),('../bad',b'never'),
                    (report('sta.rpt'),rows[report('sta.rpt')]+f'; {SYS} ; Generated ; 22.222 ; 45.000 MHz ;\n'.encode())):
            reject(dict(rows,**{k:v}))
        print(f'PASS Document45 AFSM5 synthetic evidence scenarios: {count}; no vendor/physical release')

if __name__=='__main__':main()

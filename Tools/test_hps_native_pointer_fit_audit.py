#!/usr/bin/env python3
"""Native pointer fit report parser tests (synthetic evidence only)."""
import csv,hashlib,json,re,subprocess,sys,tempfile,zipfile
from pathlib import Path
from test_hps_ddr_fit_audit import fixture,CORNERS

ROOT=Path(__file__).resolve().parents[1]
REV='atlas_hps_native_pointer_fit'
PIX='native_pixel:pll|ip~PLL_OUTPUT_COUNTER|divclk'
AUD='av:pll|ip~PLL_OUTPUT_COUNTER|divclk'
PVCO='native_pixel:pll|ip~FRACTIONAL_PLL|vcoph[0]'
AVCO='av:pll|ip~FRACTIONAL_PLL|vcoph[0]'
MANIFEST=ROOT/'Hardware/hps_ddr_board/full_board_fpga_pin_manifest.csv'

def make_fixture(dest,defect=None):
    base=dest.parent/'base.zip'
    fixture(base,'native')
    with zipfile.ZipFile(base) as z:
        files={Path(i.filename).name.replace('hps_ddr_diag',REV):z.read(i) for i in z.infolist()}
    for name in files:
        if not name.endswith('.sof'):
            files[name]=files[name].replace(b'hps_ddr_diag',REV.encode()).replace(b'atlas_hps_ddr_board_diag_top',b'atlas_hps_ddr_board_top')
    pin=b'\n'.join(l for l in files[REV+'.pin'].splitlines() if l.strip().startswith(b'HPS_'))+b'\n'
    for r in csv.DictReader(MANIFEST.open()):
        n=r['port']; direction='bidir' if r['direction']=='inout' else r['direction']
        if defect=='missing_pin' and n=='HDMI_MCLK':continue
        pin+=f"{n} : {r['pin'][4:]} : {direction} : {r['io_standard']} : : 3A : Y\n".encode()
    if defect=='unexpected_active_pin':pin+=b'UNEXPECTED_GPIO : Y12 : output : 3.3-V LVTTL : : 3A : Y\n'
    files[REV+'.pin']=pin
    ddr=files[REV+'.sta.rpt'].decode().split('; hps_sys|',1)[1]
    ddr='; hps_sys|'+ddr
    def row(name,kind,period,mhz,rise,fall,invert,master):
        return f'; {name} ; {kind} ; {period} ; {mhz} MHz ; {rise} ; {fall} ; 50 ; 1 ; 1 ; 0 ; 0 ; 0 ; 0 ; {invert} ; {master} ; fixture ;\n'
    clocks={
        'sys_clk':row('sys_clk','Base','20.000','50.0','0.0','10.0','false',''),
        PVCO:row(PVCO,'Generated','1.224','816.993','0.0','0.612','false','sys_clk'),
        AVCO:row(AVCO,'Generated','1.628','614.25','0.0','0.814','false','sys_clk'),
        PIX:row(PIX,'Generated','13.469','74.242','0.0','6.7345','false',PVCO),
        AUD:row(AUD,'Generated','81.380','12.288','0.0','40.690','false',AVCO),
        'hdmi_fwd':row('hdmi_fwd','Generated','13.469','74.242','6.7345','13.469','true',PIX),
        'hdmi_audio_mclk':row('hdmi_audio_mclk','Generated','81.380','12.288','0.0','40.690','false',AUD),
        'hdmi_audio_sclk':row('hdmi_audio_sclk','Generated','325.520','3.072','81.380','244.140','false',AUD)}
    if defect=='missing_audio':del clocks[AUD]
    if defect=='missing_audio_sclk':del clocks['hdmi_audio_sclk']
    if defect=='rounded_mhz':clocks[AUD]=clocks[AUD].replace('12.288 MHz','12.29 MHz')
    if defect=='inconsistent_mhz':clocks[AUD]=clocks[AUD].replace('12.288 MHz','12.31 MHz')
    if defect=='wrong_audio_rate':clocks[AUD]=clocks[AUD].replace('81.380 ; 12.288','80.000 ; 12.500')
    if defect=='wrong_sclk_rate':clocks['hdmi_audio_sclk']=clocks['hdmi_audio_sclk'].replace('325.520 ; 3.072','162.760 ; 6.144')
    if defect=='wrong_video_master':clocks['hdmi_fwd']=clocks['hdmi_fwd'].replace(PIX,AUD)
    if defect=='wrong_video_inversion':clocks['hdmi_fwd']=clocks['hdmi_fwd'].replace('true','false')
    if defect=='wrong_audio_master':clocks[AUD]=clocks[AUD].replace(AVCO,PVCO)
    if defect=='wrong_audio_waveform':clocks[AUD]=clocks[AUD].replace('40.690','30.690')
    if defect=='duplicate_audio':clocks['alias']=clocks[AUD].replace(AUD,'av:other~PLL_OUTPUT_COUNTER|divclk')
    files[REV+'.sta.rpt']=(''.join(clocks.values())+('' if defect=='no_same_build_ddr' else ddr)).encode()
    rows=[]
    relevant=('sys_clk',PIX,AUD,'hdmi_fwd','hdmi_audio_mclk','hdmi_audio_sclk')
    for c in CORNERS:
        for k,domains in [('Setup',relevant),('Hold',relevant),('Recovery',relevant[:3]),('Removal',relevant[:3]),('Minimum Pulse Width',relevant[:3])]:
            for n in domains:
                if defect=='missing_audio_hold' and c==CORNERS[0] and n=='hdmi_audio_sclk' and k=='Hold':continue
                s='-0.111' if defect=='negative_audio_hold' and n==AUD and k=='Hold' else '0.111'
                rows.append(f"Type : {c} Model {k} '{n}'\nSlack : {s}\nTNS : 0.000\n")
    files[REV+'.sta.summary']='\n'.join(rows).encode()
    if defect=='wrong_revision':files[REV+'.fit.summary']=files[REV+'.fit.summary'].replace(REV.encode(),b'atlas_hps_native_fit')
    receipt={'status':'protected_generated_metadata_review_only','mailbox_abi':'1.1',
             'native_data_width':256,'native_address_units':'words','native_debug_masters':0,
             'physical_access_allowed':False,'span_bytes':128,'candidate_physical_base':'0xFF209000',
             'metadata_sha256':'1'*64,'generated_hdl_sha256':'2'*64,
             'custom_source_sha256':{n:hashlib.sha256((ROOT/'Hardware'/rel/n).read_bytes()).hexdigest()
                 for rel,names in [('hps_extended',('atlas_hps_avalon_agent.sv','atlas_hps_avalon_agent_pointer.sv')),
                                   ('',('atlas_hps_ddr_guard.sv','atlas_hps_ddr_backend.sv'))]
                 for n in names}}
    if defect=='stale_qsys_source':receipt['custom_source_sha256']['atlas_hps_ddr_guard.sv']='0'*64
    if defect=='wrong_abi':receipt['mailbox_abi']='1.0'
    if defect=='wrong_ddr_width':receipt['native_data_width']=128
    if defect=='wrong_mailbox_span':receipt['span_bytes']=128*1024*1024
    if defect=='wrong_mailbox_base':receipt['candidate_physical_base']='0xFF208000'
    if defect=='unsafe_receipt':receipt['physical_access_allowed']=True
    with zipfile.ZipFile(dest,'w') as z:
        if defect!='missing_qsys_receipt':z.writestr('qsys-review.json',json.dumps(receipt))
        for name,b in files.items():
            folder='old_build/' if defect=='mixed_reports' and name.endswith('.sta.summary') else 'output_files_HPS_NATIVE_POINTER/'
            z.writestr(folder+name,b)
        z.writestr('pll/atlas_text_pixel_pll.qip','synthetic pixel QIP')
        if defect!='missing_audio_qip':z.writestr('pll/atlas_audio_pll.qip','synthetic audio QIP')
        if defect=='duplicate_report':z.writestr('old/'+REV+'.fit.summary',files[REV+'.fit.summary'])

def main():
    cases=[None,'rounded_mhz','inconsistent_mhz','missing_audio','missing_audio_sclk','wrong_audio_rate','wrong_sclk_rate',
           'wrong_video_master','wrong_video_inversion','wrong_audio_master','wrong_audio_waveform',
           'duplicate_audio','missing_audio_hold','negative_audio_hold','no_same_build_ddr',
           'missing_pin','unexpected_active_pin','mixed_reports','wrong_revision','missing_audio_qip','duplicate_report',
           'missing_qsys_receipt','stale_qsys_source','wrong_abi','wrong_ddr_width','unsafe_receipt','wrong_mailbox_span','wrong_mailbox_base']
    with tempfile.TemporaryDirectory() as d:
        dest=Path(d)/'native.zip'
        for case in cases:
            make_fixture(dest,case)
            r=subprocess.run([sys.executable,str(ROOT/'Tools/audit_hps_ddr_fit.py'),str(dest),'--native-pointer'],capture_output=True,text=True)
            assert (r.returncode==0)==(case in (None,'rounded_mhz')),(case,r.stdout,r.stderr)
            if case in (None,'rounded_mhz'):
                result=json.loads(r.stdout)
                assert result['revision']==REV and result['fpga_pins']==52 and result['hps_pins']==120
                assert result['pixel_clock_name']==PIX and result['audio_clock_name']==AUD
                assert abs(result['audio_sample_hz']-48000)<1 and result['hps_margin_rows']==32
                assert result['physical_access_allowed'] is False and result['requires_ignored_assignments_and_unconstrained_paths_review']
            else:assert 'FAIL:' in r.stderr,(case,r.stderr)
    print(f'PASS {len(cases)} synthetic native pointer fit report cases')

if __name__=='__main__':main()

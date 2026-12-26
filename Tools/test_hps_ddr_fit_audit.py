#!/usr/bin/env python3
"""Synthetic HPS/FPGA report fixture; never a board fit."""
from pathlib import Path
import tempfile,subprocess,sys,zipfile,re,json,csv
ROOT=Path(__file__).resolve().parents[1]
QSF=ROOT/'Hardware/hps_ddr_selftest/hps_ddr_diag.qsf'
PIN=ROOT/'Hardware/stage_a/output_files/hack.pin'
MARGIN=ROOT/'Hardware/stage_a/hps_sdram_p0_summary.csv'
TOOL=ROOT/'Tools/audit_hps_ddr_fit.py'
REV='hps_ddr_diag'
CORNERS=('Slow 1100mV 100C','Slow 1100mV -40C','Fast 1100mV 100C','Fast 1100mV -40C')

def fixture(path,defect=None):
    p=REV+'.';files={p+'map.summary':f'Analysis & Synthesis Status : Successful - fixture\nRevision Name : {REV}\nTop-level Entity Name : atlas_hps_ddr_board_diag_top\n',p+'fit.summary':f'Fitter Status : Successful - fixture\nRevision Name : {REV}\nTop-level Entity Name : atlas_hps_ddr_board_diag_top\nDevice : 5CSEBA6U23I7\nTiming Models : Final\n',p+'asm.rpt':f'; Assembler Status ; Successful - fixture ;\n; Revision Name ; {REV} ;\n',p+'sof':b'synthetic mock only'}
    rows=[]
    for c in CORNERS:
        for kind,names in [('Setup',('sys_clk','clk_25','hdmi_fwd')),('Hold',('sys_clk','clk_25','hdmi_fwd')),('Recovery',('sys_clk','clk_25')),('Removal',('sys_clk','clk_25')),('Minimum Pulse Width',('sys_clk','clk_25'))]:
            for n in names:rows.append(f"Type : {c} Model {kind} '{n}'\nSlack : 0.111\nTNS : 0.000\n")
    files[p+'sta.summary']='\n'.join(rows)
    files[p+'sta.rpt']='; Clock Name ; Type ; Period ; Frequency ;\n; sys_clk ; Base ; 20.000 ; 50.0 MHz ;\n; clk_25 ; Generated ; 40.000 ; 25.0 MHz ;\n; hdmi_fwd ; Generated ; 40.000 ; 25.0 MHz ;\n'
    pin=[]
    for line in PIN.read_text().splitlines():
        x=[v.strip() for v in line.split(':')]
        if len(x)>4 and x[0].startswith('HPS_') and x[2] and x[3]:pin.append(line+'\n')
    for ball,name in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',QSF.read_text(),re.M):
        direction='input' if name in ('CLOCK_50','KEY[0]') else 'bidir' if name.startswith('HDMI_I2C_') else 'output'
        pin.append(f'{name} : {ball} : {direction} : 3.3-V LVTTL : : 3A : Y\n')
    files[p+'pin']=''.join(pin);files['hps_sdram_p0_summary.csv']=MARGIN.read_text()
    if defect in ('native','native_missing_corner','native_negative','native_duplicate','native_wrong_instance','native_csv_conflict'):
        source=list(csv.DictReader(MARGIN.read_text().splitlines()[1:],skipinitialspace=True))
        native=''
        for corner in CORNERS:
            native+='; hps_sys|hps_0|hps_io|border|hps_sdram_inst ;\n; Path ; Operating Condition ; Setup Slack ; Hold Slack ;\n'
            for row in source:
                if not row['Path'].endswith(f'({corner} Model)'):continue
                native+=f"; {row['Path']} ; {corner} Model ; {row['Setup Margin']} ; {row['Hold Margin']} ;\n"
        if defect=='native_missing_corner':native=native[:native.rfind('; Write (')]
        if defect=='native_negative':native=native.replace('; 0.537 ;','; -0.537 ;',1)
        if defect=='native_duplicate':native+=native
        if defect=='native_wrong_instance':native=native.replace('hps_sys|hps_0|hps_io|border|hps_sdram_inst','other|hps_sdram_inst')
        files[p+'sta.rpt']+=native
        if defect!='native_csv_conflict':del files['hps_sdram_p0_summary.csv']
        else:files['hps_sdram_p0_summary.csv']=files['hps_sdram_p0_summary.csv'].replace('0.537,0.503','0.437,0.503')
    if defect=='wrong_revision':files[p+'fit.summary']=files[p+'fit.summary'].replace(REV,'wrong_project')
    if defect=='bad_fit':files[p+'fit.summary']=files[p+'fit.summary'].replace('Successful','Failed')
    if defect=='bad_clock':files[p+'sta.rpt']=files[p+'sta.rpt'].replace('50.0 MHz','25.0 MHz')
    if defect=='missing_corner':files[p+'sta.summary']='\n'.join(rows[:-1])
    if defect=='negative_timing':files[p+'sta.summary']=files[p+'sta.summary'].replace('0.111','-0.111',1)
    if defect=='wrong_pin':files[p+'pin']=files[p+'pin'].replace('CLOCK_50 : V11','CLOCK_50 : T8')
    if defect=='wrong_hps_pin':files[p+'pin']=files[p+'pin'].replace('HPS_ENET_RX_DATA[3]          : A9','HPS_ENET_RX_DATA[3]          : A10')
    if defect=='wrong_hps_standard':files[p+'pin']=files[p+'pin'].replace('SSTL-15 Class I','2.5 V',1)
    if defect=='bad_hps_margin':files['hps_sdram_p0_summary.csv']=files['hps_sdram_p0_summary.csv'].replace('0.537,0.503','-0.001,0.503',1)
    if defect=='missing_hps_margin':del files['hps_sdram_p0_summary.csv']
    if defect=='missing_sof':del files[p+'sof']
    with zipfile.ZipFile(path,'w') as z:
        for n,b in files.items():z.writestr('output/'+n,b)
        if defect=='duplicate':z.writestr('other/'+p+'fit.summary',files[p+'fit.summary'])

def main():
    cases=[None,'wrong_revision','bad_fit','bad_clock','missing_corner','negative_timing','wrong_pin','wrong_hps_pin','wrong_hps_standard','bad_hps_margin','missing_hps_margin','missing_sof','duplicate','native','native_missing_corner','native_negative','native_duplicate','native_wrong_instance','native_csv_conflict']
    with tempfile.TemporaryDirectory() as d:
        z=Path(d)/'fixture.zip'
        for case in cases:
            fixture(z,case);r=subprocess.run([sys.executable,str(TOOL),str(z)],capture_output=True,text=True)
            assert (r.returncode==0)==(case in (None,'native')),(case,r.stdout,r.stderr)
            if case in (None,'native'):
                x=json.loads(r.stdout);assert x['hps_pins']==120 and x['fpga_pins']==38 and x['hps_margin_rows']==32 and x['physical_access_allowed'] is False
            else:assert 'FAIL' in r.stderr,(case,r.stderr)
    print(f'PASS HPS DDR fit report gate {len(cases)} synthetic fixtures')
if __name__=='__main__':main()

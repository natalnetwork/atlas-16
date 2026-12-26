#!/usr/bin/env python3
"""Synthetic Quartus output examples; never claim they are physical reports."""
from pathlib import Path
import subprocess,sys,tempfile,zipfile,re,json
ROOT=Path(__file__).resolve().parents[1]
QSF=ROOT/'Hardware/sdram_selftest/xsd_full_diag.qsf'
AUDIT=ROOT/'Tools/audit_xsd_report.py'
CORNERS=('Slow 1100mV 100C','Slow 1100mV -40C','Fast 1100mV 100C','Fast 1100mV -40C')
CLOCKS=('sys_clk','clk_25','sdram_clk','hdmi_fwd')

def fixture(path, mhz=25, defect=None):
    rev='xsd_full_diag_25' if mhz==25 else 'xsd_full_diag'
    p=rev+'.'
    files={p+'map.summary':f'Analysis & Synthesis Status : Successful - fixture\nRevision Name : {rev}\nTop-level Entity Name : atlas_xsd_full_diag_top\nTotal pins : 74\n',
           p+'fit.summary':f'Fitter Status : Successful - fixture\nRevision Name : {rev}\nTop-level Entity Name : atlas_xsd_full_diag_top\nDevice : 5CSEBA6U23I7\nTiming Models : Final\nTotal pins : 74 / 314 ( 24 % )\n',
           p+'asm.rpt':f'; Assembler Status ; Successful - fixture ;\n; Revision Name ; {rev} ;\n',
           p+'sof':b'synthetic fixture only; not a bitstream'}
    rows=[]
    for c in CORNERS:
        for kind,domains in [('Setup',CLOCKS),('Hold',CLOCKS),('Recovery',CLOCKS[:2]),('Removal',CLOCKS[:2]),('Minimum Pulse Width',CLOCKS[:2])]:
            for d in domains:rows.append(f"Type : {c} Model {kind} '{d}'\nSlack : 0.125\nTNS : 0.000\n")
    if defect=='missing_timing':rows.pop()
    if defect=='bad_timing':rows[0]=rows[0].replace('0.125','-0.125')
    if defect=='bad_tns':rows[0]=rows[0].replace('0.000','-0.020')
    files[p+'sta.summary']='\n'.join(rows)
    files[p+'sta.rpt']='; Clock Name ; Type ; Period ; Frequency ;\n'+''.join(f'; {d} ; {"Base" if d=="sys_clk" else "Generated"} ; {20 if d=="sys_clk" or d=="sdram_clk" and mhz==50 else 40}.000 ; {50 if d=="sys_clk" or d=="sdram_clk" and mhz==50 else 25}.0 MHz ;\n' for d in CLOCKS)
    if defect=='wrong_clock':files[p+'sta.rpt']=files[p+'sta.rpt'].replace('; sdram_clk ; Generated ; 40.000 ; 25.0 MHz','; sdram_clk ; Generated ; 20.000 ; 50.0 MHz')
    pins=[]
    for pin,name in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',QSF.read_text(),re.M):
        direction='bidir' if name.startswith(('SDRAM_DQ[','HDMI_I2C_')) else 'input' if name in ('CLOCK_50','KEY[0]') else 'output'
        pins.append(f'{name} : {pin} : {direction} : 3.3-V LVTTL : : 3A : Y\n')
    files[p+'pin']=''.join(pins)
    if defect=='wrong_pin':files[p+'pin']=files[p+'pin'].replace('CLOCK_50 : V11','CLOCK_50 : W11')
    if defect=='wrong_io':files[p+'pin']=files[p+'pin'].replace('3.3-V LVTTL','2.5 V',1)
    if defect=='wrong_dir':files[p+'pin']=files[p+'pin'].replace('SDRAM_DQ[0] : V12 : bidir','SDRAM_DQ[0] : V12 : output')
    if defect=='missing_pin':files[p+'pin']='\n'.join(pins[1:])
    if defect=='wrong_revision':files[p+'fit.summary']=files[p+'fit.summary'].replace(rev,'xsd_full_diag')
    if defect=='missing_sof':del files[p+'sof']
    with zipfile.ZipFile(path,'w') as z:
        for name,value in files.items():z.writestr(('other/' if defect=='mixed_project' and name.endswith('.sof') else 'output/')+name,value)
        if defect=='ambiguous':z.writestr('other/'+p+'fit.summary',files[p+'fit.summary'])

def main():
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);count=0
        for mhz,defect,expected in [(25,None,True),(50,None,True),(25,'wrong_clock',False),(25,'wrong_revision',False),(25,'bad_timing',False),(25,'bad_tns',False),(25,'missing_timing',False),(25,'wrong_pin',False),(25,'wrong_io',False),(25,'wrong_dir',False),(25,'missing_pin',False),(25,'missing_sof',False),(25,'ambiguous',False),(25,'mixed_project',False),(50,'old_project',False)]:
            file=d/'fixture.zip';fixture(file,mhz,defect)
            result=subprocess.run([sys.executable,str(AUDIT),str(file),'--mhz',str(25 if defect=='old_project' else mhz)],capture_output=True,text=True)
            assert (result.returncode==0)==expected,(defect,result.stdout,result.stderr)
            if expected:
                output=json.loads(result.stdout);assert output['clock_mhz']==mhz and output['pins']==74 and output['timing_checks']==56 and output['physical_ram_pass'] is False
            else:assert 'FAIL' in result.stderr,(defect,result.stderr)
            count+=1
        print(f'PASS report gate {count} synthetic fixture cases')
if __name__=='__main__':main()

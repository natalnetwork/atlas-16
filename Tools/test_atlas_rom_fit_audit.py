#!/usr/bin/env python3
"""Synthetic ROM standalone fit report gate cases; never physical reports."""
from pathlib import Path
import tempfile,subprocess,re,sys,zipfile,json
from audit_atlas_rom_fit import QSF,REV,TOP,RATES,CORNERS
ROOT=Path(__file__).resolve().parents[1]
def fixture(path,defect=None):
    f={}
    f['map.summary']=f'Analysis & Synthesis Status : Successful - fixture\nRevision Name : {REV}\nTop-level Entity Name : {TOP}\n'
    f['fit.summary']=f'Fitter Status : Successful - fixture\nRevision Name : {REV}\nTop-level Entity Name : {TOP}\nDevice : 5CSEBA6U23I7\nTiming Models : Final\n'
    f['asm.rpt']=f'; Assembler Status ; Successful - fixture ;\n; Revision Name ; {REV} ;\n'
    f['sof']=b'not a real programming file'
    rows=[]
    for c in CORNERS:
        for kind,names in [('Setup',tuple(RATES)),('Hold',tuple(RATES)),('Recovery',('clk_50','clk_25')),('Removal',('clk_50','clk_25')),('Minimum Pulse Width',('clk_50','clk_25'))]:
            for n in names:rows.append(f"Type : {c} Model {kind} '{n}'\nSlack : 0.111\nTNS : 0.000\n")
    f['sta.summary']='\n'.join(rows)
    f['sta.rpt']='; Clock Name ; Type ; Period ; Frequency ;\n; clk_50 ; Base ; 20.000 ; 50.0 MHz ;\n; clk_25 ; Generated ; 40.000 ; 25.0 MHz ;\n; hdmi_fwd ; Generated ; 40.000 ; 25.0 MHz ;\n'
    pins=[]
    for b,n in re.findall(r'^set_location_assignment PIN_(\w+) -to (\S+)$',QSF.read_text(),re.M):
        direction='input' if n in ('CLOCK_50','KEY[0]','KEY[1]','SW[0]') else 'bidir' if n.startswith('HDMI_I2C_') else 'output'
        pins.append(f'{n} : {b} : {direction} : 3.3-V LVTTL : : 3A : Y\n')
    f['pin']=''.join(pins)
    if defect=='wrong_revision':f['fit.summary']=f['fit.summary'].replace(REV,'wrong')
    if defect=='negative':f['sta.summary']=f['sta.summary'].replace('0.111','-0.111',1)
    if defect=='missing_corner':f['sta.summary']='\n'.join(rows[:-1])
    if defect=='bad_clock':f['sta.rpt']=f['sta.rpt'].replace('50.0 MHz','25.0 MHz')
    if defect=='bad_pin':f['pin']=f['pin'].replace('KEY[1] : AH16','KEY[1] : Y24')
    if defect=='unexpected':f['pin']+='SDRAM_CLK : Y12 : output : 3.3-V LVTTL : : 3A : Y\n'
    if defect=='missing_pin':f['pin']=f['pin'].replace(pins[-1],'')
    if defect=='missing_sof':del f['sof']
    with zipfile.ZipFile(path,'w') as z:
        for name,data in f.items():z.writestr('output_files_ROM/'+REV+'.'+name,data)
        if defect=='duplicate':z.writestr('other/'+REV+'.sof',f['sof'])
def main():
    cases=(None,'wrong_revision','negative','missing_corner','bad_clock','bad_pin','unexpected','missing_pin','missing_sof','duplicate')
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'fixture.zip'
        for case in cases:
            fixture(path,case)
            r=subprocess.run([sys.executable,str(ROOT/'Tools/audit_atlas_rom_fit.py'),str(path)],capture_output=True,text=True)
            assert (r.returncode==0)==(case is None),(case,r.stdout,r.stderr)
            if case is None:
                j=json.loads(r.stdout);assert j['fpga_pins']==40 and j['physical_access_allowed'] is False
    print('PASS ten synthetic ROM fit report gate cases')
if __name__=='__main__':main()

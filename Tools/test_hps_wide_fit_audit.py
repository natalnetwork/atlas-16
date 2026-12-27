#!/usr/bin/env python3
"""Synthetic wide full-fit evidence, not a claim about physical timing."""
from pathlib import Path
import tempfile,subprocess,sys,zipfile,json,csv,re
from test_hps_ddr_fit_audit import fixture
ROOT=Path(__file__).resolve().parents[1]
TOOL=ROOT/'Tools/audit_hps_ddr_fit.py'
MANIFEST=ROOT/'Hardware/hps_ddr_board/full_board_fpga_pin_manifest.csv'
CLOCK='wide_pixel:pll|atlas_pixel_pll:ip|outclk0'

def main():
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);diag=d/'diag.zip';fixture(diag,'native')
        with zipfile.ZipFile(diag) as z:base={i.filename:z.read(i) for i in z.infolist()}
        for defect in (None,'legacy_rate','wrong_forwarded_rate','missing_pll','duplicate_pll','negative_timing','incomplete_corner','wrong_revision','missing_pin'):
            dest=d/'wide.zip'
            with zipfile.ZipFile(dest,'w') as z:
                for name,data in base.items():
                    name=name.replace('hps_ddr_diag','atlas_hps_wide_fit')
                    if not name.endswith('.sof'):
                        data=data.replace(b'hps_ddr_diag',b'atlas_hps_wide_fit').replace(b'atlas_hps_ddr_board_diag_top',b'atlas_hps_ddr_board_top').replace(b'clk_25',CLOCK.encode())
                    if name.endswith('.pin'):
                        data=b'\n'.join(l for l in data.splitlines() if l.strip().startswith(b'HPS_'))+b'\n'
                        for r in csv.DictReader(MANIFEST.open()):
                            n=r['port'];ball=r['pin'][4:];direction='bidir' if r['direction']=='inout' else r['direction']
                            if defect=='missing_pin' and n=='HDMI_I2S0':continue
                            data+=f"{n} : {ball} : {direction} : {r['io_standard']} : : 3A : Y\n".encode()
                    if name.endswith('.sta.rpt'):
                        lines=[]
                        for l in data.splitlines():
                            if CLOCK.encode() in l:
                                if defect=='missing_pll':continue
                                if defect!='legacy_rate':l=l.replace(b'40.000',b'37.037').replace(b'25.0 MHz',b'27.0 MHz')
                                if defect=='duplicate_pll':lines.append(l.replace(b'outclk0',b'outclk1'))
                            elif b'hdmi_fwd' in l and defect!='wrong_forwarded_rate':
                                l=l.replace(b'40.000',b'37.037').replace(b'25.0 MHz',b'27.0 MHz')
                            lines.append(l)
                        data=b'\n'.join(lines)+b'\n'
                    if defect=='negative_timing' and name.endswith('.sta.summary'):data=data.replace(b'0.111',b'-0.111',1)
                    if defect=='incomplete_corner' and name.endswith('.sta.summary'):
                        data=re.sub(rb"Type[^\n]*Setup '[^']+'\nSlack[^\n]*\nTNS[^\n]*\n",b'',data,count=1)
                    if defect=='wrong_revision' and name.endswith('.fit.summary'):data=data.replace(b'atlas_hps_wide_fit',b'atlas_hps_full_fit')
                    z.writestr(name,data)
            result=subprocess.run([sys.executable,str(TOOL),str(dest),'--wide'],capture_output=True,text=True)
            assert (result.returncode==0)==(defect is None),(defect,result.stdout,result.stderr)
            if defect is None:
                j=json.loads(result.stdout);assert j['fpga_pins']==52 and j['hps_pins']==120 and j['revision']=='atlas_hps_wide_fit' and j['physical_access_allowed'] is False
                assert j['pixel_clock_name']==CLOCK and j['pixel_clock_mhz']==27
    print('PASS 9 synthetic 720x480 fit report cases')
if __name__=='__main__':main()

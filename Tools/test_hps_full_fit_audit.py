#!/usr/bin/env python3
"""Synthetic full-board report fixture, not a physical fit."""
from pathlib import Path
import tempfile,subprocess,sys,zipfile,json,csv
from test_hps_ddr_fit_audit import fixture
ROOT=Path(__file__).resolve().parents[1]
TOOL=ROOT/'Tools/audit_hps_ddr_fit.py'
MANIFEST=ROOT/'Hardware/hps_ddr_board/full_board_fpga_pin_manifest.csv'
def main():
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);diag=d/'diag.zip';fixture(diag,'native')
        with zipfile.ZipFile(diag) as z:base={i.filename:z.read(i) for i in z.infolist()}
        for defect in (None,'diag_profile','bad_gpio','negative_timing','missing_pin','wrong_revision'):
            dst=d/'full.zip'
            with zipfile.ZipFile(dst,'w') as z:
                for name,data in base.items():
                    if defect!='diag_profile':
                        name=name.replace('hps_ddr_diag','atlas_hps_full_fit')
                        if not name.endswith('.sof'):
                            data=data.replace(b'hps_ddr_diag',b'atlas_hps_full_fit').replace(b'atlas_hps_ddr_board_diag_top',b'atlas_hps_ddr_board_top')
                        if name.endswith('.pin'):
                            data=b'\n'.join(l for l in data.splitlines() if l.strip().startswith(b'HPS_'))+b'\n'
                            for r in csv.DictReader(MANIFEST.open()):
                                n=r['port'];ball=r['pin'][4:];direction='bidir' if r['direction']=='inout' else r['direction']
                                if defect=='bad_gpio' and n=='GPIO_1_UART_TX':ball='T8'
                                if defect=='missing_pin' and n=='HDMI_I2S0':continue
                                data+=f"{n} : {ball} : {direction} : {r['io_standard']} : : 3A : Y\n".encode()
                        if defect=='negative_timing' and name.endswith('.sta.summary'):data=data.replace(b'0.111',b'-0.111',1)
                        if defect=='wrong_revision' and name.endswith('.fit.summary'):data=data.replace(b'atlas_hps_full_fit',b'hps_ddr_diag')
                    z.writestr(name,data)
            result=subprocess.run([sys.executable,str(TOOL),str(dst),'--full'],capture_output=True,text=True)
            assert (result.returncode==0)==(defect is None),(defect,result.stdout,result.stderr)
            if defect is None:
                j=json.loads(result.stdout);assert j['fpga_pins']==52 and j['hps_pins']==120 and j['revision']=='atlas_hps_full_fit' and j['physical_access_allowed'] is False
    print('PASS 6 synthetic full-system report profile cases')
if __name__=='__main__':main()

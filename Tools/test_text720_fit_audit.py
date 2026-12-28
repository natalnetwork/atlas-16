#!/usr/bin/env python3
"""Synthetic fit evidence only, not a physical timing result."""
from pathlib import Path
import tempfile,subprocess,re,sys,zipfile,json
from test_atlas_rom_fit_audit import fixture
ROOT=Path(__file__).resolve().parents[1]
TOP='atlas_text720_diag_top';REV='atlas_text720_diag';PLL='pll|atlas_text_pixel_pll_inst|altera_pll_i|general[0].gpll~PLL_OUTPUT_COUNTER|divclk';VCO='pll|atlas_text_pixel_pll_inst|altera_pll_i|general[0].gpll~FRACTIONAL_PLL|vcoph[0]'
def main():
    cases=(None,'wrong_revision','negative','missing_corner','bad_pll','bad_forward','duplicate_pll','missing_pll','bad_pin','unexpected','missing_pin','unconstrained_clock','unconstrained_hdmi','no_font','missing_rom','missing_pixel_reset','missing_vco','bad_vco','bad_phase','bad_master','no_qip','duplicate','native','native_wrong_font','legacy_wrong_font')
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);base=d/'base.zip';fixture(base)
        with zipfile.ZipFile(base) as z:data0={i.filename:z.read(i) for i in z.infolist()}
        for defect in cases:
            dest=d/'text720.zip'
            with zipfile.ZipFile(dest,'w') as z:
                for name,raw in data0.items():
                    name=name.replace('atlas_rom_diag',REV).replace('output_files_ROM','output_files_TEXT720')
                    data=raw.replace(b'atlas_rom_diag_top',TOP.encode()).replace(b'atlas_rom_diag',REV.encode()).replace(b'clk_50',b'sys_clk').replace(b'clk_25',PLL.encode()).replace(b'KEY[0]',b'KEY0')
                    if name.endswith('.pin') or name.endswith('.sta.rpt'):
                        data=b'\n'.join(l for l in data.splitlines() if b'KEY[1]' not in l and b'SW[0]' not in l)+b'\n'
                    if name.endswith('.sta.rpt'):
                        data=data.replace(b'40.000',b'13.469').replace(b'25.0 MHz',b'74.24 MHz')
                        # Real derived clock table contains the internal VCO as well
                        # as the external divider and inverted HDMI forwarded clock.
                        data=data.replace(f'; {PLL} ; Generated ; 13.469 ; 74.24 MHz ;'.encode(),
                          f'; {PLL} ; Generated ; 13.469 ; 74.24 MHz ; 0.000 ; 6.734 ; 50.00 ; 11 ; 1 ; ; ; ; ; false ; {VCO} ; source ; {{ {PLL} }} ;'.encode())
                        data=data.replace(b'; hdmi_fwd ; Generated ; 13.469 ; 74.24 MHz ;',
                          f'; hdmi_fwd ; Generated ; 13.469 ; 74.24 MHz ; 6.734 ; 13.469 ; ; 1 ; 1 ; ; ; ; ; true ; {PLL} ; {PLL} ; {{ HDMI_TX_CLK }} ;'.encode())
                        data+=f'; {VCO} ; Generated ; 1.224 ; 816.99 MHz ; 0.000 ; 0.612 ; 50.00 ; 6 ; 98 ; ; ; ; ; false ; sys_clk ; source ; {{ {VCO} }} ;\n'.encode()
                        lines=data.splitlines()
                        if defect=='bad_pll':lines=[l.replace(b'74.24 MHz',b'74.00 MHz') if PLL.encode() in l else l for l in lines]
                        if defect=='bad_forward':lines=[l.replace(b'13.469',b'14.000') if b'hdmi_fwd' in l else l for l in lines]
                        if defect=='missing_pll':lines=[l for l in lines if PLL.encode() not in l]
                        if defect=='duplicate_pll':lines+= [l.replace(b'PLL_OUTPUT_COUNTER|divclk',b'PLL_OUTPUT_COUNTER2|divclk') for l in lines if l.startswith(f'; {PLL} ;'.encode())]
                        if defect=='missing_vco':lines=[l for l in lines if not l.startswith(f'; {VCO} ;'.encode())]
                        if defect=='bad_vco':lines=[l.replace(b'816.99 MHz',b'74.24 MHz') if l.startswith(f'; {VCO} ;'.encode()) else l for l in lines]
                        if defect=='bad_phase':lines=[l.replace(b'0.000 ; 6.734',b'1.000 ; 7.734') if l.startswith(f'; {PLL} ;'.encode()) else l for l in lines]
                        if defect=='bad_master':lines=[l.replace(VCO.encode(),b'sys_clk') if l.startswith(f'; {PLL} ;'.encode()) else l for l in lines]
                        data=b'\n'.join(lines)+b'\n'
                        if defect=='unconstrained_clock':data=data.replace(b'Unconstrained Clocks ; 0 ; 0',b'Unconstrained Clocks ; 1 ; 1')
                        if defect=='unconstrained_hdmi':data=data.replace(b'LED[0] ; No output delay',b'HDMI_TX_D[0] ; No output delay')
                    if name.endswith('.map.rpt'):
                        if defect!='no_font':
                            font=b'atlas_native12x21.hex' if defect in ('native','legacy_wrong_font') else b'atlas_text8x14.hex'
                            data+=b'; '+font+b' ; yes ; Auto-Found Hexadecimal (Intel-Format) File ;\n'
                        if defect=='missing_rom':data=data.replace(b'rom_test.hex ; yes',b'rom_test.hex ; no')
                    if name.endswith('.pin'):
                        if defect=='bad_pin':data=data.replace(b'KEY0 : AH17',b'KEY0 : Y24')
                        if defect=='unexpected':data+=b'SDRAM_CLK : Y12 : output : 3.3-V LVTTL : : 3A : Y\n'
                        if defect=='missing_pin':data=b'\n'.join(l for l in data.splitlines() if b'HDMI_TX_D[0]' not in l)+b'\n'
                    if name.endswith('.fit.summary') and defect=='wrong_revision':data=data.replace(REV.encode(),b'wrong')
                    if name.endswith('.sta.summary'):
                        for corner in ('Slow 1100mV 100C','Slow 1100mV -40C','Fast 1100mV 100C','Fast 1100mV -40C'):
                            data+=f"\nType : {corner} Model Minimum Pulse Width '{VCO}'\nSlack : 0.612\nTNS : 0.000\n".encode()
                        if defect=='negative':data=data.replace(b'0.111',b'-0.111',1)
                        if defect=='missing_corner':data=re.sub(rb"Type[^\n]*Setup '[^']+'\nSlack[^\n]*\nTNS[^\n]*\n",b'',data,count=1)
                        if defect=='missing_pixel_reset':data=re.sub(rb"Type[^\n]* Recovery '"+re.escape(PLL.encode())+rb"'\nSlack[^\n]*\nTNS[^\n]*\n",b'',data,count=1)
                    z.writestr(name,data)
                if defect!='no_qip':z.writestr('pll/atlas_text_pixel_pll.qip',b'# synthetic fixture only')
                if defect=='duplicate':z.writestr('other/'+REV+'.sof',b'fixture')
            r=subprocess.run([sys.executable,str(ROOT/'Tools/audit_text720_fit.py'),str(dest)]+(['--native'] if defect in ('native','native_wrong_font') else []),capture_output=True,text=True)
            assert (r.returncode==0)==(defect in (None,'native')),(defect,r.stdout,r.stderr)
            if defect in (None,'native'):
                j=json.loads(r.stdout);assert j['fpga_pins']==38 and j['pixel_clock_mhz']==74.24 and j['physical_access_allowed'] is False
                assert j['profile']==('native720' if defect=='native' else 'scaled854')
    print('PASS 25 synthetic text720 fit evidence cases')
if __name__=='__main__':main()

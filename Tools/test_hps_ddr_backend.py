#!/usr/bin/env python3
"""Check real Stage A F2SDRAM interface metadata and independent RTL bench."""
from pathlib import Path
import subprocess,tempfile,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]

def main():
    hw=ROOT/'Hardware';stage=hw/'stage_a'
    metadata=ET.parse(stage/'hack_hps_sys.sopcinfo').getroot()
    port=metadata.find('.//module[@name="hps_0"]/interface[@name="f2h_sdram0_data"]')
    assert port is not None
    props={p.get('name'):p.findtext('value') for p in port.findall('parameter')}
    assert props['addressUnits']=='WORDS' and props['burstcountUnits']=='WORDS'
    assert props['associatedClock']=='f2h_sdram0_clock' and props['associatedReset']=='h2f_reset'
    assert props['isBigEndian']=='false' and props['bitsPerSymbol']=='8'
    ports={p.findtext('role'):(p.findtext('direction'),int(p.findtext('width'))) for p in port.findall('port')}
    expected={'address':('Input',27),'burstcount':('Input',8),'waitrequest':('Output',1),
              'readdata':('Output',256),'readdatavalid':('Output',1),'read':('Input',1),
              'writedata':('Input',256),'byteenable':('Input',32),'write':('Input',1)}
    assert ports==expected,ports
    qsys=ET.parse(stage/'hack_hps_sys.qsys').getroot()
    assert any(c.get('start')=='f2sdram_only_master.master' and c.get('end')=='hps_0.f2h_sdram0_data' for c in qsys.findall('connection'))
    assert any(c.get('start')=='clk_0.clk' and c.get('end')=='hps_0.f2h_sdram0_clock' for c in qsys.findall('connection'))
    print('PASS checked-in Stage A uses 256-bit F2SDRAM, word addresses and 32 byte enables',flush=True)
    tool=ROOT.parent/'toolchain/iverilog/usr'; lib=tool/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'ddr.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_hps_ddr_backend','-o',str(out),str(hw/'atlas_hps_ddr_backend.sv'),str(hw/'tb_hps_ddr_backend.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(out)],check=True)
        guard=Path(d)/'guard.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_hps_ddr_guard','-o',str(guard),str(hw/'atlas_hps_ddr_backend.sv'),str(hw/'atlas_hps_ddr_guard.sv'),str(hw/'tb_hps_ddr_guard.sv')],check=True)
        subprocess.run([str(tool/'bin/vvp'),'-M',str(lib),str(guard)],check=True)
if __name__=='__main__':main()

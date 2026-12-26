#!/usr/bin/env python3
"""Derive a distinct, ungenerated protected HPS-DDR3 Platform Designer source.

Only the protected component reaches f2h_sdram0_data. Remove debug Avalon
masters (including indirect HPS and raw SDRAM masters); preserve HPS DDR
configuration and extended mailbox. No actual generation or programming.
"""
from pathlib import Path
import argparse,shutil,tempfile,xml.etree.ElementTree as ET
from prepare_extended_hps import derive as derive_extended
ROOT=Path(__file__).resolve().parents[1]

def derive(destination):
    destination=destination.absolute()
    if destination.exists():raise FileExistsError(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='atlas-ddr-source-',dir=destination.parent) as tmp:
        work=Path(tmp)/'profile';derive_extended(work)
        qsys=work/'atlas_extended_hps.qsys';tree=ET.parse(qsys);q=tree.getroot()
        original=ET.tostring(q.find('module[@name="hps_0"]'))
        debug={m.get('name') for m in q.findall('module') if m.get('kind')=='altera_jtag_avalon_master'}
        assert debug=={'f2sdram_only_master','fpga_only_master','hps_only_master'}
        old=[c for c in q.findall('connection') if c.get('end')=='hps_0.f2h_sdram0_data']
        assert len(old)==1 and old[0].get('start')=='f2sdram_only_master.master'
        for m in q.findall('module'):
            if m.get('name') in debug:q.remove(m)
        for c in q.findall('connection'):
            if any((c.get(k) or '').split('.')[0] in debug for k in ('start','end')):q.remove(c)
        for i in q.findall('interface'):
            assert (i.get('internal') or '').split('.')[0] not in debug
        # All security-relevant topology lives in module/connection
        # entries; remove stale GUI layout metadata from the derivative.
        for p in q.findall('parameter'):
            if p.get('name')=='bonusData':q.remove(p)
        module=ET.Element('module',{'name':'ddr_guard','kind':'atlas_hps_ddr_guard','version':'1.0','enabled':'1'})
        # Insert next to the existing extended component before connections.
        index=list(q).index(q.find('connection'));q.insert(index,module)
        interface=ET.Element('interface',{'name':'ddr_ctrl','internal':'ddr_guard.ddr_ctrl','type':'conduit','dir':'end'})
        q.insert(list(q).index(q.find('module')),interface)
        c=ET.SubElement(q,'connection',{'kind':'avalon','version':'25.1','start':'ddr_guard.ddr_master','end':'hps_0.f2h_sdram0_data'})
        for name,value in [('arbitrationPriority','1'),('baseAddress','0x0000'),('defaultConnection','false')]:
            ET.SubElement(c,'parameter',{'name':name,'value':value})
        ET.SubElement(q,'connection',{'kind':'clock','version':'25.1','start':'clk_0.clk','end':'ddr_guard.clock_sink'})
        ET.SubElement(q,'connection',{'kind':'reset','version':'25.1','start':'hps_0.h2f_reset','end':'ddr_guard.reset_sink'})
        assert ET.tostring(q.find('module[@name="hps_0"]'))==original
        assert [c.get('start') for c in q.findall('connection') if c.get('end')=='hps_0.f2h_sdram0_data']==['ddr_guard.ddr_master']
        assert not any(c.get('end')=='hps_0.f2h_axi_slave' for c in q.findall('connection'))
        # Keep original source-only mailbox derivative intact and output a
        # new system name (the Qsys FILENAME placeholder follows filename).
        tree.write(work/'atlas_ddr_hps.qsys',encoding='UTF-8',xml_declaration=True);qsys.unlink()
        for name in ('atlas_hps_ddr_guard.sv','atlas_hps_ddr_backend.sv'):
            shutil.copyfile(ROOT/'Hardware'/name,work/'ip'/name)
        shutil.copyfile(ROOT/'Hardware/hps_extended/atlas_hps_ddr_guard_hw.tcl',work/'ip/atlas_hps_ddr_guard_hw.tcl')
        # Refuse to overwrite any existing user output directory.
        destination.mkdir(exist_ok=False)
        for p in work.iterdir():
            if p.is_dir():shutil.copytree(p,destination/p.name)
            else:shutil.copyfile(p,destination/p.name)
    print('PASS protected HPS DDR source, no raw JTAG Avalon masters (NOT generated)')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);derive(p.parse_args().destination)

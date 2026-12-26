#!/usr/bin/env python3
"""Validate source-only protected DDR Platform Designer derivative."""
from pathlib import Path
import hashlib,subprocess,sys,tempfile,re,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'Hardware/stage_a/hack_hps_sys.qsys'
TOOL=ROOT/'Tools/prepare_hps_ddr.py'

def main():
    before=hashlib.sha256(BASE.read_bytes()).digest()
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'profile'
        subprocess.run([sys.executable,str(TOOL),str(out)],check=True)
        q=ET.parse(out/'atlas_ddr_hps.qsys').getroot();original=ET.parse(BASE).getroot()
        modules={m.get('name'):m for m in q.findall('module')}
        assert modules['ddr_guard'].get('kind')=='atlas_hps_ddr_guard'
        assert not any(m.get('kind')=='altera_jtag_avalon_master' for m in modules.values())
        assert not any('rom_loader' in n for n in modules)
        for name in ('hps_0','clk_0','mm_bridge_0'):
            assert ET.tostring(modules[name])==ET.tostring(original.find(f'module[@name="{name}"]'))
        conns=[(c.get('kind'),c.get('start'),c.get('end')) for c in q.findall('connection')]
        assert [x for x in conns if x[2]=='hps_0.f2h_sdram0_data']==[('avalon','ddr_guard.ddr_master','hps_0.f2h_sdram0_data')]
        assert not any(x[2]=='hps_0.f2h_axi_slave' for x in conns)
        assert [x for x in conns if x[2]=='ddr_guard.reset_sink']==[('reset','hps_0.h2f_reset','ddr_guard.reset_sink')]
        assert [x for x in conns if x[2]=='ddr_guard.clock_sink']==[('clock','clk_0.clk','ddr_guard.clock_sink')]
        assert ('clock','clk_0.clk','hps_0.f2h_sdram0_clock') in conns
        assert ('avalon','mm_bridge_0.m0','extended_mailbox.slave') in conns
        native=q.find('connection[@start="ddr_guard.ddr_master"]');assert native.find('parameter[@name="baseAddress"]').get('value')=='0x0000'
        interfaces={i.get('name'):i.get('internal') for i in q.findall('interface')}
        assert interfaces['ddr_ctrl']=='ddr_guard.ddr_ctrl'
        assert 'hps_0_h2f_reset' not in interfaces
        assert max(i for i,e in enumerate(q) if e.tag=='connection')<min(i for i,e in enumerate(q) if e.tag=='interconnectRequirement')
        assert q.find('parameter[@name="projectName"]').text=='atlas_ddr_hps.qpf'
        assert (out/'atlas_ddr_hps.qpf').exists() and 'IP_SEARCH_PATHS' in (out/'atlas_ddr_hps.qsf').read_text()
        assert interfaces['mailbox_ctrl']=='extended_mailbox.mailbox_ctrl'
        assert 'hps_0.f2h_sdram0_data' not in interfaces.values() and 'hps_0.f2h_axi_slave' not in interfaces.values()
        tcl=(out/'ip/atlas_hps_ddr_guard/atlas_hps_ddr_guard_hw.tcl').read_text()
        assert 'add_interface_port ddr_ctrl port_reset_active port_reset_active Output 1' in tcl
        assert (out/'ip/atlas_hps_avalon_agent/atlas_hps_avalon_agent_hw.tcl').is_file()
        agent_tcl=(out/'ip/atlas_hps_avalon_agent/atlas_hps_avalon_agent_hw.tcl').read_text()
        assert 'ANALYZE_HDL' not in tcl and 'ANALYZE_HDL' not in agent_tcl
        assert 'minimumResponseLatency' not in agent_tcl and 'waitrequestAllowance' not in agent_tcl
        for role,port,direction,width in [('address','av_address','Output',27),('burstcount','av_burstcount','Output',8),('read','av_read','Output',1),('write','av_write','Output',1),('writedata','av_writedata','Output',256),('byteenable','av_byteenable','Output',32),('waitrequest','av_waitrequest','Input',1),('readdata','av_readdata','Input',256),('readdatavalid','av_readdatavalid','Input',1)]:
            assert f'add_interface_port ddr_master {port} {role} {direction} {width}' in tcl,(role,port)
        assert 'ddr_master addressUnits WORDS' in tcl and 'ddr_master burstcountUnits WORDS' in tcl
        assert 'ddr_master associatedReset reset_sink' in tcl
        assert not re.search(r'add_interface_port ddr_ctrl av_',tcl)
        for source in ('atlas_hps_ddr_backend.sv','atlas_hps_ddr_guard.sv'):
            assert (out/'ip/atlas_hps_ddr_guard'/source).read_bytes()==(ROOT/'Hardware'/source).read_bytes()
        assert not (out/'atlas_extended_hps.qsys').exists()
        snapshots={p:p.read_bytes() for p in out.rglob('*') if p.is_file()}
        fail=subprocess.run([sys.executable,str(TOOL),str(out)],capture_output=True,text=True)
        assert fail.returncode!=0 and all(p.read_bytes()==b for p,b in snapshots.items()),'destination overwritten'
    assert hashlib.sha256(BASE.read_bytes()).digest()==before
    print('PASS protected HPS DDR source topology and component contract (NOT generated)')
if __name__=='__main__':main()

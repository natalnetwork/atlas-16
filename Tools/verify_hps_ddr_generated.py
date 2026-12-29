#!/usr/bin/env python3
"""Fail-closed generated HPS-DDR3 metadata + port review; not a hardware test."""
from pathlib import Path
import argparse,sys,json,re,xml.etree.ElementTree as ET
from verify_extended_hps import verify as verify_mailbox,require
MODULE='atlas_ddr_hps'
MASTER={'address':('Output',27),'burstcount':('Output',8),'read':('Output',1),'write':('Output',1),'writedata':('Output',256),'byteenable':('Output',32),'waitrequest':('Input',1),'readdata':('Input',256),'readdatavalid':('Input',1)}
CONTROL={'hps_ready':('input',1),'cfg_verified':('input',1),'enable_request':('input',1),'quiesce_request':('input',1),'cfg_base_line':('input',27),'enabled':('output',1),'quiescent':('output',1),'config_rejected':('output',1),'port_reset_active':('output',1),'req_valid':('input',1),'req_write':('input',1),'req_addr':('input',26),'req_wdata':('input',16),'req_len':('input',6),'req_ready':('output',1),'rsp_valid':('output',1),'rsp_error':('output',1),'rsp_last':('output',1),'rsp_data':('output',16),'rsp_ready':('input',1)}

def check_port(interface,expected,clock,reset):
    require(interface is not None,'missing memory interface')
    props={p.get('name'):p.findtext('value') for p in interface.findall('parameter')}
    require(props.get('addressUnits')=='WORDS' and props.get('burstcountUnits')=='WORDS','wrong Avalon address/burst units')
    require(props.get('associatedClock')==clock and props.get('associatedReset')==reset,'wrong clock/reset association')
    ps=interface.findall('port');actual={p.findtext('role'):(p.findtext('direction'),int(p.findtext('width'))) for p in ps}
    require(len(ps)==len(actual) and actual==expected,'wrong native Avalon port roles/directions/widths')

def review(metadata:Path,hdl:Path,native_pointer=False,module_name=MODULE):
    outcome=verify_mailbox(metadata,hdl,module_name=module_name,native_pointer=native_pointer)
    root=ET.parse(metadata).getroot()
    require(not any(m.get('kind')=='altera_jtag_avalon_master' for m in root.findall('.//module')),'raw JTAG master still generated')
    guard=root.findall('.//module[@name="ddr_guard"]');require(len(guard)==1 and guard[0].get('kind')=='atlas_hps_ddr_guard','missing guarded master')
    native=guard[0].find('interface[@name="ddr_master"]');check_port(native,MASTER,'clock_sink','reset_sink')
    blocks=native.findall('memoryBlock');require(len(blocks)==1,'ambiguous native DDR target map')
    b=blocks[0];require(b.findtext('name')=='hps_0_bridges.f2h_sdram0_data' and int(b.findtext('baseAddress'),0)==0 and int(b.findtext('span'),0)==4294967296,'incorrect native DDR aperture')
    # The 4 GiB native port is not a permission grant; the guard admits
    # only a separately verified 128 MiB region within fitted 1 GiB DDR.
    inverse={role:('Input' if direction=='Output' else 'Output',width) for role,(direction,width) in MASTER.items()}
    for module in ('hps_0','hps_0_bridges'):
        i=root.find(f'.//module[@name="{module}"]/interface[@name="f2h_sdram0_data"]')
        check_port(i,inverse,'f2h_sdram0_clock','h2f_reset')
    cs=root.findall('connection')
    target='hps_0_bridges.f2h_sdram0_data'
    connections=[c for c in cs if c.get('end') in (target,'hps_0.f2h_sdram0_data')]
    require(len(connections)==1 and connections[0].get('start')=='ddr_guard.ddr_master' and connections[0].get('end')==target,'unguarded/ambiguous native DDR connection')
    require(int(connections[0].findtext('parameter[@name="baseAddress"]/value'),0)==0,'incorrect native DDR connection base')
    require(not any(c.get('end') in ('hps_0.f2h_axi_slave','hps_0_bridges.f2h_axi_slave') for c in cs),'indirect raw HPS ingress remains')
    def source_for(end,start):
        links=[c for c in cs if c.get('end')==end];require(len(links)==1 and links[0].get('start')==start,f'wrong/missing clock or reset {end}')
    source_for('ddr_guard.clock_sink','clk_0.clk');source_for('hps_0_bridges.f2h_sdram0_clock','clk_0.clk');source_for('ddr_guard.reset_sink','hps_0_bridges.h2f_reset')
    source=re.sub(r'/\*.*?\*/|//[^\n]*','',hdl.read_text(),flags=re.S)
    top=re.search(r'\bmodule\s+'+re.escape(module_name)+r'\s*\((.*?)\)\s*;',source,re.S);require(top is not None,'generated top header missing')
    ports={}
    for d,hi,lo,n in re.findall(r'\b(input|output|inout)\s+(?:(?:wire|logic|reg)\s+)?(?:\[\s*(\d+)\s*:\s*(\d+)\s*\]\s*)?([A-Za-z_]\w*)',top[1]):
        require(n not in ports,f'duplicate top port {n}');ports[n]=(d,abs(int(hi)-int(lo))+1 if hi else 1)
    actual={n.removeprefix('ddr_ctrl_'):v for n,v in ports.items() if n.startswith('ddr_ctrl_')}
    require(actual==CONTROL,'wrong protected DDR conduit directions/widths')
    require(not any(re.search(r'(?:f2h_sdram0_data|f2h_axi_slave|ddr_master|^av_(?:address|read|write|readdata|writedata|byteenable|burstcount))',n) for n in ports),'raw DDR Avalon signal exported')
    outcome.update({'status':'protected_generated_metadata_review_only','native_data_width':256,'native_address_units':'words','native_debug_masters':0,'physical_access_allowed':False})
    return outcome

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sopcinfo',type=Path);p.add_argument('generated_verilog',type=Path);p.add_argument('--native-pointer',action='store_true');a=p.parse_args()
    try:print(json.dumps(review(a.sopcinfo,a.generated_verilog,a.native_pointer),indent=2))
    except (ValueError,TypeError,OSError,ET.ParseError) as e:sys.exit(f'FAIL: {e}')

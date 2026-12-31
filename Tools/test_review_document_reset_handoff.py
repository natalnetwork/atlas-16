#!/usr/bin/env python3
"""Exercise the strict reset/handoff gate with the actual generated profile.

Supply the independently received and safely extracted source archive; no
Quartus-generated vendor files are checked into the repository or executed.
"""
import argparse, re, xml.etree.ElementTree as ET
from pathlib import Path
from review_document_reset_handoff import review, reset_topology, handoff


def changed(source, pattern, replacement):
    out,n=re.subn(pattern,replacement,source,count=1)
    assert n==1,pattern
    return out


def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);a=p.parse_args()
    root=a.root;gen=root/'atlas_file_document_hps'/'synthesis';sub=gen/'submodules'
    top=(gen/'atlas_file_document_hps.v').read_text()
    xml=(sub/'hps.pre.xml').read_bytes()
    sopc=(root/'atlas_file_document_hps.sopcinfo').read_bytes()
    primitive=(sub/'atlas_file_document_hps_hps_0_fpga_interfaces.sv').read_text()
    result=review(root)
    assert result['status']=='generated_document_reset_handoff_review_only'
    assert result['generated_reset_port_mask']==0x1ff
    assert result['host_and_document_reset_independent'] is False
    assert result['runtime_handoff_verified'] is False
    assert result['physical_access_allowed'] is False
    assert result['generated_files_reviewed']==119
    count=0
    def reject(label,fn):
        nonlocal count
        try:fn()
        except (ValueError,ET.ParseError):count+=1
        else:raise AssertionError('accepted invalid '+label)
    for label,pat,repl in [
        ('lost HPS reset',r'\.reset_in1\s*\(~hps_0_h2f_reset_reset\)',".reset_in1(1'b0)"),
        ('wrong polarity',r'\.reset_in1\s*\(~hps_0_h2f_reset_reset\)', '.reset_in1(hps_0_h2f_reset_reset)'),
        ('wrong reset clock',r'\.clk\s*\(clk_clk\)(?=,\s*//\s*clk\.clk\s*\n\s*\.reset_out)', '.clk(other_clock)'),
        ('asynchronous deassert',r'\.OUTPUT_RESET_SYNC_EDGES\s*\("deassert"\)', '.OUTPUT_RESET_SYNC_EDGES("none")'),
        ('one stage',r'\.SYNC_DEPTH\s*\(2\)', '.SYNC_DEPTH(1)'),
        ('short assertion',r'\.MIN_RST_ASSERTION_TIME\s*\(3\)', '.MIN_RST_ASSERTION_TIME(1)'),
        ('stray driver',r'wire\s+hps_0_h2f_reset_reset;', "wire hps_0_h2f_reset_reset; assign hps_0_h2f_reset_reset=1'b1;"),
        ('admin reset alias',r'\.d_reset\s*\(file_admin_reset\)', '.d_reset(file_adw_reset)'),
        ('ADW reset source',r'\.reset\s*\(rst_controller_002_reset_out_reset\)', '.reset(rst_controller_reset_out_reset)'),
        ('DDR guard reset',r'\.port_rst\s*\(rst_controller_001_reset_out_reset\)', '.port_rst(rst_controller_reset_out_reset)'),
        ('HPS master reset',r'\.hps_0_h2f_lw_axi_master_agent_clk_reset_reset_bridge_in_reset_reset\s*\(rst_controller_001_reset_out_reset\)', '.hps_0_h2f_lw_axi_master_agent_clk_reset_reset_bridge_in_reset_reset(rst_controller_reset_out_reset)'),
        ('fabric service reset',r'\.overlay_ingress_reset_sink_reset_bridge_in_reset_reset\s*\(rst_controller_002_reset_out_reset\)', '.overlay_ingress_reset_sink_reset_bridge_in_reset_reset(rst_controller_reset_out_reset)'),
        ('unexpected reset request',r'\.reset_req_in15\s*\(1\'b0\)', ".reset_req_in15(1'b1)"),
    ]:
        reject(label,lambda pat=pat,repl=repl:reset_topology(changed(top,pat,repl)))
    for n,v in [('COMMAND','0x0'),('READ','0x7'),('WRITE','0x7'),('RESET','0x3fff')]:
        pat=rb"(name='F2SDRAM_"+n.encode()+rb"_PORT_USED' value=')[^']+(')"
        new,k=re.subn(pat,lambda m:m[1]+v.encode()+m[2],xml,count=1);assert k==1
        reject(n,lambda:handoff(new,sopc,primitive))
    reject('duplicate XML',lambda:handoff(xml.replace(b'</fpga_interfaces>',b"<config name='F2SDRAM_RESET_PORT_USED' value='0x1FF'/></fpga_interfaces>"),sopc,primitive))
    reject('DTD',lambda:handoff(b'<!DOCTYPE hps>'+xml,sopc,primitive))
    sopc_edit,k=re.subn(rb'(<parameter name="F2SDRAM_RST_PORT_USED">.*?<value>)0x1FF(</value>)',rb'\g<1>0x1FE\2',sopc,count=1,flags=re.S);assert k==1
    reject('metadata mask mismatch',lambda:handoff(xml,sopc_edit,primitive))
    for label,pat,repl in [
        ('swapped read lane',r'f2h_sdram0_READDATA\[255:192\]', 'f2h_sdram0_READDATA[191:128]'),
        ('swapped write lane',r'f2h_sdram0_WRITEDATA\[255:192\]', 'f2h_sdram0_WRITEDATA[191:128]'),
        ('swapped byte lane',r'f2h_sdram0_BYTEENABLE\[31:24\]', 'f2h_sdram0_BYTEENABLE[23:16]'),
        ('wrong port width',r"12'b000000000011", "12'b000000000010"),
        ('wrong command address',r'f2h_sdram0_ADDRESS\[26:0\]', 'f2h_sdram0_ADDRESS[25:0]'),
        ('wrong read clock',r'\.rd_clk_3\(\{\s*intermediate\[5:5\]', '.rd_clk_3({intermediate[4:4]'),
    ]:
        reject(label,lambda pat=pat,repl=repl:handoff(xml,sopc,changed(primitive,pat,repl)))
    print(f'PASS actual generated document reset and 9-port handoff evidence; {count} changed inputs rejected; no runtime proof')

if __name__=='__main__':main()

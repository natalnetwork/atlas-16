#!/usr/bin/env python3
"""Check the real earlier generated R2 HDL serialization, not the new route."""
import argparse,re,xml.etree.ElementTree as ET
from pathlib import Path
from review_overlay_qsys_files import balanced,instances,hps_binding,iface,port_roles,one,IDENT,qip_references
from verify_hps_ddr_generated import review

def run(metadata,hdl,qip=None):
    # The earlier actual R2 is ABI 1.0; there is no ATB1 ingress in it.
    outcome=review(metadata,hdl,False)
    assert outcome['physical_access_allowed'] is False
    root=ET.parse(metadata).getroot()
    axi=port_roles(iface(root,'hps_0','h2f_lw_axi_master'))
    source=re.sub(r'/\*.*?\*/|//[^\n]*','',hdl.read_text(),flags=re.S)
    h=re.search(r'\bmodule\s+atlas_ddr_hps\s*\(',source);assert h
    header,end=balanced(source,h.end()-1);body=source[end:source.index('endmodule',end)]
    ps={n:(d.capitalize(),abs(int(hi)-int(lo))+1 if hi else 1) for d,hi,lo,n in re.findall(
        r'\b(input|output|inout)\s+(?:(?:wire|logic|reg)\s+)?(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?\s*('+IDENT+r')',header)}
    wires={n:abs(int(hi)-int(lo))+1 if hi else 1 for hi,lo,n in re.findall(
        r'\bwire\s+(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?\s*('+IDENT+r')\s*;',body)}
    ic=one(instances(body,'atlas_ddr_hps_mm_interconnect_0'),'R2 LW interconnect')
    assert ic[0]=='mm_interconnect_0' and ic[2]['clk_0_clk_clk']=='clk_clk'
    hps_reset,agent_reset=hps_binding(body,ps,wires,ic[2],axi,'atlas_ddr_hps')
    assert hps_reset!=agent_reset
    assert not instances(body,'atlas_overlay_register_cdc')
    print(f'PASS actual earlier R2 Standard generated HDL style, {len(axi)} HPS AXI signals and reset controller; no overlay route or physical permission')
    if qip is not None:
        refs=qip_references(qip.read_text())
        print(f'PASS actual R2 QIP syntax, {len(refs)} paths ({len(set(refs))} unique), expected HPS ISW/MISC pairs')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('sopcinfo',type=Path);p.add_argument('verilog',type=Path);p.add_argument('--qip',type=Path);a=p.parse_args();run(a.sopcinfo,a.verilog,a.qip)

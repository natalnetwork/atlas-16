#!/usr/bin/env python3
"""Narrow generated file-window metadata/top-HDL check, fail-closed.
Does not execute Tcl, Qsys, verify complete fabric netlist, bind authority,
map physical addresses, or authorize programming/MMIO.
"""
import argparse,json,re,sys,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_file_qsys import MODULE,INSTANCE,COMPONENT,AFSB,AFGE,SPAN_AFSB,SPAN_AFGE
from review_overlay_qsys_files import (
    metadata_review as overlay_metadata,one,props,port_roles,iface,bounds,map_block,
    MAPS,IDENT,balanced,instances,reset_binding,hps_binding
)
from verify_extended_hps import require
WINDOWS={"afsb":(8,AFSB,SPAN_AFSB),"afge":(5,AFGE,SPAN_AFGE)}
def roles(width):
    return {"address":("Input",width),"read":("Input",1),"write":("Input",1),
            "byteenable":("Input",4),"writedata":("Input",32),"readdata":("Output",32),"waitrequest":("Output",1)}
def invert(r):return {k:("Output" if d=="Input" else "Input",w) for k,(d,w) in r.items()}
def metadata(root):
    axi=overlay_metadata(root)
    component=one(root.findall(f".//module[@name='{INSTANCE}']"),INSTANCE)
    require(component.get("kind")==COMPONENT and len(root.findall(f".//module[@kind='{COMPONENT}']"))==1,"wrong/duplicate file component")
    expected={"clock_sink","reset_sink","afsb","afge","afsb_link","afge_link"}
    require({x.get("name") for x in component.findall("interface")}==expected and len(component.findall("interface"))==len(expected),"unexpected file interfaces")
    clock=iface(root,INSTANCE,"clock_sink");reset=iface(root,INSTANCE,"reset_sink")
    require(clock.get("kind")=="clock_sink" and port_roles(clock)=={"clk":("Input",1)},"wrong file clock")
    require(reset.get("kind")=="reset_sink" and port_roles(reset)=={"reset":("Input",1)} and
            props(reset).get("associatedClock")=="clock_sink" and props(reset).get("synchronousEdges")=="DEASSERT","wrong file reset")
    for bus,(width,offset,span) in WINDOWS.items():
        slave=iface(root,INSTANCE,bus);conduit=iface(root,INSTANCE,bus+"_link")
        require(slave.get("kind")=="avalon_slave" and port_roles(slave)==roles(width),"wrong "+bus+" slave roles")
        require(conduit.get("kind")=="conduit_end" and port_roles(conduit)==invert(roles(width)),"wrong "+bus+" conduit roles")
        expected_props={"associatedClock":"clock_sink","associatedReset":"reset_sink","addressUnits":"WORDS",
                        "addressAlignment":"NATIVE","addressSpan":str(span//4),"bitsPerSymbol":"8","isBigEndian":"false",
                        "maximumPendingReadTransactions":"0","maximumPendingWriteTransactions":"0","readLatency":"0",
                        "readWaitTime":"0","writeWaitTime":"0","holdTime":"0","setupTime":"0"}
        for k,v in expected_props.items():require(props(slave).get(k)==v,"wrong "+bus+" property "+k)
        require(props(slave).get("waitrequestAllowance","0")=="0","nonzero waitrequest allowance")
        require(props(conduit).get("associatedClock")=="clock_sink" and props(conduit).get("associatedReset")=="reset_sink","file conduit clock/reset")
        endpoint=INSTANCE+"."+bus;observed=[]
        for m in root.findall(".//module"):
            for i in m.findall("interface"):
                hits=[b for b in i.findall("memoryBlock") if b.findtext("name")==endpoint]
                if hits:
                    require(len(hits)==1,"duplicate file mapping");observed.append((m.get("name"),i.get("name")))
        require(sorted(observed)==sorted(MAPS),"wrong/aliased file master")
        for mod,name in MAPS:
            i=iface(root,mod,name);base=0;container=None
            if mod.startswith("hps_0_arm"):
                container=map_block(i,"hps_0_bridges.axi_h2f_lw");base,size=bounds(container)
                require(offset+span<=size,"outside LW container")
            entry=map_block(i,endpoint);require(bounds(entry)==(base+offset,span),"wrong file offset/span "+bus)
            for block in i.findall("memoryBlock"):
                if block is entry or block is container:continue
                start,size=bounds(block);require(start+size<=base+offset or start>=base+offset+span,"file window overlap "+str(block.findtext("name")))
    connections=root.findall("connection")
    attached=[c for c in connections if c.get("start","").startswith(INSTANCE+".") or c.get("end","").startswith(INSTANCE+".")]
    expected={("avalon","hps_0_bridges.h2f_lw",INSTANCE+"."+bus) for bus in WINDOWS}
    expected|={("clock","clk_0.clk",INSTANCE+".clock_sink"),("reset","clk_0.clk_reset",INSTANCE+".reset_sink"),("reset","hps_0_bridges.h2f_reset",INSTANCE+".reset_sink")}
    require(len(attached)==len(expected) and {(c.get("kind"),c.get("start"),c.get("end")) for c in attached}==expected,"wrong file topology")
    for bus,(_,offset,_) in WINDOWS.items():
        c=one([c for c in attached if c.get("end")==INSTANCE+"."+bus],bus)
        require(int(c.findtext('parameter[@name="baseAddress"]/value'),0)==offset,"wrong direct file connection offset")
    return axi
SHARED_RESET_PORT="overlay_ingress_reset_sink_reset_bridge_in_reset_reset"
def check_slave_fabric_reset(ip,reset,endpoint_instance,submodules,module_name,fabric,endpoints):
    """Dedicated top reset or actual Quartus 25.1 merged-reset child routes.

    A matching shared top net alone is insufficient: every named translator,
    slave agent and its two FIFOs must receive that clock/reset in the actual
    reviewed fabric HDL. This is intentionally a narrow structural check,
    not proof of AXI completions, full generated logic or timing.
    """
    require(ip.get("clk_0_clk_clk")=="clk_clk","file fabric clock mismatch")
    own=endpoint_instance+"_reset_sink_reset_bridge_in_reset_reset"
    if own in ip:
        require(ip[own]==reset,"file fabric clock/reset mismatch")
        return
    require(ip.get(SHARED_RESET_PORT)==reset and submodules is not None,"file fabric clock/reset mismatch")
    filename=module_name+"_"+fabric
    path=submodules/(filename+".v")
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<10_000_000,"missing/unsafe shared-reset fabric HDL")
    clean=re.sub(r"/\*.*?\*/|//[^\n]*","",path.read_text(),flags=re.S)
    h=one(list(re.finditer(r"\bmodule\s+"+re.escape(filename)+r"\s*\(",clean)),"shared-reset fabric module")
    header,end=balanced(clean,h.end()-1)
    body=clean[end:clean.index("endmodule",end)]
    ps={}
    for d,hi,lo,n in re.findall(r"\b(input|output|inout)\s+(?:(?:wire|logic|reg)\s+)?(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?\s*("+IDENT+r")",header):
        require(n not in ps,"duplicate shared-reset fabric port");ps[n]=(d.capitalize(),abs(int(hi)-int(lo))+1 if hi else 1)
    require(ps.get("clk_0_clk_clk")==("Input",1) and ps.get(SHARED_RESET_PORT)==("Input",1),"wrong shared-reset fabric clock/reset direction")
    required={"altera_merlin_slave_translator":lambda e:e+"_translator",
              "altera_merlin_slave_agent":lambda e:e+"_agent",
              "altera_avalon_sc_fifo":lambda e:e+"_agent_rsp_fifo"}
    def child(kind,name):
        return one([row for row in instances(body,kind) if row[0]==name],name)[2]
    for ep,width in endpoints.items():
        for role,(di,w) in invert(roles(width)).items():
            require(ps.get(ep+"_"+role)==(di,w),"wrong fabric endpoint direction/width "+ep+"."+role)
        for kind,namer in required.items():
            n=namer(ep);ports=child(kind,n)
            require(ports.get("clk")=="clk_0_clk_clk" and ports.get("reset")==SHARED_RESET_PORT,"shared clock/reset child mismatch "+n)
            if kind=="altera_merlin_slave_translator":
                for role in roles(width):require(ports.get("av_"+role)==ep+"_"+role,"wrong fabric translator endpoint "+ep+"."+role)
        ports=child("altera_avalon_sc_fifo",ep+"_agent_rdata_fifo")
        require(ports.get("clk")=="clk_0_clk_clk" and ports.get("reset")==SHARED_RESET_PORT,"shared clock/reset read-data FIFO mismatch "+ep)

def hdl(text,axi,module_name=MODULE,extra_exports=None,submodules=None,extra_endpoints=None):
    source=re.sub(r"/\*.*?\*/|//[^\n]*","",text,flags=re.S)
    h=re.search(r"\bmodule\s+"+re.escape(module_name)+r"\s*\(",source);require(h is not None,"missing generated top")
    header,end=balanced(source,h.end()-1);body=source[end:source.index("endmodule",end)]
    ps={}
    for d,hi,lo,n in re.findall(r"\b(input|output|inout)\s+(?:(?:wire|logic|reg)\s+)?(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?\s*("+IDENT+r")",header):
        require(n not in ps,"duplicate generated port");ps[n]=(d.capitalize(),abs(int(hi)-int(lo))+1 if hi else 1)
    expected={f"file_{bus}_{role}":dw for bus,(width,_,_) in WINDOWS.items() for role,dw in invert(roles(width)).items()}
    if extra_exports:
        require(not set(expected)&set(extra_exports),"duplicate file export contract");expected.update(extra_exports)
    require({n:dw for n,dw in ps.items() if n.startswith("file_")}==expected,"wrong exported file ports")
    windows=one(instances(body,COMPONENT),"file component HDL");require(windows[0]==INSTANCE and not windows[1],"wrong file instance")
    p=windows[2];ports={"h_clk","reset"}|{f"{side}_{bus}_{role}" for bus,(width,_,_) in WINDOWS.items() for role in roles(width) for side in ("h","d")}
    require(set(p)==ports and p["h_clk"]=="clk_clk","wrong file ports or host clock")
    wires={}
    for hi,lo,n in re.findall(r"\bwire\s+(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?\s*("+IDENT+r")\s*;",body):
        require(n not in wires,"duplicate internal wire");wires[n]=abs(int(hi)-int(lo))+1 if hi else 1
    def internal(net,w):require(net not in ps and wires.get(net)==w,"wrong internal file wire "+str(net));return net
    reset=internal(p["reset"],1);icnames=set();nets={}
    for bus,(width,_,_) in WINDOWS.items():
        for role,(_,w) in roles(width).items():
            require(p[f"d_{bus}_{role}"]==f"file_{bus}_{role}","crosswired exported "+bus+" "+role)
            net=internal(p[f"h_{bus}_{role}"],w)
            m=re.fullmatch(r"(mm_interconnect_\d+)_"+INSTANCE+"_"+bus+"_"+role,net)
            require(m is not None,"wrong file-window internal route");icnames.add(m[1]);nets[f"{INSTANCE}_{bus}_{role}"]=net
    require(len(icnames)==1 and len(nets)==len(set(nets.values())),"file windows routing alias")
    icname=next(iter(icnames));ic=one(instances(body,module_name+"_"+icname),"file LW fabric")
    require(ic[0]==icname,"wrong file interconnect instance");ip=ic[2]
    for k,v in nets.items():require(ip.get(k)==v,"wrong interconnect file link "+k)
    endpoints={INSTANCE+"_"+bus:width for bus,(width,_,_) in WINDOWS.items()}
    endpoints["overlay_ingress_slave"]=6
    if extra_exports:endpoints["file_admin_window_slave"]=5
    if extra_endpoints:
        require(not set(endpoints)&set(extra_endpoints),"duplicate endpoint contract")
        endpoints.update(extra_endpoints)
    check_slave_fabric_reset(ip,reset,INSTANCE,submodules,module_name,icname,endpoints)
    hps_reset,_=hps_binding(body,ps,wires,ip,axi,module_name)
    reset_binding(body,reset,{"~reset_reset_n","~"+hps_reset})
    return icname
def review(meta:Path,verilog:Path):
    require(meta.is_file() and verilog.is_file() and not meta.is_symlink() and not verilog.is_symlink(),"missing/unsafe generated inputs")
    require(meta.stat().st_size<20_000_000 and verilog.stat().st_size<10_000_000,"oversized generated inputs")
    raw=meta.read_bytes();require(b"<!DOCTYPE" not in raw.upper(),"DOCTYPE not allowed")
    axi=metadata(ET.fromstring(raw))
    fabric=hdl(verilog.read_text(),axi,submodules=verilog.parent/'submodules')
    return {"status":"file_window_metadata_top_hdl_review_only","relative_windows":{k:{"offset_bytes":v[1],"span_bytes":v[2]} for k,v in WINDOWS.items()},
            "fabric":fabric,"physical_access_allowed":False,"generated_axi_completion_proven":False,"authority_proven":False,"full_qip_and_board_review_required":True}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sopcinfo",type=Path);p.add_argument("verilog",type=Path);a=p.parse_args()
    try:print(json.dumps(review(a.sopcinfo,a.verilog),indent=2))
    except (ValueError,OSError,TypeError,ET.ParseError) as e:sys.exit("FAIL: "+str(e))

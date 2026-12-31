"""Additional independent generated AFSM metadata and named HDL review.
No Tcl execution, Qsys generation, device access, fit or authority.
"""
import argparse,json,re,sys,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_file_admin_profile import MODULE,INSTANCE,COMPONENT,OFFSET,SPAN
from review_file_qsys import metadata as previous_metadata,hdl as previous_hdl,WINDOWS,roles,invert,check_slave_fabric_reset
from review_overlay_qsys_files import one,props,port_roles,iface,bounds,map_block,MAPS,IDENT,balanced,instances,reset_binding,hps_binding
from verify_extended_hps import require
EXPORTS={"file_admin_"+k:dw for k,dw in invert(roles(5)).items()}
EXPORTS["file_admin_reset"]=("Output",1)
ENDPOINT=INSTANCE+".slave"
def window_metadata(root,instance,offset,span,expected_count):
    INSTANCE,OFFSET,SPAN,ENDPOINT=instance,offset,span,instance+".slave"
    component=one(root.findall(f".//module[@name='{INSTANCE}']"),INSTANCE)
    require(component.get("kind")==COMPONENT and len(root.findall(f".//module[@kind='{COMPONENT}']"))==expected_count,"wrong/duplicate AFSM component")
    require({i.get("name") for i in component.findall("interface")}=={"clock_sink","reset_sink","slave","device"} and
            len(component.findall("interface"))==4,"unexpected AFSM interfaces")
    c=iface(root,INSTANCE,"clock_sink");r=iface(root,INSTANCE,"reset_sink")
    require(c.get("kind")=="clock_sink" and port_roles(c)=={"clk":("Input",1)},"wrong AFSM clock")
    require(r.get("kind")=="reset_sink" and port_roles(r)=={"reset":("Input",1)} and
        props(r).get("associatedClock")=="clock_sink" and props(r).get("synchronousEdges")=="DEASSERT","wrong AFSM reset")
    s=iface(root,INSTANCE,"slave");d=iface(root,INSTANCE,"device")
    require(s.get("kind")=="avalon_slave" and port_roles(s)==roles(5),"wrong AFSM slave roles")
    require(d.get("kind")=="conduit_end" and port_roles(d)==dict(invert(roles(5)),reset=("Output",1)),"wrong AFSM conduit roles")
    for k,v in {"associatedClock":"clock_sink","associatedReset":"reset_sink","addressUnits":"WORDS",
        "addressAlignment":"NATIVE","addressSpan":"32","bitsPerSymbol":"8","isBigEndian":"false",
        "maximumPendingReadTransactions":"0","maximumPendingWriteTransactions":"0","readLatency":"0",
        "readWaitTime":"0","writeWaitTime":"0","holdTime":"0","setupTime":"0"}.items():
        require(props(s).get(k)==v,"wrong AFSM property "+k)
    require(props(s).get("waitrequestAllowance","0")=="0","nonzero AFSM waitrequest allowance")
    require(props(d).get("associatedClock")=="clock_sink" and props(d).get("associatedReset")=="reset_sink","AFSM conduit clock/reset")
    observed=[]
    for m in root.findall(".//module"):
        for i in m.findall("interface"):
            hits=[b for b in i.findall("memoryBlock") if b.findtext("name")==ENDPOINT]
            if hits:
                require(len(hits)==1,"duplicate AFSM mapping");observed.append((m.get("name"),i.get("name")))
    require(sorted(observed)==sorted(MAPS),"wrong/aliased AFSM master")
    for mod,name in MAPS:
        i=iface(root,mod,name);base=0;container=None
        if mod.startswith("hps_0_arm"):
            container=map_block(i,"hps_0_bridges.axi_h2f_lw");base,size=bounds(container)
            require(OFFSET+SPAN<=size,"AFSM outside LW container")
        entry=map_block(i,ENDPOINT);require(bounds(entry)==(base+OFFSET,SPAN),"wrong AFSM offset/span")
        for b in i.findall("memoryBlock"):
            if b is entry or b is container:continue
            start,size=bounds(b);require(start+size<=base+OFFSET or start>=base+OFFSET+SPAN,"AFSM overlap "+str(b.findtext("name")))
    cs=root.findall("connection")
    attached=[c for c in cs if c.get("start","").startswith(INSTANCE+".") or c.get("end","").startswith(INSTANCE+".")]
    expected={("avalon","hps_0_bridges.h2f_lw",ENDPOINT),("clock","clk_0.clk",INSTANCE+".clock_sink"),
        ("reset","clk_0.clk_reset",INSTANCE+".reset_sink"),("reset","hps_0_bridges.h2f_reset",INSTANCE+".reset_sink")}
    require(len(attached)==len(expected) and {(c.get("kind"),c.get("start"),c.get("end")) for c in attached}==expected,"wrong AFSM topology")
    c=one([c for c in attached if c.get("end")==ENDPOINT],ENDPOINT)
    require(int(c.findtext('parameter[@name="baseAddress"]/value'),0)==OFFSET,"wrong direct AFSM connection offset")
    return True
def metadata(root):
    axi=previous_metadata(root)
    window_metadata(root,INSTANCE,OFFSET,SPAN,1)
    return axi
def window_hdl(text,axi,fabric,instance,export,module_name,export_roles,endpoints,submodules=None):
    INSTANCE,MODULE,EXPORTS=instance,module_name,export_roles
    source=re.sub(r"/\*.*?\*/|//[^\n]*","",text,flags=re.S)
    h=re.search(r"\bmodule\s+"+re.escape(MODULE)+r"\s*\(",source);require(h is not None,"missing generated top")
    header,end=balanced(source,h.end()-1);body=source[end:source.index("endmodule",end)]
    ps={}
    for d,hi,lo,n in re.findall(r"\b(input|output|inout)\s+(?:(?:wire|logic|reg)\s+)?(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?\s*("+IDENT+r")",header):
        require(n not in ps,"duplicate generated port");ps[n]=(d.capitalize(),abs(int(hi)-int(lo))+1 if hi else 1)
    require({n:v for n,v in ps.items() if n.startswith(export+"_")}==EXPORTS,"wrong AFSM exported ports")
    require(not any(INSTANCE+"_slave_" in n or n.startswith("trusted_") for n in ps),"raw admin host/authority export")
    admin=one([row for row in instances(body,COMPONENT) if row[0]==INSTANCE],"AFSM component HDL");require(admin[0]==INSTANCE and not admin[1],"wrong AFSM instance")
    p=admin[2];ports={"h_clk","reset","d_reset"}|{side+"_"+r for side in ("h","d") for r in roles(5)}
    require(set(p)==ports and p["h_clk"]=="clk_clk" and p["d_reset"]==export+"_reset","AFSM port/clock/exported reset")
    wires={}
    for hi,lo,n in re.findall(r"\bwire\s+(?:\[\s*(\d+)\s*:\s*(\d+)\s*\])?\s*("+IDENT+r")\s*;",body):
        require(n not in wires,"duplicate HDL wire");wires[n]=abs(int(hi)-int(lo))+1 if hi else 1
    def internal(net,w):require(net not in ps and wires.get(net)==w,"wrong internal AFSM wire "+str(net));return net
    reset=internal(p["reset"],1);nets={}
    for role,(_,width) in roles(5).items():
        require(p["d_"+role]==export+"_"+role,"crosswired AFSM export "+role)
        net=internal(p["h_"+role],width)
        require(net==f"{fabric}_{INSTANCE}_slave_{role}","wrong independent AFSM fabric binding "+role)
        nets[INSTANCE+"_slave_"+role]=net
    require(len(set(nets.values()))==len(nets),"aliased AFSM bus")
    ic=one(instances(body,MODULE+"_"+fabric),"shared LW fabric");require(ic[0]==fabric,"wrong AFSM fabric instance")
    ip=ic[2]
    for k,v in nets.items():require(ip.get(k)==v,"AFSM fabric route "+k)
    check_slave_fabric_reset(ip,reset,INSTANCE,submodules,MODULE,fabric,endpoints)
    hps_reset,_=hps_binding(body,ps,wires,ip,axi,MODULE);reset_binding(body,reset,{"~reset_reset_n","~"+hps_reset})
    return fabric
def hdl(text,axi,submodules=None):
    fabric=previous_hdl(text,axi,module_name=MODULE,extra_exports=EXPORTS,submodules=submodules)
    endpoints={"overlay_ingress_slave":6,"file_windows_afsb":8,"file_windows_afge":5,INSTANCE+"_slave":5}
    # Legacy has exactly one administrative component; no hidden second.
    require(len(instances(re.sub(r"/\*.*?\*/|//[^\n]*","",text,flags=re.S),COMPONENT))==1,"wrong admin instance count")
    return window_hdl(text,axi,fabric,INSTANCE,"file_admin",MODULE,EXPORTS,endpoints,submodules)
def review(meta:Path,verilog:Path):
    require(meta.is_file() and verilog.is_file() and not meta.is_symlink() and not verilog.is_symlink(),"missing/unsafe generated inputs")
    require(meta.stat().st_size<20_000_000 and verilog.stat().st_size<10_000_000,"oversized generated inputs")
    raw=meta.read_bytes();require(b"<!DOCTYPE" not in raw.upper(),"DOCTYPE not allowed")
    axi=metadata(ET.fromstring(raw));fabric=hdl(verilog.read_text(),axi,submodules=verilog.parent/'submodules')
    windows={k:{"offset_bytes":v[1],"span_bytes":v[2]} for k,v in WINDOWS.items()};windows["admin"]={"offset_bytes":OFFSET,"span_bytes":SPAN}
    return {"status":"afsm_window_metadata_top_hdl_review_only","relative_windows":windows,"fabric":fabric,
            "physical_access_allowed":False,"generated_axi_completion_proven":False,"authority_proven":False,"full_qip_and_board_review_required":True}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sopcinfo",type=Path);p.add_argument("verilog",type=Path);a=p.parse_args()
    try:print(json.dumps(review(a.sopcinfo,a.verilog),indent=2))
    except (ValueError,OSError,TypeError,ET.ParseError) as e:sys.exit("FAIL: "+str(e))

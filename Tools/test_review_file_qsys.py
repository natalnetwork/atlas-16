"""Synthetic generated file windows, independent defects; not vendor evidence."""
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
from test_review_overlay_qsys_files import make,param,block,port,interface,MAPS
from review_overlay_qsys_files import balanced
from review_file_qsys import review
import re
MODULE="atlas_file_hps";INSTANCE="file_windows";COMPONENT="atlas_file_hps_windows"
BUSES={"afsb":(8,0x40400,1024),"afge":(5,0x40800,128)}

def fixture(root):
    meta,hdl,_=make(root);r=ET.parse(meta).getroot();r.set("name",MODULE);r.set("kind",MODULE)
    component=ET.SubElement(r,"module",name=INSTANCE,kind=COMPONENT)
    i=ET.SubElement(component,"interface",name="clock_sink",kind="clock_sink");port(i,"clk","Input",1)
    i=ET.SubElement(component,"interface",name="reset_sink",kind="reset_sink");port(i,"reset","Input",1)
    param(i,"associatedClock","clock_sink");param(i,"synchronousEdges","DEASSERT")
    exports=[];wires=[];bind={"h_clk":"clk_clk","reset":"overlay_reset"};inter={"file_windows_reset_sink_reset_bridge_in_reset_reset":"overlay_reset"}
    for bus,(width,offset,span) in BUSES.items():
        i=ET.SubElement(component,"interface",name=bus,kind="avalon_slave")
        props={"associatedClock":"clock_sink","associatedReset":"reset_sink","addressUnits":"WORDS","addressAlignment":"NATIVE",
               "addressSpan":span//4,"bitsPerSymbol":8,"isBigEndian":"false","maximumPendingReadTransactions":0,
               "maximumPendingWriteTransactions":0,"readLatency":0,"readWaitTime":0,"writeWaitTime":0,"holdTime":0,"setupTime":0}
        for k,v in props.items():param(i,k,v)
        j=ET.SubElement(component,"interface",name=bus+"_link",kind="conduit_end")
        param(j,"associatedClock","clock_sink");param(j,"associatedReset","reset_sink")
        for role,n,d in (("address",width,"Input"),("read",1,"Input"),("write",1,"Input"),("byteenable",4,"Input"),
                         ("writedata",32,"Input"),("readdata",32,"Output"),("waitrequest",1,"Output")):
            port(i,role,d,n);opposite="Output" if d=="Input" else "Input";port(j,role,opposite,n)
            exp=f"file_{bus}_{role}";net=f"mm_interconnect_0_{INSTANCE}_{bus}_{role}"
            exports.append(f"{opposite.lower()} wire "+(f"[{n-1}:0] " if n>1 else "")+exp)
            wires.append("wire "+(f"[{n-1}:0] " if n>1 else "")+net+";")
            bind[f"d_{bus}_{role}"]=exp;bind[f"h_{bus}_{role}"]=net;inter[f"{INSTANCE}_{bus}_{role}"]=net
        for mod,iface in MAPS:
            k=interface(r,mod,iface);base=0
            if mod.startswith("hps_0_arm"):
                base=int(next(x for x in k.findall("memoryBlock") if x.findtext("name")=="hps_0_bridges.axi_h2f_lw").findtext("baseAddress"),0)
            block(k,INSTANCE+"."+bus,base+offset,span)
        c=ET.SubElement(r,"connection",kind="avalon",start="hps_0_bridges.h2f_lw",end=INSTANCE+"."+bus);param(c,"baseAddress",offset)
    for k,start,end in (("clock","clk_0.clk","clock_sink"),("reset","clk_0.clk_reset","reset_sink"),("reset","hps_0_bridges.h2f_reset","reset_sink")):
        ET.SubElement(r,"connection",kind=k,start=start,end=INSTANCE+"."+end)
    meta.write_bytes(ET.tostring(r))
    s=hdl.read_text().replace("atlas_overlay_hps",MODULE)
    pos=s.index(");");s=s[:pos].rstrip()+",\n"+",\n".join(exports)+s[pos:]
    pos=s.index(");")+2;s=s[:pos]+"\n"+"\n".join(wires)+s[pos:]
    pattern=re.search(r"atlas_file_hps_mm_interconnect_0 mm_interconnect_0\(",s);assert pattern
    _,end=balanced(s,pattern.end()-1)
    s=s[:end-1]+",\n"+",\n".join(f".{k}({v})" for k,v in inter.items())+s[end-1:]
    s=s.replace("endmodule",COMPONENT+" "+INSTANCE+"(\n"+",\n".join(f".{k}({v})" for k,v in bind.items())+");\nendmodule")
    hdl.write_text(s);return meta,hdl

def main():
    with tempfile.TemporaryDirectory() as td:
        meta,hdl=fixture(Path(td)/"fixture");mc=meta.read_bytes();hc=hdl.read_bytes()
        good=review(meta,hdl);assert good["physical_access_allowed"] is False
        cases=0
        def reject(label):
            nonlocal cases
            try:review(meta,hdl)
            except (ValueError,OSError) as exc:assert str(exc),label;cases+=1
            else:raise AssertionError(label)
        def mutate(fn,label):
            r=ET.fromstring(mc);fn(r);meta.write_bytes(ET.tostring(r));reject(label);meta.write_bytes(mc)
        def endpoint(r,bus="afsb",idx=0):
            return next(x for x in interface(r,*MAPS[idx]).findall("memoryBlock") if x.findtext("name")==INSTANCE+"."+bus)
        mutate(lambda r:endpoint(r).find("span").__setattr__("text","128"),"wrong AFSB span")
        mutate(lambda r:endpoint(r,"afge",2).find("baseAddress").__setattr__("text","0x40800"),"relative not ARM translated")
        mutate(lambda r:block(interface(r,*MAPS[0]),"collision",0x40410,4),"overlap")
        mutate(lambda r:block(interface(r,"mm_bridge_0","m0"),INSTANCE+".afge",0x40800,128),"alias")
        mutate(lambda r:interface(r,INSTANCE,"afge").find("port[role='address']/width").__setattr__("text","8"),"AFGE width")
        mutate(lambda r:interface(r,INSTANCE,"afsb").find("parameter[@name='addressUnits']/value").__setattr__("text","SYMBOLS"),"address units")
        mutate(lambda r:next(x for x in r.findall("connection") if x.get("end")==INSTANCE+".afge").set("start","mm_bridge_0.m0"),"wrong master")
        mutate(lambda r:ET.SubElement(r,"connection",kind="conduit",start="other.owner",end=INSTANCE+".afge_link"),"untrusted authority topology")
        mutate(lambda r:interface(r,INSTANCE,"afsb").find("parameter[@name='readLatency']/value").__setattr__("text","1"),"pipelined latency")
        for before,after,label in (
            (b".d_afsb_read(file_afsb_read)",b".d_afsb_read(file_afge_read)","crosswired strobe"),
            (b".d_afge_byteenable(file_afge_byteenable)",b".d_afge_byteenable(4'hf)","fixed device byteenable"),
            (b".h_afsb_waitrequest(mm_interconnect_0_file_windows_afsb_waitrequest)",b".h_afsb_waitrequest(1'b0)","lost waitrequest"),
            (b".file_windows_afge_read(mm_interconnect_0_file_windows_afge_read)",b".file_windows_afge_read(mm_interconnect_0_file_windows_afsb_read)","interconnect alias"),
            (b".file_windows_reset_sink_reset_bridge_in_reset_reset(overlay_reset)",b".file_windows_reset_sink_reset_bridge_in_reset_reset(1'b0)","fabric reset bypass"),
            (b"output wire [7:0] file_afsb_address",b"output wire [6:0] file_afsb_address","export width"),
        ):
            assert before in hc,label;hdl.write_bytes(hc.replace(before,after,1));reject(label);hdl.write_bytes(hc)
        assert review(meta,hdl)["physical_access_allowed"] is False
        print(f"PASS synthetic generated file-window review with {cases} independent defects rejected")
if __name__=="__main__":main()

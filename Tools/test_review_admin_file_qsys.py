"""Synthetic generated AFSM inventory and topology: not vendor evidence."""
import hashlib,re,shutil,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from test_review_file_qsys import fixture as old_fixture,MAPS,block,port,param,interface
from review_overlay_qsys_files import balanced
from prepare_file_admin_profile import derive,MODULE,INSTANCE,COMPONENT,OFFSET,SPAN
from review_full_file_qsys import review
from review_file_qsys import roles,invert
def fixture(root,other):
    meta,hdl=old_fixture(other);derive(root)
    r=ET.parse(meta).getroot();r.set("name",MODULE);r.set("kind",MODULE)
    component=ET.SubElement(r,"module",name=INSTANCE,kind=COMPONENT)
    clock=ET.SubElement(component,"interface",name="clock_sink",kind="clock_sink");port(clock,"clk","Input",1)
    reset=ET.SubElement(component,"interface",name="reset_sink",kind="reset_sink");port(reset,"reset","Input",1)
    param(reset,"associatedClock","clock_sink");param(reset,"synchronousEdges","DEASSERT")
    slave=ET.SubElement(component,"interface",name="slave",kind="avalon_slave")
    for k,v in {"associatedClock":"clock_sink","associatedReset":"reset_sink","addressUnits":"WORDS","addressAlignment":"NATIVE",
       "addressSpan":32,"bitsPerSymbol":8,"isBigEndian":"false","maximumPendingReadTransactions":0,
       "maximumPendingWriteTransactions":0,"readLatency":0,"readWaitTime":0,"writeWaitTime":0,"holdTime":0,"setupTime":0}.items():param(slave,k,v)
    device=ET.SubElement(component,"interface",name="device",kind="conduit_end")
    param(device,"associatedClock","clock_sink");param(device,"associatedReset","reset_sink");port(device,"reset","Output",1)
    exports=["output wire file_admin_reset"];wires=[];bind={"h_clk":"clk_clk","reset":"overlay_reset","d_reset":"file_admin_reset"}
    inter={INSTANCE+"_reset_sink_reset_bridge_in_reset_reset":"overlay_reset"}
    for role,(di,w) in roles(5).items():
        opp="Output" if di=="Input" else "Input";port(slave,role,di,w);port(device,role,opp,w)
        exp="file_admin_"+role;net=f"mm_interconnect_0_{INSTANCE}_slave_{role}"
        exports.append(f"{opp.lower()} wire "+(f"[{w-1}:0] " if w>1 else "")+exp)
        wires.append("wire "+(f"[{w-1}:0] " if w>1 else "")+net+";")
        bind["d_"+role]=exp;bind["h_"+role]=net;inter[INSTANCE+"_slave_"+role]=net
    for mod,iface in MAPS:
        i=interface(r,mod,iface);base=0
        if mod.startswith("hps_0_arm"):
            base=int(next(b for b in i.findall("memoryBlock") if b.findtext("name")=="hps_0_bridges.axi_h2f_lw").findtext("baseAddress"),0)
        block(i,INSTANCE+".slave",base+OFFSET,SPAN)
    c=ET.SubElement(r,"connection",kind="avalon",start="hps_0_bridges.h2f_lw",end=INSTANCE+".slave");param(c,"baseAddress",OFFSET)
    for k,src,dst in (("clock","clk_0.clk","clock_sink"),("reset","clk_0.clk_reset","reset_sink"),("reset","hps_0_bridges.h2f_reset","reset_sink")):ET.SubElement(r,"connection",kind=k,start=src,end=INSTANCE+"."+dst)
    gen=root/MODULE/"synthesis";sub=gen/"submodules";sub.mkdir(parents=True)
    metadata=root/(MODULE+".sopcinfo");top=gen/(MODULE+".v");metadata.write_bytes(ET.tostring(r))
    s=hdl.read_text().replace("atlas_file_hps",MODULE)
    # The old component is atlas_file_hps_windows, not a generated top
    # submodule name. Undo the name-only replacement for that component.
    s=s.replace(MODULE+"_windows","atlas_file_hps_windows")
    pos=s.index(");");s=s[:pos].rstrip()+",\n"+",\n".join(exports)+s[pos:]
    pos=s.index(");")+2;s=s[:pos]+"\n"+"\n".join(wires)+s[pos:]
    m=re.search(MODULE+r"_mm_interconnect_0 mm_interconnect_0\(",s);assert m
    _,end=balanced(s,m.end()-1)
    s=s[:end-1]+",\n"+",\n".join(f".{k}({v})" for k,v in inter.items())+s[end-1:]
    s=s.replace("endmodule",COMPONENT+" "+INSTANCE+"(\n"+",\n".join(f".{k}({v})" for k,v in bind.items())+");\nendmodule")
    top.write_text(s)
    refs=[f'set_global_assignment -name SOPCINFO_FILE [file join $::quartus(qip_path) "../../{MODULE}.sopcinfo"]',
          f'set_global_assignment -name MISC_FILE [file join $::quartus(qip_path) "../../{MODULE}.qsys"]',
          f'set_global_assignment -name VERILOG_FILE [file join $::quartus(qip_path) "{MODULE}.v"]']
    for src in sorted((root/"ip").rglob("*.sv")):
        shutil.copyfile(src,sub/src.name);refs.append(f'set_global_assignment -name SYSTEMVERILOG_FILE [file join $::quartus(qip_path) "submodules/{src.name}"]')
    (sub/"fabric.v").write_text("module vendor_fixture(); endmodule\n");refs.append('set_global_assignment -name VERILOG_FILE [file join $::quartus(qip_path) "submodules/fabric.v"]')
    qip=gen/(MODULE+".qip");qip.write_text("\n".join(refs)+"\n")
    return metadata,top,qip,sub
def main():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)/"candidate";meta,top,qip,sub=fixture(root,Path(td)/"synthetic")
        good=review(root,admin=True);assert not good["physical_access_allowed"] and not good["authority_proven"]
        assert good["relative_windows"]["admin"]=={"offset_bytes":OFFSET,"span_bytes":SPAN}
        assert len(good["custom_source_sha256"])==8
        data=meta.read_bytes();hdl=top.read_bytes();count=0
        def reject(label):
            nonlocal count
            try:review(root,admin=True)
            except (ValueError,OSError) as exc:assert str(exc),label;count+=1
            else:raise AssertionError(label)
        def xml_mut(fn,label):
            r=ET.fromstring(data);fn(r);meta.write_bytes(ET.tostring(r));reject(label);meta.write_bytes(data)
        def target(r,idx=0):return next(b for b in interface(r,*MAPS[idx]).findall("memoryBlock") if b.findtext("name")==INSTANCE+".slave")
        xml_mut(lambda r:target(r).find("span").__setattr__("text","64"),"short AFSM span")
        xml_mut(lambda r:target(r,2).find("baseAddress").__setattr__("text","0x40880"),"untranslated ARM map")
        xml_mut(lambda r:block(interface(r,"mm_bridge_0","m0"),INSTANCE+".slave",OFFSET,SPAN),"extra master")
        xml_mut(lambda r:next(x for x in r.findall("connection") if x.get("end")==INSTANCE+".slave").set("start","mm_bridge_0.m0"),"wrong ingress")
        xml_mut(lambda r:interface(r,INSTANCE,"device").find("port[role='reset']/direction").__setattr__("text","Input"),"wrong exported reset direction")
        xml_mut(lambda r:interface(r,INSTANCE,"slave").find("parameter[@name='readLatency']/value").__setattr__("text","1"),"wrong read latency")
        for before,after,label in (
           (b".d_reset(file_admin_reset)",b".d_reset(1'b0)","export reset disconnected"),
           (b".h_read(mm_interconnect_0_file_admin_window_slave_read)",b".h_read(mm_interconnect_0_file_windows_afge_read)","crosswired AFGE"),
           (b".file_admin_window_slave_write(mm_interconnect_0_file_admin_window_slave_write)",b".file_admin_window_slave_write(mm_interconnect_0_file_windows_afge_write)","fabric alias"),
           (b".file_admin_window_reset_sink_reset_bridge_in_reset_reset(overlay_reset)",b".file_admin_window_reset_sink_reset_bridge_in_reset_reset(1'b0)","reset bypass"),
           (b"output wire [4:0] file_admin_address",b"output wire [7:0] file_admin_address","bad exported size"),
           (b".d_afsb_read(file_afsb_read)",b".d_afsb_read(file_admin_read)","old window crosswire"),
        ):
            assert before in hdl,label;top.write_bytes(hdl.replace(before,after,1));reject(label);top.write_bytes(hdl)
        src=sub/(COMPONENT+".sv");old=src.read_bytes();src.write_bytes(old+b"// drift\n");reject("generated custom drift");src.write_bytes(old)
        prior=qip.read_bytes();qip.write_bytes(prior+b"exec arbitrary-command\n");reject("QIP not executed");qip.write_bytes(prior)
        assert review(root,admin=True)==good
        print(f"PASS full synthetic AFSM QIP/source/DDR/ATB/file review, {count} independent defects rejected")
if __name__=="__main__":main()

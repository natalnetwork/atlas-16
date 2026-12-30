#!/usr/bin/env python3
"""Actual duplex NIC launch and terminal over separate protected mailbox."""
import argparse,subprocess,tempfile,shutil,zlib,json
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
RTL=("atlas_ne2000_bulk_stage_cdc_frontend","atlas_ne2000_bulk_stage_cdc","atlas_ne2000_cdc_mailbox",
     "atlas_ne2000_bulk_duplex_word_frontend","atlas_ne2000_bulk_tx_word","atlas_ne2000_bulk_rx_handoff",
     "atlas_ne2000_bulk_rx_stage","atlas_ne2000_host_rx_frontend","atlas_ne2000_host_full_frontend",
     "atlas_ne2000_host_tx_guard","atlas_ne2000_rx_frontend","atlas_ne2000_session_guard","atlas_ne2000_host_rx_guard",
     "atlas_ne2000_probe","atlas_ne2000_rx_stage","atlas_ne2000_rx_plan","atlas_ne2000_rx_writer",
     "atlas_ne2000_tx_frontend","atlas_ne2000_tx_plan","atlas_ne2000_tx_snapshot")
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path)
    p.add_argument("--source",type=Path,default=HW/"atlas_ne2000_bulk_launch_cdc.sv")
    p.add_argument("--mutations",action="store_true");p.add_argument("--yosys",type=Path)
    a=p.parse_args()
    if a.iverilog_root:
        tool=a.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:p.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);binary=path/"sim"
        payload=bytes.fromhex("024154160001")+bytes((k*17+23)&255 for k in range(54))
        packet=bytes((1,0x47,64,0))+payload+zlib.crc32(payload).to_bytes(4,"little")
        (path/"packet.hex").write_text(packet.hex("\n")+"\n")
        maximum=b"\xff"*6+bytes((k*107+9)&255 for k in range(1508))
        packet=bytes((0x21,0x7d,0xee,0x05))+maximum+zlib.crc32(maximum).to_bytes(4,"little")
        (path/"maximum.hex").write_text(packet.hex("\n")+"\n")
        def run(src,h,d,negative=False,fault=0):
            top="tb_ne2000_bulk_launch_cdc"
            subprocess.run(cc+["-g2012","-s",top,f"-P{top}.H={h}",f"-P{top}.D={d}",f"-P{top}.FAULT_CASE={int(fault)}","-o",str(binary),str(src)]+[str(HW/(x+".sv")) for x in (*RTL,top)],check=True)
            result=subprocess.run(vv+[str(binary)],cwd=path,capture_output=True,text=True,timeout=60)
            if negative:
                assert result.returncode!=0 and "FATAL:" in result.stdout,result.stdout+result.stderr
                print(result.stdout.splitlines()[0])
            else:
                print(result.stdout,end="");result.check_returncode()
        for h,d in ((5,7),(7,5),(3,19),(17,3),(5,5),(11,13)):run(a.source,h,d)
        run(a.source,5,7,fault=1)
        original=a.source.read_text()
        bad_echo=".d_rsp_payload(response_payload)"
        assert original.count(bad_echo)==1
        fault_src=path/"bad_echo.sv"
        fault_src.write_text(original.replace(bad_echo,".d_rsp_payload(response_payload^276'h200)"))
        run(fault_src,5,7,fault=2)
        if a.mutations:
            mutations=(
                ("high source lifetime","h_req_lifetime==h_lifetime","h_req_lifetime[31:0]==h_lifetime[31:0]"),
                ("high source lease","h_req_lease==h_lease","h_req_lease[31:0]==h_lease[31:0]"),
                ("high source session","h_req_session==h_session","h_req_session[31:0]==h_session[31:0]"),
                ("high destination lifetime","d_req_life==d_lifetime","d_req_life[31:0]==d_lifetime[31:0]"),
                ("high destination lease","d_req_lease==d_lease","d_req_lease[31:0]==d_lease[31:0]"),
                ("high destination session","d_req_session==d_session","d_req_session[31:0]==d_session[31:0]"),
                ("high reader lifetime","h_rsp_lifetime==h_saved_life","1'b1"),
                ("high reader lease","h_rsp_lease==h_saved_lease","1'b1"),
                ("high reader session","h_rsp_session==h_saved_session","1'b1"),
                ("old grant admission","&&!h_quarantined&&!h_fault","&&!h_fault"),
                ("sticky source invalidation lost","&&h_owner_current&&!h_invalidated&&h_reader_exact","&&h_owner_current&&h_reader_exact"),
                ("stale reader consumes","discard_reply||(h_rsp_valid&&h_rsp_ready)","discard_reply||(hm_rsp_valid&&h_rsp_ready)"),
                ("control stop bypass",".h_stop(h_stop||!h_request_allowed)",".h_stop(!h_request_allowed)"),
                ("actual local result hidden","d_local_error<=terminal_local_error","d_local_error<=0"),
                ("actual terminal code falsified","d_code<=terminal_code","d_code<=4'd7"),
                ("destination lost owner false no-accept","if(!d_owner_current)begin d_status<=3;","if(!d_owner_current)begin d_status<=2;"),
                ("historic terminal rewritten","assign response_payload={d_echo,d_status,d_local_error,d_code,d_transport};","assign response_payload={d_echo,((d_status==0&&!d_owner_current)?2'd3:d_status),d_local_error,d_code,d_transport};"),
            )
            for name,before,after in mutations:
                assert original.count(before)==1,(name,before)
                mutant=path/"mutant.sv";mutant.write_text(original.replace(before,after))
                run(mutant,5,7,negative=True)
                print("Rejected:",name)
            for name,before,after in (
                ("mismatched actual terminal accepted","terminal_frame==d_saved_frame","1'b1"),
                ("wrong terminal ACK","&&terminal_exact&&!d_fault","&&!d_fault"),
            ):
                mutant=path/"fault_mutant.sv"
                assert original.count(before)==1
                mutant.write_text(original.replace(before,after))
                run(mutant,5,7,negative=True,fault=1)
                print("Rejected:",name)
            for name,before,after in (
                ("mismatched echo ignored","h_pending&&raw_echo==h_echo","h_pending"),
                ("protocol fault admission bypass","&&!h_quarantined&&!h_fault","&&!h_quarantined"),
            ):
                mutant=path/"fault_mutant.sv"
                assert original.count(before)==1
                mutant.write_text(original.replace(before,after).replace(bad_echo,".d_rsp_payload(response_payload^276'h200)"))
                run(mutant,5,7,negative=True,fault=2)
                print("Rejected:",name)
        if a.yosys:
            top="atlas_ne2000_bulk_launch_cdc";raw=path/"shape.json"
            def check_shape(src):
                cmd=f'read_verilog -sv "{src}" "{HW/"atlas_ne2000_cdc_mailbox.sv"}"; hierarchy -check -top {top}; proc; flatten; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json "{raw}"'
                subprocess.run([str(a.yosys.resolve()),"-Q","-T","-q","-p",cmd],check=True)
                m=json.loads(raw.read_text())["modules"][top]
                cells=m["cells"];nets=m["netnames"]
                assert not any("latch" in c["type"] or "mem" in c["type"] for c in cells.values())
                def bits(n):return nets[n]["bits"]
                def registers(clock):
                    reg={}
                    for c in cells.values():
                        if "dff" not in c["type"]:continue
                        con=c["connections"]
                        if con["CLK"]!=bits(clock):continue
                        assert int(c["parameters"]["CLK_POLARITY"],2)==1
                        reg.update(zip(con["Q"],con["D"]))
                    return reg
                def from_input(d,q):
                    if d==q:return True
                    for c in cells.values():
                        con=c["connections"]
                        if c["type"]=="$mux" and d in con["Y"]:
                            k=con["Y"].index(d)
                            if q in (con["A"][k],con["B"][k]) and "0" in (con["A"][k],con["B"][k]):return True
                    return False
                allowed=set()
                for name,clock,src in (("request_sync","d_clk","req_toggle"),("response_sync","h_clk","reply_toggle"),
                    ("h_up_sync","d_clk","h_up"),("d_up_sync","h_clk","d_up")):
                    stage=bits("mailbox_inst."+name);reg=registers(clock);source=bits("mailbox_inst."+src)[0]
                    assert len(stage)==2 and all(q in reg for q in stage)
                    assert from_input(reg[stage[0]],source) and from_input(reg[stage[1]],stage[0]),name
                    allowed.add((stage[0],source))
                for name in ("mailbox_inst.request_sync","mailbox_inst.response_sync","mailbox_inst.h_up_sync","mailbox_inst.d_up_sync","mailbox_inst.h_reset_release","mailbox_inst.d_reset_release","h_release","d_release"):
                    first=bits(name)[0]
                    uses=[(c["type"],port) for c in cells.values() for port,connections in c["connections"].items()
                          if c["port_directions"][port]=="input" and first in connections]
                    assert len(uses)==1 and uses[0][1]=="D",(name,uses)
                for launch,capture,clock,width in (("h_launch","d_capture","d_clk",267),("d_launch","h_capture","h_clk",276)):
                    aa,bb=bits("mailbox_inst."+launch),bits("mailbox_inst."+capture);reg=registers(clock)
                    assert len(aa)==len(bb)==width
                    assert all(q in reg and from_input(reg[q],v) for v,q in zip(aa,bb)),capture
                    allowed.update(zip(bb,aa))
                # Every cross-domain FF dependency must be one of the
                # directly verified mailbox bits; no other raw crossing.
                owners={q:clock for clock in ("h_clk","d_clk") for q in registers(clock)}
                drivers={}
                for c in cells.values():
                    if "dff" in c["type"]:continue
                    con=c["connections"]
                    inp=[b for port,bb in con.items() if c["port_directions"][port]=="input" for b in bb if isinstance(b,int)]
                    for port,bb in con.items():
                        if c["port_directions"][port]=="output":
                            for b in bb:
                                if isinstance(b,int):drivers[b]=inp
                inputs={}
                for n,p in m["ports"].items():
                    if p["direction"]=="input" and n not in ("h_clk","d_clk","reset"):
                        owner="h_clk" if n.startswith("h_") else "d_clk"
                        inputs.update((b,owner) for b in p["bits"])
                from functools import lru_cache
                @lru_cache(None)
                def roots(b):
                    if b in owners or b in inputs:return frozenset([b])
                    return frozenset().union(*(roots(x) for x in drivers.get(b,()))) if isinstance(b,int) else frozenset()
                for c in cells.values():
                    if "dff" not in c["type"]:continue
                    con=c["connections"];clock="h_clk" if con["CLK"]==bits("h_clk") else "d_clk"
                    for q,d in zip(con["Q"],con["D"]):
                        for source in roots(d):
                            if (owners.get(source) or inputs.get(source))!=clock:
                                assert (q,source) in allowed,(q,source,clock)
                    for port,bb in con.items():
                        if port in ("D","Q","CLK") or c["port_directions"][port]!="input":continue
                        for b in bb:
                            assert all((owners.get(x) or inputs.get(x))==clock for x in roots(b)),(port,clock)
                for n,p in m["ports"].items():
                    if p["direction"]!="output":continue
                    clock="h_clk" if n.startswith("h_") else "d_clk"
                    for b in p["bits"]:
                        assert all((owners.get(x) or inputs.get(x))==clock for x in roots(b)),("output",n,clock)
                for name,clock in (("mailbox_inst.h_reset_release","h_clk"),("mailbox_inst.d_reset_release","d_clk"),("h_release","h_clk"),("d_release","d_clk")):
                    stage=bits(name)
                    cc=[c for c in cells.values() if c["type"]=="$adff" and c["connections"]["Q"]==stage]
                    assert len(cc)==1,name
                    c=cc[0]
                    assert c["connections"]["ARST"]==bits("reset") and c["connections"]["CLK"]==bits(clock),name
                    assert int(c["parameters"]["ARST_POLARITY"],2)==1 and int(c["parameters"]["ARST_VALUE"],2)==0
                    assert c["connections"]["D"]==["1",stage[0]],name
                ff=sum(int(c["parameters"]["WIDTH"],2) for c in cells.values() if "dff" in c["type"])
                print("PASS generic protected CDC",ff,"FF bits, 267/276 exact payload launch/capture bits, four control and four reset-release chains, no other crossings/RAM/latches/SCC")
            check_shape(a.source)
            if a.mutations:
                for name,before,after in (
                    ("raw source to destination output","assign launch_frame=d_frame","assign launch_frame=h_req_frame"),
                    ("raw destination to source output","h_rsp_valid&&raw_status==0?raw_code:4'b0","h_rsp_valid&&raw_status==0?terminal_code:4'b0"),
                    ("raw remote authority comparison","h_saved_life==h_lifetime","h_saved_life==d_lifetime"),
                ):
                    assert original.count(before)==1
                    mutant=path/"structural_mutant.sv";mutant.write_text(original.replace(before,after))
                    try:check_shape(mutant)
                    except AssertionError as e:print("Rejected structural:",name,str(e)[:160])
                    else:raise AssertionError("structural defect escaped: "+name)
if __name__=="__main__":main()

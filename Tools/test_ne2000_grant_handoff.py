#!/usr/bin/env python3
"""Independent trusted authority handoff with the real retained lease allocator."""
import argparse,subprocess,tempfile,shutil,json
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path)
    p.add_argument("--source",type=Path,default=HW/"atlas_ne2000_grant_handoff.sv")
    p.add_argument("--fault",type=int,default=0);p.add_argument("--ratio",type=int,nargs=2);p.add_argument("--mutations",action="store_true");p.add_argument("--yosys",type=Path)
    a=p.parse_args()
    if a.iverilog_root:
        tool=a.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:p.error("Icarus required")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d);binary=path/"sim"
        def run(src,h,d,negative=False,fault=0):
            top="tb_ne2000_grant_handoff"
            subprocess.run(cc+["-g2012","-s",top,f"-P{top}.H={h}",f"-P{top}.D={d}",f"-P{top}.FAULT_CASE={fault}","-o",str(binary),str(src),str(HW/"atlas_ne2000_service_authority.sv"),str(HW/(top+".sv"))],check=True)
            result=subprocess.run(vv+[str(binary)],cwd=path,capture_output=True,text=True,timeout=60)
            if negative:
                assert result.returncode!=0 and "FATAL:" in result.stdout,result.stdout+result.stderr
                print(result.stdout.splitlines()[0])
            else:
                print(result.stdout,end="");result.check_returncode()
        for h,d in ([a.ratio] if a.ratio else ((5,7),(7,5),(3,19),(17,3),(5,5),(11,13))):run(a.source,h,d,fault=a.fault)
        original=a.source.read_text()
        capture="d_capture<=h_launch;"
        echo="h_echo<=d_capture;"
        assert original.count(capture)==1 and original.count(echo)==1
        faults={
            1:(capture,"d_capture<=h_launch^(h_launch[127:64]==1?(192'b1<<96):192'b0);"),
            2:(capture,"d_capture<=h_launch^(h_launch[127:64]==1?(192'b1<<40):192'b0);"),
            3:(echo,"h_echo<=d_capture^(h_launch[127:64]==1?(192'b1<<96):192'b0);"),
        }
        def altered(src,fault):
            before,after=faults[fault]
            assert src.count(before)==1
            fake=path/"fault.sv";fake.write_text(src.replace(before,after))
            return fake
        if not a.fault:
            for fault in faults:run(altered(original,fault),5,7,fault=fault)
        if a.mutations:
            mutations=(
                ("source lease high-water bypass","h_source_lease>h_last_attempt","h_source_lease!=0"),
                ("destination premature grant without commit","&&commit_sync[1]&&\n        d_quiescent","&&\n        d_quiescent"),
                ("quiescence bypass","d_quiescent&&d_peer_armed","d_peer_armed"),
                ("peer freshness bypass","d_peer_armed&&d_peer_confirmed","d_peer_confirmed"),
                ("historical reader misused for request","h_reader_authorized&&h_state==H_COMMIT&&live_sync[1]&&!reject_sync[1]","h_reader_authorized"),
                ("destination local fence not immediate","!d_local_fence&&!d_bad_lifetime&&!d_lifetime_fault;\n    assign {d_lifetime","!d_bad_lifetime&&!d_lifetime_fault;\n    assign {d_lifetime"),
                ("source exact authority bypass","h_source_ok&&{h_source_lifetime,h_source_lease,h_source_session}==h_launch","h_source_ok"),
                ("source reader loss not sticky","if(!h_current)h_reader<=0;","if(1'b0)h_reader<=0;"),
                ("source canceled prepare forgotten","if(!h_current)h_cancel<=1;","if(1'b0)h_cancel<=1;"),
                ("no source withdrawal after echo check","if(h_cancel||!h_current||reject_sync[1]||h_echo!=h_launch)","if(reject_sync[1]||h_echo!=h_launch)"),
                ("fabricated peer withdrawal","else if(!d_peer_confirmed)d_peer_armed<=1;","else d_peer_armed<=1;"),
                ("host stopped release proof bypass","assign h_drained=h_live&&h_state==H_IDLE&&h_low","assign h_drained=h_up&&h_state==H_IDLE&&h_low"),
                ("destination stopped release proof bypass","d_live&&d_state==D_IDLE&&!offer_sync[1]&&!commit_sync[1]","d_up&&d_state==D_IDLE&&!offer_sync[1]&&!commit_sync[1]"),
                ("transport reset clears source high-water","if(rst)begin h_last_attempt<=0;","if(link_reset)begin h_last_attempt<=0;"),
                ("transport reset clears destination high-water","if(rst)begin d_last_seen<=0;","if(link_reset)begin d_last_seen<=0;"),
                ("destination lifetime fault not sticky","if(d_bad_lifetime)d_lifetime_fault<=1;","d_lifetime_fault<=0;"),
            )
            for name,before,after in mutations:
                assert original.count(before)==1,(name,before)
                mutant=path/"mutant.sv";mutant.write_text(original.replace(before,after))
                run(mutant,5,7,negative=True)
                print("Rejected:",name)
            for name,before,after,fault in (
                ("prepared echo ignored","||h_echo!=h_launch","",1),
                ("destination lease high-water bypass","d_saved_lease>d_last_seen","d_saved_lease!=0",1),
                ("destination session high-water bypass","d_saved_session>=d_session_high","1'b1",2),
            ):
                # Echo condition occurs twice (reject decision and report). For
                # mutation only replace first, leave rejecting report intact.
                assert before in original,(name,before)
                mutant=altered(original.replace(before,after,1),fault)
                run(mutant,5,7,negative=True,fault=fault)
                print("Rejected:",name)
        if a.yosys:
            top="atlas_ne2000_grant_handoff";raw=path/"shape.json"
            def check_shape(src):
                cmd=f'read_verilog -sv "{src}"; hierarchy -check -top {top}; proc; flatten; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json "{raw}"'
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
                for name,clock,src in (("offer_sync","d_clk","h_offer"),("commit_sync","d_clk","h_commit"),
                    ("ack_sync","h_clk","d_ack"),("live_sync","h_clk","d_live_mark"),("reject_sync","h_clk","d_reject"),
                    ("h_up_sync","d_clk","h_up"),("d_up_sync","h_clk","d_up")):
                    stage=bits(name);reg=registers(clock);source=bits(src)[0]
                    assert len(stage)==2 and all(q in reg for q in stage)
                    assert source in registers("h_clk" if clock=="d_clk" else "d_clk"),src
                    assert from_input(reg[stage[0]],source) and from_input(reg[stage[1]],stage[0]),name
                    allowed.add((stage[0],source))
                for name in ("offer_sync","commit_sync","ack_sync","live_sync","reject_sync","h_up_sync","d_up_sync","h_release","d_release"):
                    first=bits(name)[0]
                    uses=[(c["type"],port) for c in cells.values() for port,connections in c["connections"].items()
                          if c["port_directions"][port]=="input" and first in connections]
                    assert len(uses)==1 and uses[0][1]=="D",(name,uses)
                for launch,capture,clock,width in (("h_launch","d_capture","d_clk",192),("d_capture","h_echo","h_clk",192)):
                    aa,bb=bits(launch),bits(capture);reg=registers(clock)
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
                    if p["direction"]=="input" and n not in ("h_clk","d_clk","rst","transport_reset"):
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
                for name,clock in (("h_release","h_clk"),("d_release","d_clk")):
                    stage=bits(name)
                    cc=[c for c in cells.values() if c["type"]=="$adff" and c["connections"]["Q"]==stage]
                    assert len(cc)==1,name
                    c=cc[0]
                    assert c["connections"]["ARST"]==bits("link_reset") and c["connections"]["CLK"]==bits(clock),name
                    assert int(c["parameters"]["ARST_POLARITY"],2)==1 and int(c["parameters"]["ARST_VALUE"],2)==0
                    assert c["connections"]["D"]==["1",stage[0]],name
                ff=sum(int(c["parameters"]["WIDTH"],2) for c in cells.values() if "dff" in c["type"])
                print("PASS generic protected CDC",ff,"FF bits, 192/192 exact preparation/echo bits, seven control and two reset-release chains, no other crossings/RAM/latches/SCC")
            check_shape(a.source)

            if a.mutations:
                for name,before,after in (
                    ("raw destination echo comparison","h_echo!=h_launch","d_capture!=h_launch"),
                    ("fabricated source echo bank","h_echo<=d_capture;","h_echo<=h_launch;"),
                    ("combinational remote active source","live_sync<={live_sync[0],d_live_mark};","live_sync<={live_sync[0],d_authorized};"),
                    ("first-stage acknowledgment used","if(ack_sync[1])begin","if(ack_sync[0])begin"),
                    ("first-stage offer used","wire d_take=d_live&&d_state==D_IDLE&&offer_sync[1];","wire d_take=d_live&&d_state==D_IDLE&&offer_sync[0];"),
                    ("first-stage commit used","d_candidate_ok&&offer_sync[1]&&commit_sync[1]","d_candidate_ok&&offer_sync[1]&&commit_sync[0]"),
                ):
                    assert before in original,(name,before)
                    mutant=path/"structural_mutant.sv";mutant.write_text(original.replace(before,after,1))
                    try:check_shape(mutant)
                    except (AssertionError,KeyError) as e:print("Rejected structural:",name,str(e)[:160])
                    else:raise AssertionError("structural defect escaped: "+name)
if __name__=="__main__":main()

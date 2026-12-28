#!/usr/bin/env python3
"""Audit exact three-clock CDC register-to-register crossings, not placement."""
import argparse, collections, json, subprocess, tempfile
from pathlib import Path
from test_ne2000_host_cdc_frontend import HW, FILES as BASE_FILES
TOP="atlas_ne2000_three_clock_frontend"
FILES=(*BASE_FILES,"atlas_ne2000_host_cdc_frontend","atlas_ne2000_supervisor","atlas_ne2000_supervised_frontend","atlas_ne2000_admin_cdc")

O="core.nic."
T=O+"transport."
A="admin_transport.admin_mailbox."
BUNDLES=((T+"h_launch",T+"d_capture",183,"h_clk","clk"),
         (T+"d_launch",T+"h_capture",186,"clk","h_clk"),
         (A+"h_launch",A+"d_capture",195,"a_clk","clk"),
         (A+"d_launch",A+"h_capture",397,"clk","a_clk"))
CONTROLS=((T+"req_toggle",T+"request_sync","h_clk","clk"),
          (T+"reply_toggle",T+"response_sync","clk","h_clk"),
          (T+"h_reset_release",T+"h_up_sync","h_clk","clk"),
          (T+"d_reset_release",T+"d_up_sync","clk","h_clk"),
          (O+"run_enable",O+"run_sync","clk","h_clk"),
          (O+"ack",O+"ack_sync","h_clk","clk"),
          (A+"req_toggle",A+"request_sync","a_clk","clk"),
          (A+"reply_toggle",A+"response_sync","clk","a_clk"),
          (A+"h_reset_release",A+"h_up_sync","a_clk","clk"),
          (A+"d_reset_release",A+"d_up_sync","clk","a_clk"))
RESETS=((T+"h_reset_release","h_clk",O+"mailbox_reset"),
        (T+"d_reset_release","clk",O+"mailbox_reset"),
        (O+"h_control_release","h_clk",O+"mailbox_reset"),
        (O+"d_control_release","clk",O+"mailbox_reset"),
        (A+"h_reset_release","a_clk","rst"),
        (A+"d_reset_release","clk","rst"))

def audit(m,report_path=None):
    cells=m["cells"]; nets=m["netnames"]
    def bits(n):
        assert n in nets,("missing structural endpoint",n)
        return nets[n]["bits"]
    clocks={bits(c)[0]:c for c in ("h_clk","clk","a_clk")}
    qinfo={}; sinks=collections.defaultdict(list); graph=collections.defaultdict(set)
    uses=collections.defaultdict(list)
    for name,c in cells.items():
        con=c["connections"]
        ins={k:v for k,v in con.items() if c["port_directions"][k]=="input"}
        outs={k:v for k,v in con.items() if c["port_directions"][k]=="output"}
        for port,bb in ins.items():
            for b in bb:
                if isinstance(b,int):uses[b].append((name,port))
        if "dff" in c["type"]:
            cl=clocks[con["CLK"][0]]
            assert int(c["parameters"]["CLK_POLARITY"],2)==1,name
            for i,(q,d) in enumerate(zip(con["Q"],con["D"])):
                assert q not in qinfo
                qinfo[q]=(cl,d,c,name)
                if isinstance(d,int):sinks[d].append((cl,q,"D"))
            for port,bb in ins.items():
                if port in ("CLK","D"):continue
                for b in bb:
                    if isinstance(b,int):sinks[b].append((cl,con["Q"][0],port))
        elif c["type"]=="$mem_v2":
            # The actual packet RAMs are synchronous NIC-domain storage.
            assert all(clocks[x]=="clk" for x in con["RD_CLK"]+con["WR_CLK"] if isinstance(x,int))
            # Small register-file arrays have asynchronous read ports;
            # treat their inputs as NIC sinks and output state as NIC
            # origins, conservatively also propagate address dependence.
            if "0" in c["parameters"]["RD_CLK_ENABLE"]:
                for x in con["RD_ADDR"]:
                    if isinstance(x,int):graph[x].update(con["RD_DATA"])
            for q in con["RD_DATA"]:qinfo[q]=("clk",None,c,name)
            for port,bb in ins.items():
                if port in ("RD_CLK","WR_CLK"):continue
                for b in bb:
                    if isinstance(b,int):sinks[b].append(("clk",con["RD_DATA"][0],port))
        else:
            assert not any(x in c["type"] for x in ("latch","dff","mem")),name
            # Conservative all-input-to-all-output cone. May overapproximate
            # but must never omit an unexpected cross-domain dependency.
            dest={b for bb in outs.values() for b in bb if isinstance(b,int)}
            for bb in ins.values():
                for b in bb:
                    if isinstance(b,int):graph[b].update(dest)
    expected=set()
    for a,b,n,src,dst in BUNDLES:
        aa,bb=bits(a),bits(b)
        assert len(aa)==len(bb)==n
        for x,y in zip(aa,bb):
            assert qinfo[x][0]==src and qinfo[y][:2]==(dst,x),(a,b,x,y)
            expected.add((x,y,"D"))
    for a,b,src,dst in CONTROLS:
        x=bits(a)[-1];y,z=bits(b)
        assert x in qinfo and qinfo[x][0]==src,("registration",a)
        assert qinfo[y][:2]==(dst,x) and qinfo[z][:2]==(dst,y),b
        assert uses[y]==[(qinfo[z][3],"D")],("first stage fanout",b,uses[y])
        expected.add((x,y,"D"))
    for name,cl,reset in RESETS:
        y,z=bits(name);c=qinfo[y][2]
        assert qinfo[y][0]==qinfo[z][0]==cl and c is qinfo[z][2]
        assert c["type"]=="$adff" and c["connections"]["ARST"]==bits(reset)
        assert c["parameters"]["ARST_POLARITY"]=="1" and c["parameters"]["ARST_VALUE"]=="00"
        assert c["connections"]["D"]==["1",y] and uses[y]==[(qinfo[z][3],"D")]
    run=qinfo[bits(O+"run_enable")[0]][2]
    assert run["type"] in ("$adff","$adffe"),"run launch must be locally reset"
    assert run["connections"]["ARST"]==bits(O+"d_control_up")
    assert int(run["parameters"]["ARST_POLARITY"],2)==0 and run["parameters"]["ARST_VALUE"]=="0"
    # Functional data/control is distinct from intentional ordinary
    # asynchronous reset assertion. The latter also masks ready/valid
    # immediately; do not treat its fanout as blanket timing exceptions.
    reset_node=bits(O+"mailbox_reset")[0]
    reset_origin=bits("core.supervisor.reset_q")[0]
    def reach(origin,block=None):
        seen=set();work=[origin]
        while work:
            b=work.pop()
            if b in seen or b==block:continue
            seen.add(b);work.extend(graph[b]-seen)
        return seen
    def cross(origin,src,block=None):
        return {(origin,q,port) for b in reach(origin,block)
                    for dst,q,port in sinks[b] if dst!=src}
    def reset_sinks(origin):
        # Exact post-optimization sink inventory (shared EN/ARST is
        # represented by first Q, D by actual bit). Two h_state D bits.
        return {(origin,bits(n)[i],port) for n,i,port in [
            (T+"req_toggle",0,"EN"),(T+"h_launch",0,"EN"),(T+"h_capture",0,"EN"),
            (T+"h_state",0,"D"),(T+"h_state",1,"D"),(T+"h_state",0,"EN"),
            (O+"ack",0,"D"),(O+"ack",0,"EN"),
            (T+"h_reset_release",0,"ARST"),(O+"h_control_release",0,"ARST")]}
    reset_expected=reset_sinks(reset_origin)
    assert reset_node in reach(reset_origin)
    assert cross(reset_origin,"clk",reset_node)==set(),"reset_q bypasses reset net"
    observed=set()
    for origin,(src,*_) in qinfo.items():observed.update(cross(origin,src))
    assert observed==expected|reset_expected,("unexpected or missing crossing",observed-(expected|reset_expected),(expected|reset_expected)-observed)
    # Primary port ownership is explicit. Coordinated rst is an external
    # reset prerequisite; local loss is the only nonclock port permitted
    # to reach ordinary foreign state, by the same reset net.
    admin_ports=set("a_cmd_valid a_cmd_ready a_cmd_epoch a_cmd_id a_cmd_arg a_cmd_op a_rsp_valid a_rsp_ready a_rsp_epoch a_rsp_id a_rsp_arg a_rsp_next_epoch a_rsp_op a_rsp_result a_rsp_status a_rsp_session a_rsp_ticket a_drained".split())
    host_ports=set("h_req_valid h_req_ready h_req_lane h_req_session h_req_token h_req_op h_req_index h_req_data h_rsp_valid h_rsp_ready h_rsp_accepted h_rsp_lane h_rsp_session h_rsp_token h_rsp_op h_rsp_index h_rsp_data h_rsp_result h_drained".split())
    nic_ports=set("loss peer_reset_confirmed host_fault req_valid req_write req_word req_port req_wdata req_ready rsp_valid rsp_error rsp_ready rsp_rdata irq".split())
    assert set(m["ports"])==admin_ports|host_ports|nic_ports|{"rst","clk","h_clk","a_clk"},"port ownership list needs review"
    def port_domain(name):
        if name in admin_ports:return "a_clk"
        if name in host_ports:return "h_clk"
        assert name in nic_ports,name
        return "clk"
    output_foreign={}
    outputs=collections.defaultdict(set)
    for name,p in m["ports"].items():
        if p["direction"]=="output":
            for b in p["bits"]:
                if isinstance(b,int):outputs[b].add((name,port_domain(name)))
    def foreign_outputs(origin,src,block=None):
        return {(name,domain) for b in reach(origin,block) for name,domain in outputs[b] if domain!=src}
    for name,p in m["ports"].items():
        if p["direction"]!="input" or name in ("rst","clk","h_clk","a_clk"):continue
        for b in p["bits"]:
            if name=="loss":
                assert cross(b,"clk")==reset_sinks(b),"loss fanout differs"
                assert cross(b,"clk",reset_node)==set(),"loss bypasses reset net"
                foreign=foreign_outputs(b,"clk")
                assert foreign_outputs(b,"clk",reset_node)==set(),"loss bypasses reset output mask"
                output_foreign[name]=foreign
            else:
                assert not cross(b,port_domain(name)),("foreign input path",name,cross(b,port_domain(name)))
                assert not foreign_outputs(b,port_domain(name)),("foreign input output",name,foreign_outputs(b,port_domain(name)))
    for b,(src,*_) in qinfo.items():
        foreign=foreign_outputs(b,src)
        if b==reset_origin:
            assert foreign_outputs(b,src,reset_node)==set(),"reset_q bypasses output mask"
            output_foreign["reset_q"]=foreign
        else:assert not foreign,("foreign register output",b,foreign)
    wanted_mask={(n,"h_clk") for n in ("h_rsp_op","h_drained","h_rsp_accepted","h_rsp_index",
        "h_rsp_data","h_rsp_token","h_rsp_session","h_rsp_valid","h_rsp_lane","h_rsp_result","h_req_ready")}
    assert output_foreign=={"loss":wanted_mask,"reset_q":wanted_mask},("ordinary reset output masks",output_foreign)
    roots={b for b in qinfo if reset_node in reach(b)}
    assert roots=={reset_origin},"unexpected registered ordinary reset owner"
    in_roots={n for n,p in m["ports"].items() if p["direction"]=="input" and
              any(reset_node in reach(b) for b in p["bits"])}
    assert in_roots=={"rst","loss"},"unexpected external ordinary reset owner"
    if report_path:
        rows=[]
        for launch,capture,width,src,dst in BUNDLES:
            rows.extend({"kind":"bundled_data","source":f"{launch}[{i}]","target":f"{capture}[{i}]",
                         "src_clock":src,"dst_clock":dst,"sink":"D"} for i in range(width))
        for source,chain,src,dst in CONTROLS:
            base=source if len(bits(source))==1 else source+"[1]"
            rows.append({"kind":"control_first_stage","source":base,"target":chain+"[0]",
                         "src_clock":src,"dst_clock":dst,"sink":"D"})
        # Map reset sinks to exact selected named bit aliases, rather than
        # unstable cell IDs. EN and ARST represent one shared cell input.
        for _,q,port in sorted(reset_expected,key=lambda r:(r[1],r[2])):
            choices=[n for n in (T+"req_toggle",T+"h_launch",T+"h_capture",T+"h_state",O+"ack",T+"h_reset_release",O+"h_control_release") if q in bits(n)]
            assert len(choices)==1
            n=choices[0]
            name=n if len(bits(n))==1 else f"{n}[{bits(n).index(q)}]"
            rows.append({"kind":"ordinary_reset_fanout","source":"core.supervisor.reset_q","target":name,
                         "src_clock":"clk","dst_clock":"h_clk","sink":port})
        assert len(rows)==981
        report={"top":TOP,"paths":rows,"reset_release_chains":[{"chain":n,"clock":cl,"reset":r} for n,cl,r in RESETS],
                "ordinary_loss_primary_input_same_reset_sinks":10,
                "ordinary_reset_output_masks":sorted(n for n,_ in wanted_mask),
                "port_domains":{n:port_domain(n) for n in sorted(admin_ports|host_ports|nic_ports)},
                "limitations":"Generic RTL register audit; no post-fit node, reset timing, route, MTBF or STA proof."}
        report_path.write_text(json.dumps(report,indent=2)+"\n")
    return len(expected),len(reset_expected)

def netlist(yosys,overrides,out):
    sources=[overrides.get(q,HW/(q+".sv")) for q in (TOP,*FILES)]
    cmd="read_verilog -sv "+" ".join(f'"{p}"' for p in sources)
    cmd+=f'; hierarchy -check -top {TOP}; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json "{out}"'
    subprocess.run([yosys,"-Q","-T","-q","-p",cmd],check=True)
    return json.loads(out.read_text())["modules"][TOP]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--yosys",default="yosys");p.add_argument("--mutations",action="store_true");p.add_argument("--inventory",type=Path);a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        assert audit(netlist(a.yosys,{},d/"net.json"),a.inventory)==(971,10)
        print("PASS 971 registered functional crossings (961 data + 10 control), 10 separate ordinary reset fanout sinks, six reset release chains, exact primary port domains and output masks")
        if a.mutations:
            ordinary="atlas_ne2000_host_cdc_frontend"
            mailbox="atlas_ne2000_cdc_mailbox"
            admin="atlas_ne2000_admin_cdc"
            ordinary_text=(HW/(ordinary+".sv")).read_text()
            cases=[
                ("run_decode",ordinary,ordinary_text.split("    logic run_enable;")[1].split("    always_ff @(posedge h_clk)")[0], "\n    assign run_enable=state==START||state==RUNNING;\n"),
                ("first_stage_fanout",ordinary,".h_stop(!h_control_up||!run_sync[1])",".h_stop(!h_control_up||!run_sync[0])"),
                ("bit_rotation",mailbox,"d_capture<=h_launch;","d_capture<={h_launch[REQUEST_BITS-2:0],h_launch[REQUEST_BITS-1]};"),
                ("foreign_enable",ordinary,"else if(h_drained)ack<=0;","else if(h_drained&&active)ack<=0;"),
                ("reset_stage_used",mailbox,"wire h_up=h_reset_release[1]","wire h_up=h_reset_release[0]"),
                ("admin_reset_coupled",admin,".reset(rst),.h_stop",".reset(rst||loss),.h_stop"),
                ("raw_admin_output",TOP,".a_rsp_ticket(a_rsp_ticket),.a_drained(a_drained),",".a_rsp_ticket(),.a_drained(a_drained),"),
                ("reset_bypass",ordinary,"else if(h_drained)ack<=0;","else if(h_drained||transport_reset)ack<=0;"),
                ("foreign_admin_input",admin,".reset(rst),.h_stop(1'b0)",".reset(rst),.h_stop(loss)"),
            ]
            for label,module,old,new in cases:
                content=(HW/(module+".sv")).read_text()
                assert content.count(old)==1,label
                content=content.replace(old,new)
                if label=="raw_admin_output":
                    content=content.replace("endmodule","assign a_rsp_ticket=admin_live_epoch;\nendmodule")
                mutant=d/(label+".sv");mutant.write_text(content)
                try:
                    audit(netlist(a.yosys,{module:mutant},d/"net.json"))
                except AssertionError as e: print("Reject",label,str(e)[:180],flush=True)
                else: raise AssertionError("structural mutant survived: "+label)
            print(f"PASS {len(cases)} deliberate three-clock structural defects rejected")
if __name__=="__main__":main()

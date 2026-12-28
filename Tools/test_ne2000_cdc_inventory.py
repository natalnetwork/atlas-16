#!/usr/bin/env python3
"""Audit the exact full-profile CDC register-to-register crossings, not placement."""
import argparse, collections, json, subprocess, tempfile
from pathlib import Path
from test_ne2000_host_cdc_frontend import HW, FILES, TOP

BUNDLES=(("transport.h_launch","transport.d_capture",183,"h_clk","clk"),
         ("transport.d_launch","transport.h_capture",186,"clk","h_clk"))
CONTROLS=(("transport.req_toggle","transport.request_sync","h_clk","clk"),
          ("transport.reply_toggle","transport.response_sync","clk","h_clk"),
          ("transport.h_reset_release","transport.h_up_sync","h_clk","clk"),
          ("transport.d_reset_release","transport.d_up_sync","clk","h_clk"),
          ("run_enable","run_sync","clk","h_clk"),
          ("ack","ack_sync","h_clk","clk"))
RESETS=(("transport.h_reset_release","h_clk"),("transport.d_reset_release","clk"),
        ("h_control_release","h_clk"),("d_control_release","clk"))

def audit(m):
    cells=m["cells"]; nets=m["netnames"]
    def bits(n):
        assert n in nets,("missing structural endpoint",n)
        return nets[n]["bits"]
    clocks={bits(c)[0]:c for c in ("h_clk","clk")}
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
    for name,cl in RESETS:
        y,z=bits(name);c=qinfo[y][2]
        assert qinfo[y][0]==qinfo[z][0]==cl and c is qinfo[z][2]
        assert c["type"]=="$adff" and c["connections"]["ARST"]==bits("mailbox_reset")
        assert c["parameters"]["ARST_POLARITY"]=="1" and c["parameters"]["ARST_VALUE"]=="00"
        assert c["connections"]["D"]==["1",y] and uses[y]==[(qinfo[z][3],"D")]
    run=qinfo[bits("run_enable")[0]][2]
    assert run["type"] in ("$adff","$adffe"),"run launch must be locally reset"
    assert run["connections"]["ARST"]==bits("d_control_up")
    assert int(run["parameters"]["ARST_POLARITY"],2)==0 and run["parameters"]["ARST_VALUE"]=="0"
    # Enumerate every cross-domain path from a register or synchronous
    # memory output to a sequential input, including enables/resets.
    observed=set()
    for origin,(src,*_) in qinfo.items():
        seen=set();work=[origin]
        while work:
            b=work.pop()
            if b in seen:continue
            seen.add(b)
            for dst,q,port in sinks[b]:
                if dst!=src:observed.add((origin,q,port))
            work.extend(graph[b]-seen)
    assert observed==expected,("unexpected or missing crossing",observed-expected,expected-observed)
    return len(observed)

def netlist(yosys,wrapper,mailbox,out):
    sources=[wrapper,mailbox,*[HW/(q+".sv") for q in FILES if q!="atlas_ne2000_cdc_mailbox"]]
    cmd="read_verilog -sv "+" ".join(f'"{p}"' for p in sources)
    cmd+=f'; hierarchy -check -top {TOP}; flatten; proc; opt; memory -nomap; opt; check -assert; scc -expect 0; write_json "{out}"'
    subprocess.run([yosys,"-Q","-T","-q","-p",cmd],check=True)
    return json.loads(out.read_text())["modules"][TOP]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--yosys",default="yosys");p.add_argument("--mutations",action="store_true");a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);wrapper=HW/(TOP+".sv");mailbox=HW/"atlas_ne2000_cdc_mailbox.sv"
        print("PASS",audit(netlist(a.yosys,wrapper,mailbox,d/"net.json")),"exact registered crossings (369 data + 6 control), four reset release chains")
        if a.mutations:
            cases=[
                # Existing unregistered decode, deliberately reintroduced.
                ("run_decode",wrapper,wrapper.read_text().split("    logic run_enable;")[1].split("    always_ff @(posedge h_clk)")[0], "\n    assign run_enable=state==START||state==RUNNING;\n",None,None),
                ("first_stage_fanout",wrapper,".h_stop(!h_control_up||!run_sync[1])",".h_stop(!h_control_up||!run_sync[0])",None,None),
                ("bypass_capture",mailbox,"d_capture<=h_launch;","d_capture<={h_launch[REQUEST_BITS-2:0],h_launch[REQUEST_BITS-1]};",None,None),
                ("async_foreign_enable",wrapper,"else if(h_drained)ack<=0;","else if(h_drained&&active)ack<=0;",None,None),
                ("reset_stage_used",mailbox,"wire h_up=h_reset_release[1]","wire h_up=h_reset_release[0]",None,None),
            ]
            for label,src,old,new,old2,new2 in cases:
                content=src.read_text()
                assert content.count(old)==1,label
                content=content.replace(old,new)
                if old2:
                    assert content.count(old2)==1,label
                    content=content.replace(old2,new2)
                mutant=d/(label+".sv");mutant.write_text(content)
                try:
                    audit(netlist(a.yosys,mutant if src==wrapper else wrapper,mutant if src==mailbox else mailbox,d/"net.json"))
                except AssertionError as e: print("Reject",label,str(e)[:180])
                else: raise AssertionError("structural mutant survived: "+label)
            print(f"PASS {len(cases)} deliberate full-profile structural defects rejected")
if __name__=="__main__":main()

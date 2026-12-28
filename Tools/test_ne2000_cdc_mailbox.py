#!/usr/bin/env python3
"""Coherent two-clock mailbox: varied clocks, lost reply and independent stalls."""
import argparse,json,shutil,subprocess,tempfile
from pathlib import Path
HW=Path(__file__).resolve().parents[1]/"Hardware"
RATIOS=((5,7),(7,5),(3,19),(17,3),(5,5),(11,13))
MUTANTS={
    "omit_remote_ready_host":("!reset&&h_up&&d_up_sync[1]","!reset&&h_up"),
    "omit_remote_ready_peer":("!reset&&d_up&&h_up_sync[1]","!reset&&d_up"),
    "ignore_stop":("h_live&&!h_stop&&h_state==H_IDLE","h_live&&h_state==H_IDLE"),
    "early_peer_reply":("d_live&&d_state==D_WAIT","d_live&&(d_state==D_WAIT||d_state==D_OFFER)"),
    "wrong_request_data":("d_capture<=h_launch;","d_capture<=~h_launch;"),
    "unlatched_request":("d_req_valid?d_capture:'0","d_req_valid?h_req_payload:'0"),
    "wrong_response_data":("h_capture<=d_launch;","h_capture<=~d_launch;"),
    "unlatched_response":("h_rsp_valid?h_capture:'0","h_rsp_valid?d_rsp_payload:'0"),
    "no_request_toggle":("req_toggle<=~req_toggle","req_toggle<=req_toggle"),
    "bad_reply_toggle":("reply_toggle<=d_seen","reply_toggle<=~d_seen"),
    "early_host_drain":("assign h_drained=h_live&&h_state==H_IDLE;","assign h_drained=h_live;"),
    "early_host_ready":("h_live&&!h_stop&&h_state==H_IDLE","h_live&&!h_stop"),
}
def run(cc,vv,source,path,ratio,negative=False):
    hh,dh=ratio;out=path/"mailbox"
    subprocess.run(cc+["-g2012","-s","tb_ne2000_cdc_mailbox",
      "-P",f"tb_ne2000_cdc_mailbox.HH={hh}","-P",f"tb_ne2000_cdc_mailbox.DH={dh}",
      "-o",str(out),str(source),str(HW/"tb_ne2000_cdc_mailbox.sv")],check=True)
    r=subprocess.run(vv+[str(out)],text=True,capture_output=True,timeout=30)
    if negative:
        assert r.returncode and "FATAL:" in r.stdout and "check " in r.stdout,r.stdout+r.stderr
        print(r.stdout.splitlines()[0])
    else:
        print(r.stdout,end="");r.check_returncode()
def shape(yosys,source,path):
    out=path/"shape.json"
    cmd=(f'read_verilog -sv "{source}"; hierarchy -check -top atlas_ne2000_cdc_mailbox; '
         'proc; opt; memory -nomap; opt; check -assert; scc -expect 0; '+f'write_json "{out}"')
    subprocess.run([yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=60)
    m=json.loads(out.read_text())["modules"]["atlas_ne2000_cdc_mailbox"]
    cells=m["cells"];nets=m["netnames"]
    assert not any("latch" in c["type"] or "mem" in c["type"] for c in cells.values())
    # Generic synthesis must retain each exact two-control-stage path.
    # Inspect actual D/Q and clock in the flattened netlist, not source annotations.
    def bits(name):return nets[name]["bits"]
    def registers(clock):
        reg={}
        for c in cells.values():
            if "dff" not in c["type"]:continue
            con=c["connections"]
            if con["CLK"]!=bits(clock):continue
            polarity=int(c["parameters"]["CLK_POLARITY"],2)
            assert polarity==1
            for q,d in zip(con["Q"],con["D"]):reg[q]=d
        return reg
    for name,clock,src in (("request_sync","d_clk","req_toggle"),
                           ("response_sync","h_clk","reply_toggle"),
                           ("h_up_sync","d_clk","h_up"),
                           ("d_up_sync","h_clk","d_up")):
        stage=bits(name);reg=registers(clock)
        # synchronous reset becomes a mux or SDFF. Mapped D inputs either
        # equal raw stage or select reset zero on a local control.
        def from_input(d,q):
            if d==q:return True
            for c in cells.values():
                con=c["connections"]
                if c["type"]=="$mux" and d in con["Y"]:
                    k=con["Y"].index(d)
                    if q in (con["A"][k],con["B"][k]) and "0" in (con["A"][k],con["B"][k]):return True
            return False
        assert len(stage)==2 and all(q in reg for q in stage),(name,stage)
        assert from_input(reg[stage[0]],bits(src)[0]) and from_input(reg[stage[1]],stage[0]),(name,stage,reg)
    # First stages may only feed the next synchronizer stage, never
    # functional logic. Reset-release uses async assert, two shift stages.
    for name in ("request_sync","response_sync","h_up_sync","d_up_sync",
                 "h_reset_release","d_reset_release"):
        first=bits(name)[0]
        uses=[(c["type"],port) for c in cells.values()
              for port,connections in c["connections"].items()
              if c["port_directions"][port]=="input" and first in connections]
        assert len(uses)==1 and uses[0][1]=="D",(name,"first-stage fanout",uses)
    for name,clock in (("h_reset_release","h_clk"),("d_reset_release","d_clk")):
        stage=bits(name)
        reset_regs=[c for c in cells.values() if c["type"]=="$adff" and
                    c["connections"]["Q"]==stage]
        assert len(reset_regs)==1,name
        c=reset_regs[0]
        assert c["connections"]["ARST"]==bits("reset") and c["connections"]["CLK"]==bits(clock),name
        assert c["parameters"]["ARST_POLARITY"]=="1" and c["parameters"]["ARST_VALUE"]=="00",name
        assert c["connections"]["D"]==["1",stage[0]],name
    # Every bundled-data bit is a local register sampled directly from
    # the corresponding stable launch register; no bitwise sync bank.
    for launch,capture,clock in (("h_launch","d_capture","d_clk"),("d_launch","h_capture","h_clk")):
        a,b=bits(launch),bits(capture);reg=registers(clock)
        assert len(a)==len(b) and all(q in reg and from_input(reg[q],v) for v,q in zip(a,b)),capture
    ff=sum(int(c["parameters"]["WIDTH"],2) for c in cells.values() if "dff" in c["type"])
    assert 750<=ff<=780,ff
    print(f"PASS generic CDC shape: {ff} FF bits, four two-stage control chains, two reset-release chains and full bundled capture, no RAM/latch/SCC")
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iverilog-root",type=Path)
    parser.add_argument("--yosys")
    parser.add_argument("--mutations",action="store_true")
    a=parser.parse_args()
    if a.iverilog_root:
        tool=a.iverilog_root.resolve();lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)];vv=[str(tool/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:parser.error("Icarus required")
    source=HW/"atlas_ne2000_cdc_mailbox.sv"
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        for ratio in RATIOS:run(cc,vv,source,path,ratio)
        if a.mutations:
            original=source.read_text()
            for name,(old,new) in MUTANTS.items():
                assert original.count(old)==1,(name,old)
                mutant=path/(name+".sv");mutant.write_text(original.replace(old,new))
                print("Reject",name);run(cc,vv,mutant,path,(5,7),True)
            print(f"PASS {len(MUTANTS)} deliberate CDC logic defects rejected")
        if a.yosys:
            shape(a.yosys,source,path)
            if a.mutations:
                original=source.read_text()
                for name,old,new in (
                    ("request_first_stage_fanout","D_IDLE:if(request_sync[1]!=d_seen)","D_IDLE:if(request_sync[0]!=d_seen)"),
                    ("response_first_stage_fanout","H_WAIT:if(response_sync[1]==req_toggle)","H_WAIT:if(response_sync[0]==req_toggle)"),
                    ("reset_first_stage_fanout","wire h_up=h_reset_release[1]","wire h_up=h_reset_release[0]"),
                ):
                    assert original.count(old)==1,name
                    mutant=path/(name+".sv");mutant.write_text(original.replace(old,new))
                    try:shape(a.yosys,mutant,path)
                    except AssertionError as e:print(f"Reject structural {name}: {str(e)[:200]}")
                    else:raise AssertionError(f"structural mutation survived: {name}")
                print("PASS three first-stage fanout defects rejected structurally")
if __name__=="__main__":main()

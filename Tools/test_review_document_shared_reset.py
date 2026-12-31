"""Synthetic reproduction of Quartus 25.1 shared reset serialization.
Real vendor input remains private; only independently generated fixtures here.
"""
import tempfile
from pathlib import Path
from test_review_document_file_qsys import fixture,MODULE
from review_full_file_qsys import review
from review_file_qsys import roles
PORT="overlay_ingress_reset_sink_reset_bridge_in_reset_reset"
ENDS={"overlay_ingress_slave":6,"file_windows_afsb":8,"file_windows_afge":5,"file_admin_window_slave":5,"file_adw_window_slave":5}
def shared_fixture(root,src):
    meta,top,qip,sub=fixture(root,src)
    s=top.read_text()
    for n in ("file_windows","file_admin_window","file_adw_window"):
        key=f".{n}_reset_sink_reset_bridge_in_reset_reset(overlay_reset)"
        assert key in s
        s=s.replace(",\n"+key,"",1)
    top.write_text(s)
    f=sub/(MODULE+"_mm_interconnect_0.v")
    header=["input wire clk_0_clk_clk",f"input wire {PORT}"]
    body=[]
    for end,width in ENDS.items():
        params=roles(width)
        for role,(di,w) in params.items():
            d="output" if di=="Input" else "input"
            header.append(d+" wire "+(f"[{w-1}:0] " if w>1 else "")+end+"_"+role)
        clock=f".clk(clk_0_clk_clk), .reset({PORT})"
        body.append("altera_merlin_slave_translator "+end+"_translator("+clock+", "+", ".join(f".av_{r}({end}_{r})" for r in params)+");")
        body.append("altera_merlin_slave_agent "+end+"_agent("+clock+");")
        for suffix in ("rsp_fifo","rdata_fifo"):body.append("altera_avalon_sc_fifo "+end+"_agent_"+suffix+"("+clock+");")
    f.write_text("module "+MODULE+"_mm_interconnect_0("+",\n".join(header)+");\n"+"\n".join(body)+"\nendmodule\n")
    qip.write_text(qip.read_text()+f'set_global_assignment -name VERILOG_FILE [file join $::quartus(qip_path) "submodules/{f.name}"]\n')
    return meta,top,qip,f
def main():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)/"candidate";meta,top,qip,f=shared_fixture(root,Path(td)/"synthetic")
        result=review(root,document=True)
        assert not result["physical_access_allowed"] and not result["authority_proven"]
        mutations=0
        def wrong(path,old,new):
            nonlocal mutations
            raw=path.read_text();assert old in raw;path.write_text(raw.replace(old,new,1))
            try:review(root,document=True)
            except (ValueError,OSError):mutations+=1
            else:raise AssertionError("accepted "+old)
            finally:path.write_text(raw)
        for end in ENDS:
            wrong(f,f"{end}_agent(.clk(clk_0_clk_clk), .reset({PORT})",f"{end}_agent(.clk(clk_0_clk_clk), .reset(1'b0)")
            wrong(f,f"{end}_translator(.clk(clk_0_clk_clk), .reset({PORT})",f"{end}_translator(.clk(clk_0_clk_clk), .reset(1'b0)")
            wrong(f,f".av_address({end}_address)",".av_address(5'b0)")
            wrong(f,f"{end}_agent_rsp_fifo(.clk(clk_0_clk_clk)",f"{end}_agent_rsp_fifo(.clk(1'b0)")
        wrong(qip,f"submodules/{f.name}", "submodules/fabric.v")
        wrong(top,f".{PORT}(overlay_reset)",f".{PORT}(1'b0)")
        assert review(root,document=True)==result
        print("PASS document shared reset structural coverage;",mutations,"defects rejected")
if __name__=="__main__":main()

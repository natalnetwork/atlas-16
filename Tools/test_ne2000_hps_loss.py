#!/usr/bin/env python3
"""Independent hardware reset/fail-closed loss indication; offline only."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from prepare_hps_ddr import derive

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / "Hardware"
TOP = "atlas_ne2000_hps_loss"
TB = "tb_ne2000_hps_loss"
BEHAVIOR_MUTANTS = {
    "miss_short_reset": ("@(posedge clk or posedge capture_reset)", "@(posedge clk)"),
    "ignore_hardware_reset": ("rst||hps_reset_active", "rst"),
    "ignore_service_loss": ("reset_sample[1]||service_loss", "reset_sample[1]"),
    "startup_open": ("loss<=1'b1;", "loss<=1'b0;"),
    "reset_release_stuck": ("{reset_hold[0],1'b0}", "2'b11"),
    "early_reset_release": ("if(capture_reset)reset_hold<=2'b11;", "if(capture_reset)reset_hold<=2'b00;"),
}
STRUCTURE_MUTANTS = {
    "bypass_second_stage": ("loss<=reset_sample[1]||service_loss;", "loss<=reset_sample[0]||service_loss;"),
    "bypass_resynchronizer": ("loss<=reset_sample[1]||service_loss;", "loss<=reset_hold[1]||service_loss;"),
    "raw_hardware_into_output": ("loss<=reset_sample[1]||service_loss;", "loss<=reset_sample[1]||service_loss||hps_reset_active;"),
    "shorten_hold": ("{reset_hold[0],1'b0}", "2'b00"),
}

def inspect_shape(netlist):
    m = netlist["modules"][TOP]
    ports = m["ports"]
    assert set(ports) == {"clk","rst","hps_reset_active","service_loss","loss"}
    def b(name):
        assert name in m["netnames"], name
        return m["netnames"][name]["bits"]
    cells = list(m["cells"].values())
    def cell(typ, q):
        choices = [c for c in cells if c["type"] == typ and c["connections"].get("Q") == q]
        assert len(choices) == 1, (typ, q)
        return choices[0]
    def or_gate(y, inputs):
        hit = [c for c in cells if c["type"] == "$logic_or" and c["connections"]["Y"] == y]
        assert len(hit) == 1
        c = hit[0]["connections"]
        assert {tuple(c["A"]),tuple(c["B"])} == {tuple(x) for x in inputs}
    hold, sample = b("reset_hold"), b("reset_sample")
    assert len(hold) == len(sample) == 2
    h = cell("$adff",hold); s = cell("$sdff",sample); l = cell("$sdff",b("loss"))
    assert h["connections"] == {"Q": hold, "D": ["0",hold[0]],"CLK":b("clk"),"ARST":b("capture_reset")}
    assert int(h["parameters"]["ARST_VALUE"],2) == 3
    assert int(h["parameters"]["ARST_POLARITY"],2) == 1
    or_gate(b("capture_reset"),[b("rst"),b("hps_reset_active")])
    assert s["connections"] == {"Q":sample,"D":[hold[1],sample[0]],"CLK":b("clk"),"SRST":b("rst")}
    assert int(s["parameters"]["SRST_VALUE"],2) == 3
    assert l["connections"]["CLK"] == b("clk") and l["connections"]["SRST"] == b("rst")
    assert int(l["parameters"]["SRST_VALUE"],2) == 1
    or_gate(l["connections"]["D"],[[sample[1]],b("service_loss")])
    # No other cell may be driven by either first stage, raw reset or
    # hold output: exact five-cell shape enumerates all connections.
    assert len(cells) == 5 and all(int(c["parameters"]["CLK_POLARITY"],2)==1 for c in (h,s,l))
    assert all(int(c["parameters"]["SRST_POLARITY"],2)==1 for c in (s,l))

def source_topology(tmp):
    """Static check of source candidate, explicitly not generated/fitted."""
    profile = tmp / "source"
    derive(profile, native_pointer=True)
    q = ET.parse(profile / "atlas_ddr_hps.qsys").getroot()
    sources = [c.get("start") for c in q.findall("connection") if c.get("kind") == "reset"
               and c.get("end") == "ddr_guard.reset_sink"]
    assert sources == ["hps_0.h2f_reset"]
    assert not any(i.get("internal") == "hps_0.h2f_reset" for i in q.findall("interface"))
    tcl = (profile / "ip/atlas_hps_ddr_guard/atlas_hps_ddr_guard_hw.tcl").read_text()
    for line in ("set_interface_property reset_sink associatedClock clock_sink",
                 "set_interface_property reset_sink synchronousEdges DEASSERT",
                 "add_interface_port reset_sink port_rst reset Input 1",
                 "add_interface_port ddr_ctrl port_reset_active port_reset_active Output 1"):
        assert line in tcl
    guard = (profile / "ip/atlas_hps_ddr_guard/atlas_hps_ddr_guard.sv").read_text()
    assert "assign port_reset_active=port_rst;" in guard
    board = (HW / "hps_ddr_board/atlas_hps_ddr_board_top.sv").read_text()
    assert ".ddr_ctrl_port_reset_active(port_reset_active)" in board
    assert "atlas_ne2000_hps_loss" not in board
    print("PASS HPS reset source topology candidate (not generated or physically bound)")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--iverilog-root",type=Path)
    p.add_argument("--yosys")
    p.add_argument("--mutations",action="store_true")
    a = p.parse_args()
    if a.iverilog_root:
        r=a.iverilog_root.resolve()
        lib=r/"lib/x86_64-linux-gnu/ivl"
        cc=[str(r/"bin/iverilog"),"-B",str(lib)]
        vv=[str(r/"bin/vvp"),"-M",str(lib)]
    else:
        cc=[shutil.which("iverilog")];vv=[shutil.which("vvp")]
        if not cc[0] or not vv[0]:p.error("Icarus required")
    src = HW/(TOP+".sv")
    original = src.read_text()
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t)
        def run(source, bad=False):
            exe=tmp/"test.vvp"
            subprocess.run(cc+["-g2012","-s",TB,"-o",str(exe),str(source),
                               str(HW/"atlas_ne2000_supervisor.sv"),str(HW/(TB+".sv"))],check=True)
            result=subprocess.run(vv+[str(exe)],capture_output=True,text=True,timeout=30)
            if bad:
                assert result.returncode and "FATAL:" in result.stdout and "check " in result.stdout,result.stdout+result.stderr
                print(result.stdout.splitlines()[0])
            else:
                print(result.stdout,end="");result.check_returncode()
        def synth(source):
            out=tmp/"net.json"
            cmd=f'read_verilog -sv "{source}"; hierarchy -check -top {TOP}; proc; opt; check -assert; scc -expect 0; write_json "{out}"'
            subprocess.run([a.yosys,"-Q","-T","-q","-p",cmd],check=True,timeout=60)
            return json.loads(out.read_text())
        def mutant(name,change):
            old,new=change
            assert original.count(old)==1,(name,old)
            f=tmp/(name+".sv");f.write_text(original.replace(old,new))
            return f
        source_topology(tmp)
        run(src)
        if a.mutations:
            for name,change in BEHAVIOR_MUTANTS.items():
                print("Reject",name,flush=True);run(mutant(name,change),True)
            print(f"PASS {len(BEHAVIOR_MUTANTS)} deliberate loss behavior defects rejected")
        if a.yosys:
            inspect_shape(synth(src))
            print("PASS generic netlist: two async hold stages, two synchronous sample stages, registered loss OR, no bypass")
            if a.mutations:
                for name,change in STRUCTURE_MUTANTS.items():
                    net=synth(mutant(name,change))
                    try:inspect_shape(net)
                    except AssertionError:print("Reject",name)
                    else:raise AssertionError("structural mutation survived: "+name)
                print(f"PASS {len(STRUCTURE_MUTANTS)} structural defects rejected")

if __name__=="__main__":main()

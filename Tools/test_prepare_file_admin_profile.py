"""AFSM source-only Qsys and actual board module wiring, not generated IP."""
import argparse,json,re,tempfile,subprocess
from pathlib import Path
import xml.etree.ElementTree as ET
from test_hps_ddr_board import declarations
from review_overlay_qsys_files import instances,one,EXPORTED
from verify_hps_ddr_generated import CONTROL
from verify_extended_hps import PORTS
from review_file_qsys import WINDOWS,roles,invert
from prepare_file_qsys import derive as files, MODULE as OLD
from prepare_file_board_shell import render as old_shell,BASE
from prepare_file_admin_profile import derive,render,MODULE,INSTANCE,COMPONENT,OFFSET,SPAN,TOP
ROOT=Path(__file__).resolve().parents[1];HW=ROOT/"Hardware"
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path,required=True);a=p.parse_args()
    iv=a.iverilog_root.resolve();bin=iv/"bin";libs=iv/"lib/x86_64-linux-gnu/ivl"
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);base=d/"base";new=d/"new";files(base);derive(new)
        a=ET.parse(base/(OLD+".qsys")).getroot();b=ET.parse(new/(MODULE+".qsys")).getroot()
        for tag in ("module","interface"):
            for el in a.findall(tag):
                assert ET.tostring(b.find(f"{tag}[@name='{el.get('name')}']"))==ET.tostring(el)
        before={ET.tostring(x) for x in a.findall("connection")};after={ET.tostring(x) for x in b.findall("connection")};assert before<=after
        extra=[x for x in b.findall("connection") if ET.tostring(x) not in before]
        assert {(x.get("start"),x.get("end"),x.get("kind")) for x in extra}=={
           ("hps_0.h2f_lw_axi_master",INSTANCE+".slave","avalon"),
           ("clk_0.clk",INSTANCE+".clock_sink","clock"),
           ("clk_0.clk_reset",INSTANCE+".reset_sink","reset"),
           ("hps_0.h2f_reset",INSTANCE+".reset_sink","reset")}
        c=one([x for x in extra if x.get("kind")=="avalon"],"AFSM")
        assert int(c.find("parameter[@name='baseAddress']").get("value"),0)==OFFSET==0x40880
        assert SPAN==128 and OFFSET%SPAN==0
        assert {x.get("name") for x in b.findall("interface")}-{x.get("name") for x in a.findall("interface")}=={"file_admin"}
        manifest=json.loads((new/(MODULE+"_source.json")).read_text())
        assert not manifest["physical_access_allowed"] and not manifest["fit_allowed"] and not manifest["protected_driver_supplied"]
        assert not manifest["generated_review_complete"] and not list(new.glob("*.sof"))
        tcl=(new/"ip"/COMPONENT/(COMPONENT+"_hw.tcl")).read_text()
        assert "trusted_" not in tcl and "owner_id" not in tcl
        for role,(di,w) in roles(5).items():
            assert f"add_interface_port slave h_{role} {role} {di} {w}" in tcl
            assert f"add_interface_port device d_{role} {role} "+("Output" if di=="Input" else "Input")+f" {w}" in tcl
        assert "add_interface_port device d_reset reset Output 1" in tcl
        prior=old_shell();source=(new/(TOP+".sv")).read_text();assert source==render()
        assert declarations(source,TOP)==declarations(BASE.read_text(),"atlas_hps_ddr_board_top")
        old_bind=one(instances(prior,OLD),"prior Qsys")[2];new_bind=one(instances(source,MODULE),"new Qsys")[2]
        assert {n:new_bind[n] for n in old_bind}==old_bind
        admin={f"file_admin_{r}":(di.lower(),w) for r,(di,w) in invert(roles(5)).items()};admin["file_admin_reset"]=("output",1)
        assert set(new_bind)-set(old_bind)==set(admin)
        assert all(new_bind[n]==n for n in admin)
        provider=one(instances(source,"atlas_file_supervisor_mmio"),"real provider")[2]
        for r in roles(5):assert provider["avs_"+r]=="file_admin_"+r
        for r in ("boot","lease","id"):assert provider["owner_"+r]=="file_owner_"+r
        assert provider["reset"]=="services_reset" and provider["clk"]=="CLOCK_50"
        assert "assign services_reset=!file_board_ready||file_admin_reset;" in source
        core=one(instances(source,"atlas16_top"),"guest")[2];assert not any("file_admin_" in v for v in core.values())
        # Compile candidate with the actual board provider and exactly
        # named synthetic Qsys black box, never vendor-generated HDL.
        old=BASE.read_text();old_outer=declarations(old,"atlas_hps_ddr_board_top")
        base_bind=one(instances(old,"atlas_ddr_hps"),"original Qsys")[2]
        hard={n:(old_outer[v.split("[")[0].strip()][0],1 if "[" in v else old_outer[v.split("[")[0].strip()][1])
              for n,v in base_bind.items() if n.startswith(("memory_","hps_0_hps_io_"))}
        baseports=dict(PORTS,**{"ddr_ctrl_"+k:v for k,v in CONTROL.items()},**hard)
        for n in ("hps_0_f2h_cold_reset_req_reset_n","hps_0_f2h_debug_reset_req_reset_n","hps_0_f2h_warm_reset_req_reset_n"):baseports[n]=("input",1)
        baseports.update({"hps_0_f2h_stm_hw_events_stm_hwevents":("input",28),"button_pio_external_connection_export":("input",2),"dipsw_pio_external_connection_export":("input",4),"led_pio_external_connection_export":("output",8)})
        ov={n:(di.lower(),w) for n,(di,w) in EXPORTED.items()}
        fw={f"file_{bus}_{role}":(di.lower(),w) for bus,(width,_,_) in WINDOWS.items() for role,(di,w) in invert(roles(width)).items()}
        ports=dict(baseports,**ov,**fw,**admin);assert set(ports)==set(new_bind)
        q=d/"fixture.v";q.write_text("module "+MODULE+"(\n"+",\n".join(f"{di} wire "+(f"[{w-1}:0] " if w>1 else "")+n for n,(di,w) in ports.items())+"\n); endmodule\n")
        sources=sorted(f for f in HW.glob("*.sv") if not f.name.startswith("tb_"))
        cmd=[str(bin/"iverilog"),"-B",str(libs),"-g2012","-I",str(HW),"-DATLAS_BEHAVIORAL_XSD_PHY","-s",TOP,
             "-o",str(d/"candidate.vvp"),str(q),str(new/(TOP+".sv")),*map(str,sources),str(HW/"video_selftest/atlas_diag_hdmi_init.sv"),str(HW/"experimental/atlas_reflected_file_crc.sv")]
        r=subprocess.run(cmd,capture_output=True,text=True);assert r.returncode==0,r.stderr
        assert not re.search(r"Port \d+ .*expects|not a port|Padding|Pruning",r.stderr),r.stderr
        try:derive(new);raise AssertionError("existing destination overwritten")
        except FileExistsError:pass
        print("PASS isolated AFSM relative source, actual provider shell elaboration, original board/Qsys pin bindings preserved; synthetic Qsys only")
if __name__=="__main__":main()

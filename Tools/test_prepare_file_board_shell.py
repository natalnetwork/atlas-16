"""Old pin contract + candidate logical wiring, synthetic interface stubs only."""
import argparse,re,subprocess,tempfile
from pathlib import Path
from test_hps_ddr_board import declarations
from review_overlay_qsys_files import instances,one,EXPORTED
from verify_hps_ddr_generated import CONTROL
from verify_extended_hps import PORTS
from review_file_qsys import WINDOWS,roles,invert
from prepare_file_board_shell import derive,TOP,PROVIDER,BASE,PROVIDER_PORTS
from generate_hps_full_board_project import render_qsf,BOARD,source_paths
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path,required=True);a=p.parse_args()
    iv=a.iverilog_root.resolve();bin=iv/"bin";libs=iv/"lib/x86_64-linux-gnu/ivl"
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);out=d/"candidate";derive(out)
        new=(out/(TOP+".sv")).read_text();old=BASE.read_text()
        assert declarations(new,TOP)==declarations(old,"atlas_hps_ddr_board_top"),"physical pins changed"
        old_bind=one(instances(old,"atlas_ddr_hps"),"old Qsys")[2]
        new_bind=one(instances(new,"atlas_file_hps"),"candidate Qsys")[2]
        assert len(old_bind)==99 and {n:new_bind[n] for n in old_bind}==old_bind
        expected_overlay={n:(di.lower(),w) for n,(di,w) in EXPORTED.items()}
        expected_files={f"file_{bus}_{role}":(di.lower(),w) for bus,(width,_,_) in WINDOWS.items() for role,(di,w) in invert(roles(width)).items()}
        assert set(new_bind)-set(old_bind)==set(expected_overlay)|set(expected_files)
        for n in expected_overlay: assert new_bind[n]==("CLOCK_50" if n=="overlay_device_clk_clk" else n)
        for n in expected_files:assert new_bind[n]==n
        services=one(instances(new,"atlas_file_board_services"),"device services")[2]
        provider=one(instances(new,PROVIDER),"independent supervisor")[2]
        assert set(provider)==set(PROVIDER_PORTS)
        for name in ("trusted_manager_request","trusted_owner_request","trusted_owner_recovered","trusted_owner_boot","trusted_owner_lease","trusted_owner_id"):
            assert provider[name]==name and services[name]==name
        assert provider["overlay_lease_request"]=="overlay_supervisor_lease_request"
        core=one(instances(new,"atlas16_top"),"native top")
        assert core[1]["HPS_BOOT_HALT"]=="0" and core[1]["INSTRUCTION_OVERLAY"]=="1" and core[1]["OVERLAY_MAX_PAGES"]=="8" and core[1]["FILE_SERVICE_CANDIDATE"]=="1"
        for bus in WINDOWS:
            for role,port in (("address","ADDR"),("read","READ"),("write","WRITE"),("byteenable","BE"),("writedata","WDATA"),("readdata","RDATA"),("waitrequest","WAIT")):
                assert core[2][f"FILE_{bus.upper()}_{port}"]==f"file_{bus}_{role}",(bus,role)
        assert core[2]["FILE_MODE_READY"]=="file_mode_ready"
        assert core[2]["FILE_ROM_TRUSTED"]=="file_rom_trusted" and services["rom_trusted"]=="file_rom_trusted"
        assert core[2]["OVERLAY_HOST_HOLD"]=="file_core_hold" and services["core_hold"]=="file_core_hold"
        assert core[2]["FILE_AFSB_QUIESCENT"]=="afsb_quiescent" and core[2]["FILE_AFGE_QUIESCENT"]=="afge_quiescent"
        assert not list(out.glob("*.qsf")) and not list(out.glob("*.qpf"))
        assert not list(out.glob(PROVIDER+".sv")),"must not supply fake provider"
        assert (BOARD/"atlas_hps_full_fit.qsf").read_text()==render_qsf()
        assert not any(n.startswith("atlas_file_") for n in source_paths())
        try:derive(out);raise AssertionError("overwrote output")
        except FileExistsError:pass
        # Older exact hard pins are bound to physical wrapper declarations.
        old_outer=declarations(old,"atlas_hps_ddr_board_top")
        hard={n:((old_outer[v.split("[")[0].strip()][0]),1 if "[" in v else old_outer[v.split("[")[0].strip()][1])
              for n,v in old_bind.items() if n.startswith(("memory_","hps_0_hps_io_"))}
        base=dict(PORTS,**{"ddr_ctrl_"+k:v for k,v in CONTROL.items()},**hard)
        for n in ("hps_0_f2h_cold_reset_req_reset_n","hps_0_f2h_debug_reset_req_reset_n","hps_0_f2h_warm_reset_req_reset_n"):
            base[n]=("input",1)
        base.update({"hps_0_f2h_stm_hw_events_stm_hwevents":("input",28),
                    "button_pio_external_connection_export":("input",2),"dipsw_pio_external_connection_export":("input",4),
                    "led_pio_external_connection_export":("output",8)})
        assert set(base)==set(old_bind),(set(old_bind)-set(base),set(base)-set(old_bind))
        def stub(name,ports):
            return "module "+name+"(\n"+",\n".join(f"{di} wire "+(f"[{w-1}:0] " if w>1 else "")+n for n,(di,w) in ports.items())+"\n); endmodule\n"
        q=d/"qsys_fixture.v";q.write_text(stub("atlas_file_hps",dict(base,**expected_overlay,**expected_files)))
        auth=d/"supervisor_fixture.sv";auth.write_text(stub(PROVIDER,PROVIDER_PORTS))
        sources=sorted(p for p in HW.glob("*.sv") if not p.name.startswith("tb_"))
        common=[str(bin/"iverilog"),"-B",str(libs),"-g2012","-I",str(HW),"-DATLAS_BEHAVIORAL_XSD_PHY","-s",TOP,
                "-o",str(d/"candidate.vvp"),str(q),str(out/(TOP+".sv")),*map(str,sources),str(HW/"video_selftest/atlas_diag_hdmi_init.sv"),str(HW/"experimental/atlas_reflected_file_crc.sv")]
        missing=subprocess.run(common,capture_output=True,text=True)
        assert missing.returncode and PROVIDER in missing.stderr,"shell must not elaborate without trusted provider"
        result=subprocess.run(common+[str(auth)],capture_output=True,text=True)
        assert result.returncode==0,result.stderr
        assert not re.search(r"Port \d+ .*expects|not a port|Padding|Pruning",result.stderr),result.stderr
        print("PASS exact old 99 Qsys bindings and physical pin contract, new separate relative buses; synthetic source elaboration only")
        print("PASS shell refuses missing independent authority provider; no hardware fit/programming artifacts")
if __name__=="__main__":main()

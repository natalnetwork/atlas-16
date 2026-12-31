"""AFSM connected to actual board authority; compiling negative mutations."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path,required=True);a=p.parse_args()
    iv=a.iverilog_root.resolve();bin=iv/"bin";libs=iv/"lib/x86_64-linux-gnu/ivl"
    hw=ROOT/"Hardware";src=hw/"atlas_file_supervisor_mmio.sv"
    cases={
        "one-drain":("afsb_quiescent&&afge_quiescent","afsb_quiescent||afge_quiescent"),
        "premature-manager":("loader_request&&valid_run&&both_drained","loader_request&&both_drained"),
        "stage-incomplete":("staged==5'b11111&&next_identity","next_identity"),
        "bad-owner-width":("&&stage_id[31:16]==0",""),
        "identity-replay":("(stage_boot>last_boot||(stage_boot==last_boot&&stage_lease>last_lease))","1'b1"),
        "no-native-idle":("wire native_idle=!native_owner_live&&!native_grant_active&&!native_armed;","wire native_idle=1'b1;"),
        "no-sequence":("command_sequence!=next_sequence||",""),
        "partial-access":("avs_byteenable!=4'hf||",""),
        "stale-stage":("staged<=0;result<=DENIED;","result<=DENIED;"),
        "watchdog-disabled":("timer<=1||",""),
        "lost-lease":("(lease_seen&&!overlay_target_lease_valid)||",""),
        "lost-run":("||(run_seen&&!valid_run)",""),
        "no-reset-idle":("if(!bus_active)armed<=1;","armed<=1;"),
        "mutable-owner-stage":("&&!owner_request&&manager_pending==0","&&manager_pending==0"),
        "bad-status-source":("16:avs_readdata={16'b0,owner_id};","16:avs_readdata=32'b0;"),
        "board-loss-reacquire":("if(armed)fault(LOST);","if(armed)begin end"),
    }
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        def run(path,name,good,window=hw/"atlas_file_admin_window.sv"):
            exe=d/(name+".vvp")
            subprocess.run([str(bin/"iverilog"),"-B",str(libs),"-g2012","-s","tb_atlas_file_supervisor_mmio","-o",str(exe),str(hw/"atlas_file_board_authority.sv"),str(path),str(window),str(hw/"tb_atlas_file_supervisor_mmio.sv")],check=True)
            out=subprocess.run([str(bin/"vvp"),"-M",str(libs),str(exe)],capture_output=True,text=True,timeout=10)
            if good:assert out.returncode==0 and "PASS 259 " in out.stdout,(out.stdout,out.stderr);print(out.stdout.strip())
            else:assert out.returncode and "FATAL" in out.stdout,(name,out.stdout,out.stderr);print("REJECT",name)
        run(src,"good",True);s=src.read_text()
        for name,(before,after) in cases.items():
            assert s.count(before)==1,(name,s.count(before))
            path=d/(name+".sv");path.write_text(s.replace(before,after,1));run(path,name,False)
        window=hw/"atlas_file_admin_window.sv";w=window.read_text()
        window_cases={
            "reset-export":("assign d_reset=reset;","assign d_reset=1'b0;"),
            "reset-write-gate":("!reset&&h_write","h_write"),
            "reset-byte-gate":("reset?4'b0:h_byteenable","h_byteenable"),
            "canonicalize-strobes":("reset?4'b0:h_byteenable","reset?4'b0:4'hf"),
            "alias-address":("reset?5'b0:h_address","reset?5'b0:{1'b0,h_address[3:0]}"),
        }
        for name,(before,after) in window_cases.items():
            assert w.count(before)==1
            path=d/(name+".sv");path.write_text(w.replace(before,after,1));run(src,name,False,path)
        print(f"PASS {len(cases)+len(window_cases)} compiling AFSM/conduit mutations rejected")
if __name__=="__main__":main()

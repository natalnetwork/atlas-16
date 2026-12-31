"""Actual RTL guard + compiling negative mutations (no physical authority)."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path,required=True);a=p.parse_args()
    iv=a.iverilog_root.resolve();bin=iv/"bin";libs=iv/"lib/x86_64-linux-gnu/ivl"
    source=ROOT/"Hardware/atlas_file_board_authority.sv";tb=ROOT/"Hardware/tb_atlas_file_board_authority.sv"
    cases={
        "ignore-pin":("verified_pin_match&&","1'b1&&"),
        "wrong-page-count":("published_pages==4'd8","published_pages>=4'd7"),
        "incomplete-count":("verified_words==17'd90112","verified_words>=17'd90111"),
        "unheld-trust":("phase==COMMITTED&&transport_hold&&cpu_blocked","phase==COMMITTED&&transport_hold"),
        "trust-after-run":("else if(phase==COMMITTED&&transport_hold&&cpu_blocked)","else "),
        "early-release":("rom_trusted&&phase==RUNNING&&!transport_hold","rom_trusted&&!transport_hold"),
        "one-drain":("afsb_quiescent&&afge_quiescent","afsb_quiescent||afge_quiescent"),
        "stale-management":("manager_live&&trusted_manager_request","trusted_manager_request"),
        "owner-field":("assign fields_equal=&owner_match_groups;","assign fields_equal=&owner_match_groups[23:3];"),
        "replay":("(trusted_owner_boot>last_boot||(trusted_owner_boot==last_boot&&trusted_owner_lease>last_lease))","1'b1"),
        "no-recovery":("if(both_drained&&trusted_owner_recovered&&next_identity)","if(both_drained&&next_identity)"),
        "no-selector-fault":("!selector_fault&&",""),
    }
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        def run(src,name,expected):
            exe=d/(name+".vvp")
            subprocess.run([str(bin/"iverilog"),"-B",str(libs),"-g2012","-s","tb_atlas_file_board_authority","-o",str(exe),str(src),str(tb)],check=True)
            out=subprocess.run([str(bin/"vvp"),"-M",str(libs),str(exe)],capture_output=True,text=True,timeout=30)
            if expected:assert out.returncode==0 and "PASS 42" in out.stdout,(out.stdout,out.stderr);print(out.stdout.strip())
            else:assert out.returncode and "FATAL" in out.stdout,(name,out.stdout,out.stderr);print("REJECT",name)
        run(source,"good",True);s=source.read_text()
        for name,(before,after) in cases.items():
            assert s.count(before)==1,(name,s.count(before))
            path=d/(name+".sv");path.write_text(s.replace(before,after,1));run(path,name,False)
        print(f"PASS {len(cases)} compiling authority mutations rejected")
if __name__=="__main__":main()

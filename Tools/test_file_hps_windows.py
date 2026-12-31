"""Actual RTL routing checks and compiling bad variants; no generated Qsys."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path,required=True);a=p.parse_args()
    iv=a.iverilog_root.resolve();bin=iv/"bin";libs=iv/"lib/x86_64-linux-gnu/ivl"
    source=ROOT/"Hardware/atlas_file_hps_windows.sv";tb=ROOT/"Hardware/tb_atlas_file_hps_windows.sv"
    cases={
        "cross-address":("assign d_afsb_address=reset?'0:h_afsb_address;","assign d_afsb_address=reset?'0:{3'b0,h_afge_address};"),
        "cross-wait":("assign h_afsb_waitrequest=reset?'0:d_afsb_waitrequest;","assign h_afsb_waitrequest=reset?'0:d_afge_waitrequest;"),
        "reset-strobe":("assign d_afsb_read=reset?'0:h_afsb_read;","assign d_afsb_read=h_afsb_read;"),
        "wrong-byteenable":("assign d_afge_byteenable=reset?'0:h_afge_byteenable;","assign d_afge_byteenable=reset?'0:4'hf;"),
    }
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        def run(src,name,expected):
            exe=d/(name+".vvp")
            subprocess.run([str(bin/"iverilog"),"-B",str(libs),"-g2012","-s","tb_atlas_file_hps_windows","-o",str(exe),str(src),str(tb)],check=True)
            out=subprocess.run([str(bin/"vvp"),"-M",str(libs),str(exe)],capture_output=True,text=True,timeout=30)
            if expected:assert out.returncode==0 and "PASS 4096" in out.stdout,(out.stdout,out.stderr);print(out.stdout.strip())
            else:assert out.returncode and "FATAL" in out.stdout,(name,out.stdout,out.stderr);print("REJECT",name)
        run(source,"good",True);s=source.read_text()
        for name,(before,after) in cases.items():
            assert s.count(before)==1
            q=d/(name+".sv");q.write_text(s.replace(before,after,1));run(q,name,False)
        print("PASS 4 compiling RTL isolation mutations rejected")
if __name__=="__main__":main()

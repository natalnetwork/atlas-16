"""Both live identity matchers compare every bit and revoke before clock."""
import argparse,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path,required=True);a=p.parse_args()
    iv=a.iverilog_root.resolve();bin=iv/"bin";libs=iv/"lib/x86_64-linux-gnu/ivl"
    hw=ROOT/"Hardware";guard=hw/"atlas_file_board_authority.sv";sup=hw/"atlas_file_supervisor_mmio.sv";tb=hw/"tb_atlas_file_owner_match_groups.sv"
    with tempfile.TemporaryDirectory() as d:
        d=Path(d)
        def run(g,s,label,success):
            exe=d/(label+".vvp")
            subprocess.run([str(bin/"iverilog"),"-B",str(libs),"-g2012","-s","tb_atlas_file_owner_match_groups","-o",str(exe),str(g),str(s),str(tb)],check=True)
            out=subprocess.run([str(bin/"vvp"),str(exe)],capture_output=True,text=True,timeout=10)
            if success:assert out.returncode==0 and "PASS 1440" in out.stdout and "PASS 393216" in out.stdout;print(out.stdout.strip())
            else:assert out.returncode and "FATAL" in out.stdout,(label,out.stdout,out.stderr);print("REJECT",label)
        run(guard,sup,"good",True)
        for file,field in ((guard,"fields_equal"),(sup,"owner_matches")):
            before=f"assign {field}=&owner_match_groups;"
            for label,after in (
                ("drop-last",f"assign {field}=&owner_match_groups[22:0];"),
                ("drop-first",f"assign {field}=&owner_match_groups[23:1];"),
            ):
                text=file.read_text();assert text.count(before)==1
                src=d/(file.stem+"-"+label+".sv");src.write_text(text.replace(before,after))
                run(src if file==guard else guard,src if file==sup else sup,file.stem+"-"+label,False)
        print("PASS 4 compiling group omissions rejected")
if __name__=="__main__":main()

"""Exact calendar predicate/midnight rollover verification and RTL divide guard."""
import argparse,re,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--iverilog-root",type=Path,required=True)
    p.add_argument("--source",type=Path,default=HW/"rtc.sv");p.add_argument("--allow-baseline-divide",action="store_true")
    a=p.parse_args();tool=a.iverilog_root.resolve()
    text=re.sub(r"/\*.*?\*/|//[^\n]*","",a.source.read_text(),flags=re.S)
    if not a.allow_baseline_divide:
        assert not re.search(r"[%/]",text),"calendar RTL must not synthesize general modulo/division"
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for tb in ("tb_atlas_rtc_calendar_exhaustive","tb_atlas_rtc"):
            binary=d/"tb.vvp"
            subprocess.run([str(tool/"bin/iverilog"),"-B",str(tool/"lib/x86_64-linux-gnu/ivl"),"-g2005-sv","-s",tb,"-o",str(binary),str(a.source.resolve()),str(HW/(tb+".sv"))],check=True)
            subprocess.run([str(tool/"bin/vvp"),str(binary)],check=True,timeout=60)
if __name__=="__main__":main()

"""Synthetic gate and TimeQuest tabular parsing; no board tests."""
import io,tarfile,tempfile,zipfile
from pathlib import Path
from review_atlas_afsm_timing_paths import paths,review,REPORTS
HEADER="; Slack ; From Node ; To Node ; Launch Clock ; Latch Clock ; Relationship ; Clock Skew ; Data Delay ;\n"
ROW="; -4.074 ; core|src[0] ; core|dst[0] ; sys_clk ; sys_clk ; 20.0 ; -0.02 ; 24.0 ;\n"
def main():
    report=HEADER+"+----+\n"+ROW+ROW.replace("-4.074","-3.1").replace("dst[0]","dst[1]")+"+----+\n\n"
    p=paths(report,True)
    assert len(p)==2 and p[0]["slack_ns"]==-4.074 and p[0]["data_delay_ns"]==24.0
    assert paths(report.replace("sys_clk ; sys_clk","clk_25 ; sys_clk"),False)[0]["launch"]=="clk_25"
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);kit=d/"kit.zip";e=d/"e.tar.gz";gate=b"synthetic fitted gate"
        with zipfile.ZipFile(kit,"w") as z:z.writestr("Atlas16-AFSM-Timing/map-gate.json",gate)
        rows={n:report.encode() for n in REPORTS}
        rows.update({"map-gate.json":gate,"timing.log":b"ATLAS16 CORNER slow 1100mV -40C\nATLAS16 CORNER slow 1100mV 100C\nATLAS16 TARGETED REPORTS DONE\n","timing.exit-code":b"0\n"})
        def write(rs):
            with tarfile.open(e,"w:gz") as t:
                for n,b in rs.items():
                    m=tarfile.TarInfo(n);m.size=len(b);t.addfile(m,io.BytesIO(b))
        write(rows);r=review(e,kit)
        assert not r["physical_access_allowed"] and r["reports"]["sys_cold.rpt"]["worst_slack_ns"]==-4.074
        for wrong in (
            dict(rows,**{"map-gate.json":b"other"}),
            dict(rows,**{"timing.log":b"wrong"}),
            dict(rows,**{"sys_cold.rpt":report.replace("sys_clk ; sys_clk","clk_25 ; sys_clk").encode()}),
            dict(rows,**{"sys_hot.rpt":report.replace("-4.074","NaN").encode()}),
            dict(rows,**{"sys_hot.rpt":report.replace("-4.074","-2.0").encode()}),
            dict(rows,**{"../invalid":b"trap"}),
        ):
            write(wrong)
            try:review(e,kit)
            except ValueError:pass
            else:raise AssertionError("malformed evidence accepted")
        write(dict(rows,**{"timing.exit-code":b"1\n"}));assert review(e,kit)["exit_code"]==1
    print("PASS targeted timing report gate, four reports, six failed evidence cases")
if __name__=="__main__":main()

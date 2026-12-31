#!/usr/bin/env python3
"""R6 review-only: qualify raw KEY0 before fanout, retain R5 clocks/SDC."""
import argparse,hashlib,zipfile
from pathlib import Path,PurePosixPath
from review_atlas_afsm_timing_fix import review
ROOT=Path(__file__).resolve().parents[1]
OLD="Atlas16-AFSM-TimingFix-R5"
NAME="Atlas16-AFSM-TimingFix-R6"
R5_SHA="f979327b156e212c4a062f80373f4ca52de591162e3821110371e18c0289fb8a"
CDC_SHA="1ae2663d490c0f7744e5f9e85afc62f3c83a3ba9a648ca40543b581e84a57483"
def sha(b):return hashlib.sha256(b).hexdigest()
def qualify(s):
    anchor=b"    wire [4:0] host_addr;"
    assert s.count(anchor)==1 and s.count(b"KEY[0]")==10
    s=s.replace(b"KEY[0]",b"qualified_key0_n")
    s=s.replace(anchor,b"""    // R6: raw board key asserts immediately and releases on three
    // CLOCK_50 edges. Downstream client holds remain separate.
    wire qualified_key0_n;
    atlas_board_key_reset board_key(.clk(CLOCK_50),.key_n(KEY[0]),
        .qualified_key_n(qualified_key0_n));
"""+anchor,1)
    assert s.count(b"KEY[0]")==1 and s.count(b"qualified_key0_n")==12
    return s
README="""ATLAS16 AFSM TIMINGFIX R6 – NUR ANALYSE / FIT / TIMEQUEST
ZIP entpacken; im Verzeichnis Atlas16-AFSM-TimingFix-R6:
  bash refit.sh
Falls das bisherige R5-Projekt woanders liegt:
  bash refit.sh /pfad/zu/Atlas16-AFSM-TimingFix-R5/qsys

R5: 50 MHz, Setup +0,365 ns, Hold +0,076 ns.
CDC-Detailbericht: 19.637 von 19.766 offenen Eingangspfaden
sind KEY0-Resetpfade. R6 schaltet genau einen Resetqualifizierer
vor die bisherige Verteilung: sofortige Assertion, Freigabe auf
der dritten CLOCK_50-Flanke. Kein Aendern der laufenden CPU-Zyklen,
der Client-Hold-Sperren, der Pinbelegung, Takte, SDC oder Qsys.
Kein pauschaler False Path; Seed bleibt 2. Der neue Fit und die
neue CDC-Pruefung sind erforderlich. Keine physische Freigabe.
Bitte Atlas16-AFSM-TimingFix-R6-Evidence.tar.gz senden, auch bei Fehlern.
"""
def package(source,evidence,cdc,out):
    if sha(source.read_bytes())!=R5_SHA or sha(cdc.read_bytes())!=CDC_SHA:raise ValueError("not exact reviewed R5 evidence")
    result=review(evidence,source)
    if not result["fit_success"] or not result["timing_complete"] or not result["reported_timing_nonnegative"] or result["worst_setup_slack_ns"]!=.365:
        raise ValueError("not exact R5 timing pass")
    files={}
    with zipfile.ZipFile(source) as z:
        for n in z.namelist():
            p=PurePosixPath(n)
            if p.parts[0]!=OLD or p.is_absolute() or ".." in p.parts or n.endswith("/"):raise ValueError("unexpected path")
            key=str(PurePosixPath(*p.parts[1:]))
            if key in files:raise ValueError("duplicate")
            files[key]=z.read(n)
    manifest=files.pop("SOURCE-SHA256SUMS")
    expected={n:h for h,n in (ln.split("  ",1) for ln in manifest.decode().splitlines())}
    assert set(expected)==set(files) and all(sha(files[n])==h for n,h in expected.items())
    wrapper="rtl/atlas_file_admin_board_top.sv"
    qual="rtl/atlas_board_key_reset.sv"
    assert qual not in files
    files[wrapper]=qualify(files[wrapper])
    files[qual]=(ROOT/"Hardware/atlas_board_key_reset.sv").read_bytes()
    files["atlas_afsm_map.qsf"]+=b"set_global_assignment -name SYSTEMVERILOG_FILE "+qual.encode()+b"\n"
    files["START-HIER.txt"]=README.encode()
    files["refit.sh"]=files["refit.sh"].replace(b"Atlas16-AFSM-TimingFix-R4/qsys",b"Atlas16-AFSM-TimingFix-R5/qsys").replace(b"Atlas16-AFSM-TimingFix-R5-Evidence.tar.gz",b"Atlas16-AFSM-TimingFix-R6-Evidence.tar.gz")
    for n,b in files.items():
        if n not in {wrapper,qual,"atlas_afsm_map.qsf","START-HIER.txt","refit.sh"}:assert sha(b)==expected[n]
    files["SOURCE-SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):z.writestr(NAME+"/"+n,b)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        for n,b in files.items():assert z.read(NAME+"/"+n)==b
    print(out,out.stat().st_size,sha(out.read_bytes()))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("source","evidence","cdc","output"):p.add_argument(n,type=Path)
    a=p.parse_args();package(a.source,a.evidence,a.cdc,a.output)

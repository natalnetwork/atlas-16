#!/usr/bin/env python3
"""R7: exact R6 hardware, targeted synchronizer identification only.
The known R6 CDC inventory is the evidence for seven exact FPGA nodes.
HPS-vendor generated reset controller chains remain a separate review.
"""
import argparse,hashlib,tarfile,zipfile
from pathlib import Path,PurePosixPath
from review_atlas_afsm_timing_fix import review
from package_atlas_afsm_cdc_details import TCL
OLD="Atlas16-AFSM-TimingFix-R6"
NAME="Atlas16-AFSM-TimingFix-R7"
R6_SHA="810f156c7077f1740aaedc4d7458db228ccf6febbe80d88564eaa98a1eb2a212"
CDC_SHA="efb43fc924afc7e2bb4913f3e8f1c38932e2532490d6079b8056772a7c615574"
NODES=(
 ("atlas16_top:core|atlas_mode:mode_select|dip_sync[0]",2),
 ("atlas16_top:core|sound_chip:snd_inst|atlas_midi_rx:midi|rx1",2),
 ("atlas16_top:core|uart:uart_inst|atlas_midi_rx:receiver|rx1",2),
 ("atlas_diag_hdmi_init:video_only.hdmi|scl_sync[0]",2),
 ("atlas_diag_hdmi_init:video_only.hdmi|sda_sync[0]",2),
 ("atlas_board_key_reset:board_key|hold[0]",3),
 ("atlas16_top:core|atlas_video_clock:clkgen|reset_pipe[0]",2)
)
def sha(b):return hashlib.sha256(b).hexdigest()
def qsf_additions():
    lines=["# R7: exact reviewed first-stage FPGA synchronizer registers; no false paths.",
           "set_global_assignment -name OPTIMIZE_FOR_METASTABILITY ON"]
    for node,length in NODES:
        lines.extend([f'set_instance_assignment -name SYNCHRONIZER_IDENTIFICATION "FORCED IF ASYNCHRONOUS" -to {{{node}}}',
                      f'set_instance_assignment -name SYNCHRONIZATION_REGISTER_CHAIN_LENGTH {length} -to {{{node}}}'])
    return ("\n".join(lines)+"\n").encode()
README="""ATLAS16 AFSM TIMINGFIX R7 – NUR ANALYSE / FIT / TIMEQUEST
ZIP entpacken; im Verzeichnis Atlas16-AFSM-TimingFix-R7:
  bash refit.sh
Falls das bisherige R6-Projekt woanders liegt:
  bash refit.sh /pfad/zu/Atlas16-AFSM-TimingFix-R6/qsys

R6: 50 MHz, Setup +0,232 ns, Hold +0,076 ns, 132 offene Eingangspfade
(statt 19.766 in R5). Die 3 KEY0-Restpfade enden in der Resetkette.
R7 markiert sieben in RTL und R6-Netzliste nachgewiesene
FPGA-Synchronisierer gezielt fuer Quartus-Metastabilitaetsanalyse.
Keine RTL-, SDC-, Qsys-, Pin-, Takt- oder Seed-Aenderung.
Keine pauschalen Ausnahmen, keine neuen physischen Zugriffe.
Frischer Fit + CDC-Bericht erfolgen gemeinsam; alle Ergebnisse
aus dem R7-Projektordner senden, auch bei Fehlern:
  Atlas16-AFSM-TimingFix-R7-Evidence.tar.gz
  Atlas16-AFSM-TimingFix-R7-CDC-Evidence.tar.gz (falls erzeugt)
Keine FPGA-Programmierung.
"""
END=r'''
# Only after fresh successful fit and detailed STA, also collect the
# precise CDC inventory. Its source hash is in the pre-fit manifest.
# Never assemble/program; preserve even failed read-only reports.
if [[ "$mrc" == 0 && "$frc" == 0 && "$src" == 0 && "$trc" == 0 ]]; then
  mkdir cdc_evidence
  set +e
  "$sta" -t "$PWD/cdc.tcl" "$PWD/cdc_evidence" 2>&1 | tee cdc_evidence/cdc.log
  crc=${PIPESTATUS[0]}
  set -e
  printf '%s\n' "$crc" > cdc_evidence/cdc.exit-code
  cp SOURCE-SHA256SUMS QSYS-SHA256SUMS atlas_afsm_map.qsf cdc_evidence/
  (cd output_files_AFSM_MAP && sha256sum atlas_afsm_map.fit.rpt atlas_afsm_map.sta.rpt atlas_afsm_map.fit.summary atlas_afsm_map.sta.summary) > cdc_evidence/FIT-REPORT-SHA256SUMS
  tar -C cdc_evidence -czf Atlas16-AFSM-TimingFix-R7-CDC-Evidence.tar.gz .
  printf '\nCDC Exit-Code: %s\nERGEBNISDATEI: %s/Atlas16-AFSM-TimingFix-R7-CDC-Evidence.tar.gz\n' "$crc" "$PWD"
fi
'''
def package(source,evidence,cdc,out):
    if sha(source.read_bytes())!=R6_SHA or sha(cdc.read_bytes())!=CDC_SHA:raise ValueError("not exact reviewed R6 evidence")
    result=review(evidence,source)
    if not result["fit_success"] or not result["timing_complete"] or not result["reported_timing_nonnegative"] or result["worst_setup_slack_ns"]!=.232:
        raise ValueError("not exact R6 timing pass")
    with tarfile.open(cdc,"r:gz") as t:
        inventory=t.extractfile("./register_inventory.tsv").read().decode()
        ns={x.split("\t")[0] for x in inventory.splitlines()[1:]}
        assert all(n in ns for n,_ in NODES) and t.extractfile("./cdc.exit-code").read()==b"0\n"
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
    files["atlas_afsm_map.qsf"]+=qsf_additions()
    files["START-HIER.txt"]=README.encode()
    files["refit.sh"]=files["refit.sh"].replace(b"Atlas16-AFSM-TimingFix-R5/qsys",b"Atlas16-AFSM-TimingFix-R6/qsys").replace(b"Atlas16-AFSM-TimingFix-R6-Evidence.tar.gz",b"Atlas16-AFSM-TimingFix-R7-Evidence.tar.gz")
    files["refit.sh"]=files["refit.sh"].replace(b"for p in qsys output_files_AFSM_MAP evidence",b"for p in cdc_evidence Atlas16-AFSM-TimingFix-R7-CDC-Evidence.tar.gz qsys output_files_AFSM_MAP evidence",1)+END.encode()
    files["cdc.tcl"]=TCL.encode()
    for n,b in files.items():
        if n not in {"cdc.tcl","atlas_afsm_map.qsf","START-HIER.txt","refit.sh"}:assert sha(b)==expected[n]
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

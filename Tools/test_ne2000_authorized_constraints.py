"""Offline exact TimeQuest-collection mock regression, never physical STA."""
import argparse
import re
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/"Hardware/ne2000_cdc_fit"

def test(tclsh):
    profiles={
        "": "atlas_ne2000_cdc_candidate.tcl",
        "_bulk_stage":"atlas_ne2000_bulk_stage_candidate.tcl",
        "_bulk_remote_rx":"atlas_ne2000_bulk_remote_rx_candidate.tcl",
        "_bulk_remote":"atlas_ne2000_bulk_remote_candidate.tcl",
        "_grant":"atlas_ne2000_grant_candidate.tcl",
        "_three_clock":"atlas_ne2000_three_clock_candidate.tcl",
        "_retained":"atlas_ne2000_retained_candidate.tcl",
        "_authorized":"atlas_ne2000_authorized_candidate.tcl",
    }
    total=0;fails=0
    for suffix,script in profiles.items():
        fixture=SCRIPTS/f"tb_ne2000{suffix}_constraints.tcl"
        modes=set(re.findall(r'\$mode eq "([^"]+)"',fixture.read_text()))
        if suffix=="_authorized":modes.add("plan_cross_role")
        for mode in ["good"]+sorted(modes):
            r=subprocess.run([tclsh,str(fixture),mode,str(SCRIPTS/script)],
                             capture_output=True,text=True,check=True,timeout=30)
            expected="PASS" if mode=="good" else f"Rejected {mode}"
            assert expected in r.stdout,(fixture.name,mode,r.stdout,r.stderr)
            total+=1;fails+=int(mode!="good")
        print(f"PASS {script}: {len(modes)} negative fixtures, 1 exact positive")
    print(f"PASS {total} Tcl mock fixtures, {fails} rejected; no vendor STA claim")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tclsh",default=shutil.which("tclsh"));a=p.parse_args()
    assert a.tclsh,"tclsh required"
    test(a.tclsh)

#!/usr/bin/env python3
"""Check proposed extended HPS source, Avalon agent and real RTL/host service."""
from pathlib import Path
import json
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"Hardware"
TOOL=ROOT.parent/"toolchain/iverilog/usr"

def main():
    source=HW/"hps_extended"
    tcl=(source/"atlas_hps_avalon_agent_hw.tcl").read_text()
    spec=json.loads((ROOT/"Spec/hps_extended_aperture.json").read_text())
    assert spec["status"]=="proposed_source_only_not_generated" and not spec["physical_access_allowed"]
    for role,port,width in [
        ("address","avs_address",5),("writedata","avs_writedata",32),("byteenable","avs_byteenable",4),
        ("read","avs_read",1),("write","avs_write",1),("waitrequest","avs_waitrequest",1),
        ("readdata","avs_readdata",32),("readdatavalid","avs_readdatavalid",1),
        ("writeresponsevalid","avs_writeresponsevalid",1),("response","avs_response",2)]:
        assert re.search(rf"add_interface_port slave {port} {role} (?:Input|Output) {width}$",tcl,re.M)
    assert "slave addressUnits WORDS" in tcl
    assert "slave maximumPendingReadTransactions 1" in tcl
    assert "slave maximumPendingWriteTransactions 1" in tcl
    assert "slave minimumResponseLatency" not in tcl # Not supported by Quartus Lite/Standard Qsys 25.1
    assert "slave waitrequestAllowance" not in tcl # default zero; actual RTL explicitly holds waitrequest
    with tempfile.TemporaryDirectory(prefix="atlas-hps-extended-") as directory:
        work=Path(directory)
        subprocess.run(["python3",str(ROOT/"Tools/prepare_extended_hps.py"),str(work/"derived")],check=True)
        q=ET.parse(work/"derived"/"atlas_extended_hps.qsys").getroot()
        assert len([m for m in q.findall("module") if m.get("kind")==spec["component"]])==1
        assert not any(m.get("kind")=="hps_rom_loader" for m in q.findall("module"))
        lib=TOOL/"lib/x86_64-linux-gnu/ivl"
        binfile=work/"agent.vvp"
        subprocess.run([str(TOOL/"bin/iverilog"),"-B",str(lib),"-g2005-sv","-s","tb_atlas_hps_avalon_agent",
                        "-o",str(binfile),str(source/"atlas_hps_avalon_agent.sv"),str(HW/"tb_atlas_hps_avalon_agent.sv")],check=True)
        subprocess.run([str(TOOL/"bin/vvp"),"-M",str(lib),str(binfile)],check=True)
    subprocess.run(["python3",str(ROOT/"Tools/test_sector_service_cosim.py"),"--avalon"],check=True,timeout=60)
    subprocess.run(["python3",str(ROOT/"Tools/test_sector_service_cosim.py")],check=True,timeout=60)
    print("PASS extended HPS source and agent integration (NOT generated Platform Designer or physical)")
if __name__=="__main__":
    main()

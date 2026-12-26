#!/usr/bin/env python3
"""Host-only Stage A input ABI checks and keyboard-daemon fixtures."""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

def main():
    # Current checked-in Platform Designer source and generated metadata agree
    # on existing 16-byte loader span, not the older experimental system TCL.
    q = ET.parse(ROOT / "Hardware/stage_a/hack_hps_sys.qsys").getroot()
    conn = [c for c in q.findall(".//connection") if c.get("end")=="rom_loader.slave"]
    assert len(conn)==1
    base = next(p.get("value") for p in conn[0].findall("parameter") if p.get("name")=="baseAddress")
    assert int(base, 0)==0x8000
    sopc=ET.parse(ROOT / "Hardware/stage_a/hack_hps_sys.sopcinfo").getroot()
    matching=[m for m in sopc.findall(".//memoryBlock") if m.findtext("name")=="rom_loader.slave"]
    assert matching
    assert all(int(m.findtext("baseAddress"),0) in {0x8000, 0xFF208000} and int(m.findtext("span"),0)==16 for m in matching)
    assert {int(m.findtext("baseAddress"),0) for m in matching} == {0x8000, 0xFF208000}
    daemon=(ROOT / "Software/tools/input_daemon.c").read_text()
    assert int(re.search(r"^#define STAGE_A_KBD\s+(0x[0-9A-Fa-f]+)",daemon,re.M).group(1),0)==0x800c
    # Component export and hand-written board integration can be reviewed
    # independently of Qsys regeneration, which remains required.
    top=(ROOT / "Hardware/hack_top_a.sv").read_text()
    tcl=(ROOT / "Hardware/hps_loader/hps_rom_loader_hw.tcl").read_text()
    assert "add_interface_port rom_ctrl kbd_key kbd_key Output 16" in tcl
    assert re.search(r"\.rom_ctrl_kbd_key\s*\(hps_kbd_key\)",top)
    assert re.search(r"\.keyboard_in\s*\(hps_kbd_key\)",top)
    print("PASS: source ABI 0x8000/0x800c, 16-byte span, keyboard conduit intent; regenerate Qsys",flush=True)
    if not shutil.which("gcc"):
        raise SystemExit("gcc required for host keyboard fixtures")
    with tempfile.TemporaryDirectory() as td:
        exe=Path(td)/"input-test"
        subprocess.run(["gcc","-std=c11","-O2",str(ROOT/"Tools/test_input_daemon.c"),"-o",str(exe)],check=True)
        subprocess.run([str(exe)],check=True)

if __name__=="__main__":
    main()

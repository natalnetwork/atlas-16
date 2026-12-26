#!/usr/bin/env python3
"""Validate XSD v2.5's 40-pin GPIO0 manifest against DE10-Nano manual."""
import csv
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
with (root / "Spec/XSD_V25_GPIO0.csv").open() as f:
    rows = list(csv.DictReader(f))
assert [int(r["header_pin"]) for r in rows] == list(range(1, 41))
manual = subprocess.check_output(["pdftotext", "-layout", str(root / "Doc/DE10-Nano_User_manual.pdf"), "-"], text=True)
pins = {}
for line in manual.splitlines():
    m = re.match(r"(PIN_\w+)\s+GPIO_0\[(\d+)\]\s+(\d+)\s+(\d+)\s+GPIO_0\[(\d+)\]\s+(PIN_\w+)", line)
    if m:
        pins[int(m[3])] = m[1], m[2]
        pins[int(m[4])] = m[6], m[5]
assert len(pins) == 36
non_gpio = {11: "NC", 12: "GND", 29: "+3.3V", 30: "GND"}
expected = {
    "CLK", "nWE", "nCAS", "nRAS", "CS1",
    *(f"DQ{i}" for i in range(16)),
    *(f"A{i}" for i in range(13)), "BA0", "BA1",
}
seen = set()
for r in rows:
    p = int(r["header_pin"])
    s = r["xsd_signal"]
    if p in non_gpio:
        assert s == non_gpio[p] and not r["fpga_pin"] and not r["gpio0_index"] and r["direction"] == "none", r
        continue
    assert (r["fpga_pin"], r["gpio0_index"]) == pins[p], r
    assert s in expected and s not in seen, r
    assert r["direction"] == ("inout" if s.startswith("DQ") else "output"), r
    seen.add(s)
assert seen == expected
assert len({r["fpga_pin"] for r in rows if r["fpga_pin"]}) == 36
assert {r["xsd_signal"]:r["header_pin"] for r in rows if r["xsd_signal"] in ("A11","A12","CLK","CS1")} == {
    "A11":"22","A12":"19","CLK":"20","CS1":"33"
}
print("PASS XSD v2.5: 36 GPIO0 package pins, unique 16-bit DQ, 4 non-GPIO pins; no separate CKE/DQM pins.")

# QSF must bind exactly the reviewed SDRAM manifest, never separate
# CKE/DQM pins, no supply pin or duplicate FPGA pin.
qsf=(root/"Hardware/sdram_selftest/xsd_memdiag.qsf").read_text()
bindings=re.findall(r"^set_location_assignment (PIN_\w+) -to (\S+)$",qsf,re.M)
assert len(bindings)==44 and len({p for p,_ in bindings})==44
expected_qsf={"SDRAM_"+re.sub(r"^(DQ|BA|A)(\d+)$",r"\1[\2]",r["xsd_signal"]):r["fpga_pin"]
              for r in rows if r["fpga_pin"]}
assert {name:pin for pin,name in bindings if name.startswith("SDRAM_")}==expected_qsf
assert not re.search(r"-to\s+\{",qsf)
assert 'RESERVE_ALL_UNUSED_PINS_WEAK_PULLUP "AS INPUT TRI-STATED"' in qsf
print("PASS XSD diagnostic QSF: exact 36 reviewed SDRAM IOs plus 8 board IOs; no duplicated or extra SDRAM pins.")

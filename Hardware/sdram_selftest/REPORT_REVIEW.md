# FULL and FULL-25 Quartus report review

Run from the repository root, against a ZIP of the output directory from
one completed compile only:

```
python3 Tools/audit_xsd_report.py OUTPUT.zip --mhz 25
```

Use `--mhz 50` only for `xsd_full_diag`, not `xsd_full_diag_25`.
The script does not read hardware or unpack the archive. It requires the
right revision and top, final Cyclone V fitter model, successful synthesis,
fitter and assembler, 74 exact reviewed pins with direction and 3.3-V LVTTL,
expected clocks, all mandatory PVT checks and zero negative slack/TNS.
It reports a SOF hash for provenance tracking, not validation of binary
contents. Missing, mixed or ambiguous outputs are rejected. Review actual
Fitter ignored assignments and constraint coverage separately before a
limited volatile JTAG test. A report pass is **not** a physical SDRAM PASS.

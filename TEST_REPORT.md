# Testbericht
## 2026-12-25 M0 — Host-Baseline
Ausgangscommit b9b0691738ced7fb15be28039f76f7418383c522.
Reproduktion aus Repo: python3 Tools/m0_smoke.py
- PASS: sechs erwartete Maschinenwörter (2, EC10, 3, E090, 0, E308), Binärdatei 12 Byte.
- PASS: VM-Übersetzer erzeugt 26 ASM-Instruktionen; begrenztes Referenzfixture bestätigt 7+8 in RAM[5]=15, SP=256. Nicht RTL.
- PASS: numerisches @32768 wird mit Exit 1 verworfen.
- KNOWN FAIL: @PAD_CONNECTED löst Symbol zu 32768 auf und erzeugt 1000000000000000 statt A-Instruktion; Fehler in Python reproduziert. Java Symboltabelle enthält gleichen Wert; Java nicht ausgeführt.
- PASS: Linux-Host-Kompilierung hps_load.c und input_daemon.c. Keine Ausführung der hardwarezugreifenden Programme. input_daemon Warnungen Format-/String-Trunkierung in Zeile 466/480.
- NOT RUN: RTL-Testbench, Quartus, FPGA-Hardware, Java-Compiler. iverilog/vvp/verilator/quartus_sh/javac/mvn fehlen. Java Runtime 21 vorhanden.
- Source review: Hack-Screen CPU-readback fehlt sowohl in hack_ram_a.sv als auch in hack_ram.sv; Stage A keyboard=0 fest verdrahtet. Testbench endet auch bei fail via $finish (kein sicherer Nonzero-Exit). Keine RTL-PASS-Aussage.
- Manual referenzierte Datei identisch mit Repo (SHA256 d04eebe56a3a8996d547271ca8bd2c0eb23c676eabb4e30fd900eed7ab31fae7).

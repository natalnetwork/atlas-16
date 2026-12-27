# Atlas 16 – Gatterlabor

This educational code is deliberately separate from production FPGA source.
Use it with chapter 5 of [the German textbook](../hack_plus_lehrbuch.md).

## Run the structural versus real RTL comparison

From the repository root with Icarus Verilog installed:

```sh
iverilog -g2005-sv -s tb_nand_to_alu -o atlas-lab.vvp Hardware/hack_cpu.sv Doc/labs/nand_to_alu.sv Doc/labs/tb_nand_to_alu.sv
vvp atlas-lab.vvp
```

Expected: `PASS: 9238 complete truth/ALU/register comparisons`.
16 complete four-input truth tuples, 64 x 12 x 12 ALU control/operand
cases, six load/reset/hold register checks. The structural logic uses
explicit NAND primitives, while the actual `hack_alu` RTL uses word
operators. Both are simulated, not physically fitted. To study the
difference between register and combinational behaviour, try varying
the input before a rising edge. For a useful intentional failing test,
copy the lab file and change only the final NAND of `lab_xor` into AND;
compile the copy and confirm the truth test rejects it. Restore the
unmodified file afterwards.

No exercise accesses a physical board, interfaces or live DDR. The
SR-latch/master-slave diagrams in the book are functional teaching
models; the RTL uses real clocked-register semantics rather than
combinational feedback.

## Sound-Registerlabor (Kapitel 9)

- [audio_register_probe.asm](audio_register_probe.asm): isolierter PSG-Registertest, schreibt 0 / 25.000 / 3 und schaltet wieder stumm.
- [pcm_byte_probe.asm](pcm_byte_probe.asm): vier synthetische Samplemarker, Adress-/Längen-/Rate-Programmierung, Statusabfrage und ACK. Nur in einer exklusiv reservierten Labor-RAM-Fixture ausführen.
- [AudioProbe.jack](AudioProbe.jack): Host-Jack-Compiler-Beispiel, benötigt eine passende Memory.poke-Bibliothek; kein nativer AtlasOS-Aufruf.
- `python3 Doc/labs/check_audio_examples.py --jack`: prüft Assembly-Wörter und MMIO-Schreibsequenzen mit dem Hack-Referenzmodell und expliziter Status-Fixture; optional Host-Java-Compiler → Jack-VM. Kein tatsächlicher MMIO-/DDR-Zugriff und keine Audioausgabe.
- Tatsächliche RTL-Prüfung: `Hardware/tb_atlas_sound.sv`, `Hardware/tb_atlas_pcm_voice.sv`, `Hardware/tb_atlas_audio_top.sv`; siehe `Tools/test_hack_rtl.py` und Testbericht.

## UART, Timer, RTC und Eingaben (Kapitel 10)

- [uart_echo_once.asm](uart_echo_once.asm) empfängt ein einzelnes Byte,
  speichert den Zustand und wartet auf TX_READY vor dem Echo.
- [timer_poll_once.asm](timer_poll_once.asm) zeigt das 16-Bit-Komplement
  für Reload=49999 und das W1C-Protokoll; die erste Periode ist
  länger als die nachfolgenden Perioden.
- [PeripheralProbe.jack](PeripheralProbe.jack) zeigt Masken, Lesen und
  Schreiben über die originale Jack-Memory-Schnittstelle sowie
  verschachtelte Funktions- und Methodenaufrufe. Das ist eine
  Host-Compiler-Übung, keine native AtlasOS-API.
- `python3 Doc/labs/check_peripheral_examples.py --jack` verifiziert
  24/21 Assembly-Wörter und 12 ISR-Wörter (direkter Vergleich mit dem RTL-Test), UART-/Timer-MMIO-Sequenzen mit einer
  künstlichen Statusfixture, alle 65.536 Stick-Bitkombinationen,
  sowie 68 erwartete VM-Zeilen. Die Fixture führt keine realen
  I/O-Zugriffe durch. Die tatsächlichen RTL-Benches stehen in Kapitel 10.

## Sektor-HAL, AtlasFS, ATX1 (Kapitel 11 und 17)

- [sector_header_request.asm](sector_header_request.asm): 18
  Instruktionen, nur ein Aufruf-Fragment für den bestehenden
  serialisierten Kernel-HAL; kein selbständig bootendes Programm.
- [StorageProbe.jack](StorageProbe.jack): prüft RAM27/31 und liest
  ein gültiges erstes Sektorwort. Benötigt eine passende Memory-
  Bibliothek und exklusiven Clientkontext; Host-Jack-Compilation
  demonstriert, keine native Link-/Laufzeitabnahme.
- `python3 Doc/labs/check_storage_examples.py --jack`: 4
  Anfrage-/Busy-Fälle, genaue MMIO-freie RAM-Schreibreihenfolge,
  23 Jack-VM-Zeilen, vollständiges 2048-Byte-AtlasFS-Beispiel:
  HELLO.TXT = ABC, SUM.ATX = 21+21. Unabhängige Header- und
  Directory-Literale, Sektorpads, verfälschte Datei abgelehnt,
  Python-ATX-Modell und tatsächlicher assemblierter Hack-Interpreter
  liefern beide Ergebnis 42 in 4 ATX-Schritten. Nur Offline-Fixtures.

## Jack vom Lexer bis zum Maschinenwort (Kapitel 13)

- [Sys.jack](Sys.jack): isolierte Jack-Funktion mit einer statischen
  Variable, ohne OS-Bibliotheksaufrufe.
- `python3 Doc/labs/check_jack_pipeline.py` (JDK und Python 3):
  echte Tokenizer-/Compiler-/VM-Übersetzer-/Assembler-Ausgabe,
  danach Classic-Hack-Referenzmodell. 24 Token, sieben VM-Zeilen,
  134 Wörter, zwei Durchläufe zu 132 retirierte Instruktionen.
  Kontrolliert die Stackpositionen, Sys.0/RAM[16]=42 und alle vier
  restaurierten Basisregister. Stoppt bewusst beim ersten Return,
  nicht ein natives bootfähiges Sys.init oder ein OS-ABI-Beweis.
- Die Grenzen der vorhandenen Python-VM-Implementierung stehen
  in Kapitel 13.3; weiterführende Jack-, BASIC- und C-Toolchain-
  Arbeit bleibt ein eigener Entwicklungsabschnitt.
- `python3 Doc/labs/check_book_structure.py`: lokale Links,
  Überschriftenanker, Codefences, Tabellen und Mermaid-Grundstruktur.
  Kein externer Linkcrawler und kein visueller Mermaid-Renderer.

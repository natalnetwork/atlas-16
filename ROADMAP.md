# Atlas-16 — Entwicklungsroadmap
Stand 2026-12-25. Autorisierter Auftrag: der separat dokumentierten Projektspezifikation.
Abnahme pro Meilenstein: Spezifikation, Implementierung, reproduzierbare Tests,
lokaler Commit; Simulation, Synthese und Hardware-Abnahme getrennt ausweisen.

| Meilenstein | Abnahme | Stand |
|---|---|---|
| M0 | Geprüfter Ausgangscommit, Werkzeugliste, Host-Smoke, Blocker und lokale Roadmap | Ausgangsstand erfasst; vollständige FPGA-Toolchain offen |
| M1 | Original-Hack CPU/ROM/RAM/Screen/KBD, Instruktions- und Referenzvergleich, Moduswahl nur beim Reset | M1a/b Host/Assembler, M1c CPU-RTL 41.155 Vektoren, M1d 73.769 Speicherprüfungen PASS; M1e ROM-/Takt, KBD-Top und Modus offen |
| M2 | verifizierter externer SDRAM-Modulaufbau, Controller, Bankfenster, Arbiter, DMA; Speicher-/Refresh-/Backpressure-Tests | offen |
| M3 | kompatibles 512×256-Video, 256 Farben, Sprites, Blitter, Double Buffering; 640×480 nur nach Bandbreite/Timing | offen |
| M4 | PSG/PCM, Peripherie (Timer, RTC, UART, SPI, SD, HPS-Eingabe); optional OPL3/MIDI nach Machbarkeit und Lizenz | Teilmodule vorhanden, nicht integriert |
| M5 | Boot, ABI, HAL, Kernel auf Hack+; HPS nur Helfer | offen |
| M6 | CLI, Dateisystem, Programme, Ereignisse | offen |
| M7 | Graphics Library, Window Manager, Window Toolkit, Desktop | offen |
| M8 | eigener Atlas BASIC Interpreter/VM, IDE; dokumentierter GFA-kompatibler Teilumfang | offen |
| M9 | Systemprogramme, Diagnose, Beispielsoftware | offen |
| M9a | Atlas Writer gemeinsame Textengine und Codeeditor | offen |
| M9b | Writer WYSIWYG, Seitenlayout, native Dokumente, PDF | offen |
| M9c | Drucksystem HPS/CUPS, USB und IPP; HPS/FPGA ABI | offen |
| M9d | Font-API, freie Fonts/Lizenzen, Bitmapkonvertierung, UTF-8, Font Manager, Writer-/Desktop-Integration, konsistente Metriken | offen |
| M10 | reproduzierbare Gesamtsynthese, reale DE10-Nano Hardware-Abnahme inklusive Druck und Release 1.0 | offen |
| M11 | optional Atlas C89/C90 nach Kernrelease | offen |

Nächste kleine Aufgabe: M1e CPU/ROM mit synchronem ROM-Port und nachvollziehbarer Fetch-/Execute-Phase integrieren; Loader/Reset testen. Danach KBD-Top und klassischer Modus. MLAB-Ressourcen/Timing und Gesamtsynthese separat.

# Atlas16 – Meilensteine und Freigabegrenzen (SDK 0.32)

Stand: 29. Dezember 2026. **Entwicklungsstand, kein Release 1.0.**
Der historische Verlauf bleibt in ROADMAP.md, STATUS.md und TEST_REPORT.md erhalten. Diese Übersicht trennt den inzwischen erreichten Stand von den ausdrücklich noch notwendigen Freigaben. Ein Test auf einer logischen CPU/RTL-Plattform oder im Browser ist kein Beweis für physische FPGA-Timing-Reserven.

| Meilenstein | Erreicht / gegenwärtig nutzbar | Was für die endgültige Freigabe offen ist |
|---|---|---|
| M0–M1 | Hack-Referenz, CPU/ALU/ROM/RAM, Assembler, Classic-Isolation logisch geprüft | Endgültiger kombinierter Hardware-Fit und Regressionsprogramme auf dem Board |
| M2 | 16-Bit-Bankfenster, Mehrmasterbus, HPS-DDR-Backend, 128 MiB im reservierten DDR-Bereich separat physisch geprüft | Kombinierte reale DDR-Buslast/Refresh und Gesamtsystem-Boot in aktuellem Bank-ROM-Profil |
| M3 | 256 Farben, Double Buffering, Sprites, Blitter, natives 720p-Textbild; isolierte Board-Grafikdiagnose und logisch kombinierte Grafikpfade | Kombinierter physischer 720p-Bild-, DMA-/Blitter- und Speicherlasttest, Timing in allen benötigten Modi |
| M4/M4a | PSG, vier PCM-Kanäle, Audio-DMA, IRQ-Controller, Timer, RTC, UART; digitale/RTL-Prüfungen | Endgültiger physischer HDMI-Audio-/I/O-/IRQ-Test unter kombinierter Last, je nach Profil |
| M5–M6 | Boot/Shell, lesendes AtlasFS, ATX-Programme, gemeinsame API, nativer Monitor, History, Emulator-Automount | Dauerhaft beschreibbares natives Dateisystem und realer SD-/HPS-Transport; robustes Boot-/Recovery-Verfahren |
| M6n | NE2000-Entwurf mit echter NIC-RTL, RX/TX, C-Treiber, Bus-/CDC- und Besitzprotokoll in Co-Simulation | Reales HPS/Ethernet-Backend ETH0, physisches Mapping/Timing, Netzwerkstack und sichere SSH-Anbindung |
| M7 | Native Grafik-/Textdarstellung, Desktop-Launcher, Cursor, gemeinsamer ROM-Widget-Kern für TEXT/GUI/BOTH-Apps | Vollständiger Window Manager/Toolkit, weitere Widgets, physische Eingabe und kombinierte Timing-Abnahme |
| M8 | Native Batch-BASIC-Quelltextinterpretation mit Zahlen, Strings, Arrays, Kontrollfluss und Eingabe; dokumentierter APP-PC-Crosscompiler (App-Dialekt 0.11), ATX3 läuft nativ | Nativer APP-Quelltextcompiler, weitergehende Bibliotheken/Dialektfunktionen und endgültige physische Abnahme |
| M9/M9a–d | AtlasEdit und Writer mit gemeinsamen Textfunktionen, Sprachprofilen, automatischer Einrückung, drei Fontoptionen; expliziter PC-Text-, A4-PDF- und IMG-Export | WYSIWYG-Seitenansicht, persistentes WRITER.CONF, natives Schreiben, reale Drucker über HPS/USB/Netzwerk |
| M10 | Separates opt-in Bank-ROM und relative ATB1-CDC/Loader-Transport-Simulation; source-only Qsys-Reviewkit erstellt | Neues echtes Plattform-Designer-Resultat, HPS-Reset-/Drain-Nachweis, Synthese/Fitter/TimeQuest, realer Gesamtboot und unabhängige Hardware-Abnahme |
| M11 | Erste PC-Crosscompiler für Atlas C, AtlasPython und Jack erprobt, native Ausgabeprogramme im SDK | Vollständiger Atlas-C-Zielumfang und native Übersetzung bleiben optionale Software-Folgeziele, keine neue Hardwaregeneration |

## Nächste drei unabhängige Schritte

1. Emulator-/Programmierabnahme mit `TESTCHECKLISTE.md` und den mitgelieferten Beispielen. Das BASIC-Programmierhandbuch beschreibt den konkreten implementierten Dialekt (nicht volles GFA BASIC).
2. Reale, getrennte Quartus-Quellprofilqualifikation für das Bank-ROM: tatsächliche Qsys-Generation und generierte Schnittstellen prüfen; erst dann angepassten Board-Fit, Ressourcen, CDC-/TimeQuest und eine ausdrücklich qualifizierte Programmierdatei. Bisherige relative Registeroffsets sind keine physischen MMIO-Adressen.
3. Unabhängige Entwicklungsarbeit an HPS/OS-Dateizugriff, Ethernet und nativen Bibliotheks-/Sprachfunktionen fortsetzen. Für physische Abnahmen genügt die Emulator-ZIP ausdrücklich nicht.

## Nachweise / Quellen im Repository

- `STATUS.md` und `TEST_REPORT.md`: konkrete Testzahlen und historischer Entwicklungsstand.
- `Doc/HPS_DDR_BACKEND.md`, `Doc/PCM_AUDIO_PLAN.md`, `Doc/HACK_PLUS_IRQ_PLAN.md`, `Doc/HPS_STORAGE_PLAN.md`: Hardware- und Transportverträge.
- `Spec/atlas_instruction_overlay_v1.md`, `Spec/atlas_overlay_register_cdc_v1.md`, `Spec/atlas_overlay_hps_ingress_v1.md`: Bank-ROM / Transportgrenzen.
- `Spec/atlas_ne2000_v1.md` und die Folge-Spezifikationen: Packet-MMIO, CDC, HPS-Loss, Supervision.
- `Spec/atlas_basic_app_11_reference.md`, `Spec/atlas_basic_native_01.md` und Folgekapitel: unterstützte Programmiersprache.
- `Doc/Atlas16-Lehrbuch.pdf` und BASIC-Handbuch: didaktische Erläuterungen.

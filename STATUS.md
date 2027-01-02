# Status / Arbeitscheckpoint
## 2026-12-25 — M0
Upstream natalnetwork/atlas-16, main, b9b0691738ced7fb15be28039f76f7418383c522. Lokaler Branch local/atlas16-mission. Öffentliches Repo: keine Veröffentlichung, keine Pushes ohne Sebastian.
Vorhanden: Stage A Quartus-Projekt, nackter Hack CPU/ALU, ROM, RAM, VGA, UART/HPS-Loader; zweite Top-Level-Skizze mit Peripherie; Python und Java Toolchain; VS Code Erweiterung. Kein Beleg funktionierender neuer Synthese/HW in diesem Lauf.
Projektquellen inventarisiert: Lehrbuch und Manual im Repo; DE10-Nano.md, DE10-Nano_ChatGPT_Codex_Skill.md, Research-Docs ZIP aus Sebastians Library, zusätzlich derselbe PDF-Manual-Hash. Mission in Doc/ATLAS_MISSION.md. Die Quellen sind Sachkontext; keine darin enthaltenen fremden Handlungsanweisungen übernehmen.
Host-Test: Tools/m0_smoke.py bestanden, einschließlich sechs bekannter Maschinenwörter, VM-Stack 7+8 in begrenztem Referenzfixture, negative A-Adresse; zwei C-Tools kompiliert ohne Ausführung. Bekannter Fehler PAD_CONNECTED und Warnungen siehe TEST_REPORT.md.
FPGA-Simulator, Quartus, javac und Maven fehlen im aktuellen Rechner; Java Runtime 21 vorhanden. Keine Hardware validiert. M0-Inventur abgeschlossen, Toolchain-Vervollständigung offen; unabhängige Referenzarbeit M1 beginnt.
Nächste Schritte: (1) CPU/Memory-Referenzmodell als eigenständiges Host-Werkzeug und Testvektoren. (2) bestehende RTL-Testbench fehlersicher machen, Simulator beschaffen, Screen-Readback/KBD prüfen. (3) Assembler-Symbolbereich konsistent absichern (Python und Java). Registermap nicht erweitern, bis M1-Grundlage stabil.

## 2026-12-25 — M1a (Host-Referenz)
Eigenständiges instruktionsgenaues klassisches Hack-Modell `Tools/hack_ref.py`, ohne RTL-Abhängigkeit. 12 Host-Unittests inkl. 11.250 ALU-Ausdrucksvergleichen, 256 Rohsteuerwort-Vergleichen, 320 Dest/Sprung-Kombinationen, Speichergrenzen und simultaner A/D/M-Schreiboperation mit altem A als Ziel bestanden. Vorhandener VM-Smoke verwendet nun dieses Modell. M0 vollständig wiederholt; bekannter Symbolfehler und C-Warnungen unverändert. Keine RTL-Änderung, keine Hardware-/Synthese-Abnahme. Nächster Schritt M1b: Assemblerbereich mit konkreten Red/Green-Tests (Python/Java), anschließend deterministischer RTL-Vektorvergleich mit Simulator, RAM/Screen/KBD und Reset/ROM-Timing. M1 insgesamt offen.

## 2026-12-25 — M1b (Assembler-Grenzen)
Python- und Java-Assembler kontrollieren alle aufgelösten A-Operanden (0–32767), ASCII-Symbolgrammatik, ROM-Kapazität (32.768 Wörter), Labeladressen und Variablen-RAM (16–16383). `@PAD_CONNECTED` wird ausdrücklich abgewiesen; die Maske bleibt 0x8000, legal über `@32767; D=A; D=D+1` auf drei separaten Zeilen erzeugt. 10 gemeinsame CLI-Regressionstests (25 Fixtures je Backend, .hack/.bin) vor Korrektur 29 Fehlschläge, nach Korrektur beide Backends PASS. Java-Compiler-Modul im vorhandenen Runtime gefunden; alle Java-Quellen für Java 21 kompiliert, echte Java-CLI getestet; Maven/Release-17-Paket ungetestet. 12 Hack-Referenztests und M0-Smoke erneut PASS (C-Warnungen unverändert). Nächster Schritt M1c: RTL-Vergleichsvektoren, fehlersicherer Simulator-Testbench, anschließend RAM/Screen/KBD. M1 insgesamt offen, keine FPGA-Synthese oder Hardwareabnahme.

## 2026-12-25 — M1c (CPU-RTL)
Icarus Verilog 12.0 aus offizieller Debian-Quelle lokal ohne Systeminstallation bereitgestellt. CPU-Simulation im SV-2005-Modus, bestehende 16 Checks PASS. Neuer unabhängiger Vektorvergleich mit 41.155 Instruktionsschritten: ursprüngliches RTL meldete 8.226 fehlerhafte Vorflanken-/Reset-Checks (16-Bit-Adressausgabe statt A[14:0], Schreibfreigabe während Reset). Korrektur: CPU-Port bleibt 16 Bit, obere Adressleitung fest Null; mem_write während Reset gesperrt. Danach 41.155 Vektoren plus Reset PASS. Kein ROM/RAM- oder Modus-Timing, keine Synthese/HW-Abnahme. Nächster Schritt M1d: Screen-/RAM-/KBD-Datenpfad mit echten RTL-Speichern testen und Screen-Readback reparieren; danach ROM-/Reset- und Clock-Domain-Integration. M1 insgesamt offen.

## 2026-12-25 — M1d (Speicher-RTL)
Beide RAM-Decoder liefern jetzt Screen-Readback; Stage A schreibt CPU- und VGA-Lesekopie gleichzeitig. Erweiterter Decoder enthält CPU-seitiges Mono-Screen-Array, weiterhin keine DMA-/Grafikkohärenz. RAM-/Screen-/Peripherie-Schreibfreigaben während Reset gesperrt. Vollständiger 24.576-Wörter-Schreib-/Lesetest beider Decoder, unabhängiger VGA-Lesepfad, KBD-RO, MMIO-Weiterleitung, Reset und echte CPU-Screen-RMW (A=0xC000) geprüft: RED 16.397/73.769 Checks fehlgeschlagen, GREEN 73.769/73.769. Stage A verwendet explizites Verhaltensmodell für MLAB; Vendor-Primitiven, Belegung und Taktverhalten nicht geprüft. Stage A Top hat KBD weiterhin konstant Null, erweiterte Grafik-Integration offen. M1e: synchronen ROM-Lesepfad und CPU-Ausführungsphase mit realem ROM-RTL vergleichen; Reset- und Loadergrenzen klären, danach KBD-Eingabepfad und Moduswahl. Kein M1-Gesamt-PASS.

## 2026-12-26 — M1e (synchrones ROM / CPU-Ausführung)
Reale synchrone `hack_rom`-RTL, CPU, Stage-A-RAM (MLAB-Verhaltensmodell) und Avalon-Registerloader mit Host-Referenzspur gemeinsam simuliert. Ursprüngliche direkte CPU-ROM-Verbindung führte Instruktionen ohne gültige Fetch-Phase aus (RED 307/541 Checks). Neuer CPU-Parameter `SYNC_ROM=1` in beiden Tops: FETCH hält A/D/PC und blockiert Writes, EXECUTE übernimmt genau eine zuvor gelesene Instruktion; Standardmodus des isolierten Kerns unverändert. ROM-Schreibstrobe hält/resettiert CPU zusätzlich zu Loader-Reset. GREEN 541/541 Checks mit 34 retirierenden Instruktionen, echten ROM-Loader-Writes inkl. Auto-Inkrement/Wrap, genommenem/nicht genommenem Sprung, PC-Wrap, Reset vor pending write und aktualisiertem ROM-Start. Alle früheren Tests erneut PASS. Top-Verdrahtung angepasst, aber vollständige Qsys/Bridge/Vendor-/Board-Simulation, VGA-Taktinitialisierung und weitere CDC offen. Nächster Schritt M1f: KBD-Input-/Stage-A-Loader-Integration und Reset-/Taktgrenzen, anschließend Moduswahl. Keine Synthese/HW-Abnahme, M1 offen.

## 2026-12-26 — M1f (Tastatur-Eingabepfad)
Stage-A-Loader nutzt viertes bereits adressierbares Wort (Offset 0x0C), KBD_KEY 16 Bit RW vom HPS, Null bei Boardreset. Export und Top-Quelle verbinden Schlüssel mit klassischem 0x6000 RO. Qsys-/SOPCINFO-Basis und Span bestätigt (LW +0x8000, 16 Byte; neue KBD-Adresse LW +0x800C); alte experimentelle System-TCL ist nicht maßgeblich. 34 Avalon/CPU-KBD-Checks (RED 12 fehlerhaft, GREEN alle PASS). Linux-Daemon benötigt ausdrücklich passende Map `--stage-a` bzw. `--extended`, Stage A schreibt ausschließlich KBD an 0x800C, keine Loader-Steuerung oder fremde Ports. Caps/Shift/Fallback/Repeat behoben, verlorene Events räumen gehaltene Tasten. Host-Fixtures (vorher sieben Key-Fehler) und Fake-MMIO-/CLI-Tests PASS; keine /dev/mem- oder /dev/input-Ausführung. Platform Designer-Komponente/Top-Quelle geändert: generierte Bridge muss mit neuem Conduit regeneriert werden, vorher nicht bauen/flashen oder Daemon auf Board starten. Kein physischer Keyboard-PASS. Nächster Schritt M1g: VGA-Taktinitialisierung und Resetkonventionen, danach klassische Mode-Isolation und Abschluss logischer M1-Prüfung.

## 2026-12-26 — M1g (VGA-Takt und Pixel-Reset)
Uninitialisierten 50→25-MHz-Teiler beider Tops durch gemeinsames `atlas_video_clock` ersetzt: FPGA-Konfigurationsinitialwert 0, freilaufend auch bei Board-Reset; Reset-Pipeline startet gesetzt, setzt asynchron und gibt nach zwei Pixelflanken frei (synchroner VGA-Reset erhält beide Flanken). Boardreset getrennt vom ROM-/CPU-Loader, I2C-Reset und bestehende HDMI-Taktpolaritäten unverändert. Erweiterter VGA-Controller setzt Sync/DE/RGB, Shift-/Farbregister und DMA-Request definiert zurück; DE wie Sync/RGB registriert. Stage-A-QSF und SDC-Quellabsicht angepasst (verwandte Takte, keine pauschal asynchrone Ausnahme); Fitter-Registername, Initialwerte, Netzführung und I/O-Timing offen. RED alter Teiler schon bei Startup (X); zweiter RED alter erweiterter VGA bei Resetblanking. GREEN 3.671.267 logische Checks über einen vollständigen 800×525-Rasterrahmen, Stage-A-Monochrompixel/Adressen, beide Sync/DE-Zeitverläufe, Reset beim Start und im sichtbaren Bereich sowie freilaufenden Takt. Alle früheren Tests erneut PASS. Erweiterte SDRAM-Pixelfetch-Logik ausdrücklich nicht geprüft (bekannte 4-Bit-Shiftcount-Trunkierung auf 0 bei 16 Pixeln). M1h: Reset-exklusive Wahl und Isolation Hack/Hack+; Stage A bleibt klassischer Referenzpfad. Keine Synthese/Hardwareabnahme.

## 2026-12-26 — M1h (Kompatibilitätsmodus, logisches M1-Gate)
Erweiterter Top erhält SW[0] als logischen Modusport (LOW Hack, HIGH Hack+); DE10-Nano-Manual Kap. 3, S. 22–24, Tab. 3-6 bestätigt Slide-Switch-Polarität und SW[0] PIN_Y24, 3,3 V. Keine physische QSF-Zuweisung im erweiterten Top vorgenommen (Projekt/Pinabgleich fehlt). `atlas_mode` synchronisiert den stabilen Schalter, hält Systemreset drei 50-MHz-Flanken nach Konfiguration/Boardreset, übernimmt dann einmalig; CPU-Loaderreset und Umschalten während Betrieb ändern den Modus nicht. Klassischer Modus: alle 8191 Adressen 0x6001–0x7FFF liefern 0, keine MMIO-Writes/Selects, Erweiterungen in Reset, UART idle, Audio 0, keine VGA-DMA-Anfragen. Stage A bleibt klassischer Top, nicht zu Hack+ umgebaut. Erweiterter Top nutzt in klassischem Modus denselben geprüften 1bpp-VGA-Controller mit unabhängigem Lesepfad aus gemeinsamem CPU-Screen. Moduswechsel über Boardreset löscht keine RAM-/Screen-Daten. RED ursprünglicher Top: Mouse-MMIO sichtbar; GREEN 16.404 Checks im elaborierten erweiterten Top inkl. beide Power-on-Schalterwerte, komplettes reserviertes Fenster, Live-DIP/Loaderreset, Hack+ Registerwrite/Mouse-Read, Screen-Pixel, tatsächliches kurzes Hack-ROM-Programm über HPS-Mailbox (M=1 im RAM; MMIO-Write wirkungslos). Sämtliche M1a–g-Regressionen PASS. **Logisches M1-Gate bestanden**, noch keine vollständige Kompatibilitätsfreigabe (keine Quartus-Synthese, Qsys-Regeneration/Vendor-MLAB/BRAM-Timing, echte Board-/HDMI- und Originalprogramm-Abnahme stehen aus). M2a beginnt kanonische Speicher-/Registerkarte und Kollisionsprüfung, anschließend abstraktes Bank-/Businterface; keine SDRAM-Pins/Timing ohne exaktes Modul.

## 2026-12-26 — M2a (kanonische Memory-Map)
Spec/memory_map.json Schema v1: 15-Bit-Wortadressierung, lückenlose Reservierungen, Modus-/Aperturgrenzen, 150 benannte MMIO-Register inkl. aller Sprite-Attribute, Rechte/Reset/Status sowie 102 historische Assembler-Symbole. Generator erzeugt Python-/Java-Tabellen und Top-Selects; keine JSON-Abhängigkeit zur Assembler-Laufzeit. 102 Symbolwerte unverändert; 101 kodierbare Symbole mit beiden CLIs geprüft. 9 Map-Tests, gesamte 65.536 physische Adresswerte pro Modus im elaborierten Top geprüft (Mode-Fixture 147.476 Checks), alle früheren Regressionen PASS. Exklusives Bankfenster 0x7000–0x7FFF, BANK_CTRL 0x6430, Bankbits [13:0], Bit14 WP, Bit15 reserviert read zero/write ignore, Reset 0. 4KiW=8KiB je Bank, 16.384 Banken für 128 MiB/26-Bit-Wortadresse. Dekodierung vorhanden, Bankregister/Datenbus/SDRAM noch nicht implementiert. Rechte und Resetstatus beschreiben Vertrag bzw. bekannte Abweichungen, keine Vollgeräteabnahme. M2b: Bankregister und abstraktes Request/Response-Interface mit Schreibschutz, Grenzen und Backpressure; keine SDRAM-Pins/Timing ohne exaktes Modul.

## 2026-12-26 — M2b (logischer Bank-Adapter)
`atlas_bank_window.sv` implementiert isoliert BANK_CTRL (14 Bankbits, WP Bit14, Bit15 RAZ/WI, Reset 0) und 4096-Wortfenster als CPU/Backend-ready/valid-Adapter. Bei Hack+ übersetzt er die Wortadresse zu {bank_index[13:0],cpu_addr[11:0]}; Classic und WP-Writes antworten lokal ohne Backend, Fehlrouting außerhalb der beiden Fenster antwortet mit Fehler, niemals Addressalias. Ein Request gleichzeitig, Payload bis Backend-Annahme stabil, jede angenommene Backend-Operation inkl. Write braucht genau eine Completion. Antwortdaten/Fehler bis CPU-Annahme stabil; Write-/Fehlerantwortdaten Null. Gemeinsamer Boardreset verwirft Transaktionen nur mit gleichzeitig resettiertem Backend (bereits physisch geschriebene Daten nicht rückgängig). CPU-Loaderreset ist kein Bankreset; noch keine CPU-Anbindung. RED fehlendes Modul, GREEN 418.000 Checks, 16.391 angenommene Backend-Requests, alle 16.384 Banken, Offset-/Randwerte, WP, Classic, Fehler, Front-/Backend-Backpressure und Reset. Alle vorherigen Regressionen PASS. Standalone Adapter und Schema-Status, nicht im Top aktiv; keine SDRAM-Hardware-/Speicherinhaltsprüfung. M2c: CPU-Hold/Retirement und explizite Speicherzugriffsqualifikation zuerst isoliert prüfen; danach M2d Bankadapter-Integration inkl. M→ALU→M RMW, alter A-Adresse, Sprüngen, Error-/Loaderreset-Drain. Erst dann Arbiter/SDRAM-Modell.

## 2026-12-26 — M2c (CPU Hold und Retirement)
Optionaler STALLABLE=1-Modus im CPU-Kern (Default 0, beide Board-Tops weiterhin hold=0). Hold friert A/D/PC und FETCH/EXECUTE-Phase ein; Reset hat Priorität. instruction_valid und qualifizierte M-Read-/M-Write-Intents bleiben während EXECUTE-Hold aktiv, aber keine Busstrobes; retire und bestehendes mem_write nur bei zulässiger Ausführungsflanke. ALU bleibt kombinatorisch, externer Controller muss bestätigten M-Wert bis Retirement halten. RED fehlender STALLABLE-Port, zusätzlicher RED absichtlich ignoriertes Hold (Exit 1). GREEN sämtliche 41.155 Instruktionsvektoren auch mit 82.259 Halteflanken und wechselndem unbestätigtem M-Eingang, exakt dieselbe Retirement-Spur; tatsächliches synchrones ROM/Loader/RAM-Modell 34 Instruktionen mit 137 gehaltenen Flanken (1.726 Checks), 677 ohne Hold; alle Regressionen PASS. Keine CPU-Bank-Anbindung, keine neue ISA. M2d: Controller zwischen CPU und Bankadapter, pro Instruktion nur qualifizierte Requests, Read→ALU→Write→Retirement, altes A, kein Doppelwrite. CPU-only Reset drainen und verspätete Completion nicht neuer Instruktion zurechnen; Fehlerstrategie explizit testen. Bank-/SDRAM-Timing und physische Abnahme offen.

## 2026-12-26 — M2d1 (CPU–Bank-Bridge, isolierte Integration)
`atlas_cpu_bank.sv` verbindet stallbaren CPU-Core und M2b-Adapter: nur qualifizierte Hack+-M-Zugriffe auf 0x6430 oder 0x7000–0x7FFF werden übernommen, ursprüngliche Adresse bleibt bis Abschluss erhalten. Reads zuerst, bestätigter M-Wert bleibt bis Retirement stabil, RMW-Write erst nach ALU-Auswertung; Write-Completion vor Retirement. bank_owned sperrt im Integrationsmux den Legacy-Write. CPU-Reset vor Write-Angebot verwirft diesen; bereits angebotenes Request bleibt gültig, auch wenn noch keine Backend-Annahme vorliegt. Antwort drainen, keine nachfolgende RMW-Write/Retirement aus alter Instruktion; bereits erfolgte Writes ohne Rollback. Fehler führen zum Fail-stop bis CPU-/Boardreset, explizites fault-Signal (noch kein Statusregister). Shared Boardreset cancelt alle Partner gemeinsam. RED fehlende Bridge, Mutation ohne cancelled-Check scheitert bei Reset-Drain; GREEN echte synchrone ROM/CPU/Adapter-Fixture 202 Checks, 7 Backend-Reads, 5 Writes inkl. Fehler/Reset-Fällen. Prüft Bankwahl, alte A-Adresse bei AMD=M+1;JMP, Schreibschutz, keine doppelten Writes, Classic-Bypass, Read-/Write-Fehler und Neustart. Alle Regressionen PASS. Kein aktiver Bankpfad im Board-Top; M2d2 Integration mit expliziter Backend-Nichtverfügbarkeit statt vorgetäuschtem SDRAM, danach Arbiter und speicherinhaltliches Modell.

## 2026-12-26 — M2d2 (Bankpfad im erweiterten Top)
Erweiterter Top nutzt SYNC_ROM=1, STALLABLE=1, CPU–Bank-Bridge und Bankadapter; bank_owned wählt Read-Mux und sperrt Legacy-Write zu RAM/Screen/MMIO. Stage A unverändert. BANK_CTRL lokal RW, WP-Writes ins Fenster erfolgreiche No-ops; alle tatsächlichen externen Reads/Writes erhalten einen expliziten Fehler nach valid/ready statt Nullwert oder unendlichem Wait. Ein Completion pro Request, bis zur Annahme gehalten. Bank-Fault hält CPU vor fehlerhaftem Retirement; CPU-only Loaderreset löscht Fault/CPU, Bankzustand bleibt; Boardreset setzt Bank/Transport/Responder gemeinsam zurück. Kein neuer Software-Statusregisterplatz, bank_fault zunächst internes Diagnosesignal. SDRAM-Pin-Platzhalter unverändert (DQ ungetrieben im Simulationsmodell), kein physischer Bus, VGA/Audio/Sprite/Blitter-DMA noch ohne Backend. RED fehlende Top-Verbindungen, Mutation entfernte Legacy-Write-Sperre und schlug fehl; GREEN tatsächlicher Top über HPS-ROM-Loader 773 Checks, BANK_CTRL Readback ins normale RAM, WP-No-op, Read-/Write-Fail-stop, CPU- und Boardreset, Classic-Bypass; 147.476 Mode-Checks und sämtliche bisherigen Regressionen PASS. Nächster M2e: fairer Mehrmaster-Arbiter des 26-Bit-Wortbusses mit genau einem ausstehenden Transfer, stabilem Request/Response, Owner und Reset; zunächst isoliert mit deterministischem Speicher-/Backpressure-Modell und später DMA-Bridges. Exaktes SDRAM-Modul weiter offen, keine Timing-/Pin-/Hardware-Abnahme.

## 2026-12-26 — M2e1 (logischer Mehrmaster-Arbiter)
`atlas_mem_arbiter.sv`: parametrierbarer gemeinsamer 26-Bit-Wortadress-/16-Bit-Datenbus, Standard fünf Master (CPU, Video, Audio, Sprite, Blitter als geplante Nutzung), gemeinsame Systemclock und Boardreset. Round-Robin ab zuletzt angenommener Master-ID + 1; ein übernommener Request insgesamt, Owner und Payload bis Backend-Annahme gehalten; genau eine Completion gepuffert und ausschließlich dem Owner angeboten, bis dieser annimmt. Fehler weitergegeben, Write-/Fehlerantwortdaten Null. Dauerhaft anstehender Master wird nach höchstens N−1 weiteren Grants bedient, sofern angenommene Operationen jeweils fertig werden; kein fester Zyklus-/Echtzeitbound, keine atomare RMW-/Burst-/Lock-Garantie. Shared Reset cancelt alle Partner; CPU-only Reset darf nicht Arbiter resetten. RED fehlender Arbiter, Mutation mit fester Priorität scheitert am zweiten Grant; GREEN unabhängige Scoreboard-Fixtures N=1/3/5 mit 4.443/14.217/29.227 Checks und 107/333/691 abgeschlossenen Transfers. Dauerkonkurrenz 100 Grants je Master, alle nichtleeren Contender-Masken, Wrap/Gaps, Adressgrenzen, Request-/Backend-/Owner-Backpressure, frühe Antwort, late contender, Fehler, kein fremder Daten-/Response-Pfad, Reset in SEND/WAIT/RETURN. Alle bisherigen Regressionen PASS. Standalone, Top noch mit explizitem Unavailable-Responder. Nächster M2e2: unabhängiges sparsames 26-Bit-Wort-Speichermodell mit deterministischer Latenz, Schreib-/Lesedatenpersistenz und Refresh-artiger Stallsimulation (kein konkretes SDRAM-Timing), End-to-End CPU/Bankadapter + Arbiter + mindestens ein konkurrierender Master. Danach echte DMA-Adapter und Bandbreiten-/CDC-Analyse.

## 2026-12-26 — M2e2 (speicherinhaltliche End-to-End-Simulation)
`Hardware/sim/atlas_sparse_memory.sv` ausdrücklich nur Simulationsfixture, volle 26-Bit-Worttags statt gekürztem Index, deterministische Null ungefüllter Testworte, begrenzte Tag-Anzahl (Test 6, Default 64); überzählige neue Writes Fehler statt Alias/Verdrängung. Bestehende Tags weiter beschreibbar. Ein Request/Response, Fehler-Injektion bei Annahme, einstellbare abstrakte Latenz und periodische Refresh-artige Pausen blockieren Annahme und laufenden Service; keinerlei physische SDRAM-Parameter. Write wird bei Antwortgenerierung wirksam, Shared Boardreset cancelt unvollendete Operation/Antwort, erhält abgeschlossene Daten; kein Rollback. RED fehlendes Modell, Mutation auf 12-Bit-Tagvergleich scheitert im Daten-Readback. GREEN 720 Checks, 5 CPU-/28 DMA-Testmaster-/33 Backend-Requests, 54 Refresh-artige Request-Stalls in echter CPU/ROM/Bridge/Bankadapter/Arbiter-Kette. Getrennte Banken mit gleichem Offset, Adressen 0/0x3FFFFFF inkl. CPU-Maximaladresse, DMA→CPU/CPU→DMA, deterministisches konkurrierendes Write zwischen RMW-Read/Write (belegt fehlende Atomizität), CPU-only Reset drain vor konkurrierendem Master, Boardreset vor/nach Commit, Fehler/Capacity, WP in älteren Benchmarks. Alle Regressionen PASS. Kein Modell in Board-Top/Synthese benutzt. Nächster M2f1: same-clock DMA-Request-Adapter mit 27→26-Bit-Grenzprüfung und explizitem Fehler, für bestehende Puls-/Level-Req/Ack-Geräte getrennte Vertragsprüfung; keine echte Anbindung bis jeweiliges Gerät Fehler/Antwort/Adressstabilität korrekt behandelt. VGA benötigt später eigene CDC/FIFO und Bandbreitentest.

## 2026-12-26 — M2f1 (DMA-Worttransport)
`atlas_dma_word_bridge.sv` same-clock, erfasst genau einen Device-Request bei req&&ready (27-Bit-Wortadresse, Richtung, Daten); prüft Bit26 vor 26-Bit-Backend-Konvertierung und liefert lokale Fehler-Completion ohne Backend-/Aliaszugriff. Stabile gecapturete Busdaten bis valid&&ready, eine Completion pro Vorgang, dev_done genau eine Flanke mit qualifizierendem dev_error (kein Erfolgssignal!), Read-Data bis zur nächsten Completion gehalten; Write-/Fehlerdaten Null. Pulsmode: Request nach Annahme absetzbar; Levelmode: Re-Arm erst nach Low, auch bei länger gehaltenem abgeschlossenem Request. Device-only Reset unterdrückt lokale Completion und draint bereits angebotene Requests/Antworten ohne stale Daten; gemeinsamer Boardreset setzt alle Endpunkte zurück, kein Rollback. RED fehlendes Modul, Mutation ignoriert Bit26 und scheitert am ersten Overflow; GREEN 3.227/4.626 Checks für Pulse/Level, je 174 Device-/92 Backend-Annahmen und 169 abgeschlossene Device-Operationen inkl. lokaler Fehler (fünf Reset-Cancel-Fälle), Capture-/Request-/Response-Stall, frühe Antwort, obere und untere Grenzen, 80 legal/illegal korrespondierende Adressen, Read-/Write-Fehler, Level-Rearm und Reset-Drain. Alle Regressionen PASS. Noch kein Gerät oder Board-Top daran gekoppelt. M2f2: Blitter als erster same-clock DMA-Consumer mit explizitem ready/done/error und FILL/COPY-Datentest gegen Arbiter und Simulationsspeicher; vor Freigabe Breite/Höhe/Adresstrunkierung/Fehler und STAMP-Ziel-RMW getrennt behandeln. Video bleibt separater CDC/FIFO- und Bandbreitenpfad.

## 2026-12-26 — M2f2 (Blitter FILL/COPY und gemeinsamer Top-Bus)
Erster echter DMA-Consumer: Blitter hält Request bis sdram_ready, wertet Completion/Fehler getrennt aus, abortiert bei Fehler und meldet BLIT_BUSY Bit1 sticky Error (Bit0 unverändert Busy; neue gültige Startoperation/Reset löscht Fehler, ungültiger Start setzt Fehler). Geometrie: volle 16-Bit Registereingabe für Breite/Höhe/Opcode, Höhe 256 tatsächlich repräsentierbar (Reset 256); zunächst gerade 2–512 Pixel, 1–256 Zeilen, FILL/COPY; odd width/STAMP/ungültige Opcode vor Transfer abgewiesen, statt Nachbarpixel zu zerstören oder Zielwert vorzutäuschen. Vollständige Adressbereichsprüfung mit 28-Bit-Endadressberechnung und 256-Wort-Zeilenstride vor erstem Transfer, FILL ignoriert SRC; COPY vorwärts, kein memmove. Config während Busy eingefroren; Read-/Write-Fehler beendet Job, frühere erfolgreiche Writes kein Rollback. RED fehlende ready/error-Ports, Mutation ohne Ziel-Endadressprüfung scheitert. GREEN echter Blitter→Bridge→Arbiter→Simulationsspeicher 6.351 Checks, 5 Blitter-Reads, 267 Writes, 282 konkurrierende Master-Requests; mehrere Zeilen/Stride/Nachbarn, Höhe256, kompletter Adressgrenzbereich, Busy-Config, Backpressure, Fehler. Erweiterter Top bindet CPU und Blitter als zwei Master an gemeinsamen Arbiter und expliziten Unavailable-Responder, kein physischer SDRAM. HPS-ROM-Top-Fixture 1.327 Checks: fehlender Backend meldet Blitterfehler per CPU-Readback, CPU läuft weiter, Classic inert; vorherige Bank-/Mode-/alle Regressionen PASS. Keine Pixel-/SDRAM-Hardwareabnahme. Nächster M2f3/M3a: echte STAMP-Ziel-Read-before-Write- und odd-width-RMW-Pixelmaskierung mit kanonischer Byte-Reihenfolge, dann Sprite/Audio-Ownership/VGA-CDC.

## 2026-12-26 — M2f3/M3a (STAMP und Pixel-RMW)
Blitter unterstützt nun WIDTH 1–512 Pixel, 1–256 Zeilen, COPY/FILL/STAMP (Opcode2) mit ceil(width/2) Wortbreite und unveränderter Endadress- und Fehlerprüfung. Wortausgerichtete 8bpp-Rechtecke: High-Byte ist linkes Pixel, Low-Byte rechtes (Blitter/Sprite-Vertrag, VGA in M3b anpassen); odd width bewahrt Low-Byte im letzten Zielwort über echten Ziel-Read vor Write. FILL volle Worte ohne Read, odd Tail liest Ziel; COPY liest Quelle, odd Tail zusätzlich Ziel; STAMP liest Quelle und tatsächliches Ziel pro Wort, COLORKEY byteweise erhält das richtige Zielpixel, Tail erhält Low unabhängig vom Key. Bei Ziel-/Quell-Read-/Write-Error abortiert Job mit sticky Error; kein nachfolgender falscher Write/Transfer, kein Rollback oder atomarer DMA-Ausschluss. RED neue Datenfixture gegen bisheriges Modul scheitert bei odd FILL, Mutation bewahrt falsches Byte und scheitert beim Nachbarpixel. GREEN 13.158 Checks, 36 Blitter-Reads, 797 Writes, 324 konkurrierende Master-Requests inkl. alle drei Op-Varianten, odd1/3/511, full512, 256 Zeilen, transparente/opaque high/low/both, separate Ziel-Reads, Maximaladresse, Fehler bei Quell-/Ziel-Read und Write, gleiche Quell-/Zieladresse; vorherige 1.327 Top-Checks und alle Regressionen PASS. Nur logische DMA-/Speicherfixture; physischer Speicher/HDMI noch nicht. Nächster M3b: rasterpositionsgenaue 1bpp-/8bpp-Pixeldekodierung (1bpp LSB links klassisch, 8bpp high-byte links), adressgetaggte Prefetch-/Zeilenbuffer-Schnittstelle und deterministischer Unterlauf; danach CDC/FIFO und Timing-/Bandbreitenanalyse, Sprite- und Audio-Adapter. Keine echte Datenfreigabe des alten VGA-Shiftpfades ohne getesteten neuen Datenpfad.

## 2026-12-26 — M3b (positionsgetaggter Scanout)
`vga_controller.sv` ersetzt unkontrollierten SDRAM-Shiftfetch durch pixelpositionsgenauen Renderer, 800×525 Raster / 640×480 aktiv / 512×256 zentriert. Same-pixel-clock Konfiguration wird am Frame-Start übernommen; 28-bit Endadressprüfung der gesamten 8bpp- oder 1bpp-Fläche verhindert 26-Bit-Alias. Lookup ist kein DMA-Request: word_needed/word_addr pro aktuellem Pixel, Puffer muss passende 26-Bit-Wortadresse und 16-Bit-Frame-ID vor Flanke liefern. 8bpp High-Byte-links, 1bpp Bit0-links; x/y bestimmen Pixelindex, kein 4-Bit-16-Shiftcount, RGB332→RGB888 mit registriertem RGB/Sync/DE derselben Rasterposition. Missing/wrong-tag liefert schwarzes Hintergrundpixel, pixel_miss und per-frame sticky underflow; korrekt positions-/framegetaggtes Sprite kann es überdecken, miss bleibt sichtbar im Diagnosesignal. Ungültige Frame-Konfiguration liefert kein Lookup/schwarzes Bild, config_error. Frame-ID muss mit Puffergültigkeit/Reset/Wrap verbunden werden. RED alte Ports fehlen; Byte-Swap-Mutation scheitert erster Bildpixel. GREEN 11.072.147 Prüfungen über zwei vollständige Frames mit 262.144 Bildpixeln, 6 injizierten Misses, zwei ungültigen Framebereichen, Grenze bis 0x3FFFFFF, Palette-/Konfigurationswechsel am Frame-Start, Sprite-Tag, Reset und Sync/DE. Top nutzt neuen Renderer, hält erweitertes Bild ausdrücklich schwarz (kein Puffer/keine DMA-/Sprite-Quelle); CPU-VGA-Register sind vorerst Shadow-Werte, nicht unsynchronisiert an Pixelclock weitergereicht. Classic Stage A unverändert. Alle früheren Regressionen PASS. Nächster M3c: expliziter kohärenter Frame-Commit von CPU-Shadow zu Pixelclock mit stable bundled-data/toggle ack, Frame-Boundary und Busy/Fehler-Status (kollisionsfreier MMIO-Vertrag), danach getaggter Prefetch-/Linebuffer-CDC und Bandbreitenprüfung. Kein HDMI-/SDRAM-Hardware-PASS.

## 2026-12-26 — M3c (kohärenter Frame-Commit)
CPU-Shadow-Register 0x6001–0x6005 werden ausschließlich durch explizites VGA_COMMIT (0x6006, Bit0) als unveränderlicher 44-Bit-Snapshot in einen Eintrag der Clock-Domain-Mailbox übernommen. Zwei Sync-Stufen für Request-/Ack-Toggle; Pixel-Domain erfasst das gehaltene Bundle, übergibt es erst am Frame-Start an Renderer und quittiert auf derselben Flanke. Bei gleichzeitiger erstmaliger Capture und Frame-Start erst nächster Frame. Während Busy bleiben Shadow-Writes möglich, weitere Commit-Versuche werden abgewiesen. VGA_STATUS (0x6007 RO): Bit0 busy bis synchronisierter Ack verarbeitet, Bit1 reject bis nächster angenommener Commit/Boardreset, Bit2 letzte angewandte Konfiguration ungültig (derselbe Endadress-Test wie Renderer, erst mit Ack aktualisiert). 152 Register und 104 Symbole, alle 102 Legacy-Werte erhalten. CPU-Loaderreset cancelt Mailbox nicht, gemeinsamer Boardreset setzt beide Domänen und Defaults zurück. RED Modul fehlte; Mutation mit Live-Shadow statt Snapshot scheitert. GREEN 89 Checks mit unabhängigen 10/26-ns Takten und 147.484 Top-/Mode-Checks inkl. MMIO, echtem Renderer an erzwungenen Frame-Grenzen, CPU-only Reset und Classic-Isolation. Physische CDC-Constraints, Synchronizer-Platzierung, Quartus und Hardware offen; Pixelpuffer noch absichtlich leer. M3d: getaggter Dual-Clock-Linebuffer mit explizitem Producer-/Consumer-Slotbesitz, gültiger Übergabe und Reset-Invalidierung; danach Prefetch-/Busintegration und Bandbreitenmessung.

## 2026-12-26 — M3d1 (Dual-Clock-Zeilenpuffer-Slot)
`atlas_vga_line_slot.sv` ist ein eigenständig instanziierbarer 256×16-Bit-Dual-Clock-RAM-Slot mit klarer Eigentumsübergabe. System-Domain nimmt Start plus absoluten 26-Bit-Base-, 16-Bit-Frame-, 8-Bit-Zeilen- und Mode-Tag nur bei Idle an. Vorprüfung gesamte Zeile auf <=0x3FFFFFF (32 Worte 1bpp/256 Worte 8bpp). Sequenziell angenommene Put-Worte, Abort verwirft Teilzeile (auch beim letzten Wort), erst letzter erfolgreicher Store publiziert per Request-Toggle. Pixel-Domain übernimmt Descriptor nach zwei Sync-Stufen; synchroner Read liefert 16-Bit-Wert/absolute Wortadresse/Frame-Tag nach Pixelflanke, 1bpp-Indexgrenze geprüft, ungültige Read-Antwortdaten Null. Release hat Vorrang vor Read, quittiert Ownership zurück über zwei Sync-Stufen; Producer bis dahin gesperrt, kein Überschreiben. Shared Boardreset invalidiert Handshakes und Datenvalidität ohne RAM-Reset, unabhängige Domain-Freigabe getestet. Tags allein verhindern keine stale Line über Frame-ID-Wrap: Scheduler muss nicht benötigte/alte Slots explizit releasen und vor Wiederverwendung drainen. RED fehlendes Modul, Mutation ohne Ownership-Sperre scheitert. GREEN 2.764 Checks bei unabhängigen 10/26-ns Takten, volle 32-/256-Wort-Zeilen an Adressgrenze, blockierte konkurrierende Starts/Stores, lückenhafte Füllung, Abort, ungültige Reads, Read-Burst, Reset in Teil-/publizierter Zeile, erneute Nutzung. Keine Metastabilitäts-/BRAM-/Quartus-Abnahme. Noch standalone; Top unverändert schwarz. M3d2: mindestens zwei Slots und Pixel-Eigentümerauswahl mit exakter Frame/Zeile/Mode/Base-Prüfung, synchronem Read-Lookahead für Raster, Freigabe unpassender/stale Zeilen; anschließend System-Prefetch und Busintegration.

## 2026-12-26 — M3d2 (Zeilenpuffer-Pool und Raster-Lookahead)
`atlas_vga_line_pool.sv` verbindet zwei unabhängig befüllbare M3d1-Slots mit realem `vga_controller` über Pixel-Lookahead. Passende Descriptoren: exakt aktueller Frame, aktive Mode, relative Zeile, aktive Base + Zeilenoffset; ungültige/fremde Frame-/Mode-/Base-, bereits überholte Zeilen und Duplikate einer gesperrten Quellzeile releasen, spätere Zeilen desselben Frames behalten. Keine Vorfüllung zukünftiger Frame-IDs; am Frame-Start alle vorhandenen Slots freigeben, Producer muss überhängende alte Arbeit abbrechen/drainen, bevor ID wiederverwendet wird. Erste passende Zeilenquelle bleibt bis Zeilenende gesperrt; spätere Duplikate überschreiben sie nicht. Read h=63..574 liefert registriertes Wort für h=64..575 (pro Pixel ein Lesezugriff, auch wiederholtes Wort); Release bei h=575 erlaubt die letzte bereits vorliegende Antwort. Fehlende/verspätete Zeile: Schwarz und Miss nur für betroffene Rasterpixel, spätere passende Daten ohne Versatz. RED fehlendes Pool-Modul, Mutationen Lookahead um 1 Pixel und fehlender Source-Lock scheitern. GREEN 11.921 Checks/4.608 sichtbare Bildpixel in 8bpp und 1bpp mit echten Slot-RAMs, unterschiedlicher Ankunftsreihenfolge, gleichzeitigem Fill/Read, falschen Tags, Missing/Late, Duplicate-Lock, Framewechsel und ungültiger Config. Standalone Pool+Renderer-Fixture, noch kein Produktions-Prefetch oder Top-Wortpfad; keine Aussage zur FPGA-/SDRAM-Bandbreite. M3e1: kohärente Frame-Descriptor-Mailbox Pixel→System für Prefetch-Scheduler (aktives Mode/Base/Frame-ID/Invalid, Snapshot nach Frame-Grenze, Ack/Overrun, kein Rasterstall), dann Prefetch-State-Machine mit Slotfüllung, Error/Drain und gemeinsamem Arbiter.

## 2026-12-26 — M3e1 (Frame-Descriptor Pixel→System)
`atlas_vga_frame_mailbox.sv` liefert dem zukünftigen Prefetch-Scheduler einen kohärenten 44-Bit-Descriptor {Frame-ID[15:0], aktiver Mode, aktive Base[25:0], Config-Error}. Frame_Start wird um eine Pixelflanke verzögert, damit neue Renderer-Register statt des vorherigen Frames übernommen werden. Ein unveränderlicher In-flight-Snapshot mit Request/Ack-Toggle (je zwei Synchronizerstufen), in Sys gepufferter Valid/Ready-Descriptor, Ack erst bei Consumer-Annahme. Pixel-Raster wird nie gestallt: während Busy ein weiterer lokaler Latest-Snapshot, bei Überschreiben der wartenden Version bzw. Vorrang einer neueren Version beim Sendefenster sticky Overrun bis gemeinsamem Boardreset; Status separat als stabiler synchronisierter Level. Bereits angebotener Descriptor bleibt bis Annahme unverändert. Keine Rekonstruktion übersprungener Frame-IDs, kein Anspruch auf absolute Aktualität oder Wrap-Sicherheit. Shared Boardreset verwirft ausstehende und wartende Frames, unterschiedliche Reset-Freigabe möglich. RED fehlendes Modul, Mutation sofortige Frame_Start-Capture scheitert alten Frame zu erkennen. GREEN je 133 Checks/22 angenommene Descriptoren mit echtem Renderer bei 10/26 und 34/14 ns, Start während Sysreset, Backpressure, Latest-Queue mit/ohne Overrun, ungültige Konfiguration, ID FFFF→0000, Reset beider Domänen. Logischer Transport standalone, keine Top-/Prefetch-/physische CDC-Abnahme. M3e2: Sys-Prefetch-Scheduler für zwei Slots und 26-Bit-Wortbus, übernimmt Descriptor sofort (auch während Job), cancelt Teilzeile und draint schon angebotenen Request/Response vor neuem Job; nur bestätigte Reads publizieren. Sticky Overrun als kontrollierter Prefetch-Fault bis Boardreset behandeln, nicht stale Jobs weiter bedienen. Danach End-to-End und Bandbreite.

## 2026-12-26 — M3e2 (System-Prefetch-Scheduler)
`atlas_vga_prefetch.sv` nimmt im Systemtakt jeden Frame-Descriptor unabhängig vom alten Job an (widened Endadressprüfung, Invalid kein Fetch), wählt freien Line-Slot, beginnt nächste Zeile mit Frame/Mode/Base/Zeilen-Tag, liest 32/256 aufeinanderfolgende 26-Bit-Wortadressen über einen read-only Valid/Ready-Request/Response-Pfad. Nur bestätigte erfolgreiche Memory-Responses werden als Slot-Put angeboten; neue Zeile erst nach vollständiger erfolgreicher letzter Put-Annahme, Ende bei Zeile 255 ohne Wrap. Keine falsche Publikation bei Memory-Error: Teilzeile abort, Frame-Error bis nächstem Descriptor. Frame-Wechsel cancelt Teilzeile sofort, auch bei finalem Put; bei bereits angebotenem Request bleibt Adresse/Valid bis Annahme stabil, alte Completion wird anschließend gedraint (auch alte Error-Response darf neuen Frame nicht fehlschlagen lassen), neueste eingetroffene Konfiguration erst danach starten. Bereits publizierte Zeilen dürfen nur vom Pixel-Consumer entlassen werden. Sticky Frame-Mailbox-Overrun setzt Fault bis gemeinsamem Boardreset; Abort/Drain bleibt aktiv, keine neue Fetch-Arbeit. Shared Reset cancelt Scheduler/Slots/Backend gemeinsam. RED fehlendes Modul; Mutation zieht angebotenen Request bei Cancel zurück und scheitert. GREEN 74.670 Checks mit zwei echten Dual-Clock-Slots und deterministischem read-only Backend, 74.504 Requests/74.503 Completions (eine Shared-Reset-Cancel), 74.497 Stores, 527 Line-Starts, 5 Aborts: volle 256 Zeilen je Mono und Color bis 0x3FFFFFF, beide Slots voll, Grenz-/Error-/Latest-Frame-/Cancel-/Reset-Fälle. Logic-only, keine reale Backend-Latenz oder GPU-Bandbreite bewiesen; Top noch unverändert. M3e3 End-to-End mit echtem Renderer, Frame-Mailbox, Pool, Scheduler, Arbiter und sim-only read Backend/konkurrierendem Master, reale Raster-/Unterlauf- und simulierte Dienstleistungs-/Durchsatzmessung; danach Top-Anbindung explizit fehlendem physischen Backend.

## 2026-12-26 — M3e3 (Video-End-to-End und Durchsatzgrenze)
`atlas_vga_pipeline.sv` verbindet Frame-Descriptor-Mailbox, Prefetch und zwei Line-Slots als wiederverwendbaren read-only 26-Bit-Wortbus-Master. Vollständige Fixture mit tatsächlichem Renderer und Zwei-Master-Arbiter bei nominal 50/25 MHz, deterministischem sim-only Read-Backend und unabhängigem RGB/Sync/DE/Raster-Scoreboard. RED fehlender Pipeline-Wrapper; Mutation invertiert Pixelwort, RGB-Fehler erster Bildpixel. GREEN 6.300.026 Checks, fünf durchgehende natürliche 800×525-Rasterframes (655.360 Bildpixel), keine künstliche Frame-Grenze: Mono mit konkurrierendem Master 131.072 Hits/0 Misses, Color ohne Konkurrenz und frühestmöglicher registrierter Backend-Antwort 131.072/0; Color unter künstlich verzögertem Backend und Dauerkonkurrenz 1.024/130.048, jeder Hit korrekt, jeder Miss schwarz, kein Rasterstall. Nur zwei Farbzeilenäquivalente rechtzeitig; sequenzieller Fetch kann unter dieser Last nicht nachhaltig mithalten. Stress nur 47.629 Video-Completions in ca. 16,8 ms (~2,835 Mword/s), weniger als 65.536 pro Frame. Backend-Error-Frame ganz schwarz (eine tatsächliche Error-Completion, kein Fake-Erfolg), anschließender Mono-Frame wieder 131.072/0. Alter offener Read über Frame-Wechsel korrekt gedraint. Damit Funktionspfad logisch verifiziert, aber 8bpp-Deadline unter Last ausdrücklich NICHT bestanden. M3e4 Pipeline im erweiterten Top als dritter Arbiter-Master mit explizitem Unavailable-Responder integrieren; danach zeilen-/deadline-bewusster Prefetch (stale Zeilen nicht nachholen) und geeignete Burst-/Serviceplanung auf Basis messbarer Speicherparameter. Physischer SDRAM-/BRAM-/CDC-/FPGA-/HDMI-Nachweis offen, Stage A/classic unverändert.

## 2026-12-26 — M3e4 (Video-Master im erweiterten Top)
`atlas16_top.sv` bindet `atlas_vga_pipeline` an aktive Konfiguration/Rasterausgänge des tatsächlichen Renderers und dessen getaggten Pixelwort-Eingang. Gemeinsamer 3-Master-Arbiter: CPU-Bank 0, Blitter 1, Video 2 ausschließlich Read (Write=0, Wdata=0). Sprite-Pixelquelle weiterhin invalid und Sprite-/Audio-DMA nicht angebunden. Shared Boardreset / Hack-Mode-Isolation wie Frame-Commit, kein CPU-only Reset des Video-Masters. Physischer SDRAM weiterhin nicht vorhanden: vorhandener Unavailable-Responder antwortet mit expliziter Error-Completion; gültiger Frame bricht nach fehlgeschlagenem ersten Read ab, keine Fake-Pixel, Schwarz und Unterlauf. Ungültiger Frame löst keinen Video-Transfer aus. Prefetch-Busy/Error/Fault noch interne Diagnosesignale, VGA_STATUS unveränderte Commit-ABI. RED neue Top-Signale fehlen; Mutation Video req_write=1 scheitert Read-only-Check. GREEN 1.450 Checks in realem Top mit HPS-ROM-Loader und echtem CPU-Programm (Mode/Base/Commit, Poll, RAM-Sentinel), Standardframe Adresse 0, Frame-Commit Adresse 0x10001, Invalid ohne Busrequest, CPU-Fortschritt trotz Video-Error, CPU-only Reset behält Fehlerzustand, gemeinsamer Reset bricht gestallten Bus-Request ab, Classic keine Video-Busaktivität. 4 Video-Requests und 3 Error-Responses, letzter gemeinsamer Reset-Cancel. Rastergrenzen für Fixture beschleunigt, tatsächliche volle Raster wurden M3e3 geprüft. Keine Synthese/HW/Deadline-Abnahme. M3e5: kohärenter Rasterfortschritt Pixel→System (Frame + Zeilen-Watermark), veraltete Zeilen vor Fetch überspringen bzw. Teilzeile abort/drain und schnell wieder auf kommende Zeilen ausrichten, Stressabdeckung messen; anschließend Burst-/Serviceplanung für 8bpp-Deadline statt Hardwaretest mit unzureichendem Durchsatz.

## 2026-12-26 — M3e5 (Raster-Watermark und Stale-Line-Skip)
`atlas_vga_progress.sv` überträgt kohärentes {Frame-ID[15:0], erste noch nicht abgelaufene Zeile[8:0]} Pixel→System per gehaltenem Bundle und Request/Ack-Toggle, je zwei Sync-Stufen. Vor Bild Floor=0, h<576 relative y, ab h576 nächste Zeile, nach Bild 256. Nicht den alten Frame mit h/v=0 am Frame_Start übernehmen; nach Ack neuesten Stand erfassen, Zwischenpositionen dürfen entfallen. Prefetch prüft passende Frame-ID, überspringt/abortiert abgelaufene Zeilen und drainiert angebotenen Read/Response gemäß M3e2. Bei Rückstand springt er best-effort zwei Zeilen vor aktuellen Floor (max. 255), Floor256 stoppt Frame statt Wrap. So vermeidet er dauerhaftes Wiederanlaufen in bereits verstrichener Zeile; keine Deadline-Garantie. Künftige Floor-Updates während Drain dürfen Ziel erneut vorziehen, fremde Frame-ID ignoriert, neue Descriptoren haben Vorrang. GREEN Watermark 2×17 Checks bei 10/26 und 34/14 ns inkl. Wrap, Reset, Coalescing; erweiterte Prefetch-Fixture 74.744 Checks, 74.633 Reads / 74.632 Completions / 74.623 Stores / 532 Starts / 7 Aborts. Mutationen alter Frame_Start und deaktiviertes Stale-Skip scheitern.
Fünf volle Rasterframes mit nominal 50/25 MHz und unveränderter Stress-Fixture: Mono/schnelle Color/Erholungsframe jeweils 131.072/0 Hits/Misses; Color bei künstlicher Last jetzt 33.280 Hits / 97.792 Misses (statt 1.024/130.048, 32,5× mehr korrekte Treffer), 29.656 Video-Completions und 81.674 konkurrierende Completions (vorher 47.629 / 68.836). Fehlerframe schwarz mit einer Error-Completion, keine stale Completion über Framegrenze in diesem Lauf. 6.300.026 Checks; 8bpp unter Last bleibt ausdrücklich NICHT missfrei. Nächster M3e6: bounded Read-Burst-/Stream-Busvertrag (kleines nicht-monopolisierendes Quantum, z.B. 8/16/32 Worte) und fairer Arbiter mit sauberer Owner-Zuordnung je Beat, Fehler/Ende/Cancel/Drain; Single-Word CPU/Blitter unverändert. Abstrakte First-Word-Latenz und Beat-Rate separat simulieren und messen; keine physische SDRAM-Parameter erfinden. Danach Burst-Prefetch und reale Rasterlastprüfung. Ziel missfreie repräsentative Last sowie testbarer FPGA-Build vor Sebastians Hardwaretest.

## 2026-12-26 — R0.1 (Classic Runtime, separater Software-Testpfad)
Auf Wunsch erster lokaler Browser-Simulator in `Software/simulator/Atlas-16-Classic-Runtime-0.1.html`, offline ohne Installation. Instruktionsgenaues Classic-Hack-Modell (keine Takt-/Buslastsimulation), .asm-Assembler-Tabellen aus bestehendem Python-Assembler, .hack und Big-Endian-.bin Loader, Weiterlauf/Step/Pause/Reset, ROM-/RAM-Inspektion, Breakpoint, virtueller 512×256 Screen mit Tastatur (RO-KBD), drei eigene Demo-Programme. CPU-Reset erhält RAM/Screen, Cold-Start nullt deterministisch. 41.155 CPU-Referenzvektoren und 1.800 Assembler-Wörter im JS-Modell verglichen, Demo-/Parser-/UI-DOM-Fixtures PASS. Keine vollständige reale Browser-/FPGA-Abnahme, kein Hack+-Modus/SDRAM/Farb-DMA/Atlas OS. Entkoppelt Software-Test vom Board. M3e6 Read-Burst/Servicevertrag bleibt nächstes Hardware-Teilziel; Hardwaretest erst nach Farbmodus unter Last und testbarem Build.

## 2026-12-26 — M3e6 (Begrenzter Read-Burst-Bus)
`atlas_mem_burst_arbiter.sv` ist ein separater rückwärtsadaptierbarer 26-Bit-Wortbus-Arbiter. 6-Bit req_len = tatsächliche Wortzahl 1..MAX_BURST (Default 32), Writes nur len1. Endadressprüfung 27 Bit, ungültige Länge/Write/Overflow erhält lokalen terminalen Error ohne Backend-Request. RR an Kommando-Grenze, ein globales Kommando ausstehend, Owner bleibt bis terminaler Antwort. Read-Burst liefert N erfolgreiche Beats, last nur letzter; Error+Last darf früher terminieren. Ein-Beat-elastischer Antwortpuffer erlaubt gleichzeitiges Consume/Refill (ein Wort pro Systemtakt bei bereitem Partner), hält Daten/Last/Error unter Backpressure; alle Nicht-Owner-Signale 0. Malformed Backend-Framing (frühes Last ohne Error, fehlendes Last am N-ten Beat, Error ohne Last) führt terminalen Error an Owner und sticky protocol_fault/Fail-stop bis Shared Boardreset; keine Zuordnung verspäteter Beats zu weiteren Kommandos. RED fehlendes Modul; Mutation ohne Puffer-Backpressure scheitert bei gestalltem Owner. GREEN N1 11.724 Checks/58 Grants/54 Backend-Kommandos/682 Beats, N3 17.556/74/70/698, alle Längen 1–32 an Adressmaximum, Konkurrenz, Single-Word-Read/Write, gültige frühe/letzte Fehler, lokale Fehler, Early-Valid, gehaltene Gegenseite, zusammenhängende 32 Beats, malformed/reset. Keine tatsächliche physische Burst-/SDRAM-Bandbreite. Bestehender Single-Word-Arbiter im Top unverändert. M3e7: Burst-Prefetch-Adapter/Scheduler, 16/32-Wort-Chunks bis Zeilenende, Stream-Beats direkt in Slot (keine Füll-Lücke pro Wort), Last-/Error-Auswertung und vollständiger Burst-Drain bei Framewechsel/Stale/Overrun bis terminal. CPU/Blitter bleiben len1 mit Legacy-Completion. Danach kompletter Raster-/Stress-Test mit sim-only Burst-Backend (First-Word-Latenz / Beat-Rate / Stalls getrennt, keine physische SDRAM-Annahme).

## 2026-12-26 — M3e7 (Burst-Prefetch / vollständiger Drain)
`atlas_vga_burst_prefetch.sv` ergänzt read-only Burst-Consumer mit parametrierbarem BURST_WORDS (Default32, 1..32), tatsächlicher req_len und rsp_last. Chunk= min(Quantum, verbleibende Zeilenworte), nur 26-Bit vorgeprüfte Wortadressen, niemals Zeilengrenze überschreiten; erfolgreiche Beats direkt per Slot-Put-Valid/Ready ohne PUT-Zustand je Wort, Slot-Backpressure hemmt Response-Ready. Bei Framewechsel/abgelaufener Zeile/Overrun/Busfault sofort Teilslot abbrechen, unangenommenes Angebot hält Adresse/Len/Valid, alle ausstehenden Burst-Beats bis terminalem Last/Error drainen, neuester Descriptor danach; niemals alte/fehlerhafte Teilzeile publizieren (auch nicht finaler Beat). Malformed Framing (frühes Last, missing Last, Error ohne Last) setzt Fault bis Shared Boardreset; bei fehlendem Last weiter drainen bis tatsächlichem Terminal, keine neuen Fetches. Fehler+Last bei gültigem Frame beendet Frame, nächster Frame kann starten. `atlas_vga_pipeline` kann BURST_WORDS>1 auswählen; default1 benutzt bisherige Single-Word-FSM unverändert, Top explizit Legacy noch unverändert. RED fehlendes Modul, Mutation verlässt Drain vor Last und scheitert. GREEN Q32 278.650 Checks / 2.322 Kommandos / 74.213 Beats / 74.112 Stores, Q7 304.062 / 10.814 / 74.113 / 74.087, je 530 Starts/7 Aborts, vollständige Mono/Color-Flächen inkl. nicht teilendem Quantum, exakte Chunk-Adressen/Längen, Backpressure, alte Burst-Drain/Latest-Frame, stale finaler Beat, Error/Last/Busfault/Reset. Burst-Pipeline elaboriert, noch keine End-to-End-Rasterlast-Burst-Messung. M3e8: vollständige Rasterpipeline mit Burst-Arbiter und sim-only Streaming-Backend bei nominalem 50/25-MHz-Verhältnis, erster Wortlatenz und Beat-Stalls getrennt, Vergleich mit M3e5-Stress; danach Top-Burst-Anbindung mit explizitem Unavailable-Responder. Keine physische SDRAM-Behauptung.
Zusätzliche aufgenommene Entwicklungsanforderung: Hack+-Interruptarchitektur vor Kernel-ABI (M4a, `Doc/HACK_PLUS_IRQ_PLAN.md`): maskierbare VBlank-/Blitter-/Sound-/Timer-/I/O-Ereignisse, präziser Kontext und sichere Return-Semantik, Classic unverändert; noch kein Implementierungs-PASS. Grafiklast-Arbeit bleibt unmittelbar vorrangig.

## 2026-12-26 — M3e8 (Burst-Lastsimulationsgate bestanden)
`tb_vga_burst_pipeline.sv` verbindet Burst-Pipeline Q16 mit tatsächlichem Drei-Master-Burst-Arbiter und abstraktem Streaming-Read-Backend. Nominale 50/25 MHz, zwei dauerhaft anstehende konkurrierende Single-Word-Master, unter Last drei zusätzliche First-Word-Takte und periodische Request-/Beat-Lücken. Fünf natürliche Vollrasterframes, 6.300.030 Checks/655.360 Bildpixel. Mono+Konkurrenz, schnelle Color, **Color unter Last** und Mono nach Error jeweils 131.072 korrekte Bildpixel / 0 Misses. Color-Stress: 65.536 Datenbeats aus 4.096 Commands, Konkurrenten 43.854 und 43.853 Responses (beide bedient). Frame mit injiziertem Backend-Error schwarz, eine Error-Completion, sauberer Wiederanlauf. Damit repräsentative modellierte Farb-Lastprüfung bestanden; 3,901 Mword/s Video über Frame-Mittel, keine physische SDRAM-/Refresh-/Fitter-/Timing-Bandbreite behauptet. Q16 als zunächst getestetes Quantum. Nächster M3e9: den getesteten Burst-Pfad im tatsächlichen erweiterten Top aktivieren, CPU/Blitter len1 erhalten, expliziter Absent-Backend-Error+Last; danach separater DE10-Nano-Grafiktest mit klarer Grenze zur physischen externen SDRAM-Integration.

## 2026-12-26 — M3e9 (Q16 Burst im erweiterten Top)
Erweiterter Top benutzt nun `atlas_mem_burst_arbiter` (MAX_BURST32, 3 Owner), Video-Pipeline Q16 mit Word-Count/Last/Protocol-Fault. CPU-Bank und Blitter weiter exakt Single-Word (len1 und terminale Completion), unveränderte Instruktions-/Geräte-ABI. Unavailable-Responder sendet pro akzeptiertem Kommando genau einen Error+Last (auch für Burst), keine fiktiven 16 Datenworte; kein protocol_fault bei gültigem Terminal-Error. Video-Prefetch-Frame endet kontrolliert, CPU/Blitter unabhängige Fehler, Classic inert. Mutation Q1 statt Q16 schlägt in echter Top-Fixture fehl. GREEN 1.450 Video-Topchecks, 1.935 Bank-/Blitter-Topchecks (inkl. terminaler Legacy-Responses/kein Malformed-Fault), 147.484 Modechecks. Damit M3e8 repräsentative Burst-Lastsimulationskette auch produktiv logisch verdrahtet, aber externer SDRAM physisch nicht angebunden. Nächster Schritt isoliertes DE10-Nano-Grafiktestprojekt ohne externe Speicherannahmen (synthetisierbarer Muster-Backend, zwei Lastmaster, auswertbarer Unterlaufstatus) plus dokumentierter Build-/Timing-/Board-Test. Volle Hack+-Hardware-Freigabe erfordert konkretes SDRAM-Modul, Controller, Quartus und physische Tests.

## 2026-12-26 — M3e10 — eigenständige Farbdiagnose + XSD v2.5 Identifikation
Separater DE10-Nano-Quellstand in `Hardware/video_selftest` ohne HPS oder GPIO-/SDRAM-Pins, Q16 Renderer mit synthetischem Muster-Backend, 2 konkurrierenden Lesemastern, initialer Latenz und Beat-Gaps. Vollständiger Frame: 1.260.001 Checks, 131.072 korrekte Farbpixel, keine Misses, beide Konkurrenten bedient. I2C-Init: 66 Checks PASS im Slavefixture, Top-Elaboration PASS. Quartus nicht verfügbar; keine .sof, Synthese, Timing oder reale HDMI-/SDRAM-Abnahme. SDRAM XSD v2.5 identifiziert (siehe Forschungsnotiz). Nächster Schritt exakte Schaltplan-Netzzuordnung, Controller-Test und reale SDRAM-Bindung.

## 2026-12-26 — M3e11 (XSD v2.5 Pin- und Timingvertrag)
Schaltplan pinweise gegen DE10 GPIO0/JP1 Fig. 3-20 und offizielles MemTest geprüft:
36 IOs, kein CKE-/separater DQM-Ausgang. CSV `Spec/XSD_V25_GPIO0.csv` und
reproduzierbarer Handbuchcheck `Tools/test_xsd_pins.py` PASS. Datenblatt-
Timingprofil (50 MHz, konservativ -7, CL=3) und Controller-/Burst-/Refresh-
Vertrag in `Doc/SDRAM_XSD_V25_RESEARCH.md`. Noch keine Controller-RTL,
keine Quartus-Pin-/Timingfreigabe, physischer Anschluss muss vor Laden bestätigt
werden. M3e10 Testprojekt separat beim Nutzer zur Kompilierung.

## 2026-12-26 — M3e12 (isolierter XSD Init-/Refresh-Scheduler)
Logischer 50-MHz-Kommandoscheduler mit 200-us-Powerwait, separater
Init beider Chips, PRE ALL/REF/REF/MRS, periodischer Refresh beider
Chips und begrenzter Worker-Busy-Reservierung. Test 56.121 Checks PASS:
≤350 Takte pro Chip, auch spätester zulässiger 96-Takt-Worker,
unzulässige Überbelegung erzeugt sticky Deadline Fault ohne
Kommandokonflikt, Reset reinitialisiert. Mutation ignoriert Busy am
Refresh-Cutoff, schlägt fehl. Noch kein Datenpfad/Worker oder PHY;
nächster M3e13 BL8-/Single-Write-Worker mit unabhängiger
SDRAM-Befehlsfixture und 32-Wort-Antwortpuffer.

## 2026-12-26 — M3e13 (isolierter XSD Transferworker)
Logischer XSD-Transferworker ACT/READ BL8/WRITE single/PRE, 32-Wort-
Antwortbuffer und linearer 26-Bit-Wortadressraum. Unabhängige
Kommandofixture modelliert PHY-Rückgabe READ+4 und tatsächliche
physische Burst-Adressen, DQM, tRCD/tRAS/tRP/tWR. 59.678 Checks PASS,
alle Read-Längen 1..32 × alle 8 Startoffsets, Row-/Bank-/Chipgrenzen,
letztes Wort, Writes/Rücklesen, ungültige Requests, Antwortstau ohne
Worker-Busy, Reset während READ cancelt Auftrag. 780 ACT/776 READ/
3 WRITE/779 PRE inkl. eines abgeschnittenen ACT bei Reset; max 80
Busy-Takte (Budget 96). Nächster Schritt M3e14 Zusammenschaltung mit
Maintenance und Refresh unter echten Transaktionen/Antwortstau,
dann Grafik-Lastmodell. Keine physische PHY-/Timing-/Hardwareabnahme.

## 2026-12-26 — M3e14 (logischer XSD-Backend-Verbund)
Maintenance-Scheduler und Transferworker via `atlas_xsd_backend.sv`
zusammengeschaltet. Unabhängiges `sim/xsd_command_model.sv` prüft
Dual-Chip-Init, tatsächliche Bedienung der Refresh-Frist beider Chips,
BL8-/WRITE-/PRE-Kommandos, DQ/DQM und 50-MHz-Timingvertrag.
101.093 Buschecks + 74.766 Modellchecks, 264 Requests/4.263 Responses,
Refresh 189/189, größter Refresh-Abstand 314 Takte, Worker maximal 80.
Unter künstlich bis 750 Takte je Beat gehaltenem Antwort-Client
läuft Refresh weiter; keine Deadline Fault. Mutierter DQM-Mux FAIL.
Nächste Aufgabe M3e15 Backend im VGA-/Drei-Master-Lasttest auf
Kommandolevel, anschließend eigener PHY und Board-Diagnose. Keine
physische SDRAM-/Timing-/FPGA-Abnahme.

## 2026-12-26 — M3e15 (XSD-Kommandolast mit VGA bestanden)
Realer Q16 Video-Burstpfad und Drei-Master-Arbiter an kombiniertem
XSD-Maintenance-/Transfer-Backend mit unabhängiger Kommandofixture.
Vier volle 800×525-Frames, 524.288/524.288 korrekte Bildpixel,
5.040.026 Rasterchecks plus 6.184.000 SDRAM-Modellchecks, keine Misses.
256-Farben unter gleichzeitiger Last: 65.536 Videoworte, 4.096 Bursts,
14.750 und 14.749 konkurrierende Leseantworten, max Refreshabstand
259 Takte. Je Chip 14.175 periodische Refreshes über alle vier Frames.
Reproduktion `python3 Tools/test_xsd_rtl.py --graphics` Exit 0.
Dies ist eine Logik-/Kommandosimulation, nicht PHY/Pin-/Bandbreiten-
Messung auf physischem SDRAM. Nächster Schritt eigener Halbtakt-PHY
und dedizierte SDRAM-Hardwarediagnose nach Timingfreigabe.

## 2026-12-26 — M3e16 (vorläufiger XSD-Halbtakt-PHY)
`atlas_xsd_phy.sv`: 50-MHz-Logikkommandos/Adresse/Bank/CS/DQ-Daten/OE
auf fallender Flanke registriert, Speicher übernimmt mit steigender
weitergeleiteter Flanke; DQ auf fallender Flanke nach CL3 aufgenommen,
Worker konsumiert bei READ+4. ALTDDIO_OUT für physisches Clock-Forwarding
vorgesehen, Verhaltenssimulation idealer Clock und 5,4 ns Modellzugriffs-
verzögerung. 101.093 Testchecks + 74.766 Modellchecks mit denselben
264 Requests PASS; DQ-OE/Reset, 314/350 Refresh, max busy80. Falsche
Clockphase (posedge statt negedge) mutiert: FAIL beim ersten Readback.
Keine ALTDDIO-Synthese oder Routing-Verifikation, keine FPGA-
TimeQuest-/IO-Signoff. Nächster Schritt separate XSD Board-RAM-Diagnose
mit korrektem JP1-Pinmanifest, Timing-Review und realem Build.

## 2026-12-26 — M3e17 (separate XSD-RAM-Board-Diagnose)
`Hardware/sdram_selftest/xsd_memdiag.qpf`, eigenständiger Top ohne
HPS/HDMI. Exakt 36 SDRAM GPIO0/JP1-Pins, 8 Board-IOs, 3.3V LVTTL,
unused pins input tri-stated. Provisorische 50MHz-IO-SDC mit
nicht verifiziertem externen Budget; **kein Timing-Signoff**.
Scratch-Test beider Polaritäten, aller 26 Wortadressbits, vier
32-Wort-Fenster und 16 Datenbits; kein vollständiger Zelltest.
16.080 Test-/23.420 Modellchecks, 372 Writes/121 Reads einschließlich
erwartetem Bitfehler nach vollständigem Pass; Fault sticky, REF
läuft weiter. Top-Elaboration und Pinmanifestcheck PASS. Paket enthält
beide eigenständigen Quellprojekte (Grafik HF1 und SDRAM), aus ZIP
entpackte Hosttests vollständig PASS. Quartus/Fitter/TimeQuest,
physischer Anschluss an JP1 und echte Hardwaretests offen.

## 2026-12-26 — M3e18 (XSD opt-in im vollständigen Hack+-RTL-Top)
Optionales `USE_XSD_V25=1` verbindet tatsächliche CPU-Bank-, Blitter-
und Video-Busmaster mit kombiniertem XSD-Backend/Halbtakt-PHY.
Default 0 unverändert explizit unavailable. Echte via HPS-Loader
geladene CPU-Instruktionen testen zwei Chip-Banken, getrennte
Readbacks, BLIT FILL mit Readback 0xA5A5, alle drei Master bedient,
Classic isoliert, CPU-Reset erhält XSD-Init und Deadline-Fault
gibt terminale stabile Error-Response bei Backpressure, Bank
fail-stop. Test 22.972 Checks, 7 Bankanforderungen (inkl. Fehler),
1 Blitterzugriff, 65 Videobeats (inkl. Fault). Physisches GPIO0-
Audiopaar in XSD-Mode deaktiviert; kein separate CKE/DQM-Pin.
Kein Gesamttop-Quartus-/GPIO-/Timing-PASS. Nächster Schritt
IRQ-Controller (M4a) parallel zu ausstehenden Board-Tests,
anschließend Sprite/Audio-DMA und vollständige IRQ-CPU-Integration.

## 2026-12-26 — M4a1 (isolierter Hack+-Interruptcontroller)
Vorgeschlagener konfliktfreier IRQ-Block 0x6470..647F im reservierten
Raum; kanonische Map bleibt bis zur Top-Integration unverändert.
`atlas_irq_controller.sv` latched pending/Mask/Global-Enable,
8 Vektoren, feste Priorität niedrigste Nummer zuerst, W1C/Set-Wins,
kein Nesting, getrennte Return-Request/Return-Commit-Handshakes.
Classic inaktiv, keine Quelle/CPU-Kontextverdrahtung. 131.422 Checks
PASS einschließlich sämtlicher 256×256 Event-/Maskenkombinationen,
ACK-Prioritäts-Mutation FAIL. Nächstes M4a2 präzise CPU Entry/Return
und MMIO/Quellintegration, vorher kein finales IRQ-ABI.

## 2026-12-26 — M4a2 (präziser CPU-IRQ-Kontext isoliert)
`hack_cpu` optional IRQ_EXT=1 und Modus-Gate; Default deaktiviert.
Normaler Retire speichert post-retire A/D und normalen next PC
(altes A bei Jump, 15-Bit-Wrap), M-Write unverändert und kein Entry
während Hold oder FETCH. ISR darf A/D ändern, kein Nested Entry.
IRQ_RETURN-Handshake restauriert Kontext beim Retire und hat
Priorität vor neuer IRQ. Test je 59 Checks in direktem und
synchronem ROM-Modus inklusive AMD+jump, held M-RMW, PC-Wrap,
Reset und Classic-Mode. Mutation pre-retire capture FAIL.
Gesamtregression Exit 0. Noch nicht an den IRQ-Controller im
Top oder reale MMIO-/Eventquellen angeschlossen.

## 2026-12-26 — M4a3 (IRQ-Controller, CPU und konkrete Quellen im Top)
Kanonische IRQ-MMIO-Belegung 0x6470–647F mit 14 neuen Registern und
Symbolen; bestehende Werte unverändert. CPU IRQ_EXT aktiv in Hack+,
Classic bleibt inert. Quellen Timer-Ablauf, VBlank (h0/v480 Toggle
über CDC), Blitter Error/Done; Audio/UART/Input noch Null.
HPS-geladenes tatsächliches ISR-Programm auf Default- und XSD-Top:
je 1.005 Checks, 3 Entries/3 Returns, Timer, VBlank, Blitter-Fehler
oder Blitter-Erfolg, exakt post-retire A/D/PC, ACK, kein Wiederholungs-
Interrupt, Classic und CPU-Reset. VBlank CDC zwei Taktverhältnisse
515/234 Checks, je 26 Ereignisse; Hardware Device Events 65.595
Checks, Timer 2, Blit1 Done/3 Error inkl. wiederholtem invalid Start.
Kein physisches IRQ-/CDC-/FPGA-Timing. Nächster Schritt PCM/Audio-DMA
(IRQ Bits0/1) und fehlender Sprite-DMA, dann Kernel-ABI nach
finalen Hardwareverträgen.

## 2026-12-26 — M4b1 (PSG/PCM/MIDI, Audio-IRQ und I²S logisch)
Vier gepufferte PCM-Voices, zwei PSG-Squares, kontrollierter
MIDI-Receiver ohne Mehrfachtreiber, signed 16-bit Mix (mono
dupliziert), Audio-DMA als vierter Master. Neue PCM2/3- und
Status/ACK-Symbole, 183 Register / 135 Symbole, Legacy unverändert.
IRQ0 Audio-Fault, IRQ1 Blockrefill, IRQ7 MIDI receive/error,
UART und sonstige IO noch offen. HPS CPU-Programm XSD=1
4 echte Samples aus zuvor CPU-geschriebenen Worten, Rate 1000,
Refill-IRQ mit genauem Return; XSD=0 echter Terminalfehler und
Audio-Error-IRQ. Grafik+PCM-Command-Level-Stress Q16 vier missfreie
Frames, je 3215 Samples/Voice bei Rate1042, insgesamt 12860 ohne
Underrun, 6444 Audio-Worte. Dedicated HDMI-I2S-Serializer, Audio-
CDC und Bridge logisch PASS; tatsächliche 12.288-MHz-PLL,
ADV7513 Audio-I2C-Konfig, Boardpins/TimeQuest/HDMI-Sink offen.
Keine physische Sound- oder FPGA-Abnahme.

## 2026-12-26 — M3f1 (isolierter Sprite-Compositor)
16×16 8bpp, 16 Sprites, Bildclip 512×256, X/Y-Flip, high-byte-first,
Color-Key, Priorität Sprite0 sowie Behind-Background-Flag und
Frame-/Rastertagging; erweiterte Grafik nur Color. 3.102 Checks
PASS (sämtliche Pixel 4 Flipvarianten; alle Spriteprioritäten,
transparenter Key, clip, falsches Frame, monochrom/disabled).
Mutation Sprite15 statt Sprite0 bei Überlagerung FAIL.
Separater frame-stabiler Tilecache/DMA/CDC muss noch implementiert
werden, Top spritetag bleibt vorerst inaktiv. M4b1 reproduzierbarer
`python3 Tools/test_xsd_rtl.py --audio-graphics` PASS bestätigt.

## 2026-12-26 — M3f2 (isolierter Frame-Tile-Loader)
Systemdomain snapshot 16 Attribute/Tiles, ganze 128-Wort-Range
vorprüfen, acht Q16-Bursts/Tile, rohe 128 Worte, erst vollständiges
Tile gilt präsent. Fehlerhafte/ausgeschaltete Tiles transparent.
Staging-Reserve/Write/Commit/Abort, stabile Publish-Handshakes,
neuere Frames stornieren unveröffentlichte Fills und drainen
gehaltene Requests/Responses, keine stale stage writes, malformed
protokoll-fail-stop. 4.573 Checks PASS, 141 req/2193 stage writes
inkl. Tests aller 16 aktiven (128 req/2048 Worte), overflow/error,
held publish, zwei cancel-Fälle, malformed und Reset. Mutation stale
Writes FAIL. Noch keine Pixelcache-Bankownership/CDC/Top.

## 2026-12-26 — M3e10 HF2 (real Quartus Fit, timing retry)
Grafikdiagnose beim Nutzer in Quartus real kompiliert; Fitter und
Assembler PASS, .sof erzeugt, 695 ALMs (~2%), 2 RAM blocks.
Pinprüfung 41/41 korrekt 3,3V. XSD-Pads tatsächlich Weak Pull-up
statt rein hochohmig; Hold -0,079ns fast -40°C, TNS -0,459.
Kein Bitstream-Load freigegeben. HF2 korrigiert Unused Pin
Setting, Standard Fit/seed2/router MAX und explizite HDMI
Ausgangstiming-Constraints mit offenem Board-Skewbudget. Zweite
Timing-Kompilierung noch unbestätigt. XSD/sprite Entwicklung
läuft unabhängig weiter.

## 2026-12-26 — M3f3 (zweifach Tilebank/CDC und vollständige Sprite-Pipeline)
Isolierter System-/Pixel-Cache mit zwei Bank-Ownership-Toggles,
unveränderter Metadatenübergabe, synchronem 1-Pixel Lookahead,
16 parallele Tile-Readports, Frame- und Koordinatentags.
Cache 77 Checks je zwei unabhängige Taktverhältnisse PASS;
beide Banken belegt, Pause, duplicate/stale, release, abort,
illegal write fail-stop, shared reset. Bank-Verwechslungs-Mutation FAIL.
Vollständige Sprite-Pipeline CPU-Deskriptoren → Frame-Mailbox →
Q16 Tileloader → Cache → Kompositor, 2 volle natürliche Raster mit
allen 16 Sprites, 1.686.048 Checks, 6.049 Spritepixel exakt, 256
Bursts/4096 Worte, geänderte Register erst Folgeframe, keine
Deadline-/Cache-/Protokollfehler. Nächster Schritt realer Top
und fünf Master Lasttest einschließlich PCM; keine physische
BRAM/CDC/TimeQuest-/Framebuffer-Abnahme.

## 2026-12-26 — M3f4 (16 Sprites + 256 Farben + 4 PCM-Voices unter Fünf-Master-Last)
Sprite-Tilecache, Register-Snapshot und Kompositor im echten Hack+-Top
verdrahtet, fünfter read-only Q16 Master; background opacity unabhängig
vom Sprite, keine Kompositions-Rückkopplung. HPS-geladenes Hack-Programm
schreibt Sprite-MMIO und VGA-Commit, XSD-Top mit logischem PHY: 571 Checks,
8 Bursts/128 Worte und exaktes erstes Sprite-HDMI-Pixel, Classic-Isolation
und Reset PASS. Unabhängiger Vier-Frame XSD-Backend-Kommandotest bei
50/25 MHz: 524288 Bildpixel, 4112 Spritepixel, 12860 PCM-Samples,
13765/13764 konkurrierende Antworten im gesättigten Farbframe; keine
Underflows/Tile-Fehler/Protokollfehler, max Refresh 267 Takte. Logischer
M3f Grafik-/Sprite-/PCM-Lastmeilenstein bestanden. Physisches FPGA-Fit,
RAM-Inferenz/CDC/Timing sowie reale Video-/SDRAM-/HDMI-Audio-Abnahme
bleiben offen; HF2-Nutzer-Quartus-Bericht noch ausstehend.

## 2026-12-26 — M4b2a (HDMI-I2S Link und PLL-Lock-Sicherheit)
Board-facing digitales I2S-Linkmodul mit externem PLL-MCLK, Lock-Reset
für beide CDC-Domänen, Readiness erst nach tatsächlichen Audio-Takten,
MCLK ungegatet, I2S idle bei Lockverlust, einzelner Lockverlust-Event,
frische kohärente Samples nach Restart. 6708/6807 Checks bei 10/41 und
34/14 ns, bewusst gestoppter PLL-Takt und Relock vor Taktrückkehr, PASS;
Mutation ohne Audio-Ready-Abgleich FAIL. Offizielles ADV7513 Audio-
Registerfeldprofil dokumentiert. Kein tatsächlicher PLL-IP-Build oder
I2C/Pin-/HDMI-Sink-Test, HF2 Video-Diagnose unverändert.

M4b2a-HF: additionally synchronized/registered the system-clock
lock-loss event before future IRQ0 routing; async edge mutant FAIL.

## 2026-12-26 — M3e10-HF3 (detaillierte reale Hold-Analyse)
HF2 Fitter/Assembler erfolgreich, 41 Pins korrekt, 36 externe
SDRAM-Pins unangetrieben; HDMI-Timing positiv. TimeQuest Fast −40C:
clk50→clk50 +0,157ns, alle sieben negativen Pfade clk25→clk50
(Frame-Mailbox/Raster-Progress-Payload und erster Req-Sync), worst
−0,060ns. HF3 diagnostischer Pixeldivider auf fallender Referenzflanke,
physische 10ns Phasenverschiebung und passende SDC -edges {2 4 6};
keine Exceptions, übriger Hardware- und Pinstand gleich. Top-Simulation
3.360.040 Checks / 131072 Pixel / 31 I2C writes PASS, exaktes HF3 Paket
vollständig simuliert. Separates Quartus-HF3-Projekt geliefert zur
realen Setup/Hold-Beurteilung, noch keine FPGA-Freigabe.

### HF3 actual Quartus 14:05 Natal — diagnostic timing PASS
Actual hardware compiler Fitter/Assembler PASS and TimeQuest all
reported corner TNS 0, worst setup +4,071ns, hold +0,130ns, HDMI
setup +11,502ns and hold +14,844ns. All three clocks constrained,
41 port/pin and 36 unconnected XSD pin checks pass. No critical
warnings. First temporary JTAG-SOF graphics test user handoff;
actual monitor and LED observations pending. Not full system sign-off.

## 2026-12-26 — M4b2b1 (I2S-Stereo-Initialisierung und Audio-Diagnose)
Optionaler ADV7513-I2S-Stereo-Profile: 31 alte Video-Registerwrites
unverändert, 47 Audio-Initialisierungstransaktionen mit Paketen aus
bis vollständige Konfiguration. 66/98 Checks PASS. Digitaler Audio-
Diagnosekern mit zwei leisen unabhängigen elektrischen Testsignalen
(440/660 Hz nominal, Peak ±2048), echte I2C-/I2S-Pins im Modell,
89.209 Checks, 157 dekodierte Slots, 95 Transaktionen inkl NACK.
Stummschaltung bis PLL/Config und bei Fehler bis Reset; Mutation FAIL.
Keine echte PLL-IP oder HDMI-Sink-Abnahme. HF3 Video-Boardtest läuft
separat; Benutzer-SOF ist unverändert.

## 2026-12-26 — M4b2b2 (separates AV-Diagnose-Top)
HF3-Videophase und Audio-Diagnose unter einem I2C-Master verbunden.
Live SW3 Mute, sechs dokumentierte LEDs, 46 eindeutige Board-Pins.
Hosttest 3.377.219 Checks, 131072 exakte Bildpixel, 47 I2C-Writes,
51.865 I2S-Bits, Clock/Config und Mute PASS; PLL-Quelle rein logisch.
Quartus-Projekt und Bedienanleitung zur tatsächlichen Altera PLL-IP-
Generierung erstellt, keine Hersteller-IP erfunden. Realer PLL-Fit,
Audio-SCLK/SDATA/LRCLK-Constraints und Sink-Test noch offen.

## 2026-12-26 — M4c1 (UART 8N1 + IRQ6)
UART RX-Mailbox bleibt stabil bis zur echten retire-basierten CPU-
Datenleseoperation; Statusfehler sticky bis Statusread, TX busy write
verworfen mit Fehlerflag, RX-/TX-/Fehlerereignisse an IRQ6. 40 Checks
je 16/434 Takte/Bit PASS; realer HPS-geladener Hack+-Top 5.029 Checks,
zwei ISR Entries/Returns mit exakten Daten/PC/A/D, Classic isoliert.
Kanonische Map weiterhin 183 Register, 140 Symbole, Legacy-Hash
unverändert, Assemblerregression PASS. Board-/GPIO-Abnahme offen.

## 2026-12-26 — M4c2 (RTC gregorianischer Kalender / HPS Datum)
RTC zählt selbstständig Kalender, Schaltjahre und Zeit, validierte
atomare HPS-Updates mit altem CMD3 (nur Uhrzeit) und neuem CMD5 Datum
+ Zeit (HPS staging offset 0x0D). Echte Schreibpulsfolge statt
kombinatorischem gehaltenem Kommando; gültiger Update setzt Subsecond
Phase zurück. 104 isolierte + 13 echter Top/HPS/CPU Checks, 5 Updates
PASS inkl direkt aufeinanderfolgender HPS-Schreibvorgänge; Classic
isoliert. Alte CPU-Adressen unverändert; echte HPS-Bridge-Abnahme offen.

### M3e10-HF3 real board milestone (14:32 Natal)
Flüchtiger JTAG-Load auf realem DE10-Nano erfolgreich. Monitorfoto:
zentrierte 16×16 RGB332-Farbmatrix plausibel vollständig; Benutzer
bestätigt erwarteten FPGA-LED-Check für Stress/Slow-Test, keine
Underflow-/Error-Anzeige. Physische HDMI-Ausgabe und interne
Test-Backend-Buslastdiagnose bestanden. SDRAM und vollständiges
Hack+-Top sind gesonderte Hardware-Gates. XSD25 RAM-Diagnose als
separates Quartus-Projekt zur Compile-/Pin-/Timingprüfung geliefert.

## 2026-12-26 — M4c3a (HPS-vermittelter sektorweiser SSD/SD-Zugriff, isoliert)
MicroSD am HPS laut Board-Handbuch; separate Atlas-Disk-Image-Datei
als geplantes Storage-Backend, kein Zugriff auf Host-Bootdisk.
Isolierter 512-Byte-Sektortransport CPU/Host mit eigener RAM-Ownership,
Session+32bit-ID, immutable LBA/richtung, 256 einzelne Wörter mit
Bitmap, synchronized read response, Cancel/Fehler/Reset fail-closed.
2383 unabhängige Checks PASS inkl vollständigem Read/Write, stale
Token, duplicate/partial, Cancel-WRITE uncertain. Mutation FAIL.
Noch keine MMIO-/CPU-/HPS-Bridge-Anbindung oder Dateizugriffe.

## 2026-12-26 — M4c3b (Sektorregister in Hack+-Top)

Indexed CPU/HPS-MMIO-Adapter mit nichtdestruktivem DATA-Read,
Sticky Reject, Session/ID-Schatten und CPU-Reset/Classic-Isolation.
Kanonisch 190 Register und 147 Symbole; Legacy-Hash sowie Java/Python
Assemblerregression PASS. 1320 isolierte Checks, 12 reale
CPU/ROM/HPS-Top-Assertions inklusive vollständigem Host-Sektorfluss
und ersten/letzten CPU-Worten. Ausstehend: Host-Image-Dienst,
reale HPS-Bridge/FPGA-Abnahme. Kein physischer Medienzugriff.
Vollständiger hostseitiger RTL-Regressionslauf: 69 PASS, Exit 0.

## 2026-12-26 — M3e17b-R2 (real Quartus RAM fit/timing)

Standalone R2 compiled on actual Quartus Lite 25.1: 364 ALMs,
273 registers, 44/44 exact IO/pins and both 50 MHz clocks. All 28
timing summaries positive; minimum setup +0.787 ns, hold +0.165 ns,
TNS zero under stated external-delay budget. DQ input/output
registers packed, optional fast OE packing ignored and actual paths
timed. Limited JTAG scratch RAM diagnostic released for LED test;
physical pass still pending. M3e17c faster worker not yet fitted.

## 2026-12-26 — M4c3c1 (Linux image media layer)

Existing regular files only, no raw device/creation/truncation,
explicit write opt-in, flock, 512-byte bounds, full-read staging,
short/EINTR handling, synced write completion and sticky uncertain
write outcome. Strict host build and 77 checks PASS, bounds mutation
FAIL. Next: session-aware service over synthetic MMIO transport.

## 2026-12-26 — M4c3c2 (HPS host service, synthetic bridge)

Session-aware synchronous worker (fresh arm, monotonic ID, exact
claim/ownership, indexed little-endian 256-word transfer, bounded
valid polling). Host errors terminal, uncertain write fail-stop.
7104 mock-bus/real scratch-image checks PASS, replay mutant FAIL;
physical HPS bridge and RTL co-simulation remain open.

## 2026-12-26 — M3e17d (complete RAM HDMI diagnostic)

R2 actual scratch test reported address-pattern stage failure
(LED0, LED3, LED4 on). Built full 128-MiB, four-pattern scanner with
internal HDMI text/status, first/last mismatch and progress. Source
pin composition and scanner/CDC/raster/combined R2-package
behavioral simulations PASS. New Quartus fit and actual RAM test
pending; no physical memory pass claim.

## 2026-12-26 — M4c3c3 (actual RTL / C host co-simulation)

Production Linux host sector service, actual RTL MMIO/ownership and
scratch image exercise 15,325 assertions, 11,664 HPS reads and 1,050
writes PASS including post-write cancel, uncertain outcome, reset
and new session. Real bridge/ARM/board storage gate remains open.

## 2026-12-26 — M3e17d-HF1 real combined fit gate

Quartus CLI full diagnostic Fitter/Assembler PASS, exact 74 IO/pins,
four constrained clocks and 56/56 positive timing checks,
min setup +0.582 ns, hold +0.164 ns, TNS zero. Map retained all
247 pixel snapshot bits despite source warning. Standalone
volatile full RAM diagnostic released for actual monitor test.

## 2026-12-26 — M4c3d1 (extended HPS Avalon interface)

Ordered 32-bit Avalon agent with explicit byteenable handling,
registered responses and ABI identity. 1274 independent agent
checks and 15,329 real RTL/C co-sim checks PASS. Proposed 0x9000
128-byte aperture is disjoint from existing Stage A source map;
separate derivative Qsys source, not generated. No live HPS writes.

## 2026-12-26 — M3e17e real full scan / 25 MHz comparison

FULL-HF1 physical monitor: complete 268,435,456 comparisons,
192,938,036 mismatches (71.875%), first A5A5 -> A1A4 at word zero,
last A6A5 -> E6A5 at 0x0399B877. No SDRAM PASS. Independent HDMI
works; exact same scanner/controller at 25 MHz with safely rescaled
refresh generated for discriminating timing versus other faults.
25 MHz simulations PASS, actual compile/test pending.

## 2026-12-26 — M4c3d2 (safe ordered HPS program loading)

Persistent loader HALT, explicit RUN and one-shot snapshot ROM
writes. C loader checks ABI, hold and staging readback before every
word, no RUN after partial transfer failure. 98,374 host checks,
131 actual C/Avalon/CPU/ROM co-sim checks and direct loader/CPU tests
PASS. Generated physical HPS bridge and actual board loader pending.
Full host RTL regression after loader fix: 70 PASS, exit 0.

## 2026-12-26 — M4c3d3 (generated HPS map/port validator)

Read-only metadata review guard, exact candidate aperture/parent
maps and generated port widths, 10 synthetic fixture checks PASS.
Real derived Platform Designer generation remains pending.

## 2026-12-26 — M3e17f reproducible Quartus report gate

Read-only FULL/FULL-25 archive audit verifies revision, 74 exact pin
locations/directions/IO standards, final device model, successful
map/fit/assembler, four generated/base clock rates and all mandatory
56 timing checks with nonnegative slack and zero TNS. Mixed or
ambiguous report directories fail closed. 15 synthetic fixtures PASS;
actual repeated 50 MHz report passes only at 50 MHz, not 25 MHz.
No physical 25 MHz report or SDRAM PASS yet.

## 2026-12-26 — M3h1 optional HPS DDR3 backend

External XSD remains optional; add a separate 128 MiB logical backend
for the already fitted 1 GiB HPS DDR3. Existing Stage A generated
metadata confirms dedicated 256-bit word-addressed F2SDRAM interface.
Source-only adapter: one outstanding line command, 16-bit masked writes,
1–32 word ordered reads, stalls, aperture and disabled checks.
48,557 independent RTL assertions PASS (1,012 line reads, 17 writes).
Reserved physical window, generated system, reset/quiesce, full top,
bitstream fit and actual board validation still pending.

## 2026-12-26 — M3h2a HPS DDR reservation metadata review

Exclusive `no-map` 128 MiB static DT range, strict span/alignment and
memory containment, collision checks and exactly one explicit owner.
20 synthetic device-tree fixtures PASS. Candidate line base derived
from provided metadata rather than hardcoded; physical access remains
prohibited until real boot/kernel ownership and bridge readiness proof.

## 2026-12-26 — M3h2b HPS DDR capability and quiescence guard

Fail-closed boot enable and immutable live base; quiesce/ready loss
stops new transactions while old commands and responses drain, only
matching HPS peer reset can discard port state. Actual backend bench
37 assertions and four native commands PASS; full client/board reset
sequencer and generated HPS system still pending.

## 2026-12-26 — M3h2c protected HPS Platform Designer source

Separate derivative source replaces all three debug Avalon masters
with sole bounded DDR guard on F2SDRAM (not raw JTAG); HPS DDR/clock
configuration preserved, extended mailbox unchanged, HPS peer reset
feeds guard. Source topology, port widths, non-overwrite and unchanged
Stage A checks PASS. Actual Qsys generation and generated port/map
review, full-top reset and hardware test still pending.

## 2026-12-26 — M3h2d generated HPS DDR interface review

Read-only validator for protected derived generated metadata and
Verilog; exact mailbox map, native 256-bit Avalon roles/address units,
sole guard, shared clock/HPS reset and protected conduit; raw debug or
indirect routes rejected. 16 synthetic cases and 10 prior mailbox
metadata cases PASS. Actual Qsys generation not yet confirmed.

## 2026-12-26 — M3h2c-R2 actual Qsys validation fixes

First real generator reported XML connection order, unavailable custom
IP components and reset connected/exported simultaneously. R2 fixes
source order, real project discovery paths and separate custom IP
component folders; reset state now returned from guard conduit. Source
and simulation tests PASS; actual generator retry pending.

## 2026-12-26 — M3h3a optional DDR3 path in actual Atlas top

Opt-in DDR guard conduit via reset-isolation bridge; local KEY/mode
reset drains accepted old replies without resetting HPS, matching peer
reset closes client. Actual CPU bank/blitter/video test 1,917 checks
PASS and direct bridge 27 checks. No actual generated HPS system or
Linux-reserved physical memory access claimed.

## 2026-12-26 — M3h3b protected DDR model full video/audio/sprite load

Four complete frames, 524,288 pixels, zero missed pixels, 5,568,435
raster checks, four PCM voices x3,225 samples, 16 sprites in color,
two saturated read contenders. Q16 native artificial delay 4 plus
0–6 cycles jitter with waitrequest; actual HPS DDR performance unknown.
Real Qsys HF1 recognizes both custom IPs and the guard, mailbox optional
latency property removed for standard generation (HF2 retry pending).

## 2026-12-26 — M3h3c actual HPS Qsys generation verified

HF2 real Quartus 25.1 Standard Lite Platform Designer generation
succeeded (42 modules, 108 files). Actual `.sopcinfo` and generated
Verilog pass the protected metadata validator: 256-bit native data,
27-bit word-address, 32 byte enables, sole guarded F2SDRAM path, peer
reset, extended mailbox 0xFF209000/128 bytes. Three copied project RTL
files byte-identical; indirect F2H slave has no connected master.
Four-frame artificial delay 12 plus 0–6 cycle jitter also miss-free.
Actual HPS DDR board fit, boot, reservation and memory test still open.

## 2026-12-26 — M3h4a standalone HPS DDR fit-only diagnostic

Actual generated HPS system wired to independent scanner and HDMI
status, with explicit HPS-only stage/ARM/base readback/START/REVOKE;
no activity before START, safe drain on local reset/revoke. Exact 99
ports, 64 existing HPS mappings, 38 FPGA pins and 304 original HPS
assignments reviewed. Host-control 37 and diagnostic 554 checks PASS;
256 word test writes/reads all four patterns, no pre-arm/start writes.
Portable private build package created; real Quartus fit/boot pending.

## 2026-12-26 — M3h4b ordered diagnostic host API

Callback-only trusted HPS host arm/readback/start/poll/revoke, mandatory
window proof, exact identity and full scan count, fail-closed ambiguous
commands; no physical address mapping and no premature reservation
release. 80 mock checks, 52 actual C/Avalon/guard diagnostic co-sim
checks PASS; small simulated scan cannot report full-size PASS.

## 2026-12-26 — M3h4c boot evidence collector

Read-only DE10-Nano ARM HPS boot evidence script collects board
identity, relevant DT memory/reservations, filtered map/logs and bridge
state without accessing MMIO or modifying boot. Synthetic tests PASS;
actual board boot evidence still awaited.

## 2026-12-26 — M3h4d real DDR diagnostic compile and report gate

Actual Quartus Lite full compilation successful, zero errors; all
reported HPS SDRAM P0 margins positive. Warnings on 72 automatically
allocated DDR pins including RZQ, generated peripheral constraints and
unconstrained paths still require detailed .pin/Fitter/STA review. 72
HPS DDR pin locations in original Stage A pin report match board manual
Table 3-18 exactly; verify current fitted pin report before approval.
Read-only report gate 13 synthetic cases PASS. Actual hardware remains
unprogrammed; no boot/reservation/DDR access proof.

## 2026-12-26 — M3h4e/M3h5a

Complete physical Quartus diagnostic reports: exact pin/direction/I/O
standard match 158/158; RZQ D25. 92 positive fabric timing rows and 32
positive HPS PVT rows, all zero reported fabric TNS. Partial external
peripheral/I2C/KEY/LED/JTAG constraints remain (not full board signoff).
The full board source now connects the guarded HPS backend to the
Atlas top, holds CPU at power-up until explicit RUN, and elaborates
against the 99 actual generated HPS port declarations. Full board QSF
and physical fit not yet performed; HPS boot and reserved-memory
evidence/physical diagnostic remain required. No programming or MMIO.

## 2026-12-27 — M6p1: portable bounded ATX1 program ABI
Independent Python reference for a 4 KiB checked program image,
18 operations, 64-word stack, 64 private locals, at most 4096
instructions and 256 buffered ASCII bytes. All code is checked before
execution; only successful HALT publishes output and return value.
This is a host specification/model, no guest or physical execution.
Next: guest-native ATX1 validator/interpreter in an opt-in ROM profile,
then RUN in the existing verified file shell. HPS DDR remains gated
on active bitstream and real physical diagnostics.

## 2026-12-27 — M6p2: native ATX1 guest interpreter
Opt-in program profile appends actual Hack assembly to byte-identical
shell-dir ROM; 10511 words total. Full validation before execution,
bounded stack/locals/output, precise fault publication. Independent
Hack instruction oracle and real CPU RTL (behavioral RAM/ROM)
196 cases PASS, 1,005,902 RTL retired instructions. Shell RUN dispatch
and full-top simulation next; no hardware claim.

## 2026-12-27 — M6p3: native RUN and Runtime 0.3
Opt-in 11512-word native guest ROM, RUN NAME shares verified read
with TYPE. All program output is buffered until successful HALT;
hexadecimal return value and distinct ATX faults displayed natively.
16 independent guest shell oracle scenarios and exact embedded
HTML 0.3 deterministic DOM tests PASS (two actual demo programs,
TYPE, errors, HELP, Classic fallback). Physical FPGA not verified.
Actual full-top RUN simulation: 87,002 checks PASS, including
HPS sector/keyboard traffic, exact pixels, corrupt file rejects
execution and timer IRQ. Runtime 0.3 is now an optional test build.

## 2026-12-27 — M3h4k: compressed FPP x32 conversion and runner hardening
The uncompressed SE A6 RBF matches the datasheet size exactly;
standard DE10-Nano MSEL selects compressed FPP x32. Correct SoC
conversion option established and distinct compressed image prepared.
The dedicated controlled runner accepts a compile-time image-specific
CLI label, requires reviewed kernel and rechecks file hash immediately
before writable MMIO. Host/RTL co-simulation and ARM cross-build
pass. Real cold boot, firmware identity and physical DDR remain gates.

## 2026-12-27 — Atlas16 HPS visible branding
User-facing login banner, hostname alias and OS display metadata
are now Atlas16. Preserved Buildroot version and actual MiSTer
kernel provenance. Offline patch tested against a copy of the
actual dedicated boot rootfs; authentication, owner marker and
init remain byte-identical. Current live diagnostic image unchanged.

## 2026-12-27 — M7a1 Atlas Graphics Library geometry and RGB332
Independent bounded rectangle planner for two candidate 512x256
8bpp surfaces at 0x10000/0x20000 words, preserving monochrome
buffer. Signed coordinates, safe clipping, odd-left CPU RMW
strip and aligned BLIT_FILL with protected right neighbor.
122 pixel-differential rendering cases, exact bank/word and RGB
tests PASS. Host model only; native graphics primitive, surface
ownership and frame-boundary present follow. No physical RAM claim.

## 2026-12-27 — M3h4l actual HPS DDR3 diagnostic PASS
Cold boot with compressed FPP x32, real HDMI diagnostic, exclusive
live 128MiB, FPGA operating, closed mailbox PASS. Four full patterns
written and verified (268,435,456 words each) with zero errors;
explicit revoke successful. Full-board fit and ROM boot still open.

## M3h5e — protected full-board physical boot tool source
Distinct full ATD1 read-only probe, pinned boot UUID/RBF/owner
checks and fixed actual native ROM boot path. Non-ARM refusal,
host lifecycle and C/RTL synthetic DDR co-sim pass; ARM static
cross-builds pass with no live access. Quartus genvar compatibility
patch in sound source validated in 18114 sound RTL checks.
Full-board real fit, new RBF pin and actual boot remain pending.

## 2026-12-27 — full fit Quartus syntax and combinational cleanup
Real Quartus reports rejected inline genvar declarations in sprite
cache/compositor/pipeline; split declarations as for sound. IRQ
controller's conditional module-scope loop variable triggered
always_comb inference error; replace with explicit lowest-number
priority chain and direct vector selection. Sprite cache 77,
compositor 3102, frame pipeline 1686048, IRQ 131422 checks PASS;
full C/RTL co-simulation 433 checks repeated PASS. Actual Quartus
compilation still pending, not a Fitter/timing release.

## 2026-12-27 — M3h5g full physical fit / setup gate
Full-fit actual Fitter successful at 22% ALM / 18% memory bits.
CPU RAM and framebuffer inferred as embedded memory. TimeQuest
negative setup at system and pixel clocks; no programming or
physical full-system boot authorization. Remaining sector buffer
converted to one synchronous RAM access shape; protocol regression
and native C/Avalon co-sim pass. Await critical path report.

## 2026-12-27 — M6n1a NE2000 offline reference
Prioritized period-appropriate network device, no change to physical
timing gate. Independent NE2000 probe and remote-DMA reference,
8 tests PASS (all 16 KiB byte addresses; 8,192 word writes/reads,
PROM, IRQ, abort, invalid descriptor/direction/width, reset).
RX/TX frame ownership model and RTL remain next while hardware
timing report is awaited.

## 2026-12-27 — M6n1b NE2000 offline packet ownership
Nine RX/TX reference tests PASS, including 1,000 full-SRAM ring
position/length comparisons, independent FCS fixture, page wrap,
atomic overflow/filtering/busy rejection, immutable TX frame and
generation-safe completion. Prior eight probe/DMA tests PASS.
No NIC hardware, canonical map assignment or live network.
Next: M6n1c synchronous SRAM RTL with differential port tests.

## 2026-12-27 — M6n1c1 NE2000 standalone probe RTL
Synchronous dual-byte-lane packet SRAM, bounded 17-bit DMA
descriptor validation, one request/response handshake and held
response, register/IRQ/PROM/reset contract. 75,832 port
transactions / 268,969 RTL comparisons PASS including full RAM,
wrong high-byte mutation detected. Offline frame model remains
independent. No actual frame RTL, MMIO/IRQ allocation or live
network; physical timing gate remains open. Next M6n1c2
frame SRAM ownership/arbitration and ring controller.
Yosys generic memory-collection gate confirms two 8,192x8
clocked memories (one read, one write each); not actual M10K
fit or physical timing.

## 2026-12-27 — Systembuch, Block 2: FPGA, Speicher und Bus

Kapitel 4.1 und 6 auf reale RTL-Module und Primärquellen bezogen:
Register-RAM, ROM/SRAM/DRAM, synchroner lokaler Speicher, Bankfenster,
Ready/Valid, fünf Master, Burst-Fehler, 256-Bit DDR-Linien und Guard.
Historische Listings durch aktuelle Erklärungen ersetzt. Assembler-
Beispiel übersetzt; Jack-Beispiel als Nand2Tetris-Bibliothek eingeordnet.
Keine Änderung an der physischen Timing-Freigabe. Nächster Buchblock:
Video, Framebuffer, Blitter, Sprite und Grafikgeschichte.

## 2026-12-27 — M6n1c2 NE2000 frame SRAM ownership and RX layout

Optional exclusive frame-byte port sharing both existing SRAM lanes.
CPU/remote DMA exclusion, claim/release, response drain and reset
tested in 172,145 checks with cross-port reads/writes of every byte.
RX ring geometry/layout planner 129,944 independent cases PASS;
both ownership and boundary-page mutants fail. Generic memory
collection unchanged in both modes. Actual packet staging/filter,
CRC/writer/atomic CURR commit, TX engine, MMIO/IRQ allocation/HPS
endpoint remain open; no new physical timing release.

## 2026-12-27 — Systembuch, Block 3: Video und Grafik-Coprozessor

Kapitel 7/8 neu gefasst: Classic/Hack+ getrennt, Pixelpacking,
Raster-/HDMI-Signale, Frame-Commit, DDR-Prefetch und Slave-/Slot-
Eigentum, vollständige VGA/Sprite/Blitter-Registerfelder,
IRQ-Abgrenzung, Tile-Cache und Compositor, DMA-Operationen und
Maskierung; Primärquellen zu 6845, TI-VDP, IBM VGA, Amiga, Yamaha
und ADV7513. Drei Assembly-Listings übersetzt, Classic im
Hack-Orakel ausgeführt; Jack-Lehrbeispiel (kein nativer Compiler).
Sechs gezielte RTL-Benches erneut PASS, einschließlich miss-
freiem Q16-Farbframe mit zwei konkurrierenden Master-Fixtures.
Keine Änderung an Timing-Freigabe; nächster Buchblock Sound.

## 2026-12-27 — M6n1c3a NE2000 receive staging, filter and FCS

Standalone bounded FCS-free frame input, descriptor snapshot, explicit
LAST/abort and reset; exact unicast/broadcast/monitor filter, reflected
CRC32, one synchronous payload RAM and accepted-result-only read.
432 offline frame cases / 521,385 checks PASS, CRC/LAST mutants
caught; earlier planner, lease and probe regression PASS.
Generic memory-collection check passes. Next actual receive ring
writer with ordered byte spans, SRAM lease and atomic CURR/ISR
commit, then TX snapshot. No live network, allocation or timing release.

## 2026-12-27 — Systembuch, Block 4: Sound, PCM, I²S und MIDI

Kapitel 9 neu gefasst mit Primärquellen zu AY-3-8910, SID, Paula,
OPL2/3, MIDI, I²S und ADV7513. Von Zähler und Phase über
Bytepackung, FIFO/DMA, signed Mischer, CDC, Serialisierung bis
zur IRQ-/Treiber-Referenz aller 35 Soundregister. Der gefittete
Full-Fit-Stand ist Video-only; keine Sound-Ausgabe behauptet.
Zwei Assembly-Labore (24/45 Instruktionen) mit MMIO-Trace und
synthetischer Erfolgs-/Fehlerfixture geprüft. Host-Jack-Compiler
übersetzt AudioProbe.jack in 26 VM-Zeilen, keine native
AtlasOS-Laufzeit behauptet. Gezielte reale RTL-Benches erneut PASS.
Nächster Buchblock: UART, RTC, Timer, Input und Interrupt.

## 2026-12-27 — M6n1c3b NE2000 receive ring writer

Actual staging, ring plan and exclusive probe SRAM lease connected
in offline RTL test; header/payload/FCS byte order, page wrapping,
stable requests and drained responses; commit descriptor held until
accepted, then lease released. 37 frames / 1,054,463 checks PASS,
all 16 KiB SRAM read via CPU after each; reset/fault/cancellation
and two mutants checked. Generic Yosys zero problems. CPU-visible
commit consumer/ring/filter/IRQ registers still a fixture; next
M6n1c3c atomic register publication, then TX snapshot. No live
network, MMIO/IRQ allocation or physical timing release.

## 2026-12-27 — Systembuch, Block 5: UART, RTC, Timer, Input, IRQ

Kapitel 10 und 16.4 neu gefasst: geschichtliche Quellen zu UART,
8253/8254, MC146818, PC AT, HID und 8259A; vollständige 34
Gastregister (inkl. KBD), Reset/Bitfelder, Treiberkontrakte,
Countdown- und CDC-Diagramme, präziser IRQ und Grenzen.
Labore: UART 24 Wörter, Timer 21 Wörter, ISR 12 Wörter identisch
zum integrierten RTL-Test; 65.536 Analogmasken.
Beim Jack-Beispiel echten Compilerfehler im Lookahead gefunden:
qualifizierte, verschachtelte und Methodenaufrufe verloren den
Bezeichner. Nach minimaler Korrektur 68 VM-Zeilen exakt geprüft,
Audio-Jack-Regressionsbeispiel weiterhin PASS. Host-Compiler,
keine native Laufzeit. Full-RTL-Suite erneut PASS; keine physische
UART-/USB-/Timing-Freigabe. Nächster Buchblock: HPS/Boot/Storage/OS/NIC.

## 2026-12-27 — M6n1c3c1 optional NE2000 receive register publication

Actual probe register bank now consumes the trusted writer's
commit while the exclusive SRAM lease is owned and drained.
CURR/RSR/ISR.PRX update atomically, IRQ mask/W1C and unrelated RDC
preserved. One commit per lease, no subsequent byte requests.
Actual CPU geometry/filter controls checked; PSTART/PSTOP/CURR
stop-only; RCR AB/MON subset. Integrated offline bench 37 frames /
1,058,353 checks, full SRAM reread after each; guard 85 checks.
Three mutation checks fail as intended. Legacy unchanged and
generic Yosys SRAM shapes PASS. Next production RX front end,
bounded admission/filter snapshot and RXE/OVW policy; TX remains
pending. No guest MMIO, system IRQ allocation, live network,
or physical timing release.

## 2026-12-27 — Systembuch, Block 6: HPS, Boot, Datenträger, AtlasOS, Ethernet

Kapitel 11 ersetzt veralteten Loader durch tatsächlichen Avalon-Agent,
32-Wort Hostapertur, persistentes HALT/LOAD/RUN, geschützte DDR-
Bootkette und vollständigen Sektortransport (7 Gastregister).
Kapitel 17: historische Betriebssysteme, exakter ROM-RAM-Vertrag,
HAL/AtlasFS/ATX1 und native Shell; durchgerechnetes 2-KiB Image
inkl. Header, Directory, Checksummen und 32-Byte SUM.ATX.
Kapitel 18: historische Ethernet-/DP8390-/NE2000-Quellen,
alle 32 relativen Portadressen und tatsächliche Bitfelder,
Remote DMA/Ring/CRC/IRQ mit konkreten Testpaketen. Kandidaten-
MMIO nicht zugeteilt; Scheduler/TX/HPS-Transport und tatsächliche
Netzwerkfreigabe fehlen. 18 Assembly-Wörter, 23 Jack-VM-Zeilen,
ATX1 Result 42/4 Schritte und exaktes Volume offline geprüft.
Neue Ausführung realer Host-/RTL-/Gasttests PASS. Physische
DDR-Diagnose PASS, Full-Fit ohne Timingfreigabe. Nächster Buchblock:
abschließender Konsistenz-/Link-/Didaktikabgleich.

## 2026-12-27 — M6n1c3c2a composed bounded NE2000 RX front end

Production synthesizable ingress instantiates actual staging,
writer/planner, exclusive SRAM lease and CURR/RSR/PRX bank.
Initial stopped/busy/invalid-ring precedence; actual filter
snapshot, bounded source and pre-claim waits, stop/restart
cancellation, fixed post-claim internal path, held result.
49 offline frames / 1,350,147 checks, full packet SRAM reread
after each; 4 mutants rejected. Generic memory collection
passes three payload memories and no latches. Next RXE/OVW
error publication while leased, then TX. No HPS endpoint,
physical network, Atlas MMIO/global IRQ or timing release.

## 2026-12-27 — Systembuch, Block 7: redaktioneller und technischer Abgleich

Alle 20 Kapitel erhalten eine durchgehende aktuelle Lesestruktur.
Kapitel 12/13 ersetzen fehlerhafte alte Voll-Listings durch die
tatsächlichen Toolquellen, genaue Instruktionskodierung, Stackrahmen
und ein reproduzierbares Jack-Labor bis zum CPU-Ergebnis 42.
24 Token, 7 VM-Zeilen, 134 Wörter, zweimal 132 retirierte
Instruktionen; die bisherige VM-Implementierung hat nachgewiesene
offene Konformitätslücken (indirekte Segmente, Unary, signed
Vergleich, Scratchregister und Bootstrap-Endpfad). Kein
nativer Jack/OS-Laufzeitnachweis. Kapitel 15 ist ausdrücklich
ein konzeptioneller Erweiterungsausblick, kein Steckplan.
Strukturprüfung aller lokalen Links, Anker, Fences, Tabellen und
37 Mermaid-Grundstrukturen bestanden. Erster großer Buchstand,
nicht endgültiges Lehr-/Programmierhandbuch oder Hardwarefreigabe.

## 2026-12-27 — M6n1c3c2b1 standalone leased RXE/OVW publication

Actual optional probe accepts RXE/OVW through a separate trusted
handshake with shared single-publication guard and frozen valid
ring. RXE sets ISR[2] and clears RSR; OVW sets ISR[4] and preserves
RSR. No CURR/SRAM mutation; monitor blocks OVW, not malformed RXE.
Conflicting fault/success/byte offers blocked, response drain,
release/reset and mask/W1C verified. Frontend still ties inactive:
next c2b2 integrate rejection reasons/precedence. No physical
network or Atlas bus/IRQ changes.

## 2026-12-27 — M6n1c3c2b2a optional writer fault scheduling

Opt-in writer claims for malformed/filtered outcomes and checks
current ring geometry before fault/filter decision. Suppressed
intentional abort/timeout bypasses claim; cancellation before
claim leaves status untouched. Leased RXE/OVW handshake stable
under backpressure and no packet I/O. 51 integrated stage/writer/
probe frames, 1,406,373 checks, full 16-KiB guest-port reread per
frame. Actual source abort, stale/changed geometry/filter,
overflow and reset while fault held covered. Default writer and
production frontend still disabled. Next c2b2b real bounded
frontend integration.

## 2026-12-27 — M6n1c3c2b2b composed NE2000 receive fault path

Enabled actual fault writer within production frontend; source
abort/timeout discrimination, STOP precedence, bounded claim
for malformed and filtered frames too. Actual ISR.RXE/OVW and
RSR updated within drained lease, no guest fault effects on
suppressed/canceled/stale/filtered/invalid-ring outcomes.
72 offline frames / 1,921,619 checks and full 16-KiB guest
packet-SRAM reread per frame, cumulative register/IRQ/W1C,
monitor, contention, reset and restart. Local receive engine
complete for this supported subset; TX, host transport, Atlas
CPU/IRQ integration, physical timing/execution remain.

## 2026-12-27 — M6n1c4a bounded TX planner and snapshot helper

512,126 independent transmit partition cases pass. New private
1514x8 TX snapshot stage claims actual packet-SRAM read lease,
validates frozen ring, exact byte reads and drain before release.
42 offline frames / 1,350,088 checks, full guest DMA readback
after every frame; CPU rewrites original submitted bytes after
release, private snapshot remains identical. No payload exposed
on invalid/canceled/read-error/reset. Not yet actual guest TXP,
ticket/status completion, RX/TX arbitration or HPS transport.

## 2026-12-27 — M6n1c4b1 actual optional TX command reservation

Opt-in probe accepts exact guest CR=0x26 only for a valid
started/idle descriptor, atomically freezes TPSR/TBCR and
reserves SRAM while allowing normal command response drain.
Separate bounded-address read-only TX lease excludes both RX
and CPU; release drains outstanding response and restores
their readiness, not TX completion. TXP remains pending
until STOP/reset for now. 51,282 real guest/SRAM checks,
including full 16 KiB verification, five rejected mutants.
Production RX frontend remains TX-disabled; actual snapshot
connection and ticket/TSR/PTX/TXE publication are next.

## 2026-12-27 — M6n1c4b2 actual guest TX snapshot composition

Local TX frontend combines actual guest TXP reservation,
dedicated read-only SRAM lease and immutable private snapshot.
Stage readiness is required at command acceptance. After
guest response drain, bounded byte copy releases SRAM before
consumer sees result; CPU DMA and RX can resume. Actual legal
STOP/reset-port cancels snapshot at acceptance without
consumer cooperation. 10 complete offline copy cases,
286,948 checks and full guest SRAM readback incl. overwrites,
odd lengths, boundary/error indices, shared reset and restart.
Ticket/TSR/PTX/TXE, complete RX/TX frontend, external endpoint
and physical integration remain open.

## 2026-12-27 — M6n1c4c1 actual TX tickets and register status

Opt-in probe allocates nonrepeating bounded 64-bit ticket on
guest TXP, preserves sequence across STOP/guest reset, rejects
saturation and stale/wrong/early completion. Trusted successful
copy report arms later completion; local copy failure and
host-reported failure set ABT/TXE, success PTX. Actual guest
TSR/ISR/IRQ/W1C tested; CPU accept and SRAM lease prioritized,
already-frozen CPU response allows status without starvation.
49,540 actual port checks, including full 16 KiB SRAM readback
and exhaustive reduced-width sequence saturation. Actual
snapshot wrapper still ties off reports; integration next.

## 2026-12-27 — M6n1c4c2 complete local standalone TX lifecycle

Actual guest command, immutable stage, report and matched
completion now joined. Only armed copy exposes its ticket/bytes;
completion or legal STOP/reset discards held result on the
accepted edge, consumer release alone is not send completion.
Local byte-response error publishes TXE without exposing bytes.
10 complete copy cases, 287,409 checks with actual guest status,
and 49,277 checks on injected stage response error. Combined
RX/TX frontend, offline host endpoint and physical/global
integration remain.

## 2026-12-27 — M6n1d shared local RX/TX frontend

Opt-in combined real frontend uses one actual NIC and packet SRAM,
with two independent private stages. Existing RX-only default
preserved. Previously admitted RX stages while TX copies, then
claims after release; new descriptors during TX reservation reject
busy. TX snapshot held across RX commit and CPU overwrite; matched
completion waits for RX lease, independent guest IRQ/status observed.
135,359 combined checks and 72 RX cases/1,921,619 checks in each
configuration. External endpoint, global route and hardware timing
still open.

## 2026-12-27 — M6n2a offline host-link contract and functional reference

Strict typed RX/TX envelopes, paired 64-bit session and sequence/ticket,
one frame per direction, byte ordering/length validation and held
results. Actual guest-visible reference NIC effects only on complete
RX and matched TX finish after capture/release. Backpressure, stale
tickets after reset, link loss, ambiguous sink quarantine, boundaries
and timeout phases tested in 17 functional cases plus 10 length
subcases. No actual RTL bridge, live network, host MMIO or physical
release yet.

## 2026-12-27 — M6n2b1 standalone session fence RTL

Trusted closed/open/revoke boundary, full 64-bit monotonic high-water
while reset lifetime persists, one-shot administrative open and
same-edge session inhibition on reset/quiesce. Exact RX/TX/completion
predicates. 30,566 cycle vectors / 278,770 checks; 14 mutations
rejected; generic storage 66 synchronous bits, no latches or RAM.
Actual NIC port binding, coordinated drain proof, persistent
supervisor session identity, live HPS transport/CDC and timing
remain open.

## 2026-12-27 — M6n2b2a local host RX envelope fence

Actual session guard and new RX bridge connected to controlled NIC
peer; full identity and ordered framing, final byte held until
explicit commit, true peer terminal priority, ACK and revoke/drain.
31,258 checked conditions; 36 descriptors, 22 LAST, 35 terminals
plus coordinated reset, 16 mutations rejected. Generic 241
synchronous bits, no extra packet RAM. Real NIC producer/writer
binding, HPS transport and timing remain open.

## 2026-12-27 — M6n2b2b1 actual host RX frontend (RX-only)

Real session guard drives the RX host fence and the actual NIC
receiver/writer and guest port. No extra packet buffer. 199,604
checks including seven complete 16 KiB guest-DMA SRAM scans,
independent packet/FCS oracle, actual IRQ/RSR/CURR/ISR, six wiring
mutations rejected. Precommit revoke/abort leaves SRAM unchanged;
postcommit revoke drains the writer without undoing PRX. New session
waits for actual RX drain and trusted peer proof. TX intentionally
disabled in this composition. Combined TX lifecycle and drain,
HPS/CDC/ETH0 route, guest MMIO/global IRQ and timing remain open.

## 2026-12-27 — M6n2c1 local host TX ordered fence

Actual standalone synthesizable TX guard with real session guard
and controlled NIC peer. Ordered indexed reads, held-byte delivery,
exact 128-bit session/ticket, snapshot release after all host
byte handshakes, then exact trusted terminal acceptance. Ready
alone is not completion. 17,135 checks, 3,843 peer reads,
12 releases, 7 actual peer completions, 14 mutations rejected.
Generic 171 synchronous bits, no extra packet RAM. On cancellation,
fault or revoked session, no invented TX result. Actual TX drain,
admission and cancellation policy still require real NIC binding.

## 2026-12-27 — M6n2c2a actual optional TX lifecycle and local abort

Real TX frontend exports pending ticket, accepted-edge cancel
and actual TX-only drain. Optional host control closes TXP and
normal completion admission; matching trusted local abort may
publish ABT/TXE only after reservation and leases drain. No
invented external completion, no guest SRAM changes. 50,485
actual guest/RTL checks, full 16 KiB SRAM reread, 9 mutations
rejected. Legacy mode unchanged. Host guard binding and combined
session, HPS/ETH0/CDC, canonical routing and timing still open.

## 2026-12-27 — M3h5h targeted Timing-R3 refit sources

Actual full-fit TimeQuest 50 worst paths per clock (slow 100 C):
system -3.643 ns, biggest paths sector read mux and HPS revoke/
grant-to-burst address; pixel -1.419 ns directly from mode select
through tagged video/sprite logic to RGB. R3 delivers already
tested single-port sector SRAM, fixed-index one-hot arbiter and
registered command preflight, pixel-domain mode synchronization
and extra reset edge. No clock reduction or timing exception.
Fresh full RTL suite, Q16 stress miss-free, real logical DDR top
both phases and sector co-sim passed. Await fresh full Quartus
reports, no SOF programming approval.

## 2026-12-27 — M6n2c2b actual host TX-only frontend

Real session guard, ordered host TX fence and actual opt-in
NIC frontend connected. 227,565 actual RTL/guest checks and
seven full 16 KiB SRAM rereads; six boundary-size immutable
captures, true terminal IRQ, revoke/drain and explicit local
ABT. Flattened synthesis initially exposed a combinational
feedback via snapshot visibility and terminal acceptance:
independent offer equations remove the loop. Zero SCCs, no
additional packet RAM; nine wiring mutations and feedback
mutation rejected. No physical network or combined RX/TX
host binding yet.

## 2026-12-27 — M6n2d1 combined local host session

Actual RX and TX fences now operate against one shared NIC
register bank and packet SRAM under one session. Host admission
is closed on revoke; reactivation requires both directions'
actual drain plus trusted peer reset proof. 180,621 actual
guest/RTL checks and six full 16 KiB SRAM scans. Independent
RX and TX IRQ/W1C, shared lease contention, revoked committed
RX, pre-copy reserved TX, held private final byte and reset
tested. Flattened generic inference: no combinational cycles or
latches, two 8192x8 packet lanes and two 1514x8 private stages.
Offline synchronous interface only; not yet HPS/ETH0 or timing.

## 2026-12-27 — M6n2d2a bounded host word assembly lane

Local synchronous request/response word protocol stages exactly
one envelope, requires every word and zero unused bits, then
freezes a single offer under arbitrary backpressure. Distinct
64-bit command token and session, exact ACK, no replay after
acceptance, independent transport and actual message verdicts.
19,596 RTL checks, 2,795 word operations and 303 peer handshakes
for 108-, 83- and 64-bit payloads, eleven regressions caught.
No inferred RAM, latch or combinational SCC. Controlled message
peer, real session guard. Actual shared NIC composition,
output readout, CDC, HPS/ETH0 and canonical routing remain.

## 2026-12-27 — M6n2d2b real two-lane word-command NIC

Both bounded word assembly lanes now feed the actual shared
RX/TX session and one NIC. RX lane 0 assembles 108 payload bits,
TX lane 1 assembles 83; both lane drains AND actual NIC RX/TX
drain before session reopen. 143,759 RTL checks, 11,700 word
operations, 262 RX / 1,641 TX actual message handshakes and
three full SRAM scans. Exact full-width field binding, both
word and NIC verdicts, real shared SRAM contention, revoke
and reset verified; twelve injected wiring regressions rejected.
Flattened generic structure unchanged packet memory, no SCC
or latches. Output readout, actual HPS CDC/ETH0 and timing open.

## 2026-12-27 — M6n2d3a coherent local output view lane

Bounded synchronous readback for RX result, TX descriptor and
TX byte types; one immutable snapshot and one held word
response. Exact full session/view token and source payload,
ordered or repeated indexed reads, complete read mask before
release, passive and consuming profiles explicitly distinct.
16,224 RTL checks, 1,986 bus operations, 78 controlled byte
consume edges and zero consumes for passive profiles; fourteen
mutations rejected. Generic no RAM/latches/logic SCC.
Real session guard with controlled typed source; actual shared
NIC readout integration and physical HPS/CDC remain open.

## 2026-12-27 — M3w1 720×480 experimental color profile

User requested increasing color to 720×480. Optional WIDE_720
profile implements 858×525 raster, qualified external 27 MHz
clock contract, 360-word scanlines (9-bit indices/row tags),
vertical-blank frame commit, full-width sprite coordinates,
wide 360-word blitter stride and separate candidate graphics
surfaces. Classic still 512×256 logical monochrome; default
board remains 25 MHz/512×256 pending physical timing.
Actual Q16 idle-contender frame 345,600/345,600 correct;
under full simulated load 203,277 hits / 142,323 misses.
Q32 at same 50 MHz system: all 345,600 color pixels correct,
zero misses, 5,760 requests/172,800 beats, competitors
14,212 each. Four PCM voices and sprites verified, 512×256
mono both before/after clean. Actual wide blitter full
172,800-word fill and wide top/guard tests pass. New PLL,
board profile, HDMI/CDC/full physical timing remain open.

## 2026-12-27 — M3w2 (getrenntes 720×480-Platinen-Fit-Profil)
WIDE_720 im Board-Wrapper verbindet echten, separat zu generierenden
50→27 MHz Pixeltakt-PLL. LOCKED über Vierflanken-Qualifikation und
Zweiflop-Synchronisierer; Verlust widerruft DDR-Freigabe, hält Gast,
wartet tatsächlichen Guard-/Client-Drain ab, löscht Staging, verhindert
automatischen Restart. Test realer Guard/Client/Backend inklusive
angenommenem nativem Write, kurzzeitigem Verlust, ARM/START-Recovery:
48 Checks, 3 ARM-Pulse, 1 Write. Drei Mutationen (kurzer Lockverlust
verloren, asynchrone Admission, Staging bei Lockverlust erhalten)
abgewiesen. HDMI 34 I²C-Transaktionen wide video-only, 4:3/Auto-VIC,
audio off; alte Sequenzen unverändert. Separates wide QPF/QSF/SDC mit
real abgeleitetem PLL und invertiertem Ausgang, 52 FPGA-/304 HPS-
Assignments unverändert. 9 Tcl-Fixture-Fälle, 9 synthetische Wide-
Fit-Reportfälle, genaue Qsys-99-Port-Elaboration aller Board-Profile
PASS. Privates Fit-only-ZIP aus exakt bestätigtem Qsys und aktuellem
RTL, ohne generierten Pixel-PLL oder programmiertes Bitfile. Quartus
Lite muss reale PLL generieren, anschließend Fit/Timing-Berichte
überprüfen. Kein Hardware-PASS. Legacy R3 Ergebnis weiterhin offen.

## 2026-12-27 — M3w3 (synthetische 720×480-DDR-Dienstreserve)
Nur Testfixture und Auswertung, keine Produktions-RTL-Änderung oder
neues Hardwarepaket. 13 Q32-Profile mit unabhängiger Variation D (native
Basislatenz) und W (periodische Annahmesperre), exakter Akzeptanz→Antwort-
Latenz-Scoreboard und unverändert strikter Bild-/Sprite-/PCM-Prüfung.
Neun Profile PASS (je 6.362.865 Rasterchecks, 953.344 Bildpixel),
vier bewusst aufgedeckte Video-Deadline-Fehler. W2 D11 noch 345.600/0
unter Last, gemessene Antwort 13..19 Systemtakte (260..380ns), Wait max2.
D12 267.732/77.868, trotz 172.800 angeforderter Antwortworte;
D16 163.430/182.170, D20 162.991/182.609, D32 bereits ohne Zusatzlast
191.292/154.308. Keine PCM-/Protokollfehler bis zum Abbruch, keine
Aussage über weiteren Verlauf. W6/D4 aufgrund Phasenkopplung schneller
als W4/D4 im Modell; keine monotone Worst-Case-Garantie. Nächster
sinnvoller Kandidat optionale Alignment-Burstgrenzen native 16 Worte,
vorhergesagt 13.680→11.040 Video-Nativreads/Frame bei gleicher Nutzlast.
Vergleich unter denselben Profilen, altes Fit-Paket unverändert.
Echte R3/Wide-Fit-Berichte und physische Lastmessung weiter offen.

M3w4 (logischer Alignment-Versuch): Bei 720×480 und Q32 kann
die erste Burstlänge einer Zeile optional an der nativen 16-Wort-
Grenze enden. Tatsächlich gemessene Video-Nativreads pro Farbframe
13.680 → 11.040 bei unverändert 5.760 Kommandos und 172.800 Worten.
W2 D12 zuvor 77.868 Fehlpixel, jetzt 0; D13/D14 ebenfalls vollständig
korrekt. D15/D16 explizite Video-Deadline-Verletzung. Fünf vollständige
Profile je 953.344 Bildpixel, 12.808 PCM-Samples und alle Sprites.
Default-RTL-Regression und formale Alignment-off-Äquivalenz PASS;
kein geändertes Board-Fit-Paket, keine physische 720-Freigabe.

M3p1: 1280×720 RGB332/16:9 als AtlasOS-Ziel. Der isolierte
DDR-Zeilenfristtest bestätigt die Engstelle: 720p60 D4/W2 ohne
Zusatzlast 673/720 Zeilen vollständig, nur zwei vorgefüllte
Zeilen fristgerecht; 720p30 D11/W2 Vollast 720/720 fristgerecht,
23 Takte kleinste Reserve, 17.299 echte Blitter-Schreibworte,
6.399 PCM-Proben. D12/D13/D14 Fristverletzung. Noch kein
720p-Raster, kein geändertes physisches Build-Paket. Nächster
Kandidat gepufferte/überlappende native DDR-Lesezugriffe.

M3p2: Nativer Doppel-Lesepuffer isoliert verifiziert
(122.858 Checks, sechs Mutanten zurückgewiesen, Guard 46 Checks).
720p60 D4 ohne Last und mit Blitter/PCM bei drei Quellzeilen
bestanden, volle Konkurrenzlast bleibt zu knapp. Rückfall nach
Benutzerwunsch: 854×480 RGB332 als logischer Framebuffer,
standardmäßiges 720p60 HDMI-Ausgabesignal als Skalierungsziel.
Drei logische Zeilenplätze: D14/W2 Vollast 480/480 rechtzeitig,
Original-Backend 1.191 Takte kleinste Reserve, experimenteller
Lesepuffer 1.554 Takte. Noch keine fertige Skalierung/physische
720p-Ausgabe, bestehende Quartus-Pakete unverändert.

M3p3: isolierte 854×480-RGB332-Ausgabeschaltung auf
720p60-Raster vorhanden und pixelgenau getestet; echte
drei getaggte 427×16-Dual-Clock-Quellzeilenspeicher mit
Sperre über wiederholte Ausgabezeilen und exakt getrenntem
Release. Drei komplette Raster geprüft; ein kompletter
Rasterlauf über echte Quellzeilen-RAMs. Künftiger
DDR-Prefetch/CDC-Front-End, Sprite/Blitter/OS-Geometrie und
physische 74,25-MHz-PLL/HDMI-Prüfung noch offen.

M3p4: vollständiger 854-RGB332-Datenpfad über tatsächlich
instanziierte Frame-/Progress-CDC, Q32-Prefetch, drei Zeilen-RAMs,
DDR-Guard/Arbiter und Scanout im simulierten Lastversuch.
D4/W2 und D14/W2 bisheriger serieller Backend sowie D14
optionaler Doppel-Lesepuffer je 921.600/0 Pixel, 4.634.104
Rasterchecks, 480 Quellzeilen, 3.200 PCM-Proben; Blitter/CPU
auch unter Last bedient. Noch keine physische 74,25-MHz-Freigabe
oder 854-Blitter-/Sprite-/OS-Integration.

M5-ROM1: eigenständiger AtlasOS-ROM-Kaltstart in Classic-
Testprofil (6.960 native Instruktionen, synthetisierbare
BRAM-Initialisierung ohne HPS/externe DDR) komplett im RTL
geprüft, HELP/VERSION über Taster, 640×480-Monochrom-Konsole.
Testpaket an Benutzer übergeben; tatsächlicher Quartus-Fit
und TimeQuest-Bericht müssen vor JTAG geprüft werden.
Windows/Linux-Dateiaustausch über normalen FAT32-Ordner auf SD
und Netzwerk als V1.0-Anforderung festgelegt. Gast AtlasFS
bisher unveränderliches/read-only Image; physische HPS
Sektor-/Dateiweiterleitung noch nicht aktiviert.

M5-ROM-FIT1: tatsächlicher alleinstehender Classic-ROM-Fit erfolgreich.
40/40 Pins, 40 positive TimeQuest-Werte über vier PVT-Modelle,
Setup +6.557 ns, Hold +0.166 ns, 351 ALMs, 389 Register,
112 M10K, 32768x16 initialisiertes ROM. Audit verlangt den internen
Pixel-Reset-Recovery/Removal-Pfad; der externe KEY0-Reset hat keinen
getakteten Eingangspfad. Unconstrained Ports exakt Taster/SW/I2C/LED,
keine unbeschränkten Clocks oder HDMI-Daten. Isolierter temporärer
JTAG-Kaltstart erfolgreich: tatsächliches Foto des DE10-Nano-Monitors
zeigt ATLAS16 und den ATLAS>-Prompt. Benutzer bestätigt HELP und VERSION erfolgreich.

M5-EXCHANGE1: C-Host bindet einen unveränderlichen regulären Snapshot
an den verifizierten RUN-Lebenszyklus und eine neue ROM-Laufnummer.
Reale native 11.512-Wort-AtlasOS-ROM über C-Loader, tatsächliche
Avalon-Agent/CPU/Sektortransport/DDR-Guard-RTL, synthetische DDR:
MOUNT, TYPE LETTER.TXT und RUN HELLO.ATX erfolgreich, sechs Sektoren,
Ergebnis 42, Schriftzeichen direkt im Framebuffer geprüft, 619.373
Checks. Keine physische MMIO-/SD-/Netzwerkfreigabe. Physische HPS-CLI
unverändert, echter FAT32-Ordner und authentifiziertes Netzwerk folgen.

M5-API1: sprachneutrale AtlasOS API 1.0, opt-in ATX2/2 mit SYS18.
Vier native Dienste ABI_VERSION, OS_VERSION, CAPABILITIES und
CONSOLE_PUTC, gepufferte Ausgabe/strenge Formatvalidierung.
AtlasPython 0.1 PC/HPS-Crosscompiler ist der erste Sprach-Client:
ordentliche AST-Teilmenge, keine Python-Quellausführung auf dem Host.
Beispiel HELLO.py → API.ATX (34 Instruktionen), Ausgabe und 42.
API-Runtime 0.4 funktioniert im Browser-Modell, vorherige ROMs
und ATX1 bleiben unverändert. C/BASIC/Jack-Bindings als Vertrag,
Compiler-Anbindung und nativer AtlasPython-Compiler offen.
Erweiterter API-Test im vollständigen tatsächlichen CPU/HPS-Sektor-RTL
mit 11.579-Wort-ROM: 621.702 Prüfungen, MOUNT/TYPE/RUN aus normalem
PC-Ordner, sechs Sektoren, echtes kompiliertes Python-Beispiel und
Pixelvergleich PASS. Physische HPS-Verbindung noch nicht freigegeben.

M5-TEXT1: feste 8×14-Textzelle auf logischen 854×480 (106×34,
3.604 Zeichen) mit geprüftem Terminus-BDF, ISO-8859-1 und
CPC-inspiriert gelb/dunkelblau. Zwei synchrone Text-RAM-Bänke und
Glyphen-ROM ohne externen DDR-Verkehr für Text; 10.203.505 reale
RTL-Prüfungen, 921.600 aufgezeichnete Pixel, zwei vollständige
veröffentlichte Frames und vier Mutanten abgelehnt. Nativer Hack-
Assembler-MMIO-Treiber: 2.608.162 Prüfungen, zwei volle Textflächen,
Scroll/Wrap/CR/Backspace. Vollständiges opt-in AtlasOS-ROM (9.101
Wörter) in Runtime 0.5: MOUNT, DIR vierspaltig, RUN API.ATX=42.
256-Dateien-Test 112+112+32. Physische Integration des neuen
Textmodus, Quartus und 74.25MHz-Timing offen. Grafikmodus darf
proportionale Schriften nutzen; FreeSans Regular bevorzugt.

M5-TEXT2: optionaler Textanschluss am tatsächlichen Hack+-Top
(`TEXT854_MMIO=1`, Default aus, Classic isoliert). Vollständiger
64K-Wortadressvergleich je Modus einschließlich Reset und
Nichtüberlappung. Tatsächlicher C-HPS-Loader/Guard/Avalon/CPU/
Sektortransport plus Text-MMIO und realer dualer Text-RAM bei
simuliertem 74,25-MHz-Pixeltakt: 9.101 native ROM-Wörter;
MOUNT, TYPE LETTER.TXT, RUN HELLO.ATX=42 und DIR mit getrennten
Spalten und publiziertem Prompt PASS. 560.230 Host-Prüfungen,
502.925 Reads, 30.494 Writes, sechs Sektoren, alle 3.604
finalen Zellattribute geprüft, Image-SHA unverändert, sichere
Revocation. Kein neuer physischer HDMI-Mux, keine Quartus-
oder Board-Freigabe; bestehende Profile unverändert.

M5-TEXT720-FIT: separater physischer Fit-Kandidat für 854×480-Text
auf 1280×720p60 (74,250 MHz, 1650×750) ohne HPS/SDRAM/Audio.
Tatsächlicher synchroner Hack-CPU/ROM/RAM, 8076 native Wörter,
zwei vollständige Textpublikationen, 6.375.338 RTL-Prüfungen,
alle 921.600 aktiven RGB/DE/HS/VS-Pixel exakt, kurze LOCK-Verluste
und erneute I2C-NACK-Sperre. Vier HDMI-Konfigurationsprofile:
78/72/98/66 Checks; neue 37-Registerfolge RGB/16:9/full range,
auto VIC 4 erwartet, kein physischer VIC/EDID-Nachweis. Fit-Paket
38 bereits bekannte Boardpins, 23 deterministische Quellen,
reale Vendor-PLL muss in Quartus 25.1 erzeugt werden. Neue
SDC verlangt echten 74,25-MHz-derived clock und Phase/Duty,
alle Timing-Corners, keine pauschalen Ausnahmen. Keine
Quartus-/Hardware-/Programmierfreigabe. Lehrbuch §7.5.10
enthält vollständige Rasterrechnung, Signal-/PLL-/HDMI-Diagramme,
Register, Timingbudget, echtes RTL-Bild, diskreten Nachbau.

M5-EXCHANGE2: Linux/HPS-Publisher für getrennten privaten,
inhaltsadressierten Snapshot-Katalog. Ordner und Quelldateien
identitäts- und größenbegrenzt geprüft, kein Link/Overwrite,
fertiges 0444-Image atomar unter SHA256 bekanntgegeben.
10 Katalogfälle, 10 portable Austauschfälle, 10 AtlasFS-Fälle,
native JS-ROM-Routine und tatsächlicher C/RTL-Test bestanden.
Nach RUN/Bindung des ersten Images neue Version veröffentlicht:
11.512 ROM-Wörter, MOUNT, TYPE LETTER.TXT (unverändert alter
Text), RUN HELLO.ATX=42, sechs Sektoren, 619.374 Prüfungen,
563.528 Reads, 37.719 Writes, alter SHA256 unverändert
und kontrollierter REVOKE. Kein automatisches Umschalten,
keine neue physische HPS-Berechtigung, SD/Network-Integration
und Gast-Writeback weiter offen. Lehrbuch §17.7.2 ergänzt.

M5-API2: Atlas BASIC 0.1 kleiner nativer ATX2-Sprach-Client (Host-
Compiler), GFA-inspirierte Syntax, kein GFA-kompatibler Interpreter.
ASCII Lexer, rekursiver Parser und 16-Bit-Ausdrücke, LET/PRINT/EXIT,
OSVERSION/OSABIVER/OSCAPS und Aliasnamen. HELLO.BAS erzeugt exakt
dieselben 152 Programmbytes wie AtlasPython: 34 Instruktionen, Ergebnis
42, keine neue ABI/CPU/ROM-Version. 7 Compiler-Testgruppen, tatsächliche
CPU-RTL 225 Fälle/1.359.999 Instruktionen, vollständige C/RTL CPU/Loader/
Sektor-Co-Simulation 11.579 native ROM-Wörter, MOUNT/TYPE/RUN=42,
621.702 Checks, 565.646 Reads, 37.920 Writes, sechs Sektoren, SHA
unverändert, REVOKE. Tatsächlicher Chromium mit ausgeliefertem Image
MOUNT/DIR/TYPE HELLO.BAS/RUN HELLO.ATX und Vollbild PASS.
Portables BASIC-Paket, Lehrbuch §17.8.2; noch kein integrierter Editor,
on-machine Compiler, volle BASIC-Funktionalität oder Board-Freigabe.

M5-TEXT720-FIT-R2: realer R1-Fitter mit generierter Integer-N-PLL
74,242424 MHz (M49/N3/C11), 400 ALMs, 335 Registern, 132 M10K,
38 Pins und 1 PLL durchgelaufen. Vier STA-Corners nicht positiv;
min Setup −6,008 ns (Pixel), −5,520 ns (System), HDMI −1,969 ns,
Recovery −5,040 ns. Hold/Removal/Pulse Width positiv. Detaillierte
Pfade ermitteln vier erste CDC-Stufen (fünf Datenpfade), zwei
asynchrone Reset-Sync-Pfade und kombinatorischen HDMI-Ausgang.
R2 selektiert echten PLL-Output-Counter, exakt sechs auf einzelne
Synchronisator-Endpunkte begrenzte Ausnahmen; nachgelagerte Stufen,
Reset, HDMI weiterhin zeitgeprüft. Gemeinsame zusätzliche 27-Bit
HDMI-Ausgangsregisterstufe mit sofortiger Reset-Assertion und
FAST_OUTPUT_REGISTER, echte Quartus-Synchronizer-Assignments.
6.375.338 RTL-Prüfungen PASS, alle 921.600 aktiven Pixel und PNG SHA
bytegleich. R2-Patch enthält nur drei Projektdateien, kein PLL-Ersatz.
Neue echte Quartus-Timingprüfung ausstehend; keine Programmierfreigabe.

M5-TEXT720-FIT-R2-ACTUAL: Quartus 25.1 Lite Synthese, Fitter,
Assembler und TimeQuest bestanden am isolierten 720p-Testprofil.
395 ALMs/371 Register/132 M10K/38 Pins/1 PLL; tatsächlicher
Integer-N-Pixeltakt 74,242424 MHz mit 50 % Duty, 27/27 Video-
Ausgangsregister gepackt. Alle 44 STA-Einträge in vier PVT-Corners
positiv, TNS überall 0: global min Setup +1,495 ns, Hold
+0,162 ns, Recovery +9,552 ns, Removal +0,330 ns, Puls +0,612 ns.
Pin-/ROM-/Font-/Clock-Audit PASS. Temporärer JTAG-Monitortest
nach manueller Prüfung freigegeben; tatsächliche Anzeige und
LED-/Reset-Beobachtung noch ausstehend. Kein HPS/SD/Flash
oder Gesamt-Hack+-Release freigegeben.

M5-TEXT720-DISPLAY: physischer temporärer JTAG-Monitortest R2
bestanden; echter Monitor zeigt den zweiten nativen Textframe
einschließlich Latin-1 und LAST ROW (Benutzertest/Fotobeobachtung).
Kein separater LED-/Reset-/EDID/VIC-/Oszilloskopnachweis.
Schrifterscheinung im realen Monitor nicht akzeptiert:
854×480→720p fraktionales Raster, dünne/unruhige Glyphen.
Designvorschlag native 1280×720 Festzellen 12×21, 106×34,
keine Skalierung, kräftiger Bitmapfont. Drei native Pixel-
Vorschauen dem Benutzer vorgelegt; Auswahl und neue
Hardware-/Timing-/Lesbarkeitsprüfung vor Integration.

M5-TEXT720-NATIVE-GRID1: separate RTL für direkte 720p-Zellkoordinate,
106×34 × 12×21, 4px horizontal/3px vertikal Rand; exakt 1272×714
Zellpixel (908.208). Inkrementelle Pixel-/Spalten-/Glyphenzeilen-
Zähler ohne Multiplikation/Division, vorhandener 1650×750
Sync-Raster und Frame-Publikationsgrenze. Vollständiges
unabhängiges Pixel-/Index-/Sync-/Reset-Orakel: 7.095.711 Checks PASS.
Noch nicht an Font-ROM/Textbank/Board gebunden; Nutzer-Schriftwahl
offen. Bereits physisch bestandener R2-Top unverändert.

M5-TEXT720-NATIVE-FIT1: Nutzer wählte C (Liberation Mono Bold).
Unveränderte OFL-Datei 2.1.5 mit Lizenz und neue eindeutig benannte
Atlas Native Bold ROM-Konvertierung: exakt gewählte 12×21
1-Bit-Zellen, 256 × 32 Zeilen à 12 Bits, 98.304 Bitvergleiche
bitgenau PASS. Normales Zell-/MMIO-Protokoll 106×34 bleibt gleich.
Neue separate native atlas_720_text_mode und eigener Fit-Ordner,
vorheriger physischer R2 unverändert. Tatsächlicher synchroner
CPU/ROM/RAM, 8.056 native ROM-Wörter, zwei Textbänke, vollständiges
1280×720-RGB/DE/HS/VS-Orakel: 6.375.338 Checks/921.600 Pixel,
Lockverlust und NACK PASS. Rasterbild, 24-Entry-Fit-Quellen
ausgeliefert, bestehende reale PLL soll kopiert werden.
Neue physische Quartus-Runde/Monitor-Schriftprobe ausstehend.

M5-TEXT720-NATIVE-FIT1-HF1: erster echter Syntheseversuch stoppte
mit Error 10170 (Quartus Zahlenliteral direkt vor ternärem '?').
Leerzeichen im nativen Knotenzähler ergänzt, gleiche Logik;
Neukompilierung am Benutzer-PC angefordert.

M5-TEXT720-NATIVE-FIT1-ACTUAL: isolierter nativer 1280×720
Quartus-Fit nach HF1 bestanden. 44/44 Timing-Prüfungen positiv,
TNS null, Setup +1.472 ns/Hold +0.168 ns, 38 Pins abgeglichen,
27/27 HDMI-Ausgangsregister gepackt, 371 ALMs/345 Register/
140 M10K (1,131,136 Bits)/1 PLL, 74.242424 MHz. Die native
Monitor-Schriftprobe ist noch offen; das jüngste Foto wies
weiterhin die alte 854×480/Terminus-Variante aus. Diese
bleibt als akzeptierter Rückfallmodus bestehen.

M5-MODE720-EXPERIMENTAL: native fixed-720p text/graphics choice
with bounded status and no PLL change. Separate experimental
RTL selector, decoder aperture/command-status facade and
AtlasOS shell ROM flag --display720 implement MODE, MODE TEXT,
MODE GRAPHICS; 140 selector/15 MMIO tests, 571,436 exhaustive
Classic/Hack+ decoder checks and 15 independent assembled-ROM
parser/status/failure cases PASS. The default and previous ROM
images are byte-identical. Real DDR-backed 854 scanout and full
physical shared raster/board integration remain open.

M5-TEXT720-FULL-LOGICAL: native direct-font text path bound
in full HPS host/CPU/sector-service co-simulation. 9,101 ROM words;
MOUNT, TYPE, RUN returns 42, DIR and all text cells plus 252
actual output glyph pixels verified. 560,231 C checks, six sectors,
read-only image unchanged and revoke. No physical full-board or
actual 854 DDR graphics integration claimed.

M3p-BLITTER854: optionale native 854×480-RGB332-Geometrie für
den künftigen gemeinsamen 720p-Modus. 427 Wörter pro Zeile,
204.960 Wörter pro Vollbild. Echte Rechteck-/DMA-Fixture
205.016 Checks PASS, inklusive vollständigem FILL an der
obersten gültigen DDR-Adresse, Bereichsfehler ohne DMA,
COPY/STAMP und ungeraden Randpixeln. 720×480-Regression
172.856 und bisheriger 512×256-Blitter-DMA 13.158 PASS.
Top-/Busbindung des 854-Profils folgt.

M5-MODE720-FULL-LOGICAL: 10,055-word opt-in ROM, native
text plane, real protected HPS/CPU/MMIO and actual 854 scanout
with synthetic constant green framebuffer, same raster/selector.
640,869 C checks, 570,672 reads/33,438 writes/six sectors PASS:
MOUNT, TYPE, RUN=42, DIR, MODE (text), mode graphics,
MODE (graphics), MODE TEXT, invalid MODE 9, revoke and image
hash unchanged. Actual selected graphics RGB pixel and native
glyph pixels checked. Not the real shared 854 DDR raster yet.

M3p-NATIVE720-SHARED: actual native text and 854×480 DDR
graphics pipeline use one common 720p raster/selector; three
frames (blank/native glyphs/DDR graphics) at each of two modeled
service latency profiles passed 21,327,313 comparisons, zero
misses, 614,880 video words, simultaneous four PCM voices
(9,628 samples), real 854 blitter and synthetic CPU/sprite load.
Four-frame CPU hold recovery PASS 28,436,419 checks, 819,840
video words, no misses. The 854 line prefetch master remains
read-only and guard-owned. No physical HPS/DDR/HDMI claim.

M3p-NATIVE720-CLASSIC: direct centered 2× 512×256 screen
at fixed 1280×720, original synchronous screen RAM and
LSB-left word format, 3,712,503 assertions PASS. New
opt-in VGA configuration profile has exact 854 bounds;
native and legacy commit 89 checks each PASS.

M3p-NATIVE720-TOP: opt-in actual atlas16_top CLOCK_720P/
qualified lock, native Classic and Hack+ modes, two MMIO
apertures, actual shared video master, new 854 blitter and
common frame VBlank IRQ integrated. Initial sprite-disabled
test 2,605,638 assertions, actual HPS guard/CPU/ROM and
text glyph/DDR pixel/Classic/revoke passed. Later native
sprite path adapted to true scaler lookahead and enabled;
standalone real tile pipeline 9,280,573 checks, 12,122
scaled sprite pixels, 4,096 tile words PASS. Final actual
native core with sprite 2,641,430 checks, 28,898 native
reads incl. 16 sprite native reads, 446,431 video beats,
Classic native screen, guest text, real DDR graphics+sprite
pixel and protected revoke PASS. Physical binding pending;
combined real 16-sprite/4-PCM/854-blitter load D4/W2
PASS: 26,856,914 checks, 2,764,800 pixels, zero misses,
6,144 sprite tile words, 9,628 PCM samples; D14/W2 also
PASS: identical check/pixel/sample counts, zero misses,
25,909 blitter and 25,266 CPU completions, latency 16..22.

M3p-NATIVE720-AV-BOARD: actual native core bound to the opt-in HPS
board wrapper, same 52 FPGA pin assignments and 304 hard-HPS
electrical assignments, exact 99 Qsys ports. Separate physical
fit project uses real pixel/audio PLLs, native font and external
27-signal registered launch. 413 launch checks PASS. Combined
HD AV I2C 104 checks (50 exact writes including disable first and
enable last); existing profiles unchanged. AV transport HD=1
4,145 checks, 237 slots, two fault events PASS, older AV transport
2,485 checks. Actual full board with real agent/guard/core,
simulation PLLs/DDR/HDMI target and 82 guest ROM words:
64,265 checks, 28,442 native reads, 3,544 I2S slots (3,410
nonzero), 100 I2C writes including pixel relock, actual native
glyph/DDR color and signed PCM, no automatic DDR lease on relock.
Private native FIT-ONLY package passed exact 66-file RTL
elaboration; physical PLL IP and Quartus timing remain pending.
Final native board stricter stall/relock test also PASS: 64,302
checks, 28,444 native reads, 3,545 slots, 3,412 nonzero, 100 I2C
writes. Held an accepted native read across raw pixel-PLL drop,
proved guard/client remained unquiescent until its real reply,
then proved explicit re-arm required after relock.

M7a-NATIVE854-PLAN: tested geometry planner now supports candidate
bank-aligned native surfaces 0x40000..0x7209f and
0x80000..0xb209f, distinct from reset scanout and older modes.
Independent packed-pixel differential oracle: seven test methods
including native max, odd edges, first bank crossing, clips and
60 seeded native random cases PASS. New graphics driver/API
draft defines staged drawing, back-surface ownership, ACK versus
retirement, deferred presentation and cross-language bindings.
No actual native drawing or new SYS service claimed yet.

M7a2a-NATIVE854-CLIP: real guest Hack assembly clip/address helper,
RAM13700..13714 private scratch, no MMIO. Independent 279 input
cases and actual Hack CPU RTL 7,112 assertions PASS. Repeated-add
baseline max 13,103 retired instructions failed 500-instruction
budget; unrolled split-bank shift-add max 333 (445 ROM words incl.
test wrapper). True 427-word pitch and high/low lane, bounded
signed clipping without overflow. Not linked into AtlasOS yet.

M7a2b-NATIVE854-FILL: trusted actual guest assembly, not linked
default boot; odd-left CPU bank RMW, full WP selector restore,
actual blitter FILL, odd trailing byte preserved, preflight
Classic/ownership/idle validation, bounded error/timeout.
70 host instruction tests 212,739 independently compared
words including DMA error and timeout. Actual native core
12 cases + Classic, 92,876 checks, 519 writes, 1,125 native
reads, 9,821 video responses, 485 CPU bank reads, five blitter
odd-tail reads. Full 854x480 actual native core PASS:
8,471,976 checks, 204,960 writes, 48,647 native reads,
751,947 video responses. No physical throughput claim.

M7a3-PRESENT-CANDIDATE: trusted frame token, separate VGA
commit ACK, two distinct post-ACK VBlank observations,
MODE graphics acknowledgement, quarantine on uncertainty;
19 actual guest instruction model cases PASS. Full-core
retirement test remains a separate pending check.

M7b-GFX-API-STAGE: explicit reference-only SYS5..9 API 1.1,
bounded 32-command transactional batch, matching PC BASIC/
AtlasPython compilers and C/Jack target contract. API 1.0
tests unchanged PASS (9+3+3+7 methods), new API 4 methods.
Actual guest stage-only 231 independent instruction cases
and 1,348,972 real CPU RTL retired instructions / 436,649
assertions PASS. Trusted executor candidate host instruction
model PASS for complete A/B batches, errors and no graphics
batch; actual full-core execution/ROM linkage remains pending.

M7a3-PRESENT native core PASS: real FILL/PRESENT guest
routines with guarded A/B DDR and distinct old-frame retirement,
8,624,952 checks, 106,084 native reads, 16 patch writes,
1,639,680 video words and 8 VBlanks. No physical board claim.
Integrated native AtlasOS MODE-only ordered C/HPS co-simulation
PASS: 412,161 checks, 360,186 reads, 30,256 writes, 2,665,761
actual native video replies and 165,490 green native lines;
MODE TEXT/GRAPHICS/readback/invalid and revoke validated.
Legacy full C lifecycle regression PASS: 80,250 checks.
Files-only integrated rerun and native language-to-graphics full
RTL execution remain outstanding. Graphics API is not in the
default boot ROM.

M7b2-NATIVE-GFX-BOOT-CANDIDATE: passed 17 actual assembled native
ownership-init cases (max 3,408,163 instructions deliberate timeout).
Added opt-in 11,881-word graphics ROM; default/legacy/API1.0/display720
profiles byte-identical. Host model passed cold/unsupported/failed
boot hooks, A/B RUN, fault discard, no premature console publication,
runtime capability/dimensions, quarantine MODE guard and exact
Timer ISR mask/vector preflight. Actual warm CPU-only reload and
full native graphics language/file/IRQ integration tests are separate
gates; no board/desktop release claimed.

M7b-NATIVE-GFX-EXECUTOR actual complete RTL stage-to-render PASS:
12,103,504 checks, 204,960 full clear words, 16 patch words, 95,660
native reads, 1,478,559 video words, 8 VBlanks; malformed batch
rejected before drawing, correct blue/red pixels, protected revoke.
Test-only wrapper used real SDK bytecode, not full shell ROM.
M5-ATLAS-C-0.1: bounded C syntax crosscompiler into shared
ATX2; five test methods PASS. Three language GFXDEMO examples
generate byte-identical 35 instructions. Not full ANSI C or an
on-machine compiler; Jack OS API binding remains open.

Native CPU-only HPS ROM replacement ownership PASS on actual
RTL/guard: 9,702,665 checks, 119,340 DDR reads (A 66,300,
reset 53,040), 1,844,640 video words, 9 VBlanks. Old A live
at reload, TEXT/base zero and quarantine release confirmed,
old A reads stopped and protected revoke; zero external writes.
Integrated native normal ROM files-only PASS: MOUNT, TYPE LETTER.TXT,
RUN HELLO.ATX returning 42, DIR and actual native glyphs, six
completed read-only sectors; 595,237 C checks, 534,064 reads,
33,356 writes, 2,262,009 native video word replies, 140,030
modeled green lines. Revoke and immutable image checksum PASS.
Combined with separate MODE-only PASS, normal native OS functional
co-simulation complete; physical board still pending.

M7b2 candidate full graphics shell actual native C/HPS/RTL PASS:
MOUNT, malformed RUN BAD.ATX -> 46/no writes, valid RUN HELLO.ATX
-> 19/value42, exact full 204,960 clear + 16 patch words and
actual blue/red display, then MODE TEXT restores hidden output.
170 accepted Timer IRQs with global enable retained; 754,613
C checks, 670,548 reads, 38,838 writes, 6 sectors, 4,305,441
video word replies / 190,950 green native lines, immutable disk
and revoke PASS. This qualifies logical native graphics ROM,
not physical board timing or interactive GUI.

M7c transparent native glyph: host actual assembled 97 cases,
1,758 exact words, 852,270 instructions; actual RTL 14 cases +
Classic, 153,314 checks, 104 writes, 1,597 reads and 23,535
video words. Real FreeSans masks optional: 17 cases + Classic,
253,165 checks, 178 writes, 2,913 reads, 42,975 video words.
191 FreeSans Regular 14px masks rasterized from local font
with independent 4,277 foreground pixels; W/i advances 13/3.
No new font software distributed or text-mode font altered.

M7d desktop display: actual FreeSans guest draw model 208 ops,
15,420 draw ROM words, 204,960 exact words, 1,620,520 retired
instructions, failure discard. Standalone presented ROM 15,833
words; actual complete DDR and native full-raster PASS: 28,755,325
checks, 204,960 clear + 159,882 draw writes, 254,829 guarded
DDR reads, 3,894,240 video words, 19 VBlanks, 921,600 HDMI
raster pixels, every framebuffer word matched, revoke PASS.
Captured PNG pixel-identical to independent reference; not board.
Opt-in --desktop-font PATH full shell ROM 27,864 words with
FreeSans, host model exact A/B frames, DESKTOP/ESC guarded input,
timer/ownership failures; validated 11,881 graphics ROM bytes
unchanged. Complete actual integrated shell PASS: 39,714,851 checks,
8,266 boot writes, 204,960 clear + 160,064 draw writes,
264,173 DDR reads, 3,909,185 video words, 231 timer IRQs, exact
framebuffer, hidden-key guard, confirmed Escape to TEXT and revoke.
No interactive menu or app launch claimed. Physical AV fit pending.
M7d input preparation: bounded protected exchange accepts Hack
Esc140 (adjacent unknown special codes still refused), actual
C/RTL guest-capture regression 80,252 checks PASS. Pointer
reference uses logical 854×480 saturating movement, shared desktop
regions and left press/release same-region with drag/disconnect/
invalid-sample cancellation. Four test methods PASS; no host MMIO,
native mouse or menu actions yet.

M7d native pointer transport (opt-in only): matching Avalon ABI 1.1 and
guest MOUSE_META, atomic packed host update, sequence wrap, invalid
packet/raw split/HALT invalidation, coherent read-only assembly sample.
Actual mailbox 32,800 checks; Avalon legacy/native 1,274/1,286 checks;
C↔actual native guarded top 88,631 checks; legacy 80,269 checks,
immutable disk and revoke PASS. No physical mouse or cursor sprite yet.

M7d desktop input guest: actual independent assembled native pointer
state + generated hit-test over shared 10 regions, 3,158 sample
sequences, 436,523 retired oracle instructions, exact event/state,
invalid/torn metadata, drag cancellation and held reconnect PASS.
No shell hookup or cursor yet.

M7d native pointer shell: actual assembled opt-in shell polls without
keyboard, detects semantic events, close via acknowledged TEXT,
ESC priority and drag/held reconnect cancellation. Other event IDs
only, no app launches. Baseline FreeSans desktop 27,864 words and
graphics ROM unchanged. Actual full pointer shell RTL test running.

M7d optional cursor: exact capability/atomic descriptor 0x6106/6107,
19 checks incl default legacy and other sprite independence. Native
854-to-720p sprite raster 9,280,575 checks, 12,122 overlay pixels,
256 bursts/4,096 words PASS; atomic move during frame load. Actual
assembled fixed tile upload/readback 128 words, protected bank
restoration, no unsupported writes, atomic moves/hide PASS. Actual
assembled shell cursor + DESKTOP/close/ESC PASS, FreeSans ROM 30,031
words. Canonical map regenerated Python/Java/RTL (193 registers,
150 symbols, 9 tests, original symbol fingerprint). Full CPU/guard/
DDR cursor raster actual test running. Physical USB/fit pending.

M7d relative evdev input decoder: UBSan host test PASS (sat arithmetic,
SYN_REPORT atomic batch, dropped frame disconnect/reacquire, terminal
sink fault); actual decoder→protected exchange→Avalon/CPU RTL
88,774 checks, 86,323 reads, 2,123 writes, immutable image and revoke.
No real device open/scan or physical MMIO added.

M7d actual full native CPU/DDR cursor raster PASS 3,623,804 checks,
128 exact tile writes only, 54,775 guarded line reads, 144 tile line
reads, 256 sprite beats; actual HDMI original/moved/hidden pixels,
transparency and revoke. Initial fixture needed known +3 registered
pixel delay, rerun PASS. Full combined desktop cursor shell test now
running. Separate pointer ABI 1.1 fixed Qsys component (1286 Avalon
checks), protected topology unchanged, synthetic generated metadata +
source/QIP review passed, source-fit ZIP 90 files elaborated against
reviewed 99-port interface stub. Real Quartus/Qsys/PLL and physical
testing not done.

M7d actual pointer state race fixed: changing still-valid sequence
must retry, not disconnect. R1 actual full pointer shell missed click;
short real CPU fixture reproduced, R3 actual C/native RTL 124,745
checks PASS including Disk/Close/drag cancellation, terminal parser,
read-only media and revoke. Final R4 with conservative skipped-sequence
rearm and wrap 126,449 actual C/native RTL checks PASS; 3,173 assembled host samples / 496,876
instructions PASS. Corrected full shell waits sequence+KEY_POLL.
Shared glyph mask setup optional --desktop-compact: FreeSans
standard full opt-in 30,077 words, compact 24,112 words; exact
204,960 framebuffer words and failure discard verified (9,943 draw
test ROM words; 1,622,023 retired instructions). Full compact
cursor shell RTL test running. Actual HPS interactive source:
separate MMIO allowlist, opt-in fixed ROM/ABI/pinned-boot guard,
explicit relative event node, read-only snapshot, bounded terminal
key queue, 600s/periodic proof, terminal restoration, fail-closed.
Synthetic tty/pipe/UBSan/CLI and ARM syntax PASS; no real physical
device access or ARM runnable release yet.

M4 sound diagnostic addendum: optional --sound-test BEEP shell,
PSG0 50MHz/(2*25000)=1kHz, ±768 digital amplitude, 200ms owned
timer cooperative hold; busy/foreign IRQ abort and bounded
silent timeout. Actual assembled independent guest oracle PASS.
Actual CPU/IRQ/PSG accelerated timer fixture PASS 796,204 checks,
12 oscillator transitions with exact 25,000-clock half-period and
200 actual timer ticks, exact silence before/after; not a physical
audio measurement. Existing native AV source fit includes
HDMI I2S and blitter; user confirms monitor supports HDMI audio,
physical Atlas16 audio test still pending.

M6 native developer monitor phase 1: opt-in `--monitor` implements
ASM / DISASM for single canonical Hack words directly on the guest,
plus MONITOR usage. 35,402 actual assembled cases / 4,330,095
instruction retirements checked, including all reserved and
noncanonical C encodings; linked shell 10 cases / 6,330 instructions.
Native text monitor ROM 13,146 words; integrated compact desktop,
cursor and BEEP with repository Liberation Mono font 28,608 words.
Physical FPGA, full program buffering/symbols/file save/SSH still open.
Native guarded RTL keyboard/console co-simulation is a separate gate.

M6 monitor program staging: PUT/LIST/MONLEN/MONCLR (+ LEN/CLR)
use an isolated 128-word buffer. Invalid syntax, range and corrupt
count do not write it; full buffer rejects append; logical clear
makes stale words inaccessible. Actual linked Hack oracle 103,173
retirements; actual synchronous ROM RTL CPU 155 commands, 6,820
comparisons, 102,201 retirements and 9,048 checked RAM writes,
no non-RAM reads. Combined compact desktop/cursor/BEEP/monitor
29,671 words (Liberation Mono). Full guarded keyboard/console
test is separately in progress; no real hardware access.

M6 native monitor full guarded HPS/C/RTL integration for the
single-word profile PASS: five real keyboard commands, native
console cells, 507,097 checks, 445,708 reads, 39,571 writes, no
sectors, immutable image and successful revoke. Buffer-only
protected keyboard/console fixture launched separately.
The actual header CLI is now tested as well as its Python helper.
With locally supplied FreeSans Regular the compact combined
desktop/cursor/BEEP/monitor profile is 29,660 words, deterministic.

Monitor Runtime 0.6: standalone offline HTML embeds the exact
native monitor ROM, with 854×480 text mode, fullscreen and program
count from guest RAM. Real Chromium browser passed ten commands,
including native ASM/DISASM, two PUT words, LIST/LEN/CLR, invalid
index, MOUNT and RUN API.ATX returning 42; 2× fullscreen, no external
requests or unmodeled writes. Older runtime 0.5/0.5.1 unchanged.

M6 monitor staging full guarded HPS/C/RTL PASS: PUT, LIST, LEN,
CLR and invalid index, 548,391 checks / 482,025 reads / 42,712
writes / 0 sectors, exact native glyph cells, immutable image and
revoke. Named-label profile adds 16 bounded classic-style names,
forward references and per-word fixups. Native CPU RTL 183
commands / 25,778 comparisons / 151,075 retirements, including
patching every one of 128 words. Full symbol exchange test separate.
Symbol Runtime 0.7 actual browser exercises 11 guest commands and
exports exactly two resolved words as a .hack text file; invalid
or unresolved buffers blocked. Older runtimes unchanged.

Exchange Runtime 0.8 adds bounded .hack import through native
PUTHEX. File checked in entirety; program/symbol buffer must be
empty, each keyboard command is verified, cancellation retains
confirmed words. Actual linked guest and synchronous RTL CPU
140 commands, 23,576 comparisons, 143,079 retirements, 14,313
guarded RAM writes PASS. Browser small import/export, malformed
input, nonempty guard and cancellation passed. 128-word browser
test separately running. No guest filesystem writes or hardware
execution. Combined FreeSans compact optional import profile
31,251 words, leaving 1,517 words in the 32K ROM.

Named-label protected HPS/C/RTL full keyboard/console exchange
now PASS, 608,173 checks / 534,380 reads / 47,141 writes / zero
sectors, immutable test image and revoke. This was the initial
symbol ROM (15,670 words, before eight-word usage-text change);
the symbol data path is unchanged in the latest build.

Exchange Runtime 0.8 maximum-size actual browser import now PASS:
all 128 words transferred via native keyboard PUTHEX, checked
in guest RAM and exported byte-exact. This long run used identical
input logic before final native-size canvas layout update; final
layout/small-file round trip also passed separately.

SDK 0.2: structured IF/ELSE/WHILE, signed and explicit C unsigned
word comparisons, dynamic PUTC and signed/unsigned decimal output
for BASIC/Python/C using the unchanged ATX2 ABI. New restricted
Jack-to-ATX2 front end (separate from the full Jack→VM compiler),
scalar locals, let/if/while/do/return and whitelisted OS intrinsics.
41 actual guest/RTL CPU cases PASS, 3,547,205 retired instructions.
Four-rectangle graphics loop from common SDK actual native
graphics/DDR/scanout RTL PASS: 11,931,624 checks, 204,960 clear
writes, 64 patch writes, 93,471 native reads, 1,444,541 video words,
8 VBlanks. Browser SDK package with immutable AtlasFS image
passed MOUNT and all four RUN programs using the existing
Exchange Runtime 0.8. Physical board acceptance still separate.
Full guarded native HPS text-control-flow RUN regression is running.

SDK 0.2 native compiled LOOPDEMO full guarded integrated HPS/C/RTL
RUN accepted: MOUNT, TYPE, RUN (12345 and return 42), DIR,
595,525 checks / 534,311 reads / 33,356 writes / 6 sectors;
2,262,009 real guarded DDR renderer word responses and 140,030
modeled native green lines. Exact native text, immutable image
and protected revoke; physical board still separate.

Native pointer report-review gate: offline parser now recognizes the
distinct 720p/48kHz AV and pointer revision. It checks the 172 expected
physical pins, scoped video/audio PLL lineage and waveforms, forwarded
video/MCLK/SCLK, four PVT timing summaries, same-report 32 DDR margins,
Qsys ABI-1.1 receipt and exact custom-source hashes. 28 synthetic cases
PASS (two nominal including rounded MHz, 26 defects rejected). No real
new Quartus report or board acceptance; no physical access approval.

## 2026-12-28 — M6n2d3b actual NE2000 output-view composition

Optional ENABLE_VIEWS binds real RX terminal, TX descriptor and
TX held byte to 70/80/88-bit coherent local view lanes. Five
transport drains and two actual NIC drains fence local reopen.
Actual 191,464 RTL checks, 12,591 word operations, 387 RX /
1,643 TX peer handshakes, three complete SRAM scans, 13,171
view operations and 1,634 consumed bytes; exact packet/IRQ,
passive releases, stale historical responses, each isolated
drain, same-edge guest STOP, all three held views, reset and
revoke/reopen passed. 11 injected binding defects rejected;
legacy 143,759 checks and 12 prior defects rejected unchanged.
Generic flattened memory shape unchanged, no SCC/latches.
No canonical address/CDC/HPS transport/ETH0 or real fit yet.

Combined compact AtlasOS ROM (pointer/cursor/BEEP/monitor incl
PUTHEX): exact FreeSans build 31,251 of 32,768 words, 1,517 free.
Assembled guest oracle PASS 1,729,805 retirements and 204,960
framebuffer comparisons, monitor stage preserved across desktop,
coherent cursor/close and BEEP timer wrap in same linked code.
Fallback Liberation Mono 31,262 words, 1,649,382 retirements
and same functional tests PASS. Exact FreeSans hex bytes match
the new full actual CPU/DDR/720p combined fixture input.
The integrated RTL run has started; full result remains pending.
No new physical test or programming permission.

Combined compact FreeSans 31,251-word ROM full actual native
CPU/DDR/720p test PASS: 44,025,010 checks, 8,266 boot writes,
204,960 clear and 160,064 draw writes, 317,219 protected DDR reads,
4,726,890 video words, 231 timer IRQs, exact full framebuffer,
128 cursor writes and 256 sprite responses, actual cursor pixels,
click/drag/disconnect, acknowledged TEXT and post-desktop native
PUTHEX/LIST/rejection. Protected revoke, simulation exit 0.
BEEP is linked in this ROM, separate isolated digital tests;
no physical fit, sound, USB or Ethernet acceptance.

M6n2d4a synchronous local NE2000 single-slot envelope
implemented and tested against five controlled peers. 1,624 RTL
checks, 13 deliberate mutations rejected, 286 synchronous FF
bits and no RAM/latch/combinational SCC in generic synthesis.
Full epoch/token/op/index response identity, selected-lane
ownership, passive exact word-result lookup, immutable held
responses and fault/revoke behavior. This is not yet bound
to the actual NIC/session guard and not a physical gateway.

M6n2d4b actual five-lane NE2000 local envelope composition PASS:
126,574 checks, 24,992 envelope operations, 1,585 keyed actual
verdicts, 1,514 immutable TX bytes and complete RX/FCS/SRAM scan.
Eight deliberately broken bindings reject. Envelope drain is
the eighth owner in actual session admission. Guest STOP defeats
actual consuming release, revoke retains pending TX ticket
until exact trusted abort; new session needs peer reset proof.
Generic synthesis retains original four synchronous memories.
No guest MMIO allocation, physical HPS transport/CDC or ETH0 yet.

M6n2d5a isolated coherent two-clock NE2000 mailbox PASS:
40,770 RTL checks and 1,554 completed transactions at six
clock ratios, including stopped clocks, full 183/186-bit
payloads, held responses, stop admission and coordinated
reset/loss. 12 functional and three structural faulty variants
rejected; generic 757 FF bits, four two-stage control chains,
two reset-release chains, exact bundled capture, no RAM/latches/SCC.
No real NIC CDC binding, actual supervisor drain crossing or
physical HPS timing/addresses yet.

M6n2d5b real two-clock NE2000 envelope/NIC PASS:
126,674 RTL checks, 24,984 full host operations, 1,585 keyed
verdicts, 1,514 TX bytes, one actual RX/FCS and full SRAM scan.
Normal stop requires four-phase admission/drain round trip;
held replies, stopped host clock, rapid start-stop block
premature readiness. Loss revokes NIC without resetting
pending TX ticket; exact abort, newer session, withdrawal of
old open and fresh peer-reset level transition enforced.
Ten deliberate functional defects rejected; generic supervisor
sync chains and original four synchronous memories verified.
No physical timing, real HPS adapter or live networking.

M6n2d5c full-profile CDC inventory and review-only TimeQuest
candidate: 375 exact registered cross-domain dependencies
(369 data plus six control), four release chains, no extra
cross-domain sequential inputs. Registered run launch replaces
combinational decode; unchanged full RTL test 126,674 checks,
10 functional variants rejected, five structural variants
rejected. Tcl fixture validates all endpoint identities and
clocks, both full bundle budgets, eight bad selections rejected.
No actual board QSF connection, target clock, fit or timing proof.

Technical textbook update, 28 Dec: sections 18.3.14c-e
teach the actual two-clock mailbox, complete bit fields,
four-phase run/ACK/drain, loss and fresh peer proof,
375 crossing inventory and candidate timing budget.
PDF 240 pages, 275 bookmarks, 494 links, 88 Mermaid
diagrams plus 10 other figures. Existing manuscript bytes
outside the insertion and front matter retained.

M6n2d6a: isolated trusted NIC-clock administrative endpoint,
separate from ordinary commands. Epoch and 64-bit monotonic
ID, immutable keyed replies, loss priority, stop/drain, registered
revoke/reset, independently qualified peer proof, exact retained
ticket abort, fresh OPEN and explicit RUN. 344 controlled-endpoint
checks, 14 deliberate defects rejected; generic synthesis clean.
No actual NIC binding or physical HPS adapter yet.

M6n2d6b actual optional supervised NE2000: separate trusted
NIC-clock administrative endpoint bound to real dual-clock
ordinary frontend. Held admin STATUS survives ordinary loss,
actual pending TX ticket requires fresh peer evidence and
exact abort, and normal stop/revoke waits for aggregate drain.
Separate asynchronous admin transport and physical HPS/ETH0
still open.

M6n2d6c1 independent admin CDC: 195 request/397 reply bits
over dedicated clock, coordinated system reset only. Local
loss forces low-valid rearm gap without discarding queued
command or accepted reply; epoch discovery through read-only
STALE response, no raw asynchronous state. 4,238 checks,
617 completed transactions, nine defects rejected. Actual
supervisor with controlled NIC; composed three-clock test next.

M6n2d6c2 actual optional three-clock NIC: independent admin,
ordinary and NIC clocks. Keyed admin snapshots survive normal
packet loss and halted admin clock, queued stale command
returns real STALE verdict, actual exact ticket abort and
fresh peer proof recover safely. 126,863 functional checks,
41 admin ops, six integration defects rejected, 961 data
bits and ten synchronizer chains verified generically.
Physical binding/clock inventory remains open.

M6n2d6d generic three-clock CDC inventory: exact 971 functional
registered crossings (961 bundled data + 10 control), separate
10 ordinary-reset sink entries from reset_q and loss through
mailbox_reset, six release chains and exact port ownership.
Nine structural defects rejected; review-only TimeQuest
candidate preflights all endpoints and three distinct clocks,
22 synthetic constraint calls and nine bad cases rejected.
No physical reset timing or actual STA yet.

M6n2d7a independent HPS loss candidate: actual existing Qsys
source routes hps_0.h2f_reset to DDR guard port_reset_active.
Reviewed primary Cyclone V reset documentation; this is loss
indication, not external peer drain/reset proof. Isolated NIC
loss monitor captures asynchronous source reset across stopped
clock, re-synchronizes it and registers combined service loss.
147 checks, 29 episodes against actual supervisor; six
behavioral and four structural defects rejected. Existing
supervisor/admin/actual three-clock NIC and Qsys source tests
pass. No board binding, generated reset ancestry or STA claim.

M6n2d7b FPGA-retained administration owner: source-clock
64-bit allocator, one immutable 195-bit command and 397-bit
response, full-key retirement, retained last snapshot after
retirement, fenced generation and full-lifetime token.
Does not replay on service loss; old offers, wrong keys and
reserved results fail closed. 3,121 comparisons, 265 wire
transactions against controlled endpoint; 19 defects rejected.
Generic synthesis passes. Actual admin CDC binding next;
unique external boot lifetime and protected physical ingress
are not yet provisioned.

M6n2d7c actual retained-owner three-clock NIC optional profile:
FPGA owner allocates all admin IDs and retains exact key/reply;
HPS candidate loss independently qualifies in NIC domain,
trusted a_clk ingress fence remains separate from peer proof.
127,009 functional checks, 42 real admin transactions, 306,247
wire comparisons, real ticket 3 survives loss and stale owner-
queued ABORT receives actual STALE. Exact ABORT then greater
session after fresh proof, old service cannot retire/replay.
Nine binding defects rejected, four synchronous packet memories
and prior 961 payload bits/ten synchronizers retained. No board
binding, physical ingress or external proof provider.

M6n2d7d generic retained-profile structural inventory:
971 functional crossings, two registered reset origins with
20 origin/sink entries, one raw shared-ARST capture, 55
nonclock/nonroot-reset primary port domains, 793 retained
owner bits in admin clock; all exact paths and masks reviewed.
18 structural mutants rejected. Nested review-only TimeQuest
candidate preflights owner/loss registers and prior exact
collections; 22 synthetic calls, 14 bad selections rejected.
Actual RTL regression unchanged; real STA and protected
HPS ingress not yet provided.

AtlasOS interactive app model/AtlasEdit (user priority):
separate draft ATX3 host reference, TEXT/GUI/BOTH entry profiles,
persistent private memory, event-scoped bounded execution and
transactional UI publication. Actual 2,016-byte BOTH AtlasEdit
bytecode uses shared model, 1,024-character editing, labels,
text view and GUI action widgets; two one-mode alternatives.
Python model and JS reference agree on 1,800 complete event
frames/errors/private memories; browser proved mode switch keeps
document/caret, editor and host TXT export work offline. Native
Hack+ interpreter and AtlasFS save not implemented yet.

M5-APP2a/b: first native ATX3 loader and bounded event core in
Hack assembly (isolated profile). Actual CPU RTL validated all
1,683 image cases (230 valid, 1,453 rejected), and 310 events
on 261 images (1,573,727 retired instructions incl loads).
Exact image copy, bounded state banks, event/profile validation,
arithmetic/locals/memory/stack/branch/budget and rollback proven.
Empty UI frame only: SYS36–38 explicitly unsupported. Actual
AtlasEdit remains host-only until typed UI services/rendering;
no combined ROM or physical fit change. See native spec.

M5-APP2c: genuine native ATX3 typed UI/AtlasEdit, isolated ROM.
All 591 CPU-RTL events across 300 images (15,164,199 instructions),
including actual unmodified editor TEXT/GUI/BOTH bytecode. Full
copied label/textview/button frames and prior-frame ACTION
authorization verified, rollback and maximum 3,504 character words.
Native browser CPU simulator passed 1,800 exact oracle events
(99,609,219 actual Hack instructions) and Chromium editor test.
Default combined ROM unchanged; native renderer/integration next.
Actual ROM audit: 31,251/32,768 existing, new core 2,101, naive
append exceeds by 584 even before renderer. Common widget code
must be ROM-resident; protected app data memory layout to reconcile.

M8-BASIC-APP03 / M9 programming preview: actual BASIC App dialect
PC crosscompiler, APP TEXT/GUI/BOTH with persistent handlers,
checked DIM scalars/arrays, IF/WHILE/FOR, modular multiplication/
bitwise expressions, number/string labels, text views, buttons.
41 compiled native Hack event cases / 26 images, CPU RTL
6,444,390 retires incl loads, exact state/frame; valid examples
COUNTER, BUFFER, ARITH. No combined ROM change.
Native-command offline runner accepts compiled ATX3 local files.
Programming editor preview: native document/caret/key handling,
host language setup JSON, five language lexers, source import/export,
automatic BASIC/Python and C/Jack indent rules. Actual extracted
SDK end-to-end typed source, exported, compiled, loaded in TEXT/GUI.
Main technical PDF updated: 254 pages, 92 diagrams, chapter
17.10 reference; unchanged personal front matter. Native ROM
renderer, integrated lexer/IDE, AtlasFS save and On-Target compiler
still open; no complete GFA compatibility claim.

M5-APP2d1: optional compact cursor literal upload saves 641 ROM
words (combined exact 31,251 -> 30,610); 131 assembled legacy/
compact equivalence cases incl all readback fault positions,
actual pointer shell PASS; default build byte-identical.
Full compact cursor RTL run pending; not hardware release.

M5-APP2d2 / M5-APP3a: optional cursor, scene and static-shell
compression reduces combined ROM from 31,251 to 24,750 words
(default unchanged). Banked ATX3 candidate isolated ROM 2,249
words, leaving 5,769 combined budget before renderer/launcher.
Banked application state/frame transactions passed 637 native
oracle events and synchronous CPU/bridge/window RTL with 59
events. No combined app launcher or hardware release yet.

M5-APP3b: native TEXT renderer candidate verified actual AtlasEdit
and Atlas BASIC frames through Hack CPU, bank window, text MMIO
and native 720p dual-bank text plane. 10 complete frames, 108,120
exact cell comparisons. 881 ROM words; 4,888 arithmetic combined
words remain. Not yet linked into shell; no physical board release.

M5-APP3c opt-in native TEXT RUN candidate linked: 18 actual Hack
cases including genuine editor/BASIC, verified file parser, corrupt
file rejection, ESC/console restore and legacy ATX1. Full compact
desktop profile links at 28,430 words (4,338 free); combined runtime
and physical acceptance still open. GUI lifecycle not yet complete.

M5-APP3d: opt-in ROM-resident GUI frame renderer, protected AFN1
font resource, FONT/RUNGUI commands, coherent pointer/button ACTION,
F1 dual-mode transition and ESC shell restoration. Full linked
31,468 words, 1,300 free; exact actual ROM browser and extracted
SDK 0.4 tested, including own compiled BOTH application from a
separate verified disk. No on-target compiler/native IDE or
physical acceptance. Text full-top RTL run in progress, first
five complete frames checked at this checkpoint.

## 2026-12-28 — M5-APP3c RTL / M6n protected relative MMIO
The previously long-running compact native TEXT application test
finished: 44,743,691 actual RTL checks, eight full frames (57,664
cell checks), 1,060 restore checks, 26 sectors, 24,649 app reads,
18,900 app writes, 382 timer IRQs, 10,283,458 retired instructions,
21 commits. Real 28,430-word ROM, MOUNT/RUN, editor/counter, malformed
and legacy application handling, checksum failure, and shell restore.
The separate 31,468-word native GUI full RTL test is underway:
actual MOUNT and FONT resource load observed, later frame/input and
restore results pending. No new physical board acceptance.

NE2000: two isolated protected register adapters and their actual
retained three-clock NIC composition pass functional simulation:
admin 17,089; actual admin+NIC 132,079; packet 8,905; dual actual
NIC 228,753 comparisons. Separate protected leases and clock domains,
coherent readout, exact ownership/retirement, held reply delays STOP,
loss is ambiguous (no invented ACK), trusted greater-session recovery.
Generic synthesis and mutation results recorded in TEST_REPORT.
No physical bridge, authorized HPS provisioning, ETH0 packet send
or actual Ethernet acceptance. Need portable transport-service
driver, real clock-domain provisioning and measured idle budget,
bridge integration, then safe physical validation. SDK 0.4 test
checklist remains the user-facing consolidated package.

## 2026-12-28 — M8-BASIC-NATIVE1
First directly executed BASIC source interpreter foundation (isolated
actual classic Hack CPU RTL); expression, line and batch runner.
26 A–Z variables, case insensitive, numeric assignments/PRINT/EXIT,
comments, decimal, unary minus and parentheses, + - * with 16-bit
wrap. Bounded source 2048 ASCII words, 256 lines, 128 chars per line,
64 numeric output words, no partial visible output on failure.
353 expression cases (830,894 retires), 516 sequential lines
(501,636), 23 programs (271,459), guarded real CPU accesses PASS.
1179 words including test trampoline. Private work area overlaps
existing filesystem staging; not yet linked or a complete native
language/app compiler. Source-level comparisons/conditions/loops,
strings, longer names, filesystem load, console formatting, editor
integration and verified combined ROM placement remain. ATX3 app
crosscompiler SDK 0.4 remains testable and unchanged.

M8-BASIC-NATIVE1b isolated numeric condition engine tested in real
Hack CPU RTL, 1,813 comparisons/truth/error cases. Signed ordering
across -32768/32767 safe, restore source length and no variable or
source mutation. Next integrate structured IF/ELSE/ENDIF and
WHILE/WEND with verified source index and execution budget.

## 2026-12-28 — M5-APP3d GUI full RTL acceptance / M8-BASIC-NATIVE2
Actual 31,468-word GUI profile full RTL completed: PASS 55,680,602
checks, two complete GUI frames (409,920 framebuffer word comparisons),
636 console restore checks, 16 sectors, 10,779 app reads, 5,971 app
writes, 416 timer IRQs, 11,266,068 retires, seven commits. Real FONT,
RUNGUI, button click, ESC restoration and guarded DDR. Not physical.
This is the previously published original GUI profile, not yet
the new 32,079-word union on full top RTL.

Native BASIC structured pre-pass + IF/ELSE/ENDIF, WHILE/WEND,
signed conditions, strict budget and error line passed 105 programs,
2,222,980 actual Hack CPU RTL retires, 7,049 indexed words checked.
Native BASIC file command in TEXT shell uses verified AtlasFS source,
signed decimal output, zero partial result on failure. 17 linked
TEXT cases, 1,793,952 actual Hack steps; combined GUI+BASIC 17 cases,
1,803,104, retains legacy RUN and native TEXT app. Full isolated TEXT
profile RTL fixture launched, final acceptance pending. Union ROM
32,079 words, 689 free: compact checked banner saved 797 (75,254
actual cold boot checks), ROM-owned scene table saved 1,248 (exact
A/B raster and failure paths), folded matchers saved 724 (354
dispatch comparisons, original buffer preserved). Independent
offline browser: native BASIC outputs and failure plus full actual
GUI/TEXT app frames, F1, mouse, editor and ESC; full new union
hardware timing/RTL acceptance still open. Source BASIC numeric
batch and PC BASIC app crosscompiler remain explicitly distinct.

SDK 0.5 / Runtime 0.11 consolidated PC package verified extracted:
own native numeric BASIC source and compiled BOTH app in same custom
image, MOUNT/FONT/RUNGUI/F1/ESC, BEEP/monitor, no external traffic.
Book 265 pages. This is a new functional testable step; no FPGA
programming file or claim of 1.0 completion. New exact union full top
fixture launched; original TEXT BASIC top fixture already mounted.

M7-EDIT-LEX1 isolated native setup foundation (not editor integration):
ASW1 configured five-profile identifier classes and ASCII fold,
ASC1 quantized TEXT/RGB332 theme. Actual WORD_CLASS CPU RTL 1,270
cases, 19,372,585 retires; actual theme validator 41 cases, 6,205
retires; editable JSON word/extension/color tests. Full lexer,
immutable configuration load and application color/indent services
still required. Current SDK0.5 remains unchanged; no new user test.

## 2026-12-28 — M7-EDIT-LEX2 / INDENT1
Restored local checkout from verified cumulative private bundle after
cloud workspace interruption; public branch and main verified unchanged.
Two previous long full-top native BASIC runs were interrupted; partial
TEXT source output evidence retained (13,380,675 checks), no final
PASS. Exact new union full top restarted. Independent native document
lexer + indent + extension selection now implemented, actual CPU RTL
69/98/82 chained/59 tests, full JS reference class and plan comparison,
all five profiles and edited JSON. Data-only ASL1/ASI1/ASE1 validated,
no editor rendering or file write binding yet. ROM isolated routines
need budget/ownership work. SDK0.5 remains delivered and unchanged.

## 2026-12-28 — M7-EDIT-SETUP1
Protected native ASP1 loader and stage validated on actual CPU RTL:
38 load cases, six complete profile chains and 16 stage attempts,
exact stage data/class/indent checks and injected failure rollback.
Editable JSON compiles to six ASP1 files and ASE1 manifest. Isolated
service image is 4,271 words including fixture trampoline; this
does not fit current 689-word resident margin. Native editor
rendering, real file-service binding, RAM ownership, and shared
resident ROM compaction remain open. No new user test package.

M7-ROM2 compact candidate: exact used scene table bulk-clear and
shared cursor packed-color constant stubs recover 653 resident ROM
words (32,079 -> 31,426; margin 1,342). Unchanged scene raster,
204,960 exact words for each back surface, poisoned re-entry and
three failure paths; 131 cursor cases preserve readback/write order
and fault behavior. Combined BASIC shell host fixture PASS 17 cases.
SDK0.5 distributed image remains unchanged; compact candidate still
needs new full-top RTL evidence.

## 2026-12-28 — M7-ROM3 / M8-BASIC-NATIVE2 RAM ownership
Compact monitor exact mnemonic codec, packed static shell responses,
text-run desktop and shared hex formatter reduce the complete
BASIC+GUI candidate to 28,282 words (4,486 spare), no features
removed. The previous 32,079-word SDK0.5 image remains historic.
BASIC formerly overlapped the mounted directory cache; reproduced
and repaired by 256..4095 exclusive source/index placement, with AFN1
persistent metadata saved/restored. Full isolated CPU RTL passed
105 structured programs and 7,049 index words; linked shell 19 cases.
SDK0.5.1 exact extracted embedded Node CPU/device integration passed
128-entry directory + MORE after 206-line BASIC, preserved loaded
font, monitor, custom BOTH app GUI/F1/ESC, complete static raster.
Browser UI retest blocked by missing Chromium executable; official
Playwright browser download was unavailable. No new board test.
M7-EDIT-SETUP2 shared validation and operator ranges now 3,888 isolated
ROM words, exact tests pass. Resident editor mapping and binding still
open. Prior 32,079-word full-top run source+font+GUI frame1 verified,
remaining frame/exit pending; compact image needs separate full top.
Technical book Markdown updated; previous 265-page PDF retained
because browser renderer dependencies are unavailable in this workspace.

## 2026-12-28 — M7-EDIT-RESIDENT1 and prior union full-top PASS
Experimental complete 32,657-word resident ROM (111 free) links
all six editor language services with explicit non-overlapping
ownership. Actual full-ROM CPU RTL fixture PASS six profiles,
20 stage attempts, 91,728 checks; real functional guest SETUP
command verifies AtlasFS bytes, two profile loads, corrupt
header/checksum rollback and unchanged DIR cache. No app renderer
syntax/indent binding yet; standard SDK0.5.1 remains 28,282 words.
Prior 32,079-word integrated BASIC/GUI full-top actual RTL PASS
69,326,997 checks, two frames, 409,920 cell checks, 1,696 restore
checks, 24 sectors, 10,779 app reads/5,971 writes,549 timer IRQs,
14,598,233 retirements,15 commits. This is the previous image,
not the relocated SDK0.5.1. New 28,282-word compact full-top test
launched with exact BASIC directory cache guard.

## 2026-12-28 — M7-EDIT-COLOR1 / M7-EDIT-ENTER1
Experimental linked BASIC/GUI/editor ROM now 32,676 words (92 spare).
Conservative local peephole compaction recovers 385 words before
adding actual TEXT/GUI syntax and smart Enter. Syntax colors come
from the verified resident configuration and exact EDIT.ATX identity;
other applications and unconfigured editor remain plain. Smart Enter
uses the resident lexical prefix/indent plan and single atomic
document mutation in opt-in editor bytecode. Native functional
guest tests: all six profile chain CPU RTL 91,728 checks; actual
syntax renderer 17,952,058 cycles; 36 exact document states across
five languages and view switches, 81,897,897 cycles; read-only disk.
Standard SDK0.5.1 remains separately qualified. Automatic document
filename selection, native open/save, real full-top and board
acceptance, and more ROM capacity remain open.

## 2026-12-28 — M7-EDIT-NEW1 / SDK 0.6 candidate
Actual native NEW NAME automatically selects a configured language
using verified EDITOR.ASE and L0..L5.ASP; wrong-profile, truncated
manifest and missing-resource cases reject without starting app.
Manual SETUP still works. NEW is a blank unsaved editor, not opening
or saving files. Private-RAM compare chains and exact ATX3 push-tail
compaction recover another 308 words; integrated ROM 32,626 words
(142 free). All prior native color/indent and resident CPU RTL tests
rerun, 91,728 guarded checks. SDK0.6 exact archive, 82 entries:
resource rebuild byte-identical, embedded ROM+disk tested with
BASIC/Python NEW, syntax, TEXT/GUI roundtrip and prior BASIC/GUI/
monitor/128-entry directory regression. No browser DOM or board
qualification. SDK0.5.1 remains conservative comparison baseline.

## 2026-12-28 — M8-BASIC-DIV1
Optional native BASIC signed integer division now executes in the
guest ROM, truncates toward zero, shares multiplication precedence,
and reports division by zero as status 8 without emitting partial
program output. Classic two's-complement wrap preserves -32768/-1
as -32768. Actual CPU RTL PASS 623 expression cases, 1,296,972
retirements; real linked native BASIC shell plus editor PASS
7,607,193 functional cycles. Full editor union 32,723 words (45
spare). Stable SDK0.5.1/0.6 builds are unchanged; opt-in division
is a separate candidate, not another user package yet.

## 2026-12-29 — M7-EDIT-EXPORT1 / M8-BASIC-APP4 / SDK 0.7
Native editor TEXT/GUI source can now be downloaded on explicit PC
button click, using matching committed state+frame and exact
bundled executable bytes. No guest disk writes, no open existing
document, no host execution. BASIC App 0.4 adds signed truncating
division and explicit positive/negative frozen STEP, with safe
signed bound/overflow handling and atomic zero-operand faults.
Actual CPU RTL 37 compiled images/58 events, 8,979,881 retires.
SDK0.7 includes native numeric division, CALC.BAS/ATX, DIVDEMO and
DIVZERO, source export and a nine-page German programming manual.
Exact archive 89 entries; real guest in packed runtime writes source
via validated explicit download, PC packs or compiles source, same
guest runs resulting own BASIC and ATX3 apps. Verified old 128-entry
directory/app regression, core-only HTML click harness, 32,723 ROM
words. No real Chromium DOM or FPGA qualification.

## 2026-12-29 — M7-ROM5 / M8-BASIC-UNPACK / M7-EDIT-OPEN1
Optional lossless 3-letter shell prefix dispatch and native BASIC
structural token packing recover 312 + 163 ROM words from the
32,723-word candidate. CPU RTL PASS 2367 shell inputs/56,808 source
word checks; BASIC control CPU RTL PASS 105 programs/7,049 index words.
Native read-only OPEN now loads a verified ASCII/LF or CRLF source
into private seed bank 217, normalizes CRLF, rejects other control
characters, oversize/missing file, corrupt setup or inappropriate
old editor. START-only opt-in SYS41 copies once and validates seed
checksum before frame publication; no guest file writes. Exact
guest test includes 1024-character document, TEXT/GUI edit, NEW
isolation, seed select/corruption fault, and ~2011-byte BASIC.
Actual CPU RTL guarded OPEN 9 cases/92,296 retires/2,060 exact seed
checks, including select/restore fault. Combined candidate 32,623
words (145 free); SDK0.7 still previous image.
Discovered existing packed source overlap at RAM4481/4703..4707
when input exceeded ~770 bytes; opt-in safe unpack postpones source
length store and relocates scratch to 9921..9925, exact long source
PASS. Current delivered SDK0.7 is not fixed; next user package
must include safe unpack.
Prior compact SDK0.5.1 actual full-top RTL completed:
69,384,763 checks, two frames, 409,920 cell checks, 1,696 restore
checks, 24 sectors, 14,611,427 retires, 549 timer IRQs, 15 commits.
New 32,411-word editor-union test launched, not yet complete.

## 2026-12-29 — SDK0.8 / M7-EDIT-OPEN2
SDK0.8 runtime 0.14, read-only OPEN and exact seeded-editor
export integrated, nonoverlapping native BASIC unpack enabled.
Packaged examples COUNT/CALC/EXAMPLE.PY and LONG.BAS 2011 bytes.
Exact archive 91 entries; setup bytes rebuilt; actual packaged
guest OPEN CRLF, edit/close/reopen, maximum-length guard, missing
file, LONG.BAS, native division, app CALC plus legacy regression
all passed. Actual UI-script adapter opens COUNT.BAS and exports
identical committed document in both modes. Actual exported source
compiles/runs from fresh read-only disk. Updated nine-page German
manual included; real browser DOM/FPGA qualification still open.
This supersedes SDK0.7 for long BASIC sources. 32623 ROM words.

## 2026-12-29 — M9-COPY1
Host-only immutable AtlasFS copy constructor and opt-in native
editor PC image-download button now verified. Existing mounted image
and guest memory unchanged; explicit replacement applies only to
a freshly built copy, strict full v1 validation and file preservation.
Python CLI copy also creates a fresh regular image via exclusive
atomic link after sync; refused duplicates/device/symlink, no
overwrite, injected pre-/post-publication failure distinguished.
Actual guest UI adapter generated exact Python-reference new and
replacement images. No guest write service or physical media writes.
Not yet included in SDK0.8; next package candidate.

## 2026-12-29 — M6n2d9a portable host driver

C11 relative packet/admin codec and explicit owner protocol verified
against actual clocked packet and admin adapters (retained admin
owner, controlled wire counterpart), including uncertain final bus
reply, fresh capture, exact ACK/retire, stale generation and wrong
echo/session. 8,770 standalone checks; 633 packet co-sim checks
(157 reads/71 writes), 839 admin co-sim (271 reads/73 writes).
No live MMIO, Ethernet, lease or external proof provisioning; direct
C-to-complete NIC and physical authorization still open.

## 2026-12-29 — M6n2d9b actual NIC host integration

Production C driver against complete dual-MMIO three-clock NIC
RTL passed 185,191 assertions, 52,206 relative reads, 25,212
writes, 12 actual admin commands, one RX frame/guest FCS and
60 actual TX snapshot bytes despite guest live RAM overwrite.
STOP waits on retained ordinary result; actual simulated HPS
reset leaves ambiguous LOST owner, same session refuses recovery,
greater accepted session recovers without synthesizing ACK.
Controlled trusted lease/proof fixture only. Physical address
mapping, independent trusted HPS service, frame backend, CDC STA
and actual Ethernet verification remain open.

## 2026-12-29 — SDK0.9 / M9-COPY2

Runtime 0.15 includes explicit new immutable image export from
native editor. Exact 92-entry ZIP, SHA256SUMS, actual guest/UI
script adapter and Python independent copy reference passed.
New and replaced image mounted in fresh guest, BASIC and OPEN
executed exact copied source; original remained missing/new
source and otherwise unchanged. CLI generated identical copy.
ROM and sample disk unchanged from 0.8; prior native BASIC,
editor, font, GUI and long source regression pass. Ten-page
German BASIC manual includes safe image copy and exact execution
workflow, all pages rendered/reviewed. Still no guest writable
storage, real browser test or full board acceptance.

## 2026-12-29 — SDK0.10 / M8-BASIC-FOR1 / PRINT1

Opt-in foreground-tail merge retains baseline functionality:
32623 -> 31807 ROM words before features. Native FOR/NEXT with
frozen signed inclusive bound/STEP (+1, negative, zero status 9,
no wrap), and literal PRINT with quote escaping/empty line,
tagged transaction output and no partial error output. Full
union ROM 32572 words, 196 free. 340 actual CPU RTL programs,
6,420,080 retires, 1,395,516 guarded reads, 633,589 guarded
writes, 7,049 legacy index words. Exact SDK0.10 98-file ZIP:
real guest sample transcript, editor FOR/NEXT syntax and
TEXT/GUI switch, new source copy and remount/execute, previous
native/APP examples and SDK0.9 regression all PASS. Eleven-page
German BASIC manual includes new source example; rendered pages
reviewed. No native dynamic strings/INPUT/application compiler,
real browser or full FPGA acceptance. Optional full-top tail-only
test reached native BASIC transcript (13,383,329 checks) and
continues; full FOR profile launched, no final full-top claim.

## 2026-12-29 — M10-PAYLOAD1 offline SDK boot payload

Exact SDK0.10 ZIP -> validated ROM literal and matching AtlasFS
disk -> little-endian 32572-word ROM and deterministic C header.
SDK SHA pinned for this candidate; ROM LE SHA256
177c0fdd9c932e63fdfe3cdfd8d2d8528e594f150644cb0213d439f606352fc9,
84-sector disk SHA256
cfb0aac85ae5dea61d2ed759dca3bdf816e3f421ac79babaaad41d30103d1238.
No new physical register/driver authorization. Bounded regular
ZIP read, no symlinks/extraction, all payload digests, matching
embedded/standalone disk. Exact existing protected C loader
compiles on host (ARM branch syntax only); non-ARM fails before
MMIO. Actual C loader with controlled full-profile callback:
456415 checks, every expected word transferred; deliberate final
staged-data echo corruption prevented RUN, retained reservation.
Not physical ROM readback. Prepared offline payload only; no
.SOF/.RBF, no SD or HPS writes.

## 2026-12-29 — SDK0.11 / M9-WRITER1/PRINT1 candidate

AtlasWriter 0.1 is a native BOTH app sharing AtlasEdit's document
and event engine, with WOPEN, 56-column plain TEXT/GUI view and a
verified explicit PC text/image-copy/A4-PDF export. Actual exact-ROM
seed checks and CPU-RTL event tests passed. Exact packaged guest
tested opening, mode switch, failed open, preserving existing
editor, remounting and reopening a new image. Print layout verified
against native AFN1 framebuffer (excluding caret), with independent
Python PDF byte comparison. 32728 ROM words; 40 free. SDK0.11 has
106 files, both German manuals and a combined checklist. No rich-text
or paginated on-screen view, physical printer, real browser or full
FPGA qualification yet.

M10-PAYLOAD2: exact delivered SDK0.11 ROM (32728 words, LE SHA256
85e243ecf673d49954d29361976040827ed84c428e678d185e2e5e64bd6617b1)
and 92-sector disk (SHA256
1d005da82c1f3b78ed1f0c8e951431c92f7f93b70df59fb37acbff3c03d8857d)
now bound in offline candidate. Exact production C loader mock
458287 checks; corruption in final staged echo prevented RUN.
SDK0.10 also requalified; mixed/unknown profiles rejected.
No board access.

## 2026-12-29 — M10-ROMBANK1/2 isolated instruction-overlay candidate

SDK0.11 remains the delivered flat ROM. Its programming workflow
has now been tested in real Chromium: native BASIC typed in the
editor, auto-indentation, F1/arrow focus, explicit immutable copy,
file chooser remount, native source output 2/4/6 and result 3.
Exact SDK C/Python/Jack compilers each produced a program yielding
42 in the real guest. All five filename profiles (BASIC, Python,
C, Jack, Hack ASM) and their colors/indent tested with actual key
events; edited JSON C keyword and indent size 2 compiled and
loaded as native data resources in a new image. No external
requests, original images unchanged.

Separate ROM candidate: fixed common 24K words + four selectable
8K instruction pages, initial 2 used. Isolated verified held
loader/readback and precise IRQ tests passed (762205 checks);
linked far gates and missing-page trap passed 245922 checks.
Exact flat ROM reproduced then partitioned, 23 common D-preserving
gates redirect 43 static branches. Common 24379 (197 free);
editor 4876 and BASIC 3847, 7661 free in used pages; additional
two pages not yet used. Actual 340 native BASIC programs on
synchronous CPU/overlay RTL: 6364947 retires, 7049 index words.
All current guest workflows passed in functional banked model.
Generic synthesis inferred one dual-port 57344×16 memory.
No new physical address, HPS loader, Quartus fit or board claim.
The two-page functional model also passed the real Chromium
programming and Writer workflows. It is not a physical board
image, and the original SDK remains the test kit.

## 2026-12-29 — SDK0.12 banked functional preview / usability
Native command history (8 × 24), desktop launcher for Editor/Writer/
Calc, explicit emulator ATLAS.CONF automount and startup ATLAS.FNT,
Writer Sans/Mono/Serif toolbar and glyph-row merging implemented.
Actual Chromium and native guest model tests passed. 115 checked
archive members; 28.5% fewer retired instructions in the same 52-sample
Writer workload (53,434,279 to 38,189,985). Exact 4 × 921,600 host
raster pixel comparisons passed. New candidate common 24,495 words,
81 free; 6,948 free across the two overlay pages. SDK0.12 is the
PC-only preview; SDK0.11 remains the separate flat hardware base.
M10 physical integration, durable filesystem and WRITER.CONF open.
See Spec/atlas_sdk12_desktop_v1.md.

M10-ROMBANK3 (post SDK0.12): moved full native monitor into third
instruction overlay. Common space recovered 81 -> 2821 free words.
Exact linked guest regression, real synchronous CPU+overlay RTL
BASIC 340 fixtures, monitor 323 commands with 49354 comparisons
and 680678 retirements, 147456 loader checks per run. No board
test or new user release; existing SDK0.12 remains valid.

## 2026-12-29 — SDK0.13 native programming preview
Native DIM arrays A..Z (1..32 elements, zero-based; count convention
matches App BASIC), independent string variables A$..Z$ and LEN,
checked nested subscript expressions and immutable literal snapshots.
BASIC "test from editor" uses an isolated second real functional
Hack+ guest, one-file image in memory, native MOUNT/BASIC commands,
full guest console transcript; main editor/source/caret/mode and
original disk unchanged. TEXT/GUI, error, abort and disabled
non-BASIC profiles tested in actual Chromium. LEN native highlight
from JSON-derived BASIC/L1 ASP1; other profiles unchanged.
467 exact synchronous CPU/overlay RTL programs passed (8459589
retires). Actual native files, old guest UI, monitor, font errors,
invalid config, copy/sidecar 64-line output passed. SDK0.13 archive
126 byte-checked members, 15-page BASIC manual, 280-page technical
book. PC-only preview, no hardware programming or physical writes.

M10-ROMBANK4: optional logical atlas16_top overlay fetch, explicit
held loader and retirement selector, common-only IRQ and fault trap.
Actual full top linked 3-page probe passed 624548 checks, 33606 retires,
2 real IRQ returns, 7 selector attempts; default flat boot hold and
IRQ regressions pass. Canonical physical HPS/MMIO mapping not assigned,
production default flat; no FPGA fit or board claim.

M10-ROMBANK4 exact SDK0.13 native TEXT logical guest passed:
29465163 checks, 9333059 retires, 79 bank selector writes, 332 IRQs,
31 sectors, 315249 guarded DDR reads and 10269 writes. Native boot,
MOUNT, exact font, integer arrays/strings, atomic failures and monitor
fixup on actual core/overlay/720p renderer; no physical access.

M10-ROMBANK5: ATO1 logical same-clock typed protocol and full actual
instruction-memory SHA256 over verified readback. One outstanding
request; volatile epoch, exact sequence, hold/commit/acknowledged RUN,
lease loss revokes/discards. Independently pinned immutable image and
actual readback host hash. SHA engine 7145 checks, 15 messages and 108
blocks. Actual typed store 3342943 checks, 557136 responses, 245759
verified words across 1..4 extents and corruption/lease/reset cases.
Python host client to actual logical Atlas16 RTL: 344084 typed
requests, 3 confirmed lease revocations and one detected unconfirmed
revocation, exact 101/202/303 bank
signatures and genuine timer IRQ/return. Exact SDK0.13 typed full
native TEXT with protected synthetic DDR: 30766862 checks, 9506881
retires, 79 selectors, 332 IRQs, 31 sectors, 328509 reads/10269 writes,
native font/BASIC/monitor and lease revocation pass. No physical HPS
mapping, CDC, synthesis, timing, board programming or new hardware ZIP.

M10-ROMBANK5 additional exact SDK0.13 GUI/PSG logical full-top run:
86457538 checks, 14511859 retirements, 3 bank selections, 532 real
timer IRQs, 488641 guarded DDR reads/373232 writes. All 204960
logical RGB332 framebuffer words, all 921600 active 720p HDMI-path
pixels, 128 cursor tile writes, actual pointer close to TEXT, then
400 real 1-kHz signed stereo PSG transitions (200 ms, silent stop)
passed. Graphic source remains 854x480 scaled to 720p, not native
1280x720 framebuffer. PCM mix output only; physical HDMI I2S,
actual board timing and desktop app integration remain open.

M10-ROMBANK6 ATB1 relative 32-bit register interface on real ATO1
store, complete staged fields, atomic submit, exact response-identity
ACK, lease flush and no physical access. True pinned Python host
client via relative registers on the actual native logical top:
1330486 reads, 1572941 writes, 98308 acknowledgements, exact native
bank signatures 101/202/303 and real IRQ/return. Corrupted response
identity detected before ACK, lease revoked. No Qsys/CDC/physical
mapping or Quartus/board claim; default QSF unchanged.
ATB1 enhanced direct test: 4327928 checks, 131081 typed replies,
1312959 relative reads and 2097349 writes, two complete one-page
images; loss during pending request and coincident with matching RUN
ACK fails closed. No absolute address or hardware binding.

SDK0.14 native string operations: ASC and LEFT$/RIGHT$/MID$ exact
immutable slices, ordinary numeric arguments, decoded quote-pair
boundaries, per-program atomic errors. 273 functional programs/
4477386 actual Hack steps; 543 exact synchronous CPU/overlay RTL
programs/9558382 retirements. Actual Chromium console and direct
TEXT+GUI editor, highlighting, errors, old editor/cancel and desktop
history/Writer fonts/PDF regression pass. Common 21755 words, active
pages 5589/5322/2886, 10779 words free across pages. Exact SDK13
image/disk reproduced unchanged. New PC-only SDK, no physical release.
SDK0.14 actual logical native TEXT full-top ATO1 guest also passes:
35932799 checks, 11173529 retires, 107 bank selections, 399 timer
IRQs, 39 read-only sectors, 381549 protected DDR reads/10269 writes.
SLICE.BAS result 65, SLERR.BAS error10/line3, verified native outputs
and prior font/BASIC/monitor; trusted lease revoked. No physical test.

SDK0.15: native string conditions in IF/WHILE, literal or assigned
variable, exact decoded case-sensitive ASCII ordering, mixed type
error2, undef4, quote-aware comparator. 377 functional programs/
5979670 actual Hack steps; 647 exact synchronous CPU/overlay RTL
programs/11124961 retirements. Page1 5843 (+521), common 21755, pages
5589/5843/2886. Prior exact SDK14 image/disk unchanged, no physical
programmer file.
Exact native top via protected ATO1: 42388867 checks, 13256954
retires, 140 bank switches, 482 IRQs, 47 read-only sectors,
447849 DDR reads/10269 writes. CMP.BAS returns 15, CMPERR.BAS
syntax2/line3. Chromium direct TEXT and GUI editor and console
passed, prior SDK editor/desktop/Writer regressions passed.

SDK0.16 cooperative native INPUT single signed scalar: status12
suspension, state19 and native text commit, keyboard events,
strict numeric conversion and retry, backspace, Escape status11.
Actual Chromium shell and direct TEXT/GUI passed, source/caret/disk
unchanged. Isolated native 277 decimal fixtures/171325 Hack steps,
377 prior fixtures/5991188 steps. Isolated CPU RTL 60681
steps; exact synchronous overlay 647 prior programs/11141777
retires. Common 21793, pages 5589/6399/2886, free9702.
PC preview only.
Final exact native TEXT top via protected ATO1: 82435934 checks,
26177461 retires, 38339 bank switches, 999 IRQs, 72 read-only sectors,
858909 DDR reads/10269 writes. Native prompt publication, retry,
backspace, result42, cancellation and atomic post-input error all
passed, protected lease revoked. Browser fast typing queued via HAL
and tested; previous SDK15 ROM/disk/HTML byte-identical.

SDK0.17 candidate literal INPUT label, native parser/immutable
descriptor, native console prompt repeat. Isolated native 142787
steps and previous 277 decimal/377 functional tests; isolated
CPU RTL 96784 steps; exact linked regressions 647 programs,
11141777 retires. Actual browser shell and TEXT/GUI direct prompt
tests passed. Common 21793, pages 5589/6611/2886, free9490.
SDK0.17 focused exact native TEXT top via ATO1 passed 52732741
checks, 16594300 retires, 29184 bank switches, 616 IRQs, 32 sectors,
553929 DDR reads/10269 writes. Label quote/retry result42, malformed
label status2/line2, plain INPUT result42, monitor and revoked lease.
647 exact linked regressions and previous browser features passed.
PC preview only.

SDK0.18 candidate native signed MOD; 152 new functional tests,
965106 Hack steps; 377 prior functional/5991918 steps; isolated
CPU RTL 141284 steps. Exact synchronous linked 799 programs,
12105416 retires. Actual browser shell and TEXT/GUI direct test
including MOD keyword and zero-divisor atomicity passed.
Common 21793, pages 5589/6737/2886, free9364.
SDK0.18 focused exact native TEXT top via ATO1: 57899175 checks,
18260949 retirements, 29178 bank switches, 682 IRQs, 42 read-only
sectors, 606969 DDR reads/10269 writes. MOD staged results exact,
zero status8/line2, prior native INPUT/plain/prompt and monitor,
protected lease revoked; no board claim. Predecessor SDK17 ROM/
disk/HTML reproduced byte-identically.

SDK0.19 candidate native string INPUT: text/numeric type, 32
ASCII input, 212 raw-word immutable arena, quote pair encoding,
aliases/slices and buffered PRINT snapshots. Native isolated
177180 Hack steps; 799 exact linked regressions/12110908 retires.
Actual Chromium shell and direct TEXT/GUI, capacity/cancel,
overlong retry and immutable originals passed.
Common 21793, pages 5589/7053/2886, free9048.
SDK0.19 focused exact native TEXT top passed 64356285 checks,
20344308 retires, 40921 bank switches, 766 IRQs, 37 sectors,
673269 DDR reads/10269 writes. Source snapshots, empty/cancel,
numeric INPUT, monitor and revoked lease verified. PC preview.

SDK0.20 candidate native VAL(A$), signed strict numeric conversion
from source/immutable arena/slices. 128 new functional fixtures;
657 combined Hack programs / 7881628 steps, 927 exact linked RTL
programs / 13037227 retires. Actual Chromium shell and TEXT/GUI,
syntax highlighting, overflow atomicity passed. Page1 7318 words,
free8783. PC preview, not physical board acceptance.
SDK0.20 exact focused native TEXT top via ATO1 passed 30776062
checks, 9510808 retires, 3175 bank switches, 332 IRQs, 27 sectors,
328509 reads/10269 writes. Typed VAL, slice, overflow, monitor
and lease revocation verified in actual logical RTL.

SDK0.21 candidate native STR$(numeric expression) with signed
decimal formatting and immutable bounded arena. 131 new native
functional programs, 788 combined / 9419285 steps, 1058 exact
linked RTL programs / 14565415 retires. Prior SDK20 exact profile
reproduced. Page1 7554 words, free8547. Physical board pending.
SDK0.21 focused exact ATO1 native logical TEXT top passed
26903996 checks, 8260964 retires, 31 bank switches, 282 IRQs,
27 sectors, 288729 reads/10269 writes. Native STR success,
capacity error, monitor and revoked lease. Actual Chromium passed.

SDK0.22 candidate native literal/scalar string concatenation with
16 descriptors in reused input buffer, immutable bounded arena,
quote pairs and extended long slice/compare. 105 new tests, 893
combined / 11047911 steps. 1163 exact linked RTL programs /
16188821 retires. Actual browser shell/TEXT/GUI passed. SDK21
reproduced byte-identically. Page1 7835 of 8192; future large
language features need explicit bank repartition. Physical pending.
SDK0.22 focused exact ATO1 native TEXT top passed 34651525 checks,
10760967 retires, 8770 bank switches, 382 IRQs, 27 sectors,
368289 reads/10269 writes. Concatenation output snapshots,
capacity error, monitor and protected lease revoke verified.

M10-ROMBANK7 logical relative ATB1 CDC candidate exists; actual
ATB1, ATO1 and overlay store tested through unrelated clocks.
Physical address and Qsys integration remain explicitly unassigned.
M10-ROMBANK7 7238286 + 7221903 = 14460189 logical RTL checks
at the two unrelated clock ratios; 131079 typed replies per ratio,
two complete pinned images per ratio, exact host/target accesses.
Stale host armed with clock stopped across reset caught and fixed.
Physical address/Qsys/STA and board acceptance remains open.

SDK0.23 candidate: expression module common, page1 6621/8192,
common 23115/24576, original SDK22 exact reproducibility. Native
printable CHR$ plus quote pair, 112 native tests, 1005 combined
cases, 1275 exact linked programs/17449995 retirements. Actual
Chromium TEXT/GUI passed. Physical pending.
SDK0.23 exact native TEXT top ATO1 passed 39806939 checks,
12423559 retires, 8324 bank switches, 449 IRQs, 43 sectors,
421329 synthetic DDR reads/10269 writes. CHR$, concat INPUT,
capacity, monitor and revoke. Pure relocation matches prior
top 34651525 checks/10760967 retires, no switch overhead.

## SDK 0.24 – Offline-BASIC-APP-Vorschau

Runtime 0.30 compiles the editor snapshot to ATX3 in the browser host, using identical Python-compiler semantics. TEXT/GUI/BOTH previews boot a separate actual Hack+ guest, with native ROM widgets and isolated AtlasFS; explicit ATX/IMG export never overwrites existing data. APP mode and guest batch BASIC remain distinct. SDK23 ROM and memory map unchanged. No native compiler or new physical FPGA programming file; full physical board acceptance and Quartus/HPS integration remain open. See [spec](Spec/atlas_basic_browser_app_preview_v1.md).

M10-ROMBANK8: separate opt-in source-only `atlas_overlay_hps`
Qsys derivative, direct relative 0x40000/256-byte ATB1 ingress,
default profiles unchanged. Source Tcl/RTL contract and 53 negative
synthetic generated-review cases passed, actual earlier R2
Standard HDL checked for 36 AXI wires/reset ancestry. Portable
source-only reviewer ZIP passes deterministic package checks.
Both exact CDC ratios rerun, 14,460,189 logical checks passed.
New generated Qsys/fit/physical access remains unverified.

M10-ROMBANK8 full native synthetic source-copy integration PASS:
84,926,607 logical checks, 98,308 typed replies, exact full SDK24
49,152-word image readback/SHA and real native APP TEXT/GUI roundtrip.
Host and target transfer counts equal, spent lease cannot rearm.
Actual generated HPS fabric and real board still unqualified.

SDK0.25 candidate: bounded mutable APP strings, Python/browser
compiler parity and unchanged SDK24 native ROM. TEXTIN.BAS with
actual native TEXT/GUI input, Backspace, caret and Clear button;
fresh source can be typed and tested directly from native editor.
148 old APP programs byte-identical; 41 new compiler cases and
14 invalid source cases, 68 isolated native events and real CPU RTL
passed. New PC runtime 0.31 only; physical board pending.
SDK0.25 final caret-at-end exact native system RTL PASS:
63,677,573 checks, 16,875,214 retires, 1,367 banks, 632 IRQs,
29 sectors; actual offline Chromium native APP source, export,
text/GUI frames, key/Backspace, clear button and source diagnostics.
No physical DE10-Nano test or new FPGA programming file.

SDK0.26 / Runtime 0.32: native APP preview reports actual VM
error symbols and numeric codes, not normal closure. Actual
offline browser start/event overflow, normal close, original
editor/disk retention, SDK24 and SDK25 APP regressions PASS.
APPS25.IMG and guest ROM byte-identical; no new FPGA build.

SDK0.27: strict RIGHT$/MID$ in PC APP compilers;
native LINEEDIT.BAS demonstrates arrows, insert and Backspace
with stable TEXT/GUI cursor. Exact old compiler compatibility,
native isolated and actual Chromium pixel verification passed.
Full native system RTL PASS 79,837,282 checks, 20,598,365
CPU retires, 1,864 bank switches, 782 IRQs, 30 sectors; actual
file-backed caret and both frame representations. No board access.

SDK0.28: strict signed APP VAL and STR$ conversion,
NUMFIELD.BAS actual native TEXT/GUI input form with Enter/Double.
65 valid compiler parity, 5 invalid, 139 isolated native events,
real CPU RTL 14,657,917 retires; actual Chromium positive/negative
calculation and empty input fault PASS. Full native system RTL
PASS 88,368,662 checks and 22,257,633 CPU retires. No new board
access or physical programming file.

SDK0.29: APP IF/WHILE lexical string comparison, all
six relations, actual native MATCH.BAS in TEXT/GUI. 321 legacy
cases unchanged, 147 new parity cases, 312 native events,
real CPU RTL 29,442,253 retires; actual Chromium PASS.
Full native system RTL PASS 87,106,651 checks, 21,854,196
CPU retires, 1,225 banks, 832 IRQs, 29 sectors. No board access.

SDK0.30: bounded two-span APP concatenation supports
aliased suffix by copying backwards first. Native GREET app
in both modes; 468 old programs byte-identical, 70 new parity
cases and 156 native events including 1024-character prepend
and overflow rollback. Actual Chromium native TEXT/GUI passed.
Full system RTL PASS 75,409,747 checks, 19,351,774 CPU retires,
2,341 bank switches, 732 IRQs and 30 sectors. No board access.

SDK0.31: APP signed MOD shares the existing 16-round
divider. CYCLE.BAS demonstrates manual seconds wrap in both
presentations. 540 old programs byte-identical; 97 new accepted,
4 invalid and 198 native events; real CPU RTL 24,933,777 retires.
Actual Chromium source/ATX and exact TEXT/GUI frame passed.
Full native system RTL PASS 59,945,407 checks, 16,063,304
CPU retires, 1,898 bank switches, 599 IRQs and 31 sectors.
No new physical access or programmed board.

M6n2d10a: portable bounded C packet runner using existing
relative driver, continuous exclusive lease supplied independently.
1,676 exact fixture checks; 8,770 prior driver checks. Actual
three-clock NIC/host co-simulation PASS 203,779 checks,
69,340 reads, 26,546 writes, 12 admin, RX/FCS and 60 TX bytes.
5,253 runner steps, one uncertain submit and ACK observed/retired
without replay. No frame backend, physical MMIO or ETH0 access.

M6n2d10b/c/d + M6n2d11a: production bounded C lane
command/view and frame RX/TX service, exact identity validation
before consuming views, private snapshots and independently
recorded definitive TX result; one-slot offline loopback. Portable
C fixtures PASS 3,832 lane + 670,533 RX + 1,100,211 TX + 196,407
loopback assertions, ASan/UBSan and 8 deliberate mutation rejects.
Actual ordinary three-clock NIC C/RTL test PASS 2,280,163 checks,
800,824 reads and 307,886 writes, 12 admin, 2 RX/FCS frames and
180 TX snapshot bytes. Real accepted and max filtered RX, local
PTX/TXE, immutable snapshot and exact offline TX-to-RX SRAM/FCS.
Final extended actual stress PASS 6,781,012 checks, 2,378,712
relative reads, 914,766 writes, 12 admin, three RX/FCS frames and
1,694 TX snapshot bytes, 101,264 RX steps/4 frames and 81,620 TX
steps/4 recorded decisions. Maximum accepted RX and maximum TX
snapshot, offline loopback all exact. ARMv7 Cortex-A9 QEMU
fixtures repeat identical assertion counts. No physical HPS or Ethernet access.

M6n2d11b/c: opt-in tagged ordinary packet ingress;
exact lifetime, lease, session on request and response reader,
revoked grant cannot reactivate without newer lease. 218 actual
adapter tests, 10 hardware mutations rejected; generic flattened
NIC SRAM shape identical. Portable per-word C authority guard
195 checks, 8 mutants, ARMv7/QEMU and actual controlled tagged
provider PASS 8,295 checks, 118 transfers/240 observations, old
owner refused and exact retained replacement ACK, no replay.
Final tagged max-frame stress PASS 6,781,028 checks (2,378,712
reads, 914,766 writes, 12 admin, three RX/FCS frames, 1,694 TX
bytes), unchanged default PASS 2,280,163. No physical access.

SDK0.32: APP ASCII UCASE$/LCASE$ assignment and native
CASECHK dual presentation. 638 old programs byte-identical; 94
new valid / 5 invalid, 206 native events and real CPU RTL
45,882,392 retires including loads and trampolines. Actual Chromium
candidate and extracted preview native TEXT/GUI, exact pixel
oracle, real keyboard/button, source/ATX/IMG export passed.
Startup LOOPDEMO/NUMDEMO/JACK and mode changes passed. Full native
system RTL PASS 87,061,273 checks, 22,077,916 CPU retires, 1,500
bank switches, 849 IRQs, 34 sectors, 741,885 DDR reads and
893,525 writes. No new physical access.

M10-ROMBANK8-R2: source-only portable Qsys review kit, now one
explicit PC-side command for generation and exact snapshot-based
structural review/evidence ZIP. Synthetic success/failure, preflight,
mutation, symlink, overwrite and collect-only tests passed. 38-member
deterministic source ZIP, no programming files. Actual vendor
generation, AXI/drain, physical fit and board tests still open.

M6n2d12a: retained h_clk ordinary lease owner and optional
managed frontend. 223 gate/adapter checks, 13 mutants rejected,
6,000 model cycles/24,000 observations, actual tagged C provider
8,297 checks/118 transfers/240 observations, lease 1 -> 2 with
exact retained ACK and no replay. Tagged/default regressions pass;
generic 325 FF bits added, packet memories unchanged. Final managed
max-frame stress PASS 6,781,028 checks, 2,378,712 reads, 914,766
writes, three real RX/FCS frames, 1,694 TX snapshot bytes. No physical access.

M6n2d12b/c: coherent observer and C client. 238 real
view/owner checks, 12 RTL mutants; C 770 checks, 10 C mutants,
native ASan/UBSan and ARMv7/QEMU exact. Actual observed NIC provider
6,875 checks, 104 transfers/215 observations, 1,936 observer words,
exact replacement and mid-view invalidation. Generic 229 FF bits added
without RAM change. Guarded per-word 60-byte RX correctly returns actual
code10 at original fixture 16,384 idle clocks, zero bytes/commit/IRQ,
no fabricated success. Diagnostic relaxed-budget proof PASS 1,661,866 checks, max idle
98,738 clocks. Retained status-only monitor 969 checks, ten mutants,
ARMv7/QEMU exact; real guarded 60-byte RX at original 16,384-clock
fixture budget PASS, max idle 15,589, 59,054 observer words in frame.
Guarded TX immutable 60-byte snapshot/PTX also PASS; combined
1,748,311 checks/72,488 transfers/144,986 observations. Observed
wrapper extended direct stress PASS 6,781,028 checks incl max RX/TX.
Diagnostic 4,096-clock fixture still safely times out (47,401 checks,
zero actual bytes/commit/IRQ); default RTL unchanged. No physical access.

M6n2d13a: optional local h_clk RX block snapshot stage, no NIC effect.
3,432 assertions, 855 accesses/854 replies (one fenced), eleven
deliberate mutants rejected. Exact 60/61/63/1514-byte snapshots,
all final byte masks, stale requester/reader and partial discard.
Generic one 379x32 memory with one clocked read and write port.
Actual bulk handoff, CDC and physical Ethernet remain open.

M6n2d13b: optional local bulk upload now hands sealed frame to actual
unchanged RX guard and NIC. PASS 177,375 assertions, 6 complete guest
SRAM scans, 60/61/63/1514-byte exact packets/FCS, 16 mutants.
3 local clocks maximum accepted source-beat gap at default deadlines;
9,877 clocks maximum observed terminal latency including writer.
Precommit six-byte revoke discards; accepted commit survives revoke
until actual writer drains. No TX in this standalone composition,
physical HPS/ETH0/CDC/combined qualification remain open.

M6n2d13c: optional combined shared NIC with the same bulk RX scheduler
and exact-tag ordinary TX snapshot. PASS 287,202 checks, 10 complete
SRAM scans, 1,634 exact TX bytes, 16 mutations. 59 real RX bytes
during TX SRAM copy; actual TX completion waited 327 clocks through
RX writer. Same-edge terminal ACK/completion, revocation of both
owners with independent drain/peer proof. Generic memory shapes
unchanged plus RX word RAM; standalone default remains RX-only.
No external CDC, bulk TX or physical HPS/ETH0 acceptance yet.

M6n2d13d: optional actual full local RX bulk and TX word path.
109,060 checks/3 full SRAM comparisons; 486 exact words/1,938 bytes
delivered; 1,946 accepted guard byte requests incl canceled words.
Malformed real byte index fixture 49,453 checks/1 SRAM scan; no
consume or fabricated effect. 18 functional and one structural
mutant rejected. Actual completion held 327 clocks behind RX.
Generic +313 FF bits, no extra RAM. Initial SCC fixed by independent
registered offer proof; no SCC/latch/undriven afterward. Exact
private extra drain included, physical HPS/ETH0/CDC remain open.

M6n2d14a: protected pre-effect RX stage crossing reuses actual
coordinated mailbox (315/302 bits) with exact local authority at
both ends and independent reader, sticky loss quarantine, complete
echo verification. 6 clock ratios 19,265 checks; 4,764 source and
4,734 actual stage accepts, dropped/denied/lost replies distinguished.
Corrupt echo fault fixture 18 checks, 21 functional +3 structural
mutants rejected. Generic 1,833 FF bits, exact bundled registers,
no other raw cross-domain dependency/latch/RAM/SCC. No NIC launch,
physical mapped access or Quartus timing claim.

M6n2d14b: protected staging CDC bound to actual combined NIC.
742,038 assertions across six clock ratios, 24 complete SRAM scans,
9,840 actual RX bytes, 18 COMMIT/12 ACK; full max packet FCS and
ring wrap. Stop roundtrip plus exact healthy recorded 193-bit grant
before local launch. Startup idle proof exact; precommit transport
loss no PRX, postcommit real writer and old TX ticket retained.
13 functional/4 structural defects rejected. Generic 4,441 FF bits,
810 exact bundled capture bits, existing memory shapes unchanged.
Candidate Tcl mock pass; no physical TimeQuest/FPGA/HPS/ETH0.

M6n2d14c: separate optional protected actual launch/terminal CDC
lane connected in tests to real stage CDC NIC. 1,040,733 checks
6 ratios, 36 complete SRAM scans, 10,884 actual RX bytes, 42
scheduler launches/36 COMMIT/24 ACK. Actual terminal remains
historical, source loss quarantine, destination loss status3,
actual retained writer under transport loss, no replay.
Fault fixtures 49,272/49,878 checks; 21 functional/3 structural
mutants. Generic 1,659 FF, exact 267/276 crossing, no extra RAM.
Actual combined lifecycle binding and TX CDC/physical still open.

M6n2d14d: actual optional remote RX frontend integrates independent
stage and launch/terminal CDC with separate stop/drain lifecycle.
1,121,677 checks across six ratios, 24 full SRAM scans, 10,164
actual RX bytes, 24 real COMMIT/12 ACK. Held old terminal alone
blocks reopen even after actual NIC/TX drain; true fresh peer
proof independently required. Transport reset never resets NIC.
10 functional +4 structural mutants rejected; generic 6,115 FF,
1,353 exact bundled bits, 14 control chains, 12 reset-release
names; existing RAM shapes unchanged. Candidate Tcl mock only.
TX word CDC and production HPS/ETH0/FPGA qualification remain open.

M6n2d14e isolated protected TX word/descriptor CDC bound to the
actual duplex NIC: six clock ratios, 766,608 assertions, 24 full
SRAM comparisons, 2,916 delivered words / 11,628 verified bytes.
Real RELEASE/COMPLETE, successful and failed guest TX status,
actual concurrent RX writer, old owner retention and explicit
admin drain, old reader/source and pre/post-take revoke checks.
Two corrupt metadata/echo runs, 21 functional +3 structural
defects rejected; generic 2,003 FF, exact 268/386 bundled bits.
No extra RAM, latch or combinational SCC. Optional isolated
lane only, common three-lane lifecycle and physical fit open.

M6n2d14f: optional actual three-lane remote NIC composition
binds independently stopped RX-stage, RX-launch/terminal
and TX descriptor/word/terminal paths to one actual NIC.
Six clock ratios, 2,628,473 assertions, 42 full SRAM
comparisons; 10,884 actual RX source bytes, 2,466 delivered
TX words / 9,828 verified TX bytes. Independent old TX
response alone blocks session open; transport reset retains
both actual owners. Generic 8,133 FF bits, 2,007 bundled bits,
21 controls, 18 reset-release names; existing memories unchanged.
Candidate Tcl mock only. Physical HPS/ETH0/FPGA still open.

M6n2d15a isolated trusted two-clock grant handoff with real
retained lease allocator verified. Full prepared 192-bit tuple
echoed before any commit; genuine local quiescence and fresh
peer required. Separate new-operation versus historical-reader
permissions, monotonic high-water retained through transport
reset, canceled/malformed prepared grants never replayed.
6,497 assertions in six ratios, three corrupt-grant fixtures,
19 functional + six structural mutants rejected. Generic 930 FF,
384 bundled bits, seven control chains. Candidate Tcl mock only.
Actual three-lane service/authority binding, HPS/ETH0/FPGA open.

Documentation split approved 29 Dec: Atlas BASIC is now a
standalone illustrated beginner textbook and reference
(Doc/AtlasBASIC-Handbuch.md / .pdf), with 16 introductory lessons,
37 reference chapters, full APP 0.11 grammar and transferred
historical design. Shared OS/VM/hardware remain in the system
book. Exact lesson sources verified against native interpreter/
App engines; exact extracted SDK32 browser Hello World/editor
and GUI counter checked offline. No new physical or SDK release.

M6n2d15b optional trusted authority binding implemented on one actual
NE2000 RTL frontend. Three normal ingress valids/readies require
new-request authorization, historical reader separately retained.
Actual aggregate drain feeds new grant; raw independent grant and
NIC peer proofs. 105,190 checks across six clock ratios, 13 functional
plus three structural mutants rejected. Generic flattened 9,388 FF
bits, 2,391 bundled bits, 28 controls/20 reset names, unchanged RAM.
Transport reset retains actual writer/TX owner and lease floors.
No physical or live network enable; combined physical timing
candidate, production provisioning and typed host service open.

M11a started in parallel with the physical 1.0 acceptance preparation:
Atlas C 0.3 scalar console crosscompiler, C89-style braced for,
break/continue, compound assignments and stand-alone ++/--, short
circuit C truth values 0/1, bitwise operators, literal text intrinsic.
Uses existing ATX2/SYS1–4 and unchanged ROM. Native isolated
CPU RTL: 91 cases/985,774 retired instructions. Existing 41
control/API/Jack regression cases/3,547,205 instructions passed.
Compact C03 kit: original SDK32 offline runtime, all 84 files on
disk unchanged plus six C resources; three programs plus a custom
C program compiled/copied using extracted CLI tools actually ran
through the browser guest. Separate C beginner PDF 10 pages.
No full C89, pointers, native compiler, ATX3 C app or FPGA release.

M6n2d15c combined authorized network timing candidate complete
as source-only review script. Both child endpoint plans resolve
before any exception. 28 single-register first-stage cuts,
nine full banks/2391 bits with receiver-clock budgets, 20 reset
release chains validated but not cut. Exact permitted role overlaps
audited; 97 Tcl mock fixtures (89 rejected) incl. 19 new negative
cases with zero attempted exception calls. Actual predecessor
NIC RTL/synthesis rerun identical. README explicitly separates
SDK32, C03 and physical M10. No vendor fit/timing or live route.

Runtime 0.39 opt-in DIR wildcard update: native case-insensitive
* and ? selection, trailing .* for extensionless names, page
mask retained by MORE, explicit no-match and invalid mask
messages. Exact SDK32 base ROM reproduced; banked linked
common 23,621/24,576, page lengths unchanged, original APPS32
disk unchanged. PC-emulator only, no physical board claim.

M11b Atlas C 0.4 source, documentation and offline C04 kit verified.
Modular product, bounded shifts, explicit signed/unsigned behavior
and scratch disjoint from numeric print; previous 80 cases byte-identical.
87 actual CPU RTL cases, 3,240,781 CPU retires, independent simulator
and exact extracted SDK32 browser checks pass. No new ROM or hardware.
Division/remainder, arrays/functions and shared AtlasOS library bindings
remain separate steps; no claim of complete C89 or physical acceptance.

DOS1a independent native AtlasDOS iterator verified in isolated Hack
and actual CPU RTL (1,845 calls, 6,529,286 baseline versus 1,752,222
optimized CPU retires, identical outputs/cache; 731 optimized words).
Four owner-bound handle records, no token reuse, mount and owner
lifecycle revocation; one entry per step with exact DIR-mask semantics.
No public SYS binding, file metadata/read/write or allocated ROM/RAM
placement; validated parser cache fixture passes. NVDI historical
performance model documented separately from Atlas implementation.

M7r1 Resource Designer 0.1 offline PC prototype: independent .ARS tree,
stable IDs, relative geometry, palette, drag/drop, properties, undo
and explicit import/export. Actual APP BASIC surface LABEL/BUTTON/
TEXTVIEW subset compiles Python/browser byte-identically and executes
native START/ACTION. PC-side edition beside actual AtlasEdit infers
active source extension, creates new validated BAS/ATX image copy;
extracted browser tested real OPEN and native GUI preview, original
source/image immutable. Window/menu/messagebox and other controls are
design-only, C/Python/Jack/ASM export gated until GUI backend. Audit
of 14 historical base widget types plus MyDials extension documented.
No ROM/FPGA change or native RCS claim.

M7r1b Resource Designer 0.2 resize handles: mouse drag on eight edges/
corners, bounded parent and child geometry, live property inspector and
one undo per gesture. Actual standalone/embedded browser tests and
native BASIC/ATX3 preview complete; native in-editor designer remains
an explicit development goal, not the host-side prototype.

M7r1c Resource Designer 0.3: multiple siblings selectable from canvas
or tree, six alignment commands, horizontal/vertical equal spacing,
single-transaction undo and ordered sibling subtrees for design
Z-order. Shared typed parent-child validation covers add, reparent,
import and export. Standalone and embedded browser tests verify actual
generated BASIC, native START/ACTION and exact disk-copy integration.
No new ROM, FPGA bitstream or unrestricted native widget layering.

DOS1b co-resident native metadata candidate combines actual DIR/LOOKUP
parser and DOS1a iterator; verified mount snapshots, immutable name cache
and metadata CRC, exact name/index binding, atomic result/status-last,
all-owner revocation on invalid directory or transport. 364 calls and
133 directory sectors in actual CPU RTL, 10,050,970 retired instructions
(26,054,778 full-sector comparison, independent Hack oracle); 2,608
fixture words. Two integrity-gate mutations rejected. No public SYS,
data-sector reads/writes or new ROM/FPGA image. Real protected metadata
snapshot, immutable-media lease and final ROM/RAM allocation remain open.

M6n2d15d source-only typed bulk C host service and Linux durable
lifetime reservation candidate bound to actual authorized NIC in
six independent clock ratios. 1,788,974 RTL and 167,268 C checks;
12 RX and 30 TX frames, exact written guest SRAM/FCS, partial words and real
COMMIT/ACK/RELEASE/COMPLETE, actual source revocation and owner
drain. Six nonreused distinct fixture cold lifetimes allocated from
a temporary durable ledger; 35,063 C unit and 225 ledger checks,
14 plus 9 mutants rejected. No physical provisioning, HPS/ETH0,
MMIO address or FPGA acceptance. Trustworthy non-rollback storage,
independent peer proof and physical typed provider still required.

DOS1c protected mount-private metadata snapshot, actual CPU bridge/
bank-window RTL: 369 calls, 51 directory sectors, 13,903,655 retired
instructions; maximum match 15,849 instructions. Exact record
name/index, lease-bound CRC, write-protect readback, failure/recovery.
Identical 24-entry listing 3,621,409 -> 370,983 retires (89.76%
fewer), including mount/open 80.12% fewer; sector reads 50 -> 2.
Reviewed candidate RAM3200..3517 and bank218, fourth-page fit
3,171 words, no common production gate or actual allocation.
No physical storage, full ROM/ABI, data-file reads or writes yet.

DOS1d1: exact SDK32/0.39 common directory parser stages DOS1c records via
a checked page3 call/return gate (source-only, fixture lease only).
13 native scenarios / 36 sectors, 4,596,605 instructions; actual RTL
11 cases / 25 sectors, 2,616,779 checks, 11 timer IRQ entry/returns.
Cold boot disables lease; old header/lookup/error revokes private stage.
27 actual functional-runtime shell commands on 84/256 files, prior
BASIC/editor and Writer tests passed with lease withheld. Actual offline
Chromium boot, native Hello World and GUI counter passed. No release
image, public SYS path or actual immutable-media provider.

DOS1d2: owner-bound iterator and protected DOS1c record reader now
execute on the real linked SDK32 parser source via fixed private
QUERY entry. Native 437 queries/20 cases; actual IRQ-capable CPU/ROM/
bank-adapter 420 queries, 30,261,176 RTL checks; exact result/status
last, zero query metadata writes or directory rereads, corrupted
record/lease/cursor/owner revocation and backend fail-stop. Same
24-file linked legacy lookup 1,011,936 vs 385,642 instructions
(61.89% fewer) and 50 vs 2 directory sectors incl mount. Existing
SDK native and headless browser regressions pass unarmed. No public
SYS entry, real immutable provider, file-data read or FPGA acceptance.

M11c Atlas C 0.5 offline C05 kit verified; signed and unsigned 16-bit
division/remainder, compound /= and %=, zero-divisor fail-closed.
221 independently expected success programs and eight fault programs;
unchanged 157 previous program binaries. 240 real CPU RTL cases,
20,895,159 retired instructions. Offline Chromium actual SDK32/0.38
five packaged C examples, separately compiled OWN, transactional
zero fault and recovery all passed. Original 84 disk files unchanged.
No changes to ROM, hardware or ABI. C handbook 14 pages, system book
301 pages, 131 figures. Arrays, functions and shared app/GUI API
are next C steps; physical M10/1.0 acceptance remains separate.

DOS1d3a isolated native complete-file staging through actual storage
HAL, CPU and sector transport. One owner-bound slot, <=4096 bytes,
exact extent, sum16, zero padding, bank219 WP readback, status-last;
odd terminal word exposes one byte only. 53 native scenarios and
nine mutants rejected; 32 actual CPU/sector RTL cases, 1,438,397
checks, 63 requests, 2,635,005 retires; partial host transfer, timeout,
lease loss and delayed bank fail-stop. Legacy file buffer/status
untouched, existing linked SDK unchanged. No public SYS, actual
verified metadata dispatch binding, physical lease or board claim.

C05 R2 packaging correction: standalone START-ATLAS-C.html uses the
exact C05 image as its embedded default, rather than APPS32.
No compiler/guest ROM change; original 84 entries and five C examples
unchanged. Exact extracted browser boot without a selected file,
all examples, explicit alternate disk and reset to C05 verified.

DOS1d3b linked metadata-to-file candidate: successful STEP issues a
one-use owner/token/index ticket; OPEN consumes it and re-reads
exact protected record before deriving internal extent. Actual
SDK sector HAL with deferred legacy FS_STEP while file pending;
owner teardown revokes file and stale tickets, no app raw extent.
33 native cases / 7 mutants, 24 actual CPU/overlay/sector RTL cases,
134 file calls, 4,773,382 checks, 247 returned IRQs. SDK32 unarmed
browser + Node regressions pass. Common 24,310/24,576, page3
6,314/8,192. System book 303 pages. No public SYS, actual privileged
scheduler/lease or physical release.

M11d Atlas C 0.6: checked fixed local arrays (1..16 words), scalar
and indexed assignment/compound/increment, zero-fill, signed/unsigned
elements. Existing ATX2, ROM, SYS and hardware unchanged. 64 accepted
array cases plus 10 runtime faults; 386 prior programs byte-identical.
85 actual CPU RTL cases, 1,322,353 retires. Six C examples in C06.IMG
automatically embedded in START-ATLAS-C.html; source OPEN verified.

GFX1a exact frame predicate isolated: 154 ROM words, read-only
bounded semantic span comparison, checked selector restoration; 120
native cases and 79 actual synchronous CPU/bank RTL cases. Successful
no-op events on native Editor and Counter compare identical used
descriptor words and both separately rendered pixel surfaces match.
Not an authorization to skip rendering; provenance/renderer context,
page-bank placement and combined ROM integration remain open.

GFX1b actual linked unpatched GUI reuse candidate: acknowledged-front
receipt armed only after successful present, consumed at event and
comparison, exact frame match plus context recheck keeps visible front
without new token or present. 18 displayed frames match raster oracle,
965 actual CPU/bank guard cases; no SDK32 or FPGA release change.

GFX1c verified offline: current SDK32/0.39 + DOS1d3b four-page
candidate links generic acknowledged-front reuse, relocated scratch
and checked common return. Timer-only IRQ context accepted; Editor,
Writer and TEXTVIEW redraw. 37 actual CPU/overlay/bank RTL cases,
220607 checks, and actual offline Chromium keyboard/mouse test pass.
Common 24555/24576 words; no production SDK or physical release.

M11e Atlas C 0.7 verified: up to eight typed scalar helpers,
0..4 word arguments and explicit final value return; acyclic inline
expansion with disjoint fixed slots, unchanged ATX2/ROM. 38 accepted
cases, 3 transactional faults, 26 rejected source cases; 460 prior
programs byte-identical. 52 actual CPU RTL cases, 1,041,840 retires.
C07.IMG embedded by default; seven C source/ATX examples, CFUNC.C
native OPEN and RUN tested in extracted browser. No full ANSI C,
CALL/RET ABI, native compiler, C GUI or physical FPGA claim.

M6n2d15e source-only deterministic Cortex-A9 hard-float host library
build verified: all ten production C units, actual ARM target ELF,
QEMU user-mode direct and whole-archive co-simulation (six ratios
each; 1,788,974 RTL / 167,268 C checks per suite). Linux ledger and
typed bulk ARM unit/mutation tests pass. No board HPS kernel,
MMIO/provider binding, external ETH0 or physical timing verified.

GFX1d cold cursor initialization relocated to monitor page2,
common 24080/24576 (496 free vs 21), checked specific caller,
selector/D restore and fixed IRQ, unsupported capability stays
common. 1048 native exact comparisons; actual CPU RTL 56 cold + 24
hot paired cases, 361713 baseline/456591 candidate checks, 3 rejected
candidate contexts. Cold 8743 -> 9003 clocks; hot move 86 -> 86,
unchanged/hide 54 -> 54. Bank-stall and DDR counts equal; first
machine-readable ROM cycle ledger and performance method. Actual
current SDK32 browser / GFX1c and DOS regressions pass. Source-only
candidate, no board timing or release change.

GFX1e source-only plain Writer acknowledged-frame reuse: saved
identity RAM3603 plus exact mode, page0, syntax disabled, no pending
font, previous receipt dependencies. Generic/Editor/TEXTVIEW rules
unchanged. Actual functional trace 11 no-effect events 7007503 ->
1166013 cycles, 5447 -> 0 Blitter starts, complete visible pixel and
actual state equivalence; seven changed events 4483579 -> 4496866
cycles, still full redraw. Guard-only actual RTL 57 cases/304602
checks, actual captured empty/seeded Writer frame 19298/23510
clocks to compare. Not physical. Common 24082/24576=494 free.

DOS1e source-only actual ATX3 lifecycle owner: validated loader
one-use launch receipt, nonzero monotonic local generation,
exit/error/quarantine/mount revoke, exhaustion denies without wrap.
Private QUERY/FILE stamp owner from scheduler live phase and
recheck identity; arbitrary teardown denied. Pending lifecycle
attempt traps with actual HAL outstanding, no guest resumption.
Native and 8 actual RTL cases (2,088,205 checks, 989,017 retires,
152 IRQs, 11 completed sectors) pass, real SDK app lifecycle
Node/Chromium verified without lease; 176 gate cycle records.
Common 24442/24576=134 free; no public SYS or immutable media provider.

M11f Atlas C 0.8 structured early value returns verified. Braced
if/else/while/for returns join at the specific inline call site;
all syntactic fall-through paths require a value. Main uses one
HALT, helper jumps do not terminate its caller. No VM/ROM changes.
48 accepted examples, four transactional faults, 16 rejected
sources, five targeted mutations detected, 501 prior binaries
byte-identical. 69 actual CPU RTL fixture cases/838,890 retires.
Three paired clamp forms save 521–849 fixture clocks with
identical results; physical synchronous timing remains open.
C08.IMG default, eight C source/ATX examples, CRETURN.C native
OPEN and RUN and independent compilation verified in extracted
browser. Separate C book 20 pages/10 diagrams; system 314/142.

DOS1f0 common owner/fatal/FAIL cleanup factored: 206 common ROM
words reclaimed, 24,236/24,576 (340 free), all pages unchanged.
Exact 53 shared zero writes; same private and HAL state,
no new scratch/page switch. 320 paired actual synchronous RTL cases,
5,554,289 baseline/5,548,225 candidate checks, four selectors,
timer IRQ and pending/busy faults. FAIL 634 -> 428 clocks;
normal restore 334 -> 340, fatal 244 -> 254; pending unchanged.
Native 160 pairs plus targeted mutations, full actual owner file
RTL and SDK browser/Writer regressions pass. Source only, no
real lease or public SYS/physical fit.

HPS-PERF1 pure RAM NE2000 C wire codec: bounded 1–3-word
field extraction/insertion replaces per-bit loops. Public API,
validation and MMIO transaction code unchanged. 2,064,506
independent native ASan/UBSan and paired actual ARM oracle checks,
7 mutants rejected; 25 deterministic paired Cortex-A9 QEMU trace
profiles, exact results. Encode 3456->54 trace units, request decode
2782->38, response 2936->46, key 3500->39, reply 6997–6999->62.
ELF codec symbols/helpers 2166->586 bytes. Pinned maximum budget
and 10 negative fixtures; no physical cycles claim. Portable C
generates compact Thumb-2, no handwritten assembly justified here.
Static offline benchmark pair, five exact smoke digests; actual
ARM archive/RTL adapter, default full NIC, protected provider and
six-ratio bulk co-sim pass. No physical HPS/MMIO/ETH0 access.
Full tagged maximum-frame ARM/RTL stress passed 6,781,028 checks.

M10-ROMBANK9a: isolated opt-in eight-page ROM RTL, default four
unchanged. 90,112 words/176 KiB; 17-bit physical address and
counts, 4-bit page count, 3-bit bank, unchanged 15-bit CPU PC.
1,990,788 direct (all legal counts 1–8) plus 270,568 actual synchronous CPU checks, all
eight pages executed and precise IRQ on page 7; seven negative
RTL mutations rejected. Default four-page CPU 762,205 checks
and both generic synchronous memories inferred. No wide
manifest/linker/HPS/top deployment, Quartus fit or board release.

M10-ROMBANK9b: explicit offline ATLAS-IR2 profile and checked
eight-page linker complete; legacy IR1 payload/manifest and link
hashes exact. 216 image checks/280 rejections, 87 linker checks/
22 rejections and 516,801 actual synchronous CPU checks, 211
retirements, all eight pages and partial-image high gate refusal.
Six targeted mutants detected. Old pinned host rejects IR2 before
any transport access. No wide typed transport or physical fit.

M10-ROMBANK9c: isolated ATO2 transport (distinct capability,
17-bit address/count, 4-bit pages), independently pinned SHA
over actual readback, held until consumed RUN ACK. 10,863,535
checks, 1,843,314 replies, 671,743 verified words. All eight
extents, high aliases/length/corruption and lease loss. ATO1
prior/current exact 3,538,931 held/40 run clocks; versioned
budget pinned. Host/bridge unchanged; no board qualification.

## 2026-12-30 — M10-ROMBANK9d
Explizites ATO2-Hostprofil mit gepinntem IR2-Image und unverändertem
ATO1-Default: 22 negative Vorprüfungen, echte isolierte RTL-Kette
942101 typed requests bis zum CPU-Test aller acht Seiten, vier
bestätigte Fehler-Revozierungen und eine erkannte unbestätigte.
180227 Befehle für gehaltene Vollpublikation, RUN zusätzlich ein
Befehl. In 1000 laufenden Fixtur-Takten 500 Retirements, acht
Bankwechsel, Marker/D-Masken 255/255, Scratch/Bank 0, kein Trap.
ATO1 reale Top-Regression unverändert 344084 Requests. Systembuch
325 Seiten, 151 Diagramme, alte 324 Seitentexte identisch.
Keine physische Top-/Register-/CDC-/Qsys-Freigabe, SDK bleibt vierseitig.

## 2026-12-30 — DOS1f1
Unveränderlicher tatsächlicher Emulator-Medienprovider: private
Sektorkopie, Identität/Generation und unabhängig gepinnter SHA-256,
ungültige alte Receipts bei Mount/Reset/Wechsel, kein spätes
Dateiauswahl-Überschreiben. Genaues DOS1f0 ROM unverändert.
562 Provider-Checks, sieben semantische Mutanten erkannt, gepaart
44 Sektoren/11264 Wörter pro Seite, 8521471 Gastinstruktionen auf
beiden Seiten. Writer 42811426 und BASIC 25934736 unverändert.
Echter offline Browser mit Medienwechsel, Start, App, Export und
Writer. Systembuch 326 Seiten, 152 Diagramme.
Privater Gast-Lease bleibt aus; native Snapshot-Erhaltung während
LOOKUP, physische HPS/SD-Berechtigung und Schreibdienste offen.

## 2026-12-30 — GFX2a
Actual native Writer full-frame capture, two-surface reference proof
and isolated native packed-word repair. 14 real full renders; six
of twelve target candidates qualify (four repairs/two present-only),
all 204960 words match and no neighbor changes. 381 synchronous
CPU/bank RTL cases, 16928 checks, 4 compiling mutants rejected.
199 isolated asm words; exact cycle ledgers, no full-render speedup
claimed. Actual per-surface receipt authority, underlay capture
integration, ACK/failure qualification, physical timing still open.

## 2026-12-30 — ERR1
178 typed diagnostic records across 15 current domains; 72 exact
linked shell status sites and 37 real completed command observations
validated; context/unknown/duplicate status tests. Native BASIC
cold error candidate now produces BAS-008 DIVIDE BY ZERO LINE 3
and nine other readable reason codes. 216 queue cases, five native
mutants, 40+432 synchronous RTL cases (911266 checks); six full
normal events exactly unchanged, nine errors same computation
and preserved state; full error aggregate +0.09% including longer
text. Chromium actual shell and Editor pass. Candidate only, no
new SDK/FPGA qualification or complete OS-wide native catalogue.

## 2026-12-30 — DOS1f2
Host-only one-use mount authorization tied to independently pinned
immutable content, new generation and actual native header/directory/
completed-response evidence. 45 independent metadata vectors (17585
field/vector assertions), 102 lifecycle checks, 13 semantic mutants.
Actual SDK plus empty/full/mixed/damaged-file pairs: 868 verified
native records, 87 sector completions/22272 words each; exact guest
cycles and restored host receipt only after real LOOKUP validation.
Writer/BASIC fixed budgets unchanged; offline Chromium pass.
Native lease/stage disarmed, bank218 untouched, no public SYS or
physical transport/write authorization.

## 2026-12-30 — GFX2b
Isolated genuine native bounded caret strip (capture/restore/capture+paint).
162 actual synchronous CPU/bank cases, 115206 checks, six compiling mutants
rejected. Four real repairs: exact 68 reads/68 writes each and eight
instead of 136 selector writes; 17038–17085 logical clocks instead of
23834–24582, including new underlay capture. 416 isolated ROM words.
All full target pixels match reference, five bus fail-stops and two
selector failures tested; success only after verified selector restore.
No production ROM/SDK or hardware change; receipt ownership integration open.

## 2026-12-30 — M11g
Atlas C 0.9 opt-in statically shared nonrecursive helper lowering,
no altered ATX opcode/ROM. One fixed frame/body per helper, bounded
static return-site ID dispatcher; all arguments evaluated before
frame stores, invalid ID fails transactional interpreter. Legacy
inline default kept byte-identical. 86 actual CPU RTL fixture cases,
1805653 retires; six paired profiles: same values and 24 fewer
static ATX instructions, 41–53% extra fixture cycles (deliberate
size/cycle tradeoff). CSHARE runs with 16-word local array reused
four times, inline exceeds local capacity. C09 separate PC kit.

## 2026-12-30 — HDL-NAME1
Four pre-existing SystemVerilog reserved instance names (mailbox) renamed
to mailbox_inst, including all 180 corresponding hierarchy references
in eight Tcl and seven Python structural sources. Reverse replacement
recovers all 19 previous files byte-for-byte; no logic changes. Verilator
parses 135 selected files and elaborates existing native graphics top;
385 nonfatal warnings remain. All 97 Tcl mock fixtures and four stale-name
mutants fail closed as appropriate; identical paired Icarus/Yosys outputs
and simulated finish times, 6622402 explicit RTL checks each side.
No Quartus/physical timing acceptance or ROM/SDK change.

## 2026-12-30 — M10-ROMBANK9e
Separate ATB2 same-clock relative 32-bit slave, distinct magic and ATO2
profile validation, 17-bit address/counts, four-bit page count, explicit
word register and complete 13-field staging. Actual ATO2 engine/store
tested two full 90112-word images with independent SHA and exact
individual write/readback; boundary registers and all eight bank
selections read back actual first/last words. 12261711 logical RTL
checks, 360462 typed replies, 3610392 relative reads, 6127946 writes,
19476753 clocks; exact ACK before RUN and simultaneous lease revocation.
ATB1 unchanged. No production top/CDC/client/Qsys/board or SDK change.

## 2026-12-30 — DOS1f3
Distinct native metadata stage marker2/state3, independently checked
bank218 readback and opaque host receipt; no publication or reader
authority. 430 records, 6880 writes/readbacks and five paired guest
fixtures; 12 synchronous RTL cases/2652509 checks. Default unarmed
path and later ordinary lookup budgets unchanged. Native commit, physical
HPS/SD/FAT32 and persistent write remain open.

## 2026-12-30 — M10-ROMBANK9f
Separate ATB2 host client with double checked split status, 13-field
staging, exact typed reply/ACK and confirmed RUN state. Actual native
eight-bank CPU signatures and full 90112-word pinned image verified
over same-clock register RTL; no implicit downgrade to ATB1.
Existing four-bank ROM/SDK/ATB1 unchanged. Physical protected CDC,
Qsys/HPS and actual eight-bank release still open.

## 2026-12-30 — ERR2a
Fresh scoped functional-host diagnostic receipts over unchanged ERR1
ROM. Actual shell dispatch, exact status/BASIC detail writes, response
counter and drained idle boundary; typed fail-stop/quarantine distinct
from completed response. 37 exact paired shell events, 31,583,286
guest retires each; 23 lifetime/terminal cases, native GUI close and
BASIC cancel, offline browser reset/media retirement. No native
protected record, production SDK or physical timing change.

## 2026-12-30 — DOS1f4a
One-use provider preflight at genuine completed MOUNT response;
actual native protected CRC read of all staged records and status-last
checked4/marker4 (never ready2/valid1). Host independently observes
effective reads and commit instructions before a distinct receipt.
Four paired images/345 records, 5,520 additional protected reads;
12 synchronous RTL parser cases, 16 check gates and 5,748,563 checks.
No native reader grant, production SDK, persistent writes or physical
HPS/SD/FAT32 acceptance yet.

## 2026-12-30 — M10-ROMBANK9g
Distinct ATB2/ATO2 eight-page native CPU verified through the existing
44-bit asynchronous relative bus at two independent clock ratios.
Four full pinned images, 77,366,612 checks, 18,079,244 exact audited
source/target accesses, actual eight bank signatures and exact
destination RUN-ACK lease loss with no retirement. One original abandoned
staging write at the faster destination is explicitly accounted for;
replacement never accepted. Three compiling mutants rejected, ATB1 and
same-clock ATB2 exact. Default full/wide/native QSF source inventory
drift corrected without changing the existing project files. Physical
HPS/Qsys, fit/timing and actual eight-bank SDK/board release remain open.

## 2026-12-30 — M10-ROMBANK9h
Explicit eight-bank AtlasOS-derived candidate: actual native DOS
preflight moved from bank3 to bank4 with local CRC and checked
two-way gates. Bank3 frees 495 words, bank4 uses only 597, common
24,351 used. Four paired native test images add exactly 34 cold
retirements; ordinary boot/MOUNT/LOOKUP and Writer/BASIC budgets
unchanged. Actual eight-page CPU/store RTL 6,117,612 checks,
468,942 bank4 retires and six bank4 IRQs; missing-page fail-stop,
two mutants rejected, offline Chromium verified. Checked state is
still nonauthorizing. Prior IR1 exact; no new SDK or physical claim.

## 2026-12-30 — DOS1f4b1

Explicit IR2 legacy LOOKUP recheck after revocation, with distinct
one-use checked MOUNT arm, private suspension, actual five result
stores/status9 and independently verified directory/lookup. Native
event10 rereads 16 words/record from protected bank218, status-last
marker4/state4 only. 345 records/5,520 extra effective reads, exact
paired outputs and storage; actual RUNGUI owner issued only after
withdrawal. Ordinary cold lookup +6 guest instructions; Writer +81,
BASIC +2 in full functional workloads. 8,168,301 synchronous RTL
checks, ten recheck cases, 29 IRQs; real Chromium and two mutants.
No native reader grant, production SDK, persistent writes or hardware
release. Next: carry a separate bounded proof through verified app load
and actual owner issuance, then explicit publication/private query/file.

## 2026-12-30 — GFX2c

Separate explicit IR2 capture-only candidate over DOS1f0: real native
Writer pre-caret reads from protected inactive surface; two phase-local
buffers, actual PRESENT ACK/two VBlank/mode and restored instruction
selector before status-last metadata. All 14 paired full surfaces exact,
13 checked receipts, 442 extra protected reads, no repair or extra
blit/PRESENT. 14 RTL cases, 490,992 checks, four timer IRQs; eight
functional faults, three mutants, offline Chromium verified. Actual
251-line BASIC reproduces older DOS1f0 scratch collision/next LOOKUP
fail-stop in both profiles (RAM3277=834). Do not merge until fixed;
priority next isolate shared phase ownership, then resume GFX/M11.

**BASIC1PHASE (isolated DOS1f0 + combined GFX2c capture, 30 Dec):**
The reproduced long-BASIC foreground collision is fixed in two isolated
candidate profiles. Native exclusive acquisition waits for drained DOS/HAL
and retains unsigned iterator/file/owner high-water counters across BASIC
and suspended INPUT. Terminal release checks integrity, clears only the
640 known overlapping words, restores counters and clears marker last.
Next real RUNGUI succeeds. Ten guard faults and three mutants refused;
actual browser and synchronous CPU/RTL tests passed. No SDK or physical
claim. DOS1f4b1 host-derived profile must receive the explicit lifetime
adaptation separately; capture remains capture-only. Combined common ROM
24,573/24,576 words, so move cold code before adding repair.

**M11h / Atlas C 0.10 (30 Dec):** optional fast shared function return
dispatcher lowers each fixed token test to LOAD/PUSH/SUB/JZ. Same
nonrecursive frames and static branch targets; legacy inline and C09
shared outputs remain byte-identical. Six paired actual CPU-RTL
workloads save 4.67–7.73% guest clocks vs C09 shared, one static ATX
instruction per callsite; inline still fastest in these samples.
117 RTL cases / 2,526,228 retirements; C09 exact 86-case ledger retained.
Separate C10 kit: 10 example programs; existing 102 C09 disk entries
unchanged. Exact native embedded runtime core/CLI/editor tested.
New DOM test and canonical Chromium book renderer blocked by unavailable
local IPC; offline book fallback verified (system 343, C 24 pages).
No physical or new system SDK claim.

**DOS1f4b1-PHASE (30 Dec):** explicit eight-bank host-derived
profile now carries BASIC foreground isolation. Four actual entry paths
including checked/rechecked inert state4/count88; fresh host generation,
no live marker, no native reader grant. Eight lifecycle cases including
INPUT reset/retire, eight host guard faults, ten inherited core faults,
four mutants denied. Native CPU/store 16 cases, 3,801,307 checks,
2,684,132 retirements, five IRQs. Existing DOS1f4b1, BASIC1PHASE and
GFX combined ROM pins retained. Long BASIC +0.78%, Writer and full
language +0.47% functional guest cycles; identical screen, return, cache,
font and disk, next real GUI owner succeeds. Common 24,473/24,576 words.
System book 344 pages, 170 diagrams; no physical, production SDK, DOM,
reader/publication, write or GFX repair release.

**DOS1f4b2a (30 Dec):** explicit trusted-host one-use app proof
requires name/mode and actual verified lookup, file request/strobe,
sector contents, decoded staging and checksum/status12 stores, native
ATX3 opcode/operand reads and copy, owner issue and actual render
state14 (including timer IRQ return). No native lease or ROM change.
Six paired actual launches, 59,014,145 guest retires per side exactly;
34 sectors and 8,146 code-word stores; maximum 4,096-byte ATX3 wraps
copy across the two native spans. 37 denied fault scenarios plus fresh
owner2, 21 independent semantic mutations and nine compiling mutants
rejected. System book 345 pages/171 diagrams. Native gate/public file
API and physical/DOM release remain open.

**DOS1f4b2b (30 Dec):** explicit native owner-bound grant after
verified actual app load, distinct trusted request marker6, event11
protected bank reread, owner/mode/count and marker1 then READY2 last.
Actual private fixture QUERY/FETCH/CLOSE reads all 36 bytes, rejects
wrong token/EOF/record/owner/lease; ordinary events preserve same-mode
owner, exit/mode change revokes and pending HAL trap preserves request.
23 native CPU/store/bank RTL cases, 4,300,292 checks, 3,971,423 retires,
including 256-record directory, six RTL and six host mutants rejected.
Four paired actual shell launches, +1,146,459–1,146,528 guest instructions
one-time cold validation (1,344 protected reads); ordinary app-only
path +14, exact outputs. 37 host fault/lifecycle scenarios. Common
24,573/24,576 words, 3 free. System book 346 pages/172 diagrams.
No public SYS/file API, persistent writes, integrated GFX or physical/
DOM release; native exact private file payload binding remains next.

**ROMBANK9i (30 Dec):** moved 29 static cold shell message prefixes and
duplicate tails to instruction page4 with a bounded direct dispatch,
exclusive shared gate BUSY2 and checked original selector restoration.
267 common words reclaimed (24,306/24,576, 270 free); only cold
response preparation costs +192–198 guest retirements. 232 paired
synchronous RTL cases, 810,450 fixture checks across two profiles and
missing-page test; nine denials, four machine-code mutants rejected.
18 actual shell commands and 12 Writer events exact visible state;
nine ordinary command and all Writer foreground cycle counts unchanged.
Previous 23-case owner RTL, 37 host fault/lifecycle and long BASIC
phase ledgers retained. System book 347 pages/173 diagrams. Isolated
explicit candidate, not an SDK or physical release.

**DOS1f4b2c (30 Dec):** exact independent host witness of actual private
file read/stage/FETCH; same-sum baseline corruption reproduced.
8 positive paired loads (0–4096 bytes), 15 sectors/3840 staged words
and 2854 individually checked FETCH words, 35 additional scenarios.
Normal guest cycles unchanged, one forced IRQ +12 instructions.
Previous exact owner/cold-hot functional ledgers retained. ROM unchanged;
explicit isolated host candidate, not native public file authority.
Next: native interface/physical policy, reliable persistent writes.

**DOS2a (30 Dec):** tested Linux host-only persistent AtlasFS generation
transactions: immutable read-only old image; new whole-sector copy,
fsync, exact reopen/readback, atomic CURRENT change, directory fsync
and final reopen. Explicit error outcomes unchanged/unknown; bounded
retry, coherent confirmed blocked-LBA rejection, no transient bad mark.
21 actual test groups including max 32,767 sectors, six process exits,
seven compiling/runnable mutants rejected; 10 prior codec groups passed.
Actual existing C read-only media pinned old/new/old bytes unchanged.
No native guest writable ABI, FAT32 or physical SD acceptance.

**CODE1 (30 Dec):** exact native owner CRC attribution: 1,099,390 of
~1.146M extra retires (95.89%), across four actual paired launches
and 336 real CRC inputs. Research-only CRC serial/parallel and
signed integer MMIO datapaths on the actual synchronous Hack CPU,
including complete operand/result transfers and modeled 0/1/3 wait
clocks. Median no-wait CRC 25,888→453 clocks, multiply 612→52,
divide/MOD 1,128→69. 288 CRC and 9,216 integer RTL cases; eight
runnable mutants rejected; 192 CRC and 4,608 integer mapped
netlist cases exact. Cyclone-V Yosys native mapping: serial CRC
62 ALUT primitives/53 FF, integer 257 ALUT/88 FF/one 18×18
multiplier primitive, no M10K. Not actual Quartus ALM packing/time.
Recommend qualifying serial CRC first, then integer acceleration,
existing HPS FP vs a binary32 FPGA FPU measured separately; no
production MMIO/ISA, ROM, SDK or physical release change.
[Codesign review](Spec/atlas_codesign_review_v1.md).

**CODE2a (30 Dec):** after explicit CRC-first decision, qualify
isolated serial endpoint and optional native driver with exact
capability, fixed19-word count, READY/BUSY/DONE/FAULT, bounded
polling, result status and abort, exact software fallback.
13,470 endpoint checks, 36 complete transactions, five mutants
rejected; 192 actual synchronous CPU cases with absence and
four injected faults. Median checked local CRC 1,614 vs 25,888
native clocks in no-wait fixture (16×), absent +12 clocks.
No production MMIO/ROM or physical release, next actual top and
linked private owner integration.

**CODE2b (30 Dec):** opt-in CRC in actual Atlas16 flat top, classic,
loader/board reset and real IRQ isolation, exact candidate collision
check, no production map allocation. 32 actual top cases/1,006,878
checks; 12 collision profiles, six mutants, full default Hack RTL
suite 76 PASS summaries. Top CRC median 1,614 vs 26,148 clocks,
1,702 under IRQ. Separate true eight-page linked owner fixture:
23 cases × three baseline/absent/working profiles, same 4,624
protected reads and three IRQs; max 256 records 7,038,531→736,882
logical clocks (9.55×). Four added device fault profiles, six owner
mutants rejected. Actual pinned functional SDK32 host/owner/file
proof: 84-record owner 1,146,480→114,386 guest retirements, exact
payload and revocation; bad status fallback, wrong result and
CRC-valid changed record denied. Physical combined top/8-page and
Quartus fit/STA/board still open; no production ROM or SDK released.
[Full review](Spec/atlas_crc32_integration_v1.md).

**AES1a (30 Dec):** shared ROM-native alert builder/lifecycle candidate,
protected inactive-bank installer and optional existing-renderer chrome.
1,111 native calls/858,202 synchronous CPU RTL checks, 38 actual CPU +
bank-window installer cases/465,702 checks (24 delayed response fail-stops),
17 compiling mutants rejected. Three exact native RGB332 frame pairs;
two functional app→alert→native pointer OK/Cancel→original app flows,
three existing PRESENTs each and exact restored pixels. 814 lifecycle,
245 install and 120 chrome words (1,179 total candidate). No released
public SYS, no native production shell/ROM/SDK change or FPGA acceptance.
Next trusted shell binding/placement, real ownership, end-to-end app ABI.
[Review and reproduction](Spec/atlas_modal_alert_candidate_v1.md).

**AES1b (30 Dec):** exact opt-in linked IR2 F2 help through actual
shell/GUI app, guarded native stage and inactive frame, real renderer,
PRESENT, native pointer/key rearm, old pixel/owner/state/source restore.
Actual Chromium direct and verified exported ZIP entry point pass. 23
linked CPU/IR2/bank RTL cases/681,634 checks, 16 timer returns, eight
stage+safe abort, seven denied, eight delayed fail-stops. Six runnable
linked mutants rejected. Existing actual owner grant remains unchanged
on F2 denial, eight prior native private-file payload pairs pass. Four
ordinary command/ignored key budgets exact; GUI launch +4 guest retires.
Common 24,555/24,576 (21 free), page5 2,063 words. Candidate F2 only in
unarmed generic GUI apps; native full public GUI/widget ABI and physical
M10 not yet released. Default ROM/SDK unchanged.
[Review and reproduction](Spec/atlas_modal_alert_shell_candidate_v1.md).

## 2026-12-30 — ROMBANK9j / AES1c (native desktop errors)
User-confirmed F2 PC preview; requested that nonexistent app icons (Terminal in
particular) show a message box without switching to text. Done in explicit
linked 8-bank test image: cold scene staging moved to page6, private native
desktop alert/verified pre-mode file read in page7, common ROM 22736/24576
(1840 free vs 21). Terminal placeholder, real missing Editor/Writer/Calc,
read/checksum/format error, native Enter/Esc/mouse, exact original graphics
restored; installed apps retain native launch/return and F2 help. No redundant
file read; ordinary icon timings within +0.04%. Actual Chromium direct and
extracted ZIP PASS, 10 native alert cases, 3 injected graphics failures safely
quarantined, 5 runnable mutants rejected. 20 stage RTL rows /585312 checks,
23 prior F2 RTL rows /681634 checks, owner/file regressions exact. Source
`Spec/atlas_desktop_missing_app_candidate_v1.md`; exact ledger next to it.
Systembook 364 pages /184 diagrams. PC test only, no FPGA fit/board approval.
Next: retain and restore display surfaces/dirty rectangles instead of full
redraw, deeper ATX3/mode-ACK errors and public shared widget API, DOS writes,
IR2 actual top/M10/M11; separate physical acceptance.

## 2026-12-30 — AES1d (direct graphical launcher)
User verified Terminal dialog, reported transient text and menu fallbacks;
requested only explicit menu returns CLI and configurable boot mode later.
AES1d linked native direct GUI start/close (no TEXT transition), native
Text mode menu event11, no Desktop Escape or X fallback; Files/Terminal
honest graphical placeholders. Deep ATX3 header failure after verified
file load now also native alert after revocation. 24 guest click/escape
paths (12 twice), all correct exact MODE trace; 14 alert cases including
new deeper loader faults, 3 injected graphics faults quarantined, 5 linked
mutants rejected. Offline Chromium direct/extracted ZIP all 12 paths and
intentional app F1 tested. New scene stage 582488 actual CPU/overlay RTL
checks, prior F2 RTL 681634, live private owner and 8 file proof regression.
Common ROM 23005/24576 (1571 free). 367-page system book, 185 diagrams.
No physical qualification or public GUI ABI. Next: native ATLAS.CONF
boot TEXT/DESKTOP setting with safe defaults; file manager and settings
GUI later per user. See Spec/atlas_desktop_direct_launch_candidate_v1.md.

BOOTMODE1 native boot preference candidate verified: actual AtlasFS
ATLAS.CONF selects TEXT/DESKTOP; missing preserves explicit adapter/default,
invalid or unreadable falls back to TEXT with native explanation. 22 complete
guest boots, 58 CPU/IR2 RTL parser cases (275639 checks), 3 mutants rejected;
actual offline Chromium/extracted ZIP and prior direct launch/F2/owner/file
regression passed. Common ROM 23730/24576 (846 free). Systembook 369 pages,
186 diagrams. PC preview, not board release. Settings GUI remains deferred.
Next: relocate cold boot code to recover common ROM, then native Files,
persistent DOS and shared ROM widget services. See Spec/atlas_native_boot_mode_candidate_v1.md.

ROMBANK9k (separate PC candidate) moves cold setup/parser/notice to bank6;
360 common words reclaimed, 1206 free, gate BUSY=5 exclusive; 22 paired
guest boot outputs unchanged, 105 CPU/IR2 RTL rows (303375 checks), four
executable mutants rejected; actual Chromium, desktop/modal/owner/file
regression passed. Systembook 371 pages/187 diagrams. Next Window object
table with typed handles, Closable/Maximizable flags and exact restore
geometry; no minimize before multitasking. See Spec/atlas_native_boot_banked_design_v1.md.

AES2a isolated native Window table and chrome proof: four 16-word records,
one active window, handles, owner/revision, Closable/Maximizable, precise
normal/max/restore geometry and graphical close request. Native titlebar
mask icons, 1122 actual core cases /647441 RTL assertions, 11 exact
backframes, 15 denied snapshots and two fill failures, 7 mutants rejected,
10 actual offline browser actions direct/extracted. Core 1007 words and
isolated chrome 922 words; not yet linked to the 1206-word common headroom.
Window test browser ZIP, not existing AtlasEdit/Writer/Calc or hardware.
Systembook 374 pages/188 diagrams. MenuBar and graceful shutdown design
next after native integration; no real media or shutdown actions.

AES2b isolated native Window drag/resize/property fixture verified: Movable,
Resizable, programmable MinWidth/MinHeight, separate captured preview
and one committed release, all eight edges/corners, native cursor probe,
programmatic property enforcement, Esc/lost/stale abort. 3296 actual calls,
3242199 synchronous RTL checks, 12 executable mutants rejected, 52 exact
offline browser states direct/extracted, 48 graphics-only presents.
Clamped unchanged preview 674 guest retires, no redraw/swap; changed sample
131076 including full redraw. 2526 core +970 chrome +575 outline words,
not yet linked to production. Old AES2a exact regressions passed.
Systembook 376 pages/189 diagrams. Native Calc integration and MenuBar follow.

AES2c protected Window transport isolated proof: native dual table candidate
banks220/221, 66 words + additive check, exact protected load/write/readback,
old snapshot retained on faults. 3296 native calls,699 verified commits,
2597 no writes,13 fault/denial cases +3 executable mutants. Actual CPU
and bank-window RTL full corpus 6486590 assertions, fault holds CPU before
publication; 52 actual browser states/frame hashes identical to AES2b.
Interactive guest count +4.28%, conservative full-table reload budget.
Systembook 378 pages/190 diagrams. Next protected linked allocation and
real Calc app integration, then Editor/Writer and MenuBar. No FPGA claim.

AES2d first real native Calc client/close integration in opt-in IR2 PC
candidate. Existing SDK32 Calc frame, coordinate validation/translation,
shared renderer/hit-test, native X owner-exit, real F2 modal and F1 restore.
3186 record +1737 hit CPU/IR2 cases,2231058 assertions; 15 malformed
frames denied with no blits, one partial chrome failure not presented.
Five executable mutants rejected; 12 exact Chromium states direct/extracted,
24 native desktop actions and 22 boot cases passed. Common 23991/24576
(585 free). 380-page Systembuch,191 diagrams. This is a fixed first app
envelope, not the linked AES2b/c dynamic Window table; no RC1/FPGA claim.

DOS2b private HPS-shaped staged-write host reference on actual DOS2a:
bound opaque owner/generation, one sequential 512-byte chunk upload,
exact retransmission, length/digest, explicit replacement, monotonic
expiry/revoke, latched one-shot commit and read-only UNKNOWN recovery.
4 MiB (8192 chunks) actual persistent write / concurrent duplicate
COMMIT one backend call; actual production read-only C provider pinned
old/new/old exact bytes. 16 groups,10 executable mutants; prior 21
generation and 10 v1 codec groups passed. Readable error messages retain
file, LBA and outcome guidance. No native mailbox/ARM or FAT32/USB yet.
Filesystem explicitly first; Writer ODT, Office and games follow.

DOS2c/DOS2d filesystem-priority native file RPC and captured word port:
C11 HPS-shaped owner/lease/boot and exact independently verified
receipt, AFW1/AFR1 canonical LE CRC frames, 4 MiB SHA-256 staging,
one-shot commit + separate current verification, UNKNOWN fenced.
15 real backend C test groups /15 compiling mutants. Actual ARMv7
Cortex-A9 QEMU and x86 exact 8253 messages, 4 MiB; independently pinned
C read old/new/old exact 4,198,912 bytes; x86 ASan/UBSan (LSan unsupported).
New separate 282x16 candidate RTL single RAM, 234 other register bits,
generic synthesis no latch/SCC, 13,451 port strobes per actual C/RTL
host and ARM run, 16 published responses/18 host frames, read-only
reconcile, actual uncertain result and lost reply fenced, 14 RTL
mutants and nonwrap final ID. Old sector unchanged. No mapped native
guest SYS, physical HPS bridge, target daemon/persistent C backend,
directory ops or FAT32/USB qualification yet. Filesystem first.

DOS2e–g (filesystem first) isolated native CPU file transfer and
checked receipt: 396 outer checks,15 returned frames/121714 retired
instructions,5076 real PUT,930 FETCH and DATA reads each,3 actual saves.
Generic 4512 RAM bits +253 other register bits,315 cells, no latch/SCC.
Exact prior functional owner witness: actual 84-record grant and
10617686 guest retires, independent bind to identical POSIX image;
separate real diagnostic CPU 26920 retires, four complete frames and
fifth withheld on actual runtime media retirement, one save. 13 trusted
reference groups. Native 444-word test ROM validates echoed receipt
fields/CRC before ACK: 24 valid,18 rejected,2 saves incl lost COMMITTED.
Six paired identical byte/image results: +53180..54396 guest retires
for checks; CRC optimization opportunity, no physical timing claim.
11 RTL,14 JS,11 assembled mutants rejected. Systembook 389 pages/196
diagrams. Separate simulation cores, no public SYS or production
aperture, durable boot/ARM persistent service/CDC/remount/FAT32 open.

### DOS2h–j — durable native generation service (verified reference)
Native C journal, durable RPC adapter and AtlasFS regular-image store
qualify exact prior/proposed/observed receipts, monotonic boot and
one-use owner lease, crash reconciliation and independently checked drain.
Actual x86 and Cortex-A9 QEMU C providers produce identical 8,252 complete
wire frames and final image (4 MiB staged payload), no Python write callbacks.
Actual CPU/RTL endpoint plus both providers: 15 complete identical wire
responses, 922,334 retired instructions, 1,850,203 simulation clocks,
CRC-fenced committed reply and actual process exit/recovery. 12+14+12
test groups, 29 compiled mutants rejected. 393-page/198-diagram Systembuch.
This is isolated native/ARM-emulated qualification, not a deployable HPS
daemon, public SYS, physical DDR/SD/USB/FAT32 acceptance or RC1.

### DOS2k — linked native typed file gate (verified alternate profile)
Actual single synchronous Hack CPU executes protected owner publication
then fixed common private call and bank5 AFW1 construction; typed fields,
bounded payload, complete CRC, retired transport and exact/semantic AFR1
verification before ACK. Native C POSIX service/journal receives 12
byte-exact frames; 11 verified replies including errors and one corrupted
real committed reply fenced. 17 malformed local inputs rejected without
MMIO, stale grant epoch denied, real timer IRQ returned, retained old
image and independent recovery. 3,989,055 native retirements, 8,253,173
simulation clocks including loader/peer. Seven compiling mutants rejected.
Common 24,412/24,576, page5 2,094 words; 50,647 existing instructions
unchanged except 312 checked linker relocation words. Systembook 396
pages/199 diagrams. Alternate explicit cold owner profile, fixture supplies
initial app proof and trusted association; no public SYS/current SDK,
physical bridge/board, actual AtlasOS remount or FAT32/USB qualification.

### DOS2l — measured optional reflected CRC acceleration
Native bank5 hardware driver with exact software fallback: seven paired
actual CPU/C-service profiles produce byte-identical 12 request/reply
frames each and identical final persistent image, including error paths.
Full 512-byte chunk 328,107 → 37,470 retirees (-88.58%, 8.76×), simulated
clocks 656,563 → 75,289. Serial and parallel exact same CPU/clock counts;
serial 113 generic LUT proxies/66 FF versus parallel 133/45; provisional
serial choice for current polled CPU, no physical Cyclone V fit/timing.
Missing hardware only +72 retires/block. Six actual linked fault cases,
six compiled driver mutants, seven engine mutants, prior seven linked
mutants and mapped binary equivalence/reset proofs pass. Common ROM
unchanged; bank5 +241 words. Systembook 399 pages/200 diagrams.
Optional alternate test profile only; public SYS, deployed trusted HPS
bridge and remount, physical board/FAT32/USB still open.

### DOS2m – trusted host file service control (verified reference)

Reusable C supervisor now owns live/receipt admission, whole
282-word capture, native durable exchange once, exact 62-word
publication, and actual revoke plus independent drain/recovery.
17 direct real RTL/C groups and one linked actual CPU group:
44 verified frames, 35,736 fixture operations; 11 compiling
mutants rejected; 17 direct groups under UBSan. Six linked frames
and canonical image exactly match direct test; full 512-byte
block remains 37,470 retired instructions. Unacknowledged commit,
lost publication, owner loss during actual save, real pointer
cutover fault and startup evidence remain recoverable or fenced.
No ROM/RTL modification; physical register/CDC adapter, deployed
HPS service, public SYS/remount/FAT32/USB not yet qualified.

Systembuch 402 Seiten mit 202 Diagrammen.

### DOS2n — relative HPS register and dual-clock bridge

Concrete AFSM register/CDC adapter wraps actual file transport
and new reusable C supervisor. Three unrelated clock ratios,
21 total groups, 48 verified guest frames; 1,045,043 total
fixture operations. Six RTL and three C compiling mutants
rejected; normal wire and final image hashes exact DOS2m.
Actual slow-HPS modeled bridge overhead ≈46,283 CPU clocks,
near the current ≈49,152-clock polling budget, excluding
storage. Generic 2,164 LUT6/1,965 FF incl. transport/CDC,
not physical mapping. Next bulk path and asynchronous native
wait/continuation; production owner, public SYS/remount/FAT32
and actual board acceptance still open.

Systembuch 405 Seiten mit 204 Diagrammen.

### DOS2o — autonomous full-frame path and actual native CPU

Distinct AFSB bridge with dual-clock packed capture/reply RAM,
autonomous mover, native bulk C callbacks and actual retired
guest frontend. Three direct clock ratios, 33 bridge/store
groups, 72 normal frames plus error replies; five actual linked
CPU groups, 22 normal frames, two explicit recovery tests.
Same wire/image bytes; host MMIO accesses −85..96%, modeled
bridge 6.45..20.70× faster than word reference. Actual live
full block 38,190/38,790 retires versus paused 37,470,
1,485/2,748 bridge clocks. Explicit 65,000-cycle delay after
real C COMMIT causes existing guest CANCEL/failure and
independent proposed generation recovery; native reply CRC
corruption likewise refused, no replay. Next async wait
with protected native continuation, not a longer spin.
Physical target mapping/owner/boot, public SYS/remount/USB open.

Systembuch 408 Seiten mit 206 Diagrammen.

DOS2p: protected native async wait candidate, explicitly opt-in. Actual
Hack+ CPU/AFSB/C: eleven groups, six normal request/reply pairs exactly
match previous wire/image. 65 retirements to PENDING, full block 38,034
active retires versus old live 38,190. Real 1,500 timer IRQs across
32-bit wrap success; 5,000 ticks after actual COMMIT fails and recovery
confirms generation independently, no duplicate write. Owner, selector,
marker, backward time, high jump, budget and timer faults detected.
Seven compiling omissions rejected; two legacy linked CPU regressions
unchanged. Common ROM 24,517/24,576 words. Protected dispatcher/public
SYS integration, deployed HPS/physical media remain open.

Systembuch 411 Seiten mit 208 Diagrammen.

DOS2q opt-in: actual AtlasOS KERNEL_START programs timer/IRQ; real
render-completion gate admits private grant-bound request, autonomous
pending hold/wake and fixed native return to KEY_POLL without fixture
PC resume. Six normal wire/image pairs unchanged. 200,000 device-clock
delayed reply: 195,476 held clocks (97.738%), 2,262 actual retirements,
four real timer wakes across rollover. Four watchdog wakes recover lost
timer source safely after actual COMMIT, 5,000 accelerated timer IRQs
also expire/recover. 14 actual CPU/AFSB/C groups, prior 3 linked CPU
regressions unchanged; six native omissions rejected. Isolated hold gate proxy 30 LUT6/18 FF, no target
timing proof. App typed descriptor, public SYS/receipt, independent
production trust adapter/boot/mount and actual USB remain open.
Systembuch 414 Seiten, 210 Diagramme.

DOS2r opt-in: actual cold ATX3 loader moved to bank6, fixed shell return
with redundant saved selector, scope and timer-only IRQ checks, selector
readback, no dynamic caller. Common 24,530 → 24,445 words, 85 recovered,
131 free. Paired 1,690 actual shell loader cases, 240 accepted; seven
actual START events with 553,582 identical retirements and exact state/
frame words. Cold invocation +294 retires; 568 precise source IRQs.
14 injected faults and 9 compiling omissions rejected. Next private
event-bound application payload staging, then trusted receipt/public SYS.
Existing browser proof observer is not relaxed; target/HPS/USB open.
Systembuch 417 Seiten, 212 Diagramme.

DOS2s explicit opt-in native ATX3 event payload staging (SYS42, private):
logical heap index and 1–512 bytes copied to a bounded private stage
(4992–5247); metadata 3640–3652, speculative marker 1, committed marker
2 only after successful event and owner/mode/work-bank validation.
Duplicate, failure, stale launch, owner teardown and range gates tested.
16 actual CPU/overlay/DDR test groups, 1,573,085 checks, 458,708 retires,
8 IRQs, 7 rejected compiling omissions; 1,690 loader regressions,
six normal dispatcher frames unchanged. Common ROM 24,574/24,576 words.
Next: recover common ROM, bind typed file operation/name/handle/receipt
and trusted HPS service. No public ABI, actual file write, media access,
or physical FPGA acceptance; this candidate is not a production image.
Systembuch 419 Seiten, 213 Diagramme.

DOS2t opt-in: protected immutable desktop scene staging in IR2 bank7
(BUSY8/EVENT15, fixed caller, saved selector/inverse, scope and IRQ guards,
restore readback), RAM4096–5435 overlap excluded before scene writes.
Recover 2,400 common words, 22,174/24,576 used, 2,402 free.
43 actual CPU/overlay runs, 16 valid and 27 fault cases, 1,119,685 checks,
exact ordered 2,483 prior scene stores; nine compiling omissions rejected.
Actual native shell instruction/MMIO model: exact A/B framebuffers/cursor,
+490 retires per complete desktop rebuild (~0.038% first frame).
DOS2s stage, DOS2r loader/start and normal DOS2q dispatcher regressions
exact counters/data, no hot path penalty. Next typed app request/receipt,
trusted HPS adapter and media qualification; public file API and target
acceptance still open. Systembuch 421 Seiten, 214 Diagramme.

DOS2u explicit opt-in typed app BEGIN (experimental SYS43, exclusive
EVENT16), 56 bytes: op/flags/total size/name/digest. Actual VM event
and accepted native text renderer precede bounded descriptor preparation.
Marker4 materializing; recheck owner/mode/bank/IRQ; marker3 prepared
last, ARM and boot/epoch remain zero. Invalid jobs scrub stage; controlled
owner revoke scrubs prepared/partial descriptor. No HPS submission.
24 actual CPU/overlay/DDR rows, 11,641,009 checks, 24 IRQs, 4 prepared,
10 malformed, 7 traps, 1 busy render, 2 failed events; 1,056 independent
name vectors (170/886); nine compiling omissions rejected. 16 generic
stage cases same outcomes (+356 total retires); seven START events
unchanged; one extra SYS43 loader row intentionally accepted; exact
43 scene regression cases and six C-peer frames (+4 retires per call).
Common 23,104/24,576; 1,472 words free. Next trusted boot/lease association,
native transaction/result/receipt and actual HPS submission; public API,
SDK and FPGA/media acceptance open. Systembuch 423 Seiten, 215 Diagramme.

DOS2v isolated CPU-domain grant echo: authenticated host offer boot/
opaque lease/owner/epoch must match current armed live transport.
CPU scoped read-only boot/owner/epoch, no lease exposure or transport
arm; revoke/fence/reset hide and clear, same-boot epoch replay denied.
224 directed tests, 4,096 random CPU edges / 8,192 comparisons,
15 compiling omissions rejected. Generic synthesis 399 LUT6/274 FF,
zero SCCs; not Cyclone V ALM/Fmax. No new address allocation, CDC,
production witness, firmware integration or physical media. Next
actual AFSB/host offer and prepared native BEGIN in a single fixture,
then trusted transaction/receipt. Separate source-only candidate.

Systembuch 424 Seiten, 216 Diagramme.

DOS2w explicit opt-in: actual ATX3 app native BEGIN, prepared marker3,
coherent read-only grant echo twice, descriptor/owner/mode/IRQ checks,
native AFSB and real C durable supervisor in one simulated core.
Retained state/owner/boot/epoch/Tx/name/total/result RAM3659..3681.
No app-supplied authorization or fixture typed descriptor injection.
14 actual end-to-end cases and 7 compiling omissions rejected; exact
wire/receipt, owner/lease rejects, retained uncertain state, blocked
exit/toggle. Synthetic images unchanged (BEGIN does not write).
24,490 common words, 86 free; native normal BEGIN+render 118,200
retirements, not board timing. All 1,690 loader/7 START, 16 generic
stage, 24 local BEGIN, 43 scene and 6 legacy C-peer regression outcomes
retained; cold loader +10, scene/legacy call +6 retires each, START
unchanged. Next recover shared ROM for native CHUNK/COMMIT/ABORT/
RELEASE; independent production CDC/witness, public SDK, FPGA and
USB/FAT32 acceptance still open. Systembuch 426 Seiten, 217 Diagramme.

### DOS2x/y — bounded native application SAVE (opt-in)

DOS2x banks the cold write dispatch/reply on page 7: 23,491 common ROM
words (1,085 free), 999 recovered versus DOS2w. DOS2y extends the protected
application stage with SYS44/EV19/type5, 56-byte header and 0–456 payload
bytes. One native event drives actual BEGIN, optional CHUNK, COMMIT,
RELEASE through the trusted C peer on a synthetic regular image. Native
transaction ID and verified receipt are retained; invalid/uncertain result
is fenced, no automatic retry. Private scratch 3682–3706, 3720–3731;
SYS43 remains BEGIN-only. No default profile change, bulk guest API,
physical ARM/FPGA/SD/USB/FAT32 or power-loss acceptance. See
Spec/atlas_atx3_file_save_v1.md and associated executable test reports.
Systembuch 427 Seiten, 218 Diagramme.

### DOS2z — native multi-event file stream (opt-in)

Native SYS45 continues the existing owner-bound SYS43 BEGIN using
1–510 bytes per CHUNK; COMMIT/ABORT and verified RELEASE, native
32-bit byte position at RAM3707–3710, no guest-supplied offset/ID.
Verified no-request local denials, fail-stop on invalid grant/reply,
receipt and diagnostics with C service, exact synthetic persistent
images including 515 and 1,020 bytes. 16 integration cases with
69 exact wire exchanges, 1,095 assembled arithmetic cases and
two rejected arithmetic mutations; 14 prior BEGIN and six SAVE
regressions plus 12 C-store tests. Blocked read/write and read/write
timeouts retain unchanged image, LBA and diagnostics; timeouts three
attempts. Common ROM 23,889 words (687 free), bank7 6,399. Full
large-file RTL test is separate; 4 MiB is a checked limit, not a
physically proven file transfer. No public SDK, production ARM/HPS,
SD/USB/FAT32 or board acceptance. Systembuch 428 Seiten, 219 Diagramme.
Next: guest-visible owner-bound receipt/status query and public API
integration, actual HPS witness/production end-to-end media path.

### DOS2aa — owner-scoped file status query (opt-in)

Native VM SYS46 pops an index 0–11 and pushes only static status fields:
transaction state, result class, error/outcome, position/total, LBA,
phase/attempt and errno. Valid current KEY/ACTION scope, current grant,
retained owner/mode; invalid index, foreign or unavailable scope denied.
No raw transaction/grant/boot/epoch or arbitrary kernel memory, no
transport operation. Tested 13 VM-model cases, three rejected compiling
mutations, three actual native C-peer cases with 180 app comparisons and
15 wire exchanges, six prior SAVE regression cases and representative
STREAM. Common 24,174 words (402 free); bank7 unchanged. Systembuch
429 Seiten, 220 Diagramme. Public API bindings, production HPS/SD/USB/
FAT32 and FPGA acceptance remain open. Next: native public API and
cycle/ROM optimization, HPS witness/daemon and reliable real-media path.

### DOS2ab/ac — coherent HPS-only file grant bridge and C binding

Relative AFGE HPS-only port transfers an immutable complete offer through
a single asynchronous mailbox to the CPU-domain echo, actual C supervisor
bind/ARM epoch, exact accepted CPU tuple/epoch checked twice. STOP,
reset inhibit, malformed stage/ACK and HPS access loss fail closed,
no offer or file mutation replay. Integrated AFSB+AFGE blocks guest
commands without an active grant and withdraws after grant loss.
7,465 RTL checks across six clock ratios; nine compiling mutations
rejected. Exact unchanged ROM; ten native application scenarios, 44
file exchanges and ten bind/lifecycle cases (nine faults plus fresh
rebind) passed with actual C+RTL and synthetic regular images. No direct
fixture grant offer in this profile. Previous echo/AFSB/native regression
passes; same normal model retirements 1,013,783, slow case +12.
Generic structure 1,332 LUT6/1,602 FF versus prior 399/274, zero SCC.
Not Cyclone V timing/ALMs, physical SD/USB/FAT32 or ARM hardware.
Independent CPU native owner/mount witness and ordered privileged
physical HPS mapping still need production integration. Systembuch
430 Seiten, 221 Diagramme. Next: independently derived native owner
scope and real board HPS storage service.

### DOS2ad — derived native owner/scope witness (opt-in)

Fixed authenticated ROM monitor mirrors actual CPU retired writes to
17 documented kernel words and checks current owner/mode, protected
gate, bank/PC, stage/transaction and IRQ scope. No testbench calling or
guest-supplied scope in this candidate. 32 directed checks, 13 rejected
compiling mutations; eight real CPU/ROM/AFSB/AFGE/C-peer scenarios
(34 exact wire exchanges, 8,219,859 independent observation checks)
retain wire results and model retirements exactly. Same ROM SHA/profile;
generic structural 178 LUT6/272 FF, zero SCC. Independent authenticated
ROM and CPU-local RAM ownership, HPS boot/lease/mount witness and
physical device mapping remain production requirements. No SD/USB/
FAT32 or FPGA/ARM hardware acceptance. Systembuch 431 Seiten,
222 Diagramme. Next: actual top-level board-ready protected profile
and privileged HPS/Linux storage daemon, exchange media.

### DOS2ae: eight-bank logical system top
Actual atlas16_top overlay now parameterizes 4/8 pages with 16/17-bit
physical loader address/count, 3/4-bit page count and 2/3-bit selector;
default unchanged. Full RTL load and verify, corrupt final word denied,
every bank executed, timer IRQ in final bank returned, highest physical
word retired, warm and board reset checked. 721,063 (4-page) and 1,114,355
(8-page) checks; prior top 624,548 and invalid selector 45, isolated
8-page store 1,990,788 and CPU 270,568 checks; CRC collision 12x16.
No native file MMIO physical allocation or board fit. Next protected
fixed-ROM file aperture routing and HPS/Linux integration.

### DOS2af: protected file transport in actual logical top
Explicit eight-bank pinned ROM candidate, CPU AFSB/CRC/AFGE echo
read/write mux, separate relative HPS ports, actual retired native
scope, fresh held post-verification ROM-trust edge and independent
HPS owner inputs. Default off, incompatible selector/config blocked.
Eleven RTL cases, 2,713,161 checks, six rejected compiled mutations,
three clock ratios, 282 request and 62 response words exchanged via
actual CPU/HPS top, CRC32 and grant echo exact, revoke on trust/owner/
HPS loss or CPU reset. Fixture ROM qualification TEST ONLY; prior
pinned native/C-peer verification separate. No real digest admission,
physical Qsys/board/ARM/SD/USB/FAT32 proof. Native polling retained;
actual timer/IRQ qualified wait, trusted HPS service and mount
identity next. System book 433 pages.

### DOS2ag: pinned Linux mount identity and guarded regular-image store
Private root FD, exact dev/inode/mount ID/namespace, no symlink path
components, sticky revoke and exact FD guard. Actual C durable store
with ACCESS/UNKNOWN on mount loss (no unverified UNCHANGED, persistent
pending journal), original/replacement images checked; eight witness
groups, six guarded cases, five rejected compiling mutations, 12 store
and 14 durable regression tests; previous 29 store mutants. Bounded
32-transfer proof + phase/flush/commit checks, 4 MiB host byte oracle;
paired host guarded timing 1.0283 s per-sector versus 0.0871 s batched
(different samples, not HPS cycles). Private regular images only, no
physical media mount/USB/FAT32 or ARM hardware proof. Next: trusted HPS
supervisor/boot/lease/live witness and safe drain/eject.

### DOS2ah: trusted HPS Linux regular-image service lifecycle
Owned guarded journal and volume FDs, separate configured roots, actual
inspected receipt, authenticated external owner ingress, AFSB and AFGE
coherent relative windows, explicit startup/finish/retained recovery.
Before non-SNAPSHOT GO/enable/AFGE ACK and grouped payload, independently
recheck roots and both live callbacks; drain control remains available
after loss. Actual pinned ROM/CPU + C service: 515-byte native save,
five exact wire pairs and 1,013,783 retires identical to prior, 1,029,720
witness checks; corrupt COMMIT recovery identical (1,032,244 retires),
lost AFGE STOP prevents early recovery/close. Synthetic path loss during
response staging: zero post-loss PUBLISH GO, exact proposed image
recovered on explicit fresh service boot, no replay. Six lifecycle
cases, four guarded journal cases, eight configuration checks,
five compiled mutations rejected; prior regressions. Source-only
regular images, board identity fixture, no real ARM daemon/MMIO,
SD/USB/FAT32/eject or FPGA acceptance. Next: trusted physical board
adapter/boot authority and actual FAT32 exchange path.

### DOS2ai: real FAT32-format regular-image PC interchange reference
Strict root 8.3, FAT mirrors/chains and backup/FSInfo validation,
bad/missing/blocked cluster handling, copy-only create/replace,
explicit AtlasFS import/export with exact content, exclusive new
regular-image CLI. Actual mkfs.fat 4.2 64-MiB volume, mtools 4.0.48
independent read/write and six fsck.fat-clean generated images including
4 MiB; 19 negative cases and seven rejected executable mutations.
Verified extracted German PC ZIP test kit with real FAT32/AtlasFS
images and CLI, originals retained. Physical Windows mount, HPS
Linux vfat, native AtlasDOS mount/eject, SD/USB/FPGA remain unqualified.
Source and generator public; actual test archive delivered separately.

### DOS2aj: guarded Linux vfat exchange candidate
Separate mounted-volume witness checks kernel fs magic, exact mountinfo
ID/root/path/device/options, fdinfo, namespace and pinned FD; no fallback
to ordinary directories. C exchange creates only new 8.3 root files with
guarded 64-KiB batches, exclusive stage, fsync/readback, no-replace
publication, final sync/verification; late or uncertain errors sticky
and no replay. Verified 34 mountinfo fixtures, 7 live non-vfat rejections,
21 POSIX fixture groups (4 MiB), 16 syscall faults and 14 compiling
mutations. Flush/session close is NOT physical eject. Actual kernel
vfat/FAT32 volume, ARM/HPS, explicit replacement, native guest transport
and physical SD/USB/Windows acceptance remain open. No media touched.

### DOS2ak: exact AtlasFS/external file handoff on x86 and ARM
Guarded current-receipt-only source read and typed export to create-only
exchange; import stages and SHA-verifies bytes without a new write lease.
Existing C durable FWR actually commits the staged bytes in the fixture.
4 MiB exported, 515 bytes imported; x86 and Cortex-A9 QEMU identical
export/import SHA-256 and final canonical generation-1 image. Six C test
groups and six rejected compiling mutations; guarded data opens pin file
type before reading; separate disk-full/digest-mismatch errors. Real
mount/physical HPS/FPGA/USB, guest routing and eject still unqualified.

### DOS2al: source-only separate HPS AFSB/AFGE Qsys windows
Stage A relative aperture checked in both LW and ARM maps; candidate
AFSB 0x40400 / 1024 B and AFGE 0x40800 / 128 B after proposed ATB1.
Prior topology preserved; two isolated same-host-clock conduits only,
no owner/ROM authorization. 4,096 RTL routing/reset checks, four
compiling defects and 15 synthetic generated metadata/HDL defects
rejected. No actual Qsys generation, board binding, physical address,
fit/programming or physical MMIO permission. Full QIP/authority and
board integration remain open.

### DOS2am: independent held ROM proof and source-only board shell
Full combined canonical Qsys/source/QIP inventory and DDR/ATB1/new-window
review (21 rejected synthetic defects); actual ATB2/ATO2 plus full native top,
fixed actual-readback ROM pin, real separate STOP/drain witnesses, fresh
trusted management/owner with monotonic identity; 42 authority checks,
12 compiling defects rejected. Two actual 90,112-word image loads in full
top RTL, 180,228 typed operations each: original pin ran (102 retires),
different self-consistent image remained held (0). Old top/packed/AFGE
regressions and full/wide/native project identity retained. New shell
preserves physical pins/99 old Qsys bindings; independent durable trusted
provider deliberately unresolved, synthetic interface elaboration only.
No physical Qsys generation, timing, FPGA/HPS or USB claim.

### DOS2an: controlled external release ticket and live native drain gate
Actual native idle/clear journal and both repeated STOP/drain statuses
required, stable capability/snapshot and guarded roots. Production paired
vfat session flushes, rechecks, consumes volume handles; namespace-pinned
ticket permits fresh read-only original-ID/device/path/alias checks.
31 mountinfo and 9 POSIX/synthetic lifecycle groups, 13 compiling defects
rejected; actual C/native RTL gate tests separate false drain, active
grant, lost read, unstable snapshot and sticky root loss, 3 rejected
mutations. Actual corrupt-commit CPU RTL (1,044,990 checks) denied
release until the recovered journal and final drain were verified. ARM
QEMU parser/exchange regression exact. No actual mount,
unmount, USB power-off or physical eject; board/guest routing still open.

### DOS2ao: whole block-disk verification and one-shot normal unmount
Original process-local admission serial, fixed sysfs diskseq/geometry/
partition link+inode inventory, holder/slave and swap exclusions,
complete non-propagating mount-table evidence in repeated snapshots.
Separate privileged adapter requires undefined independent admin guard,
root-owned nonsymlink parents, fresh actual vfat proof, and one normal
UMOUNT_NOFOLLOW attempt; no replay, no force/lazy, uncertain result
never success. 26 scope + 17 adapter groups, 22 compiling mutants
rejected; 7 identical actual-C x86/ARM QEMU results. Prior vfat checks
retained. Test fixtures never invoke real unmount. Physical USB/HPS,
exclusive broker/provider, actual mount, FPGA and guest routing open.

### DOS2ap: isolated namespace admin broker and actual native release lease
Single-task root dedicated process, one distinct pinned mount namespace,
recursive private propagation and fresh complete procfs check. Actual
native service owns opaque exclusive release lease with double gate,
sticky loss, final gate and fenced rebind after uncertainty. Real broker
guard combines service lease, same namespace/process and original ticket;
normal unmount candidate composed under guard. 17 broker +4 release-
lease groups against actual C/ROM/CPU RTL and wrapped kernel metadata/
calls, prior seven service groups and eight configurations retained.
14 compiling service/broker defects rejected.
ARMv7 Cortex-A9 cross compile of production C, previous seven exact
ARM QEMU adapter cases retained. No actual namespace/device mount or
unmount was executed. Physical board-side management provider, HPS
register mapping, real vfat/USB and guest routing remain open.

### DOS2aq: managed durable host owner issuance
Actual journal boot, monotonically consumed per-boot lease and exact
guarded current receipt form immutable one-shot proposal; managed mode
rejects arbitrary caller ingress even without pending plan. With plan,
other bind/finish/close/release excluded. Actual activation rechecks
clear journal/serial, receipt, both independent live port callbacks;
native grant then performs existing protected protocol. Six managed
native groups, two broker integration cases, actual native guest
515-byte SAVE (1,013,783 retires / 1,029,719 witness checks) and corrupt
COMMIT recovery (1,032,244 / 1,044,989). Same guest retirements as earlier,
new owner denied until verified final journal drain. Seven compiling
managed-owner mutants rejected. ARM cross compile.
Physical board provider and hardware mapping remain open.

### DOS2au: live-document SHA-256 source candidate
Separate bounded 16-bit stream around the existing compressor, not the
pinned overlay loader. 106 messages including 4 MiB, 8,826,349 RTL checks;
4 KiB 6,404 and 4 MiB 6,422,660 isolated clocks; eight compiled mutants.
Fixed slots reduce estimated ALUT primitives 5,279 to 3,428 at identical
clock count. No production bus, MMIO, ROM or hardware changes. HPS
OpenSSL pure-memory comparative benchmark prepared; actual HPS cycles and
owner-bound immutable buffer service remain open. ROM pinned loader
regression 10,863,535 checks, exact prior budget.

### DOS2av: actual Quartus 25.1 Qsys generation reviewed
Owner-generated Qsys exit 0 (45 modules, 113 reported files). Actual
merged reset serialized under overlay name; child translator, agent and
FIFO clock/reset and endpoint ports verified. 136 generated ports, 36
AXI, 256-bit DDR, 119 QIP refs, eight exact custom sources. 18+8 synthetic
and nine real-tree defects rejected; prior 14/21/15 retained. Source-only
analysis kit uses 72 Atlas files, local 133 exact generated inputs, actual
header stub closure. Owner has kit, actual map evidence pending. No fit,
programming, protected HPS deployment or physical acceptance.

### DOS2aw
First actual Quartus Map rejected three SystemVerilog parameter-header
localparam declarations. They are now local body constants and direct,
identical port-width expressions. Both ATO1/ATO2 exact RTL cycle budgets
and full system top regressions pass. R2 analysis-only kit delivered;
actual map retry pending, no resource utilization yet.

### DOS2ax actual Quartus R2 Map successful
Owner R2 Analysis & Synthesis exit 0: 0 errors, 205 warnings; estimate
14,314 ALMs, 20,386 combinational ALUTs, 19,278 registers, 1,924,128
block memory bits, 2 DSP blocks, 172 pins. Confirmed complete 90,112-word
overlay inferred in block memory (1,441,792 bits). Actual fitting and
TimeQuest pending, separate gate kit delivered. Logical ownership
monitor tests check 90,026 edges over ten clock cases with 687
different-bank concurrent accesses and two mutants rejected. 34
mixed-clock RAM warning and 35 ignored async_reg attribute instances
remain physical CDC/STA gates; no RTL production changes or board release.

### TimingFix R1: actual Fitter successful; RTL timing corrections
Actual R2: 13,800/41,910 ALMs, 265/553 RAM blocks, 19,388 registers,
1,924,128 block-memory bits, 2/112 DSP blocks, 172 exact intended pins,
four reviewed reserved JTAG pins. Fitter and STA process exit 0 do not
imply timing closure. Slow-cold sys_clk setup -4.074 ns, slow-hot
-3.187 ns; all 32 dedicated HPS DDR timing margin rows nonnegative.
Detailed paths proved the RTC modulo chain and ROM-pin-to-file path.
RTC divide removed via exact bounded residue logic; SHA equality bit
registered with actual readback digest. Four source RTL changes only;
no relaxed SDC, clock change or protocol cycle changes. Logical tests
pass; fresh actual R1 fit/STA requested. Physical release remains open.

### DOS2ay: live-document immutable capture reference
Private bounded HPS C snapshot scoped to independently supplied owner,
boot/lease and exact volume receipt. Sequential 512-byte copies, seal
SHA, read only sealed copies, monotonically increasing snapshot ticket,
sticky loss/revoke. 16,450 typed checks, 4 MiB complete readback, actual
FWR 515-byte synthetic image SAVE, 11 compiled mutations, allocation/
hash fault injection, x86 and emulated ARM exact hashes, 15 existing
FWR RPC groups. No production/native route or media authorization.

### TimingFix R2 — parallel exact identity match
Actual R1 Map/Fitter/STA all completed with 0 errors; 13,586/41,910
ALMs (214 fewer), 265/553 RAM blocks, 2/112 DSPs, 172 intended pins
matched. The worst sys_clk setup improved from -4.074 ns to -0.928 ns
(slow hot); cold -0.757 ns. Same-domain Fmax 47.78 MHz worst, not a
full timing signoff. Detailed report now identifies owner identity
comparison/control, not RTC or ROM digest, on all 80 targeted worst
paths in each slow corner. R2 deliberately preserves 24 parallel
six-bit comparison nodes for the full 144-bit exact identity and
their combinational reduction in both board authority and supervisor.
No SDC, clock, CPU cycle or dynamic revocation changes. RTL owner
tests pass; fresh actual R2 Map/Fitter/STA evidence pending.

### TimingFix R3 — separate pure file-store datapath
Actual R2: Map, Fitter, STA and targeted TimeQuest completed successfully
as tool stages, but setup closure failed: cold -1.314 ns, hot -1.354 ns
(sys_clk 50 MHz); TNS -232.436/-275.990 ns; hold +0.076 ns. 13,640/41,910
ALMs, 19,422 registers, 265/553 RAM blocks, 2/112 DSPs; 172/172 pins
and all 32 dedicated HPS DDR margins matched/passed. The worst path
changed to HPS mailbox saved_data[24] through DDR revoke/hold, native
file read selection, CPU ALU and file transfer capture memory. The actual
file frontend accepts pure writes only (read intent must be false), hence
this memory-read-to-file-write data cone is unnecessary. R3 calculates
exactly the same ALU result from A/D independently for that path. The
ordinary Hack CPU ALU, retirement, revoke/match checks, clock and all
constraints remain unchanged. No added CPU cycles. Fresh R3 actual
Map/Fit/STA is required; no physical access authorized.

### DOS2az: isolated native frozen-document serialization
Actual synchronous Hack CPU executes a bounded A/D ASCII packer of the
existing local ATX3 Writer layout. Scope/owner/version checks before and
after copy, exact odd padding, zero rollback and no overwrite of a busy
snapshot. 84 actual RTL cases, 1,955,636 retires, 43,008 exact packed words;
five mutations rejected. 414 ROM words, maximum 54,417 retires; no current
ROM or physical map change. The trusted freeze/version source, exclusive
scratch allocation and actual authorized HPS/FWR path remain open.

### TimingFix R4 — distinct sector stage write marker
Actual R3 Fitter and STA stages completed, worst 50-MHz sys_clk setup
cold -0.579 ns, hot -0.612 ns; TNS -71.789/-91.941 ns, hold +0.076 ns.
13,588 ALMs, 19,425 registers, 265 RAM blocks, 2 DSPs, 172 correct pins,
all 32 dedicated HPS DDR margins nonnegative. Targeted reports now
identify HPS mailbox saved_data through revoke/hold and CPU read ALU,
sector fetch/index and command decode into the sector cpu_seen bitmap.
R4 uses the already registered stage-write index and exact offset-5
strobe, which cannot overlap offset-4 fetch or offset-0 command. The
separate generic transport retains the previous rejection semantics.
RAM address/data controls, ready/transfer/state, read/write/error and
revocation behavior are unchanged. No new cycles, no clock or SDC
change. R4 actual Map/Fit/STA and independent CDC/IO gates remain open.

### DOS2ba: actual banked Writer event to snapshot (test-only)
The native loader and synchronous CPU execute Writer edits, seal the
inactive state/frame and restore the bank before invoking DOS2az at the
successful YIELD edge. Explicit request fixture only; no fabricated
work document and no event-return race (22 events, 10 captures, 5,120 exact packed words). Existing staging and metadata
collisions with modal/LOAD/BASIC forbid a persistent production snapshot
until a separate lifetime or storage reservation is proven. Active ROM
and TimingFix R4 kit remain unchanged; no physical media operation.

### DOS2bb: cold committed-state bank snapshot (test-only)
Separate cold capture derives the active state bank, selects with WP,
reads only protected committed bytes, validates and restores the original
selector before ready. Poisoned event work never accessed; injected read
fault fail-stops before ready. No ordinary event code changed, no active
ROM/FPGA/physical media modification. Storage lease/authority still open.

### DOS2bc: actual native snapshot → sealed C capture → FWR test image
Exports ten verified real RTL Writer snapshots, feeds a private C
adapter that checks live identity/receipt/version/exclusive state on
both fixed blocks and after hashing, requires verified scrub/release
before returning sealed bytes. Exact final native document successfully
saved through existing real C FWR into synthetic image. 114 typed
checks, 29 fault variants, eight rejected mutations. No physical native
provider, new ROM/FPGA or media changes. R4 still awaiting actual Fit.

### DOS2bd: exact loaded SDK Writer code proof (opt-in)
Actual CPU compares all 1,480 pinned loaded words rather than filename
or checksum, grouped OR/AND exact, 1,493 RTL cases incl every mutated
word. Explicit cold gate links into prior DOS2aa with owner/phase checks;
22 linked cases and 12 ordinary key/render pairs with identical cycles.
Common 24,314/24,576, page6 7,389/8,192; active ROM/R4 unchanged.

### DOS2be — exclusive native Writer snapshot lifecycle and live C FWR
Exact genuine image verified, actual native nonwrapping owner-version,
read-only cold capture, fixed held scheduler wait, verified scrub and
release; timeout/mismatches fail-stop. Native linked model and actual
CPU/bank RTL (4 cases) passed. Two actual native model edits traversed
live C ingest and C FWR to exact synthetic file image. Physical HPS ACK
and transport still fixture-only; active ROM/R4 unchanged.

### DOS2bf — ADC1 private transfer on existing mailbox (source-only)
Separate typed fixed-size ADC1/ADR1 capture wire, no FWR mutation until
native source scrub and response delivery observed. Real RTL mailbox +
C supervisor/durable journal/store tests with actual model native
snapshot; 132 frame results, 26 supervisor results, 9 mutants denied.
Existing FWR traffic unchanged. Actual native sender/physical witness
and R4 Fit/CDC outstanding.

### DOS2bg–DOS2bi — actual native typed transport and private coherent witness
The explicit DOS2bg ROM emits complete ADC1 frames and validates ADR1,
scrubs 512 words and verifies native release. It is not the R4 hardware
ROM. DOS2bh independent retired-PC witness validates ordered scrub,
actual request/ACK identity and native return; DRAINING is incomplete,
not delivery. DOS2bi adds coherent source-only independent HPS/CPU tag
and nonce query. Six clock ratios, 3,708 dedicated checks; 42 coherent
queries over 17,796 real linked model/RTL mailbox trace events, 7,435
witness checks; 13 CDC mutants rejected. R4 timing/physical CDC and
actual privileged HPS provider/public SAVE/FAT32 integration open.

### R4/R5 and DOS2bj
R4 actual final fit: hot setup -0.101 ns, TNS -1.355 ns, cold Fmax
50.33 MHz/hot 49.75 MHz. 172 expected pins matched; zero negative HPS
DDR margins. R5 only Fitter initial placement seed 2, all logic and
constraints byte-identical; actual R5 and independent CDC/IO pending.
DOS2bj source-only ADW1 relative window and trusted C witness client
verified, including actual native instruction-model/real RTL transport
and same C durable FWR synthetic save. 3,838 window and 54 client checks;
19 executable RTL/C mutants rejected. 69 coherent queries, 5 captures
and 6 fault paths. Full CPU RTL, privileged physical HPS binding,
native SAVE and USB/FAT32 acceptance remain open.

### R5/R6 and DOS2bm
Actual R5 50 MHz timing checks passed (+0.365 ns hot setup, +0.076 ns
hold). Independent CDC reports show KEY0 accounts for 19,637 of 19,766
unconstrained input paths; no calculated design MTBF. R6 isolates
raw board reset with a three-clock release, tested in RTL and delivered
for fresh Quartus verification; no programming until independent
CDC/I/O and driver checks. DOS2bk/bl integrated actual CPU, retire
monitor, guest frontend, AFSB, ADW1 and C witness; DOS2bm adds the
one-shot, host-selected destination save coordinator using the actual
durable C FWR/journal. The exact native capture was saved and verified
in an isolated regular-image test. Guest SAVE/API and physical FAT32,
USB and board acceptance remain open.

Actual R6 subsequent physical toolchain report: 50 MHz timing checks
nonnegative, worst setup +0.232 ns/hold +0.076 ns; 132 instead of
19,766 unconstrained input paths. Fresh CDC details pending.

R6 CDC report completed. Raw KEY0 now reaches exactly three
synchronizer registers. 132 input paths, 328 output paths classified;
five automatic candidate chains, no computed design MTBF. R7 marks
seven exact FPGA synchronizer starts and combines fresh fit and
CDC inventory in one run. Actual R7 result pending.

Actual R7 Map/Fit/STA and integrated CDC archives match the exact
package and each other. 50 MHz checks remain nonnegative (+0.232 ns
setup, +0.076 ns hold), all 172 pins match; five AUTO chains with no
MTBF. Quartus warning 136021 explicitly preserved braces as part of
all seven target names in both metastability assignments. R8 corrects
only the 14 literal QSF target spellings; fresh actual fit/CDC pending.

DOS2bn: an opt-in trusted destination job now binds filename/replace to
an exact admitted grant, prior receipt, epoch and native version before
capture. The terminal typed result survives repeated reads, and can
only be cleared after independently proven supervisor finish/drain;
uncertain writes are never replayed. Actual CPU/ADW1/C synthetic save
composition passed. Physical HPS authority, guest UI/SAVE and FAT32/USB
acceptance remain open.

Actual R8 Map/Fit/STA/CDC PASS for 50 MHz constrained paths and seven
explicitly identified FPGA synchronizers. +0.585 ns setup, +0.076 ns
hold; four corners each include all seven intended chains in reported
MTBF, greater than one billion years per chain (model estimate). Two
automatic generated HPS reset chains remain uncomputed; independent
HPS peripheral IO and privileged driver gate still precede programming.

DOS2bo: opt-in managed host service owns document job with real AFSB
and AFGE transport/grant, actual guarded disposable image and journal;
AFGE status is continuously checked at private save boundaries.
Joint drain before result retirement, no journal release after ambiguous
AFGE STOP, read-only recovery before acknowledgment. Board HPS hard IO
pin review reconciles all 41 actual fitted ports to the board manual.
Physical ADW1 mapping, pinmux/driver/electrical review and actual media
remain open. The final publication will include version-pinned web and
offline simulator and exercise materials for readers without FPGA.

DOS2bp: managed ADW1 C witness client can keep the monotonically
increasing nonce across exact new leases within one durable boot and
coordinated reset generation. Actual HDL/CDC test passed 1,2,3 GO/ACKs
without reset; changed reset identity or ambiguous GO poisons old client.
R8 original Qsys handoff matches all 133 sources, seven hard pinmux
interfaces and three generated reset controllers audited; actual boot,
privileged driver and mapped ADW1 remain open.

DOS2bq: actual packed AFSB requires a new opt-in WNS1 read-only
post-capture/pre-response SNAP to support the actual ADW1 C client.
Managed service now owns ADW1 across leases and pins the same reset
generation, with the three-port joint drain gate before any durable
journal release. 21 RTL profile/phase/clock cases and 18 managed
service cases pass, including 16 monotonic ADW1 GO/ACKs across two
committed documents, six missing-proof recoveries and two sticky reset
faults. 11 compiling C/RTL mutants rejected. Existing R8 profile has
neither ADW1 nor WNS1; no physical access authorized.

DOS2br: exact linked Writer on synchronous CPU, actual bank
transport/retirement monitor, authenticated AFSB/AFGE, ADW1 and
managed host C service now tested together. Successful native
document saves on real simulated ports plus drain-loss recovery,
ambiguous ADW1 observation and CRC corruption verified. AFGE
withdrawal independently fences AFSB; exact pre-withdrawal IDLE
preparation freezes trusted operations and final release still needs
all three drains. 6,434,094 simulated clocks, 7,098 checks and 25
actual ADW1 GO queries across four cases. Physical HPS context,
mapping, privilege and separate fit remain open.

DOS2bs: actual HPS-clock association for ADW1, from exact acknowledged
WNS1 SNAP metadata and synchronized AFGE activity, replaces raw
CPU-to-HPS context fixture in the linked native test. Four actual
CPU/three-port cases still pass (6,434,402 clocks, 7,098 checks,
25 GO queries), six new profile/clock context cases, five new
mutants and AFGE regression 7,687 checks/nine mutants passed.
Proposed separate ADW1 128-byte relative aperture collision checked
against all four actual R8 metadata views, 18 modified maps rejected.
No generated ADW1 profile or physical access yet.

DOS2bt: actual document-only three-port source component encapsulates
retired submit/ACK witnesses, authenticated ports and HPS-side
synchronized ADW1 CPU drain. Same four linked CPU cases pass
(6,434,402 clocks, 7,098 checks, 25 GO); three separate hardware
trust admission denials tested. Distinct ADW1 Qsys source derivation
preserves prior modules, routes, exports and clocks/resets; five
mutated sources rejected. No board shell or generated Qsys/fit yet.

DOS2bu: actual atlas16_top mutually exclusive source-only document
route, opt-in WNS1 and ADW1, default legacy hierarchy preserved.
Seven actual top profile/access tests and four compiling mutants,
prior full legacy top fixture 271,798 checks passed. Icarus-only
temporary equivalent ALU port alias works around existing compiler
assertion; original CPU source unchanged. Exact document ROM loader,
code-protection gate, supervisor three-drain identity, new shell
and physical qualification remain open.

DOS2bv: Writer executable locked in actual document top at admitted
retired gate before native compare. Attempts blocked before RAM
and sticky owner revoke; guest/reset cannot unlock. 25 directed
guard checks, 9 compiling mutants, actual full-top RAM protection
270,402 checks plus bypass mutation rejected, exact 4 linked
CPU/C cases and 3 trust denials passed. Exact separate board
loader/authority and supervisor integration next.

DOS2bw–ca: independent document board authority, v2 typed AFSM,
separate Qsys/source shell and managed C client validated. Exact two
ROM readbacks total 10,644,860 actual RTL assertions; only pinned ROM
starts. Actual ADW nonce reset freshness, owner consumption and four
native save/error cases checked, 7,659 CDC/window assertions plus 12
service checks and 11 compiled defects rejected. User Qsys source kit
delivered; actual generated evidence and physical driver are open.

DOS2cb–cc: optional AFSM v3 word 19 read-only lifetime diagnostics,
actual top observations, separate new shell with identical Qsys/pins,
and explicit bounded C client. V1/V2 reserved word unchanged;
11 v3 RTL and 11 v3 C mutants rejected. Exact pinned full top/v3
ROM run 5,322,468 assertions; wrong legacy image 5,322,445, zero
retirements (10,644,913 total). Native
managed owner plan C/RTL test, wrong profile rejection and read-only
stable observations passed. Actual durable binding, Qsys evidence,
physical fit/CDC and protected HPS transport remain open.

DOS2cd–ce: opt-in 160-byte ABR1 journal reset identity ledger and actual
native document service generation guard. Nine POSIX tests, twelve
compiled mutations, 12 prior journal and four guarded regressions;
actual pinned CPU/three ports normal and drain-loss total 3,908,324
clocks and 3,964 checks, independent receipt loss blocks save. The
protected reset provider remains a fixture; no real media qualification.

DOS2cf: external AFSM v3/ABR1/managed native service lifecycle now
joins explicit typed owner publication, independent raw observations,
immutable platform event and supervised STOP_OWNER before journal
release; actual linked simulator tests, not physical board qualification.

DOS2cg1–2: fixed-width protected kernel transport policy and real Linux
character-device wrapper (no device registration without independently
qualified provider), C device client and Python typed ATB2 adapter.
Generic x86-64 and ARM EABI5 kernel module builds; actual simulated
pinned native CPU/AFSM/three ports with protected dispatcher passed.
Physical configuration/reset/resource provider, generated Qsys and
DE10-Nano target kernel, fit/CDC and board/storage acceptance remain open.

DOS2cg3a: explicit v3 generated evidence review, narrow byte-identical
v2-to-v3 Qsys-generation reuse, canonical pinned QMR1 map and actual
kernel resource validation required before device registration. Synthetic
review and generic ARM/x86 builds pass. Actual generated evidence and
protected configuration/reset source remain open; no device mapping.

DOS2cg3b: single kernel-boot anchor now mints immutable event/session
identity; one-time char-device binding after independent ordered
reset/configured/released observations, sticky fence and separately
witnessed retirement. 743 host checks/26 executable mutants; actual
RTL/native document/ATB2 composition, normal native clocks unchanged.
Generic ARM and x86 built-in archive and inert module builds pass.
Actual protected manager load/reset observer, board-specific continuity
and drain, Qsys/Quartus evidence, client boot-pin publication and
DE10-Nano acceptance remain open.

DOS2cg3c1: actual Linux FPGA Manager load path in kernel source now
owns an exact Cyclone V manager in a dedicated worker and binds one
size/SHA-pinned private full RBF to the reset ticket. The portable
image gate rejects false/forged image evidence, missing safety before
or after load, uncertain completion or changed bytes. 253 image checks
and 20 compiled defects; 780 lifetime checks and 28 defects. Generic
ARM/x86 actual FPGA API archive compilation and inert module builds
pass. Actual bridge/reset/drain/continuity provider, fitted RBF and
target kernel/board acceptance remain open. No physical load.

DOS2cg3c2a: read-only audit of all four bridge declarations plus
manager, using existing diagnostic boot evidence. FPGA→SDRAM node in
that profile is disabled. Upstream bridge show callbacks cannot prove
complete isolation (reset polarity, partial mask and error caveats).
17 topology + 9 archive fixtures pass. Actual target bridge driver,
precise readback, boot/handoff and independent reset/drain remain open.

DOS2cg3c2b–d: pinned official MiSTer-v5.15 target source, separate
5.15.1-Atlas16-protected config (raw memory/modules/alternate paths off,
wired Ethernet/USB/storage built in), guarded manager and actual
checked bridge readback source patch successfully linked into ARM
vmlinux/zImage (7,118,072 bytes). 49,175 bridge register observation
checks/19 compiled faults, 104 staging/config groups, 8 exact-source
patch groups; actual compiled protected DTB exact delta and 14 altered
DTBs rejected. Four bridge nodes declared available; no automatic
bridge action, reserved 128 MiB no-map owner explicitly disabled.
No actual board programming, boot, reset/drain/watchdog provider, fitted
RBF or physical storage acceptance.

DOS2cg3c2e1: standalone FPGA-configuration-lifetime continuity monitor
(no service-reset/clear), independent post-release asynchronous loss
latch with fresh one-shot arm. 30 actual RTL checks, 10 executable
mutants; generic synthesis 53 cells, three actual async-preset registers,
zero latches/comb loops. Source only, not yet wired to actual AFSM/Qsys
or fitted; external HPS clock/reconfiguration evidence still required.

DOS2cg3c2e0: actual generated ADW1/AFSM v2 Qsys source inventory,
reset topology and FPGA-to-SDRAM handoff parameters independently
reviewed: 119 file references, 8 exact own RTL modules, 36 AXI wires;
three reset controllers with deassert synchronization; both admin and
ADW reset exports share a combined KEY/HPS reset (not independent).
Generated F2SDRAM usage 1 command + 4 read + 4 write, reset mask
0x1FF agrees across HPS handoff XML, SOPC metadata and hard port lanes.
26 altered inputs rejected. This is NOT a running/preloader handoff
readback, isolation/drain proof, timing approval or programming release.

DOS2cg3c2f0: pinned official MiSTer U-Boot source audited (seven exact
files, eight changed/missing files rejected). Default SPL/U-Boot can
release HPS bridges and FPGA-to-SDRAM when FPGA is ready; old QTS mask
0x3FFF differs from generated Atlas mask 0x1FF. Default environment can
load unpinned FPGA and enable bridges, so separate protected boot
profile required. No claim about the currently running binary.

DOS2cg3c2f1: separate isolation-only SPL/U-Boot source staged and
actually cross-compiled twice (ARM EABI5, soft-float). 11 changed/invalid
source inputs rejected; resolved config and linked disassembly inspected.
Generated nine-port handoff declaration retained, all 14 FPGA-to-SDRAM
ports held reset in source, HPS bridge release paths removed; main loop
prints then halts, NO kernel boot, no shell, no FPGA load. Combined
458,413-byte output is build evidence only, not a firmware release.
Remaining full QTS, source/boot/media provenance, live reset/drain,
clock/bridge and actual protected kernel boot/provider are not proven.

DOS2cg3c2e2: distinct AFSM v4 one-shot continuity guard is wired into
actual native reset observations, typed loader/manager/owner and a
source-only board shell. Actual full RTL ROM simulation: exact pinned
and intentionally wrong 90,112-word images each loaded/read back;
10,644,913 checks and 360,456 typed operations, valid native CPU
retires 129, invalid image zero; reset loss permanently revokes.
169 smaller RTL checks, 6 invalid-profile checks, 8 executable mutations;
9 shell defects and 3 conflicting-profile inputs rejected. Generic
v4 508 cells/3 async preset FFs/zero SCCs; v1–3 exact previous type
histograms. No changed Qsys IP or pin map, no physical board fit;
protected kernel v4 handshake and physical timing/boot remain open.

DOS2cg3c2e3a: private kernel v4 handshake (not yet called by physical
registration). 6,243 C/UBSan checks/9 compiled defects; 3 actual
C-to-RTL handshake flows (normal once-arm, lost arm reply, changed
external receipt) pass; actual target ARM kernel object compiled.
Old v3 transport 16,764 checks and 22 mutants unchanged. Next connect
explicit v4 choice from trusted board owner, new client and core path;
no user raw arm register or physical MMIO action.

DOS2cg3c2e3b: explicit protected AFSM v4 integration. QMR2 is a
distinct canonical map, not an automatic upgrade from QMR1; kernel
anchor associates the profile with the exact map receipt at claim
and verifies it again at bind. The real chrdev calls the private
v4 policy, and the typed user client explicitly opts in. 80 compiled
C dispatch checks/five rejected mutants; five C/actual AFSM/ATB2
RTL scenarios; 68 map defects rejected for each of synthetic and
actual returned generation inventory. A full ARM Linux 5.15.1
candidate kernel linked with the v4 policy and map validation.
Physical provider, bitstream fit and cold boot still unqualified.
Native Writer SAVE through v4 and paired v3 both use exactly
1,980,405 guest clocks, 1,984 checks, nine witness queries and
683 writes. v4 adds substantial HPS-side observation overhead; actual
bus latency requires board measurement before performance claims.

DOS2cg3c2f2a: first immutable ARM diagnostic userspace built into a
separate full kernel, hostname Atlas16. The exact 5,120-byte initramfs
and 4,604-byte ARM ELF are reproducible; 26 negative variants, eight
upstream source and four linked/compressed image defects rejected.
Actual vmlinux symbol bytes, uncompressed Image and LZ4 zImage payload
all match. External initrd and boot arguments ignored by the resolved
configuration; normal Linux fallback, full QTS and physical isolation
still require a separate qualification. Not an image to boot/flash.

DOS2cg3c2f2b1: exact distinct no-fallback Linux init source profile
and full separate ARM diagnostic kernel built. Seven modified-source,
two cross-profile, two compiled-object cases rejected. Actual
init/main.o has exactly one guarded access check and one execute
call; no alternative root or shell call. Full linked vmlinux,
raw Image and compressed zImage repeat the exact 5,120-byte
initramfs verification. No boot; generated QTS/BSP, qualified
DTB/firmware and independent physical bridge lifecycle still open.

DOS2cg3c2f2b2a: distinct v4 Quartus Map-only private kit prepared.
144 actual generated Qsys declarations, 79 exact RTL files and
133 pinned generated inputs, structural elaboration; old default
and native-AV QSF inventories reproduced exactly. Read-only QTS/BSP
collector identifies twelve missing items in the actual earlier
generation. Exact original Qsys archive supported directly. 23
collector, ten Qsys-copy, eleven report defects rejected; mock Map
success/failure/source-drift entry tests pass. Actual v4 vendor Map,
Fit, full generated BSP and physical boot remain open.

DOS2aj2a: explicit guarded vfat replacement with preserved original.
Two NOREPLACE moves (not unsupported RENAME_EXCHANGE or plain
rename), exact expected old bytes, independent new/old readbacks
and bounded flushes. Old backup retained until new verified; any
uncertainty fences the session. 14 behavior groups, 22 injected
syscall faults plus two competing entries, 11 compiling mutants.
Existing create/interchange/release tests retained. No actual
physical FAT32 or power-loss claim.

DOS2aj2b: read-only recovery observation now classifies exact target,
stage and backup bytes, no actual write, atime update, sync or rename;
guarded full snapshots and zero report on failure. Explicit immutable
AtlasFS export-replace uses source receipt and old external bytes.
19 observation/6 syscall groups, 10 recovery mutants, 24 actual
interruption states re-observed, nine interchange groups/eight mutants.
4 MiB replacement needs 28 MiB logical readback vs create's 8 MiB;
physical FAT32 throughput and guest integration remain open.

DOS2cg3c2f2b2b1: actual owner v4 Map R1 completed 0 errors and
1,071 warnings, exact inputs. RETENTION FAIL: 140,608 total memory
bits; instruction overlay 32 bits, CPU and bridge registers zero.
Critical tool warnings 18061/18010 on three async-preset power-up
levels are the precise failure; no Fitter admission. R2 changes to
one matching low-power-up async-clear continuity marker and
conservative sampled reset evidence. 31 guard RTL checks/10 defects,
51-case AFSM interface plus pre-arm/full client C/RTL checks and
generic synthesis (no init conflict) pass. Exact R2 Map kit delivered;
full native ROM regression running, actual R2 Map still open.

DOS2cg3c2f2b2b2: actual owner-generated R2 Map and combined Fitter/
TimeQuest reviewed against the exact delivered source and Qsys hashes.
Retention repaired: 1,441,792 overlay bits, CPU 96 registers and
ATB2 bridge 443 registers. Fitter 0 errors, 132 warnings; 15,691 / 41,910
ALMs, 22,264 registers, 1,924,128 / 5,662,720 memory bits and 265 / 553
RAM blocks; all 172 assigned pins match. At the two slow corners,
sys_clk setup slack is −0.692 ns and −0.669 ns; worst hold +0.076 ns.
Clock timing summaries are complete but not closed. Vendor HPS margin
summary contains no negative entry; raw HPS reports and 3 unconstrained
clocks/35 inputs/39 outputs still require independent review. This is
not a physical qualification. Exact targeted TimeQuest evidence kit
prepared to isolate critical paths and CDC. R2 native ROM regression
also completed (5,322,466 + 5,322,447 checks; pinned path accepted,
legacy path refused). See Spec/atlas_document_v4_fit_observed_r2.json.

DOS2aj2c–g: durable immutable internal intent record, exact SHA-256
recovery and guarded export, same-boot exact Linux block/namespace
receipt and clear outcome messages verified on host fixtures. No actual
removable mount, cross-boot physical identity, guest admission or ARM
runtime claim. See Spec/atlas_vfat_preserved_replace_v1.md.

DOS2aj2h: separate durable no-replace creation profile (ATVFI2),
not empty-old replacement, exact source export, retained evidence and
read-only observed state. 9 record, 11 operation, 11 syscall fault and
6 new AtlasFS export groups; seven compiling defects rejected, previous
replacement and receipt regressions pass. Real vfat/ARM/guest admission
still open.

## 2027-01-01 — Document v4 R2 targeted timing / R3 read pipeline
Complete 35-report R2 targeted timing evidence independently verified; only
Quartus metadata appended to QSF. Slow setup paths identified through protected
file MMIO to CPU ALU, marker guard checks nonnegative; not full timing signoff.
R3 opt-in captured read and live retirement check passes native pinned ROM and
Writer SAVE RTL (+588 guest clocks, 0.02969%). Combined R3 kit issued for
Quartus compilation only. No actual R3 fit result, no board programming.
Handoff preflight did not find generated HPS handoff or BSP tool.

25.1 Standard vendor GSRD references U-Boot's `cv_bsp_generator.py`, not
legacy SoC EDS; actual Lite HPS handoff generation remains open. Modern
read-only inventory now preserves HIOF and checks exact entity prerequisites.

R3 preliminary HPS audit: all 133 returned Qsys inputs verified; 230 HPS
and 179 DDR XML settings, four sequencer sources pinned and ready for
comparison to actual final vendor handoff. 18 audit groups pass; no final
handoff or boot qualification.

## 2027-01-01 — Actual R3 timing and R4 placement experiment
R3 Map/Fit/STA exit 0, 172 pins match; system setup regression from R2
−0.692 ns to R3 −3.166 ns (slow/cold), −2.866 ns slow/hot. Hold +0.076 ns.
Both tested seed 1; R3 opt-in not adopted. R4 issued with exact R2 RTL,
Qsys, pins, SDC and clocks, only seed 2 changed. Actual R4 timing pending.
Targeted R3/R4 report collection uses known exact metadata-append variant;
actual R3 fixture passes source/report hashes and rejects other changes.

DOS2aj2i: same real durable create/replace implementation now exercised on
x86-64 and emulated Cortex-A9: nine normal and eleven syscall fault groups
per ISA, identical return codes and journal/external digests. Native guest,
actual HPS/vfat mount, power-loss and physical USB remain open.

## 2027-01-01 — Actual R4 placement timing
Exact R2 logic, actual seed 2: Map/Fit/STA exit 0 and 172 pins match.
Cold sys_clk 50.17 MHz, hot 48.81 MHz; sole slow-hot setup violation
−0.488 ns (TNS −1.808 ns), hold +0.051 ns. R4 is the best candidate so
far; still not timing signoff. Detailed read-only R4 path kit issued.

R4 targeted detail integrity PASS, all 35 report groups; 14/80 slow-hot
setup paths negative, all marker timing groups nonnegative. Worst path
ROM loader/exact authority -> HPS ADW read translator. R5 seed 3 issued,
unchanged logic. Independent R4 unconstrained audit: 22,232/22,361 input
paths raw KEY0 (99.42%); R6 board-only existing reset qualifier prepared
and simulated (172 + 31 + 99 checks), not yet delivered. Actual R5 pending.

CV25 converter environment independently prepared: nine exact official
source blobs and three pinned Python 2 packages, offline help/version
smoke passes, altered/linked/extra inputs rejected. No actual HPS handoff
or vendor conversion; actual assembler output and safe boot remain open.

## 2027-01-01 — DOS2aj2j (real Linux VFAT, virtual block device)
Actual isolated QEMU TCG Linux 6.12.117 guest mounted a fresh synthetic 64 MiB FAT32 image with a real VFAT filesystem (no host mount or physical disk). Production mount guard, device-scope/volume receipt, durable intent create/replace, inspect and eject passed: 515-byte creation, 4096-byte replacement, 4 MiB creation, existing-target refusal, unchanged unrelated file, normal unmount. Actual read-only and executable mounts refused. Independent host mtools readback verified all three files byte-for-byte; fsck.fat -n exit 0. No production code change; reproducible guest fixture and result JSON. Journal was volatile guest RAM: crash/power-loss persistence, physical HPS/SD/USB, unplug and physical media remain open. No hardware programming.

DOS2aj2k: same actual virtual Linux VFAT test additionally uses a separate 64 MiB ext4 journal image. Two clean isolated guest boots, two old-boot receipt mismatches correctly fail closed (empty observation reports, no replay), independent debugfs confirms all four 184-byte records are unchanged across reboot. Independent three FAT file comparisons and both read-only filesystem checks PASS. Clean restart only, not simulated power cut or physical storage.

Document v4 actual R5 seed 3: integrity, fit/retention, 172 pins and HPS margins PASS. Worst setup −0.279 ns (R4 −0.488), worst hold +0.076 ns; both slow hot/cold setup now fail (−0.279/−0.201 ns, summed TNS −8.159 ns vs R4 −1.808 ns). R4 selected as more localized baseline with one failing corner and lower aggregate timing deficit. R6 exact board-reset candidate built from R4 seed 2; 133 original Qsys files verified, unchanged Qsys/SDC/pins and no waivers. R6 test kit delivered, actual fit pending. No programming.

DOS2aj2l abrupt simulated stop: controlled SIGKILL of spawned QEMU after successful durable file writes/readback, before eject and unmount. Restart preserved three FAT files byte-for-byte and four 184-byte ext4 intent records; both stale boot receipt inspections correctly refused, no replay; e2fsck -fn exit 0. **New blocker:** Linux admits the dirty FAT volume on reboot; fsck.fat -n exit 1 shows dirty boot byte and dirty flag remain even after normal second unmount. Whole image hash unchanged by fsck; no repair. Must add independently qualified pre-mount clean-media gate before any writable release. This is virtual process interruption, not physical power loss or a mid-operation cut.

## 2027-01-01 — DOS2aj2m (read-only FAT32 header preflight)
52 real mkfs/synthetic header test cases, exact x86/Cortex-A9 QEMU user-mode comparison and eight diagnostics PASS. Actual virtual block device preflight (exclusive read-only FD, capacity and sector size) refuses dirty volume before a second FAT mount after abrupt QEMU stop. Whole image SHA unchanged across refusal; all three files and four journal records retained. Both actual clean-boot and historical dirty-mount reproduction regressions PASS. Strict header classifier is only first-stage; full read-only filesystem verification, exclusive same-device binding and mount handoff remain open. No writable-media release. Sebastian confirmed 4 Quartus processor cores remain unchanged for comparable Fitter runs.

DOS2aj2n actual exclusive pre-mount device scope: 43 independent mountinfo/sysfs cases; held O_RDONLY|O_EXCL FD, exact pinned node/rdev/diskseq/size/logical sector, namespace and whole-disk member check, no holders/swap. Actual isolated Linux VM refuses competing exclusive open, mounted device, wrong disk generation, symlink, same-rdev replacement and dirty media before mount; raw image unchanged. ARM objects compile, existing release/device-scope mutations and regressions pass. Full filesystem-check gate and mount handoff still open; no physical access.

Document v4 actual R6 seed 2 / four cores: verified Map/Fit/STA, 172 pins and HPS margins good. Unconstrained input paths 22,361 (R4) → 132 (−99.41%); output paths 328. Worst hot setup −0.232 ns, TNS −14.392 ns; cold PASS 50.29 MHz, hot 49.43 MHz; hold +0.076 ns. 15,677 ALMs, 23,816 registers after Fitter duplication, 265 M10K, 2 DSP. Three unconstrained clocks and 35/39 input/output ports remain; targeted R6 detailed evidence requested before next candidate. No programming.

Actual R6 detail, all 35 reports: KEY0 exactly hold[0:2]; 80/80 reported slow-hot setup paths originate in file transport req_lease and reach sector transport (75 control/seen, 5 RAM data). Worst data path 19.655 ns, slack −0.232; through bound compare, cancel, grant echo, CRC/readmux and CPU ALU. Cold setup +0.117, holds and marker groups nonnegative. MTBF not calculated (no specified synchronizers); no raw async pulse qualification. R7 exact R6 logic/qualified reset, placement seed 3 only, same four CPU cores; kit delivered, actual fit pending.

DOS2aj2o full offline read-only fsck gate tested in actual virtual Linux, bound to exclusive FD and exact checker SHA. Clean image accepted scope-only; clear headers but deliberately corrupted file allocation refused by actual fsck (exit 1), no mount or raw image write. 27 strict result cases, actual guest syscall restriction tests (7 denied operations), wrong executable digest, timeout and excessive output fail closed; dirty-cut regression PASS, Cortex-A9 objects compile. Target 5.15.1 currently has seccomp disabled; must qualify new kernel config, exact ARM checker and restricted target rootfs, then exact mount transition. No physical write release.

HPS offline-check prerequisite: exact previously verified no-fallback Linux 5.15.1 config (SHA 6539337f…) cloned into separate build directory, enabled SECCOMP and SECCOMP_FILTER, olddefconfig verified exactly two enabled options plus new disabled cache-debug option. BPF_SYSCALL remains disabled. Actual ARM kernel/seccomp.o compiled with the same prior soft-float ARMv7 compiler and contains __secure_computing. No full kernel linked or booted; no checker/driver release.

## 2027-01-01 — DOS2aj2q
Actual ARMhf fsck 4.2 and x86 exact six read-only results (clean/4 MiB/dirty/free cluster/mirror divergence/FSInfo mismatch). Official Debian pinned ARM checker, libc, loader, codepage. Actual QEMU vexpress-a9 Cortex-A9 ARM Linux system clean/corrupt/sandbox cases PASS with same exclusive scope, exact checker and filter; initial ARM loader TLS refused then single __ARM_NR_set_tls allowed, no broader syscall permission. Whole raw images unchanged, no FAT mount. Protected SoCFPGA 5.15.1 seccomp candidate fully linked and exact original no-fallback embedded initramfs verified in ELF/raw Image/zImage, bridge and seccomp linked symbols present. Separate generic ARM system proof, not protected kernel boot. Mount handoff and target integration/board still open.

DOS2aj2r real ARM detached read-only mount transition: complete exclusive check before release, O_PATH pinned source, ro superblock and readonly/nosuid/nodev/noexec detached VFS attributes; exact device, root inode, mount ID, scope/generation and exclusive VFS claim rechecked, complete second offline check, no namespace attachment. Corrupt refused before mount; actual injected missing RO witness/second-check failure fence and close object. Seven ARM system cases PASS, whole images unchanged; fresh exclusive scope after close. No RW transition or physical access.

## 2027-01-01 — DOS2aj2s–x (FAT32 read-only import path)
Pinned ARM media-preflight package: exact checker/dependencies, no init or autostart, 5 actual Cortex-A9 VM CLI cases and 20 invalid invocations. Detached read-only 512-byte file read and complete 4 MiB snapshot capture verified; read-only root directory listing uses the existing DIR mask semantics. 5,114 independent mask cases. Exact target 5.15.1 linked ABI audited (23 built-in config flags, 13 symbols, 40 mutations); target still halt-only, not booted. Complete 4 MiB read-only FAT32 -> native AFW1 -> guarded AtlasFS generation in generic ARM system VM: 8,194 requests, independently generated expected image SHA exact, original file/externally stored medium unchanged, internal journal resolved/drained. Synthetic internal store is volatile initramfs, not physical persistence. Nine host import groups, 12 preceding store tests, nine interchange groups PASS. Early kernel entropy unready reproduced as EAGAIN/unchanged result; now explicitly refused before BEGIN. No RW FAT32 release or native guest UI activation. R7 Document v4 placement/timing with four cores still pending. Next: controlled synthetic writable-state experiment and exact target boot/userspace integration; no real media changes.

DOS2aj2y synthetic ARM VM transition experiments passed: same detached RO mount, RW superblock dirty witness, EROFS write refusal before explicit enable, RO rollback raw SHA unchanged; second disposable image same mount attached RO, verified pre-mount disk inventory, explicit test-only RW and guarded write, full checker clean and independent old/new file readback. 68 scope cases, updated 18-symbol/8-syscall exact target ABI audit, 45 mutations. No production writable API or physical release. Next production opaque transition/whole-disk binding and fault cases.

Actual Document v4 R7 seed 3 / four cores reviewed: worse than R6, hot setup −0.605 ns/TNS −25.298 ns, cold −0.029 ns, hold +0.076 ns; 48.53/49.93 MHz hot/cold. Same 172 pin and HPS margin acceptance; 132 input and 324 output unconstrained paths, 3 clocks. R6 retained, no further blind placement; structural focused req_lease/sector path experiment with immediate loss safety proof next. No physical programming.

2027-01-01 — Document v4 R8: R7 Seed 3 verworfen (−0,605 ns hot); R6 Seed 2 (−0,232 ns) als exakte Basis. Isolierte Sektor-Schreib-ALU ohne zusätzliche Gastzyklen und unveränderte Schutz-/Reset-/Strobelogik, 294.593 Paarvergleiche, 65.617 tatsächliche Top-Decode-Prüfungen, 3 Mutanten abgelehnt, SAT-Beweis. Exakte ROM-Gate-Regression 10.644.913 Checks auf richtigem/falschem ROM, Standard-RTL 76 PASS-Zeilen/Exit 0. `Atlas16-Document-v4-Rebuild-Fit-R8.zip` an Sebastian übergeben, vier Quartus-Kerne und 50 MHz; Fit/Timing/CDC/HPS- und physische Freigabe offen. Siehe `Spec/atlas_document_v4_sector_store_r8.md`.

DOS2aj2z (2027-01-01): exact four-sector FAT32 transition witness verified (147,482 bitflip/error cases), opt-in opaque detached RW-superblock stage consuming RO capability, per-mount RO retained, direct aligned pinned media evidence before/after, explicit rollback or sticky refusal/uncertainty. Four real synthetic ARM stage cases pass including pre/post EIO and live scope loss; all four disposable images return identical bytes after close/independent offline checker. Original pre-mount inventory now checked at same attached RW transition and after guarded write/flush in fixture only (125 synthetic scope cases). Linked target O_DIRECT path audit 22 symbols/49 mutation checks; not booted. Normal ARM read-only CLI excludes staged symbols and passes 20 invalid invocations + five VM tests. Production attachment, bounded write admission, safe release/eject, target boot and physical media remain open. No writable authority. R8 actual Quartus fit pending.

DOS2aj3a (2027-01-01): exact fixed root-controlled empty target `/run/atlas16/exchange` independently pinned including all ancestors, private namespace and pre-existing mount checks. Opt-in stage C now moves same actual detached object RO to exact target (D), no file writes; original scope, direct dirty witness, same mount identity and protected flags. Explicit ordinary rollback returns original empty target, original unmounted scope and exact clean headers; repeated attach refused. Synthetic ARM tests prove successful attach, EROFS, target replacement before move, live scope failure, moved ancestor sticky, busy normal unmount (uncertain without retry), and directory security checks. All disposable images unchanged after cleanup, fresh offline checker passes; target ABI linked 24 symbols/51 mutations, no physical runtime. 154 scope cases, 7 prior ARM + 5 CLI cases, x86 offline regression. Normal CLI excludes candidate symbols. Next E bounded writer guard/lifetime, actual target HPS and media checks still open. R8 actual Timing pending.

DOS2aj3b (2027-01-01): opt-in bounded FAT32 writer actually runs in Cortex-A9 system VM. Per-mount RW only after original same-mount/target/scope and exact dirty witness; original inventory bound to standard mount guard at every inner data operation. Active witness 74,010 cases preserves invariant boot/reserved bytes and permits normal allocation changes; full 4 MiB file write/readback and create/replace/flush/ordinary unmount proved. Eight system cases including pre/post-alias, post-enable direct read failure, withheld list/read results, EBUSY with no retry; all host fsck 0 and expected files exact, no physical access. Durable original receipt/intent integration and target HPS/USB/RC1 remain open. R8 actual Timing awaits new test evidence.

DOS2aj3c (2027-01-01): exact original pre-mount disk receipt bound to stage mount guard and native durable create/replace intent; two real ARM system cases success and retained intent before external alias failure, no replay. Three abrupt ARM QEMU power-cut tests with distinct synthetic persistent ext4 ledger: before external create, after external publish+sync prior to returned result, and during replacement after backup+sync. New boot detects dirty FAT and refuses mount; original ledger and exact data/digests survived, independent host expected old/new/artifact bytes checked. 185 scope cases, 17 receipt, 14 replacement/11 creation groups, 8 prior writer VM + 5 CLI cases, 62 target ABI mutations; no physical target or media release. R8 screenshot cold DDR3 positive but full evidence awaited.

DOS2aj3d (2027-01-01): read-only retained-intent summary and explicit no-replay diagnostic messages. 401 host cases including all byte corruptions of both wire profiles, zero output on refusal, unchanged journal metadata; 20 paired x86/Cortex-A9 intent cases, 11 status descriptions, six unsafe description mutations. Three Cortex-A9 virtual power-cut/reboot cases reverified, with filename/old-new length diagnostics and byte-identical dirty external disk during reboot. No receipt/transaction identity exported by summary; not proof of commit or authority. Target boot/native routing and physical release remain open.

Actual Document v4 R8 seed 2 / four cores: Map/Fit/STA exit 0, all 172 pins and HPS margins pass; 50 MHz closure still fails. Hot setup WNS −0.391 ns, TNS −1.145 ns (92.04% less aggregate violation versus R6), cold −0.004 ns/TNS −0.004 ns, hold +0.076 ns; hot/cold Fmax 49.04/49.99 MHz. ALMs 15,637 (−40 vs R6), 23,871 registers, 265 RAM blocks, 2 DSP. 3 unconstrained clocks and 132/333 input/output paths. Exact R8 read-only timing detail kit verified and handed over; no physical access. R8 decreases aggregate violations, not worst hot path; compare actual critical paths before another RTL/placement candidate. 45 MHz fallback only if actually generated and separately requalified.

ROM720 (01.01.2027): standalone visibility test, real unbanked AtlasOS ROM shell 12,814 words, actual Hack CPU, internal RAM and native 1280×720 text plane, HELP/VERSION front-panel input. 95 core checks/5,000,020 system cycles, 47 board checks/37 I2C transfers with fixture PLL, repeated cold reset and immediate blanking on lock loss. Exact packaged source rerun passes. No HPS/DDR/SD/USB/graphics desktop; does not replace full Document v4 candidate. Source-only fit kit handed over; real PLL needs reuse/generation and actual fit evidence before any programming.

2027-01-01 ROM720: tatsächlicher Map/Fit/STA/Assembler erfolgreich; 44 Timingprüfungen, 40 Pins, Setup +1,472 ns, Hold +0,165 ns. Alle 40.960 ROM-/Font-Wörter in Quartus-MIFs exakt. Isolierter flüchtiger JTAG-Sichttest ohne SD freigegeben; noch kein physischer Ergebnisnachweis. Vollständiges HPS-ROM dadurch nicht qualifiziert.

2027-01-01 ROM720 physischer JTAG-Sichttest: LED0 blinkt, 1/2/4/5 an, 3 aus; Monitor meldet kein Signal. Interne ROM-Statusindikatoren positiv, physische HDMI-Ausgabe nicht bestanden. ADV7513-Kaltstart-Statusabfrage als unabhängige I2C-RTL-Primitive, 55 Wire-Level-Prüfungen PASS; Integration/erneute Quartus- und Boardprüfung offen.

2027-01-01 ROM720: Nutzer bestätigt nach anfänglichem HDMI-No-Signal tatsächlich sichtbaren Textmodus und native VERSION-Ausgabe per KEY1. Kaltstart-Reproduzierbarkeit offen; HPS/USB/Desktop nicht Bestandteil. Isolierter R2 mit HPD-/Power-/Sink-/PLL-Abfrage und kontrolliertem Wiederanlauf: 1.453 RTL-Prüfungen bestanden, inkl. echter ROM-/Text-/I2C-Integration. Neues Fit-only-Paket mit unverändertem ROM/Font/Pinout/SDC und privater Original-PLL erstellt. Keine R2-Hardwareabnahme.

2027-01-01 Document45: real 45-MHz system PLL profile (source only), native 720p pixel clock independent; Qsys ten exact changes, ROM four immediate changes, 45-MHz-specific trust and host pin. Both actual native-top simulation ratios passed, 2.457M/2.671M checks. Exact 45 image accepted after 180.228 typed transactions, old 50 image rejected with zero retirements; 10.64M checks combined. Actual HPS generation/system PLL/Fit/STA/boot pending. Combined source-generation kit prepared, no programming file. See Spec/atlas_document_clock45_v1.md.

2027-01-01 Protected HID: exact 50-profile rejected 45 ROM (180.228 typed transactions, 5.322.447 checks, zero retirements). Typed keyboard source with evdev input selection and bounded resync, 99 checks each host/Cortex-A9 QEMU; independent native key/mouse gate 271 RTL checks. No actual physical input or protected AFSM integration yet; v5 extension design next, no raw mailbox access.

AFSM5 (2027-01-01): protected keyboard/mouse protocol, independent FPGA input gate and typed guest mux, explicit v5 resource map and kernel dispatch, actual C/RTL typed host client, and exact 45 MHz source candidate integrated. Gate 271, MMIO 58, AFSM5 68+72, v4 52, C/RTL 28 and kernel dispatch 80+36 checks passed; four real ARM kernel objects compile. Generic synthesis 657 cells, 16 async FF groups, no latches/SCC. Exact source-only fit preparation requires fresh 45 MHz Qsys + system PLL. Native full-ROM keyboard integration test running; actual vendor fit, target boot, typed loader/input service and physical USB remain pending.

ATB2 protected C host (2027-01-01): exact 90,112-word upload and independent echo-SHA readback, held/explicit RUN, timed heartbeat and no retry on ambiguity implemented. PC/Cortex-A9 fixture: 180,227 held / 180,228 RUN commands, 25 checks and ten fault classes; real admin/KIO adapter via synthetic ioctl completes full RUN and rejects three terminal faults. Actual native 45 MHz/720p short guest HID fixture, 40 checks, successful key/pointer reads, legacy input ignored and neutralization. Full authenticated ROM/HID combined simulation first timed out; longer repeat running. Physical HPS/kernel/USB still unqualified.

Typed relative mouse projection and explicit Linux evdev adapter implemented: 37 atomic sample + 13 path cases, identical PC/Cortex-A9 QEMU; no physical input. Combined daemon and hardware acceptance still pending.

2027-01-01 exact OS/HID diagnostic: first failure localized to unavailable test DDR at PC 0x0219 (M=0 at 0x7000, physical bank word 0, 2,945 retires), not HID. Independent sparse DDR peer passed 11 readbacks and boundary rejection; real bridge/guard/backend simulation clears/readbacks 8,192 words with no bank error and observes both actual VBlank poll phases. Long exact-ROM and full AFSM/ATB2/HID integration runs in progress. Protected serialized host session + Linux selected input adapter implemented, 10 lifecycle and 10 selection cases PC UBSan/ARM QEMU identical; earlier loader and input regression pass. No qualified target access.
Extended DDR direct diagnostic confirms both VBlank handoffs and continued native execution; then the four-state core encounters an unknown PC after 995,253 retirees, before accepted OS input. This is a separate unresolved boot prerequisite/logic issue. A trace of the final 128 retired instructions is now instrumented; long full-authority rerun stopped pending root-cause evidence. No hardware fix claimed.
2027-01-01 AFSM5 physical boot root cause confirmed: exact page 0 PC 0x73f2 reads browser-only RAM14463 (uninitialized); PC becomes unknown at 0x73f7 after 995,252 retires. One-word physical-only D=M -> D=0 fix, correct SHA 7a2ee90a2462482ecc29dd419a48a503e6c63f569d26b4d0990019ade4864b43, TEXT safe default pending trusted native configuration. No emulator changes. Distinct hardware/host witness AFSM5 pin; old Qsys generation source and PLL unchanged. Marker seven-case oracle and 3 invalid ROMs, 58 witness checks/26 faults, 45 MHz regression and old Qsys declaration elaboration pass. Exact corrected full RTL and direct fixture running.
Corrected source-only exact physical HID ROM direct-overlay RTL boot PASS: 90,112 verified words, first actual typed keyboard read after 995,254 retires, 16,532 bank requests / 8,266 writes, zero bank errors, eight explicit checks. Full authenticated AFSM/ATB2 test and separate native VERSION command run pending. Physical acceptance remains gated.
2027-01-01 corrected AFSM5 exact full authority/boot/HID RTL PASS: 5,322,485 checks, 180,228 typed ATB2 commands, 995,079 native retires, actual typed key read, pointer sample and terminal revoke. Preceding same-clock ROM rejection PASS: 5,322,448 checks and zero native retires/key reads. Direct exact VERSION command through actual guest HAL PASS: 65 checks, 1,047,472 retires, exact ATLAS OS 0.1 console shadow. No physical target or actual video monitor proof. The issued 45 MHz Qsys/PLL generation kit remains valid; final physical fit/HPS boot/input pending.
2027-01-01 protected HID Linux front-end candidate: explicit exact-ROM offline preflight, compile-time disabled target mode by default, inherited authenticated KIO FD only when independently qualified. 18 PC/ARM UBSan/QEMU CLI cases per build mode (36 total) passed; no physical device. Prior full authenticated RTL VERSION milestone remains complete.

2027-01-01 Protected AFSM5 ARM kernel: full Linux 5.15.1 zImage rebuild and link successful. Exactly seven changed driver files plus source manifest, byte-identical R7 config and embedded isolated initramfs; new AFSM5 binding and eight additional required symbols present. 12,417 exhaustive v4/v5 policy checks and 11 rejected compiled defects; 35 kernel reviewer gate cases. Inactive linked-only candidate; actual provider, hardware, USB and 45 MHz vendor fit remain open.

2027-01-01 Document45 AFSM5 fit-only evidence review prepared: 30 synthetic positive/negative scenarios and unchanged legacy report regression pass. Source/QMR3, actual clock inventory, overlay/CPU/bridge and HID retention, all PVT summary margins and physical pin evidence checked; actual generation/Fit evidence not yet received. No physical approval.

2027-01-01 exact physical AFSM5 ROM direct desktop test: VERSION passes, DESKTOP fails three times at scene guard due to 17 uninitialized internal RAM inputs (first RAM3832 at PC2a87); unknown PC at 1,052,524 retirees, no DDR error. Experimental one-word cold-clear extension RAM16–16383 independently proved with poisoned RAM, +145,152 instructions; production image pin unchanged, full desktop RTL check in progress. Do not admit previous candidate for board programming.

2027-01-01 measured 45-MHz RTL model full-surface blitter budget: all 4 load modes pass, 819,840 exact logical/raw writes. 37.96 ms idle, 63.44 ms uniform mean load, 69.14 ms native-sized mean load, 247.98 ms deliberately saturated. Actual physical DDR/scanout benchmarks pending; no performance regression or production modification.

2027-01-01 isolated cold-clear experimental pin authenticated actual complete ATB2/AFSM5/DDR native boot: 5,322,485 checks, 180,228 typed operations, 1,371,111 retirements, real keyboard sample; old marker-only exact ROM rejected after 5,322,448 checks, zero retirements. Host C/ARM CLI + witness copied-pin tests 38 paired and 60 typed/26 failure classes passed; legacy regressions pass. Previous scene guard now defined (54 reads), extended real desktop draw still running; initial 20-minute host time limit, not guest failure. Production pins unchanged.

2027-01-01 native cold-clear desktop two independent bounded RTL runs ongoing (sampled display and complete native frame artifact). Full-frame reviewer now requires 921,600 active pixels, zero actual misses and exact PPM; 28 synthetic gate tests and PPM binary smoke PASS, full actual presentation pending. Sparse test peer optimization verified cycle-identical; C/BASIC/Python/book and FAT32 security regression groups passed. No production pin/board approval.

2027-01-01 Protected desktop scope audit and first menu integration: exact physical Document ROM still contained the old Escape/X-to-TEXT desktop, distinct from the PC direct-launch profile. Explicit source-only protected menu experiment adds the visible Text mode menu, removes Escape/old X and unimplemented Terminal text fallbacks. Actual functional instruction model: all 409,920 logical pixels match separately rendered new scene, 45 staging guard fields refuse access, six Writer events preserve exact instruction counts/bank state. Common ROM 24,451/24,576 words unchanged. Legacy Editor/Writer/Calc/Files launch paths, graphical error dialogs and selectable physical boot configuration still require integration; do not enable this experiment as a board image or release. The pending baseline native full-frame RTL test remains distinct.

2027-01-01 independent full native RTL raster (Verilator randomized two-state, not four-state): cold-clear baseline seeds 1 and 3 each 921,600 exact RGB pixels, zero scanout misses; menu prototype seeds 2 and 5 likewise match its independent scene. Seed5 additionally proves actual typed keyboard and mouse through native hardware MMIO: Escape and former X ignored, drag-out cancels, exactly one deliberate Text menu write and confirmed return. Earlier marker-only randomized seed4 rejects scene with zero blitter writes and no graphic presentation. Icarus four-state final frame remains in progress; source pin unchanged, no physical board claim. Protected Terminal modal follow-up functional model shows native unavailable dialog on both Terminal inputs, underlying controls suppressed, OK/Escape restore exact previous scene without TEXT; all 45 original guard fields and three invalid phases fail closed, six Writer events retain exact cycles/bank state. Common ROM 24,551/24,576 words, normal desktop +2,084 retirements (0.155%); actual four-state, modal RTL, direct app launch and release still open.

2027-01-01 Protected GUI bank-space recovery candidate: native renderer relocated from common to page0 (editor lex already local), shared AG_RECORD remains common. Exactly 1,297 common words freed (24,551 -> 23,254; now 1,322 free), page0 7,184/8,192. Eight actual native instruction-model selector cases match every back-surface pixel and frame bank; +205 to +221 retirements per full render, fixed selector and scratch restore. Eight invalid contexts, failed restore, invalid frame, Classic unavailable, two IRQ cases pass. Combined Terminal modal functional regression and six ordinary Writer event pairs pass unchanged. No new trusted physical ROM. RTL modal and banked app rendering remain separate, direct launch integration next.

2027-01-01 Protected GUI experiment: native Editor/Writer/Calc launch directly through verified immutable sector reads, mode requests remain GRAPHICS. Twelve error-dialog cases, eleven invalid dialog metadata cases, nine direct launch guards, five invalid executable guards, ten uncertain failure states and F1 shared Editor text/graphics lifecycle pass. Verilator seed6 actual Terminal open/close (139 checks), seed7 actual cold-mounted AtlasEdit from the native desktop through real RTL HPS sector MMIO (210 checks, 17 sectors/4352 words); three complete 720p frames each pixel exact, zero TEXT requests during normal launch/close. Common 23,746 words, page7 6,950. This GUI variant is still experimental and distinct from the physical candidate. Writer tail-damage reference + isolated word helper measured, 593 correct RTL writes, max38,423 helper clocks/event excluding planning/receipt/PRESENT and real DDR latency; not integrated. Details in Doc/Atlas16-Desktop-Protected-GUI-Experiment.md and Doc/Atlas16-Writer-Teilbild-Integrationsplan.md.

2027-01-01 strict four-state complete native 45-MHz cold-clear baseline: independent oracle matched all 921,600 actual RGB pixels, zero misses, 119 checks, 7,651,118 actual native retirements, 364,966 DDR writes, 54 defined scene-guard reads. Full experimental evidence review ready for source pin review, with prior exact typed loader accept/reject, paired CLI and witness tests; no physical access, provider or board-qualified status. This closes the isolated baseline desktop cold-RAM fault, not the experimental extended desktop's hardware qualification. Actual vendor Qsys/PLL generation still outstanding.

2027-01-01 exact 45-MHz physical source pin rebind completed after strict four-state full-frame evidence. Actual unmodified production-source typed loader: new cold-clear pin accepted (180,228 transfers, 5,322,485 checks, 1,371,111 native retirements, native key); old marker-only exact pin rejected (180,228 transfers, 5,322,448 checks, zero retirements). Production host CLI 38 PC/ARM paired cases and actual witness 60 checks, four exact profile pins/three invalid combinations, 144 actual prior Qsys port declarations and source kit/reviewer regressions passed. Qsys and PLL inputs unchanged. This is source qualification, not target boot/provider/Fit acceptance; the newer extended GUI experiment is not silently selected.

2027-01-01 immutable boot-medium + typed read-only sector adapter source proof: sealed 16 MiB-bounded snapshot exact SHA including independent post-seal readback, 2,108 PC/ARM checks and corrupt-copy rejection; 8,137 generic host service checks; typed policy 664 PC/ARM checks; actual RTL/Avalon 24,708 checks per PC/ARM configuration, read-only WRITE fails before payload, later READ exact, fence withdrawal fails closed. Prior generated legacy mailbox resource and current source-only proposed restricted sector subwindow audited, seven invalid mappings rejected; no current QMR3, actual transport, or provider permission change. See Doc/Atlas16-Immutable-Boot-Medium.md.

2027-01-01 immutable boot-media session composition: sealed image + typed guard + read-only host service now expose a one-shot local lifetime. PC UBSan/ARM-QEMU 2,167 identical checks, four mutations denied; real ARM/clocked Avalon sector test all 27 sectors exact, 123,891 checks and unchanged 79,921 reads/14,484 mailbox writes against old path. Stale/uncertain operations retire the local service and close the descriptor; no automatic retry or rearm, no new physical authority. Actual generated Qsys/PLL and independent provider/bridge lifetime remain pending.

2027-01-01 Writer damage-bank audit: proposed bank222 disjoint from listed fixed ranges; three actual functional native app lifecycles including Writer edit events, 17,163,393 retirements, 61,884 CPU-window reads/43,423 writes, no bank222 access in those cases. Actual bank-window test (418,070 checks) explicitly confirms ordinary guest selection can write bank222 and switch WP; no global isolation or allocation claimed. Compact three-word operation list fits 512 ops plus three text slots/font/header into 3,739/4,096 words; 139 format tests, 593 prior reference-plan ops round trip, 151 accepted frame comparisons preserved. No new ROM/pin or physical authority.

2027-01-01 experimental GUI shared reference disk: actual randomized two-state RTL launch/close of Editor/Writer/Calc from one exact 27-sector image, 634 checks, 52 sector transfers, 9 exact 720p rasters, no TEXT transition. Writer key seed11 actual typed A, 221 checks, 4 exact frames and 266.689 ms modeled key-to-present (5,907,149 CPU retirements including transfer polling); full redraw optimization now quantitatively justified. Experimental four-state run ongoing, no changed production source pin or board qualification.

2027-01-01 Writer capture-only reference: first acknowledged full render gives one receipt, second alternating full render gives data pair; exact frame/owner/epoch/font witness and generation, stale or invalid context irrevocably clears cache. 36 lifecycle cases, three faulty variants rejected, nine actual functional native full frames admitted only after exact comparison; same 593 isolated RTL masked-word ledger and 38,423 max helper clocks. No actual bank allocation, native capture or repair authority.

2027-01-01 Writer native capture hook audit: exact GUI ROM 22 link labels, four functional actual successful PRESENT→GUI_OK transitions, first/warm edit and F1 both modes, cold mount, close. Ordinary Writer back renderer uses 581–600 FILL and 76–78 GLYPH calls; no generic GFX_NATIVE_EXECUTE observed. Need scoped target-only invalidation during authorized full renderer, all-image invalidation otherwise. Pinned observed inventory PASS; no ROM changes or physical authority.

2027-01-01 actual warm Writer full redraw baseline now repeatably confirmed: second HID key T after A consumes 266.689017 ms and 5,906,747 CPU retirements, first key measured identically as previous. Five exact video frames, 228 checks; use warm event for fair later partial-render comparison. No production source/pin changes.

2027-01-01 Writer packed-operation native assembly: 238-word pure decoder, max 213 retires; 7,891 actual Hack RTL vectors/386,917 checks, additional all 204,960 legal addresses and 65,536 flags in functional instruction model, four mutations denied. Isolated actual synchronous CPU+bank-window composition decoder→masked-word: 593 prior reference ops exact +7 malformed denied before bus, 45,879 checks; 512 reads/593 writes/1186 selector writes unchanged, max 83,795 helper clocks (~1.86 ms at modeled 45 MHz) excludes planner/receipt/present. Original ledger unchanged. No native ROM integration/physical authority.

2027-01-01 isolated Writer capture-store candidate, 409 ROM words: canonical 64-word receipt validates before selection, exact candidate-slot readback under WP, verified restore; no validity publication. 84 actual functional cases (40 valid), four mutations denied; 83 actual synchronous CPU/bank RTL cases 489,501 checks, max 9122 modeled clocks/4001 retired; both actual synthetic read/write bus response faults fail-stop without false capture/restore. Test ABI/bank not allocated, exact font snapshot and native caller/lifetime still open.

2027-01-01 isolated native exact font snapshot and compare-only: 435 helper words, two source font slots, 2003 words copied/read back and second full compare; compare-only zero target writes. 39 functional and 39 actual synchronous four-state RTL cases, 1,051,521 checks, four mutations denied; source mutation and actual synthetic bus response fault fail closed. Capture 403,268 modeled clocks, compare 164,015 (~8.96/3.64 ms at 45 MHz). No native caller integration, actual bank allocation or physical qualification.

2027-01-01 isolated native Writer glyph and row mask planning: pure normalized glyph helper 181 ROM words, 3193 real Hack RTL cases/250,231 checks, max 259 retires; row planner 368 ROM words, 789 cases/955,954 RTL checks, max 3975 retires. Actual functional native glyph outputs feed 204 glyph rows/39,408 retires to planner, composing all 593 reference operations exactly across seven events. Eight defect mutations rejected. No external writes, no scratch/bank allocation or integrated ROM authorization. Address and actual font-read/receipt lifecycle integration open.

2027-01-01 Writer native dirty-row geometry: pure 854x480 18-bit word address, bank/offset, parity/count. 364 words, 9898 actual four-state Hack cases/1,057,881 checks, max 383 retires, four mutations denied. Functional native address handoff 102 rows/30,424 retires, existing 593 operations exact. No native allocation, bank selection or integrated present.

2027-01-01 Writer single-ROM address→mask→packet candidate: actual native calls and exact 593 packed operations from real event rows; 285 native/actual four-state RTL cases, 642,775 checks, four mutations denied, injected late malformed internal mask clears prior packet and all padding. Combined 948 ROM words, max 6298 pure retires; 86,916–88,471 retires per changed event excluding glyph/receipt/external accesses/present. No bank allocation or integrated ROM.

2027-01-01 Writer scratch candidate audit: exact GUI ROM four real successful draw scopes 503,110–519,926 retires, zero accesses in RAM5500..6011, no first-after-read in traced subsequent phases; cold/launch/close actually consume range (188 locations first written on close). Synthetic functional poison/scrub repeat preserves exact GUI and TEXT frames. No global or actual native reservation; save/error/font/IRQ lifetime still open.

2027-01-01 Writer opt-in source-only overlay candidate: exact predecessor GUI pin, relocate all nine helper scratch operands into proposed transient RAM5500..5910, append 2445 words on page4; page4 now 5398/8192, common unchanged 23746 and all original labels/gates stable, original ROM outside appended range identical. Exact linked pack 285 functional + actual 4-state RTL (642,775 checks), glyph 3193 functional, unchanged ordinary native GUI lifecycle and frames. No live caller/allocation/physical candidate; source-only SHA00455aa9... not a board image.

2027-01-01 Writer opt-in actual GUI_OK read-only identity hook: shared exact 1480-word proof via separate BUSY12/EV24 render gate, no document lease or external writes; four real Writer GUI frames success 7161 retires, mutated image denied, live doc marker skipped before writes, Editor/Calc bypass. Original document proof dispatch and state identical for true/false image; exact GUI/TEXT/F1 reference frames unchanged. Common 24070/24576, page6 8043/8192; existing opt-in uncalled helper profile unchanged. Actual functional evidence only for new gate; no capture storage, native IRQ RTL or physical release.

2027-01-01 Writer native bounded read-only frame extraction: exact independently reconstructed record/payload shape matches four actual native GUI frames. 301 functional cases, 300 actual synchronous bank RTL cases/735263 checks, 1343 words max8908 model clocks; four defect mutations denied and early/late actual bank fault failstop. Separate real CPU/IRQ controller/TIMER_ISR exercise injects two interrupts during protected reads, all 55 text words and carry exact (3019 checks, 9362 clocks/3588 retires). No physical claim or native active caller.

2027-01-01 Writer opt-in actual GUI read-only proof→frame→scrub: exact four real native Writer frames emit true bounded text, 153–155 protected reads per frame, 11318–11382 extra native retires, same sector count and full GUI/TEXT/F1 reference images, no external data writes. Static mutation declined with scrub; live doc skipped before writes; actual multiline exact full render fallback. Common24102/page4 7359/page6 8100. No persistent receipt or actual allocation/physical acceptance. Integrated synchronous RTL next.

2027-01-01 Writer opt-in linked actual synchronous capture gate: actual eight-page ROM load and exact full 90,112-word readback, synthetic fixed GUI_OK entry/context, 7 actual CPU/overlay/IRQ/window cases/409947 checks. Valid AT 24514 modeled clocks/11410 retires, 155 protected reads, two real timer IRQs and exact carry/text/selector/scrub. Wrong code, static mismatch, doc busy, multiline rejected appropriately; first/late actual memory response fault failstop, no fake return. Genuine integration RTL, not full boot or physical release, no persistent receipt.

2027-01-01 Writer candidate 16-word marker lifecycle audit: inactive ATX2 graphics queue RAM13800..13815 zero accesses across actual protected Writer lifecycle including all three real font switches, F1 and restore. Queue metadata all zero at each observed successful render proof, invalidation at fontpoll/TEXT/app restore before owner revoke. Synthetic marker poison/restore repeats exact frames and traces. Font-reference disk 43 sectors SHA5485caf6... with all pinned fonts, actual native three button switches each nine sectors and exact 2003 font words/raster; no physical media. Candidate marker not allocated, other paths still open.

2027-01-01 actual extended 45 MHz protected GUI four-state simulation partial milestone: desktop and initial Writer visible 1280x720 frames captured without missing pixels, both entire 921600-pixel rasters independently byte-exact. Actual HPS sector test path 18 read-only transfers. Writer close/restore loop still running at this checkpoint, no full lifecycle claim. Experimental ROM SHA47106483e61c383392fb6187692ad678d90a07353ead6f9d54f3bdc1bf0dbc9d distinct from physical baseline; no board claim.

2027-01-01 proposed pure 16-word Writer receipt marker reference: strict packed owner/epoch/slot/alternating generations/prepare-before-draw/verified-commit/abort/pair, 1437 checks including 500 deterministic mixed transitions, no wrap and no stale pair. No native implementation, allocation, or authority.

2027-01-01 native isolated Writer marker validation and transition: 1393 actual 4-state validation cases/59187 checks, 275 ROM words, max193 retires; combined 1169 actual transition cases/350513 checks, 831 words max743 retires. Eight defect mutations denied including unsigned/wrap/valid bits and stale/unverified commit. Old/input preserved and denied result/scratch cleared. Test-only ABI no native persistent storage or allocation.

2027-01-01 Writer marker drop/rebind distinguishes successful present without receipt from ordinary abort, retains generation and clears both validity/pending, rebind changes font safely. 1442 pure checks, 1797 functional/four-state native transitions/548630 checks, five mutations denied. Opt-in unreachable relocated page2 marker code exact SHA ac47f068..., page2 4410/8192, common24102 unchanged, actual linked 1797 four-state transitions and ordinary native GUI lifecycle unchanged. No active storage/authority.

2027-01-01 Writer opt-in live native marker lifetime candidate: actual prepare before GUI draw, Begin/Rebind after successful read-only proof, local queue phase marker13800..13815, all validity bits permanently zero, no bank222 or persistent receipt. Actual functional frame lifecycle exact, pending-doc skip, fonts/F1 preserve generation, forged pre-launch marker discarded, close clears all. Common24527/24576/page2 5085, new gate BUSY13 EV25–27; scratch5500..5561 scrub. No active persistent grant/RTL or physical release.

### Writer 0.1: Vierzustands-Lebenszyklus und synthetischer Receipt-Speichertest
- Der unveränderte geschützte GUI-45-MHz-Quellversuch (kein Quartus-/Board-Freigabestand) hat den vollständigen nativen Writer-Start und das Schließen ohne TEXT-Wechsel mit tatsächlichen 18 read-only Sektortransfers abgeschlossen. Drei vollständige 1280×720-Bilder (Desktop, Writer, wieder Desktop) wurden unabhängig byteweise verglichen: 2.764.800 Pixel, keinerlei fehlende Bildpunkte; 214 Boot-/Lifecycle-Prüfungen, 21.993.670 Retirements. Der wiederhergestellte Desktop ist bitidentisch zum Ausgangsbild.
- Separater opt-in Receipt-Speichertest: native AFN1-Kopie und Receipt-Schreib-/Readback-Helfer sind mit ausschließlich dem fest gebundenen TIMER_ISR in vierwertiger CPU/IRQ/Bankfenster-Simulation verträglich. 15 Fälle und 593.777 Prüfungen; echte Timer-IRQs in den positiven Fällen, falsche Maske, Vektor und laufende ISR vor externem Zugriff abgewiesen.
- Opt-in `writer_storage_trial_candidate=True` bindet die Helfer an die tatsächliche Writer-GUI-Phase mit synthetischem, erst am bestätigten Frame injizierten Testzeugen. Ohne/mit falschem Zeugen gehen null Zugriffe an den vorgeschlagenen Bankbereich; mit gültigem Testzeugen 4.134 Wörter geschrieben, 8.140 rückgelesen, zwei exakte Receipt-/Font-Snapshots, unveränderte volle Raster. Marker bleibt stets ungültig. Keine beschleunigte Ausgabe, keine physische Bankallokation, keine Datenträgerfreigabe. Quartus 45-MHz-Qsys-/PLL-Evidenz weiterhin erforderlich.

### Writer: verifizierter synthetischer Doppelbuffer-Receipt-Commit
- Der weitere, strikt opt-in Kandidat `writer_storage_commit_trial_candidate=True` veröffentlicht generationengebundene Marker erst nach erfolgreicher tatsächlicher Format-/Font-/Receipt-Prüfung mit explizitem synthetischem Zeugen. Erster Capture 2.003 Fontwörter + 64 Receiptwörter, zweiter vollständiger Fontvergleich ohne erneutes Fontschreiben, nur 64 Receiptwörter. Bei ausbleibendem Folgezeugen, F1/TEXT und Close keine alte Gültigkeit. Veränderte Fontkopie oder tatsächlicher Speicherantwortfehler führen zum Fail-stop, nicht zur falschen Commit-Freigabe.
- Vollen 8-Seiten-ROM-Load und gebundene Instruktionsausführung über Vierzustands-CPU/IRQ/Bankfenster bestanden: sechs synthetische Fälle, 1.305.475 Prüfungen. Erste qualifizierte Nach-Present-Kette 482.112 modellierte Takte, warm 222.988 Takte (bei 45 MHz ≈10,71/4,96 ms). Noch kein schneller Teilbildaufbau; Vollbildrenderer, physische Speicherallokation und Quartus-/Board-Freigabe unverändert separat.

- Separat nativer lesender Receipt-Paarprüfer (noch kein aufgerufener Overlay): prüft unabhängigen Owner/Epoch/Front und aufeinanderfolgende 32-Bit-Generationen einschließlich Carry, beide 64-Wort-Records, ASCII-Längen/Padding und exakte Selektorrückkehr. 51 native Fälle; 50 Vierzustandsfälle, 123.320 Prüfungen mit realen Timer-IRQs und tatsächlichem Antwortfehler. Keine externen Schreiboperationen oder Surface-Gültigkeit aus dem Reader.

- Nativer opt-in Paarleser jetzt **vor** Zielinvalidierung/normalem Vollbild-Draw auf Overlay 2 gebunden: explizite synthetische Probe, kanonischer Marker, passende Owner-/Epoch-/Generation-/Front-/Font-Slot-Felder; beide exakten Receipts gelesen und lokale Ausgabe rückgeprüft genullt. Fehlerhafte Records verwerfen beide alten Validbits, normaler vollständiger Draw bleibt unverändert. Drei tatsächliche native Writer-Lebenszyklen und fünf echte Vierzustands-Gate-Fälle (348.756 Prüfungen einschließlich vollständigem ROM-Readback und realem Timer) bestanden. Noch kein aktueller vollständiger App-/Fontbeweis vor Wiederverwendung oder Surface-Replay; keine reale Speicherfreigabe.

- Nativer opt-in PRE-Quellkandidat prüft nun **vor** jedem qualifizierten Paarabruf erneut alle 1.480 aktuellen Writer-Programmwörter und vergleicht den vollständigen aktiven AFN1-Font mit seiner gespeicherten synthetischen Kopie. Falscher Code wird vor jedem externen Zugriff verworfen; beschädigte Fontkopie oder tatsächliche Busantwortfehler führen zu Fail-stop. Drei tatsächliche native Writer-Lebenszyklen und fünf gelinkte Vierzustandsfälle, 901.132 Assertions; exakte Font-/Pair-Daten, drei Timer-IRQs im positiven Fall. Weiterhin noch vollständiges Redraw; nächster Schritt schmaler 2-Zeichen-Tail-Draw mit Blitter nach aktuellem Frame- und Glyph-Geometriebeweis, tatsächliche Bankallokation/Quartus separat.

### Writer: erster tatsächlich beschleunigter nativer Teilbildpfad (synthetische Probe)
- Nach exaktem aktuellem Code-/Font-/Receipt-/Frame-Beweis und Zielinvalidierung zeichnet der neue streng opt-in Tail-Pfad zwei aufeinanderfolgende angehängte Zeichen auf dem verifizierten inaktiven Surface: Weiß-Fill nur in den drei Tail-Zellen, zwei vorhandene native Glyphen-/Blitter-Aufrufe und Caret. Alle anderen Eingaben/Font-/Generations-/Geometriefehler bleiben im vollständigen Renderer; der Schutzkandidat verwirft den Plan auch bei erschöpfter Generation und hält nach deterministischem Draw-Fehler ohne Present an. Kein Produktionspin und keine reale Speicherallokation.
- Tatsächlicher nativer Funktionsvergleich derselben dritten Writer-Taste inkl. Proof-/Capture-Gates: 799.608 → 290.293 Retirements (−63,7 %, 2,75× weniger); vollständiger Backbuffer vor Present und Front nach Present unabhängig pixelgenau. 26 tatsächliche Tasten über Sans/Mono/Serif, 18 davon beschleunigt und pixelgenau, Backspace/Fontwechsel und Initialisierung mit regulärem Full Draw.
- Tatsächlicher Vierzustands-RTL-Gate mit realem Blitter/CPU/IRQ/Bankfenster: 1.648.141 Prüfungen, alle 204.960 Backbuffer-Wörter vor Present exakt, nur 44 CPU- und 390 Blitter-Wortschreibvorgänge (6 DMA-Starts). 246.823 Modellclocks/100.296 Retirements für qualifizierten Vor-Present-Teilpfad; ≈5,49 ms bei 45 MHz synthetischer Latenz, kein physischer DDR-/End-to-End-Messwert. Tatsächlicher erster Blitter-Antwortfehler: kein Present, konservativer Fail-stop.

- Hardware-Schutzvorschlag für Bank222: isolierter Bereichsprüfer in der vorhandenen registrierten arbiter-CHECK-Stufe ausprobiert; alle fünf Master, eingefrorener Scope, Rand-/überkreuzende Burst-Zugriffe und X-Autorität getestet. Vorhandene Arbiter-Suite mit 42.994 Vierzustandsprüfungen bestanden; kein zusätzlicher CHECK-Takt. Die echte vertrauenswürdige Scope-Erzeugung und HPS-Exklusivität fehlen weiterhin. Produktionstop/-arbiter und physische Freigabe unverändert.

### Writer: vollständiger 720p End-to-End-Abgleich mit beschleunigtem dritten Tastendruck
- Zwei vollständige tatsächliche randomisierte Zwei-Zustands-RTL-Läufe (Verilator 5.032) mit identischem retimed ROM `29f8880461ed82cd5f741e12d492706f28ba58682ff03711994b3e2489f7d0d2`, identischem unveränderlichen AtlasFS-Datenträger und HPS-DDR-Fixture. Einziger Unterschied ist die ausdrückliche **synthetische** PRE-Reservefreigabe. Beide liefern sechs vollständige identische und unabhängig exakt verifizierte 720p-Bilder (Desktop, Writer, A, AT, ATL, Desktop): insgesamt 11.059.200 Pixel, keine fehlenden aktiven Pixel, 18 tatsächliche read-only Sektoren je Lauf. Erster/zweiter Tastendruck exakt gleiche Takte/Retirements.
- Dritter qualifizierter Tastendruck im vollständigen RTL inkl. echter HAL, Proof, Blitter, Display-Present und anschließender Receipt-Capture: normal **272,575 ms** (5.993.577 Retirements), Tail **55,909 ms** (1.125.518 Retirements), **4,875×** modellierter Geschwindigkeitsgewinn bzw. 79,49 % geringere Latenz bei 45 MHz. Kein physischer DE10-Nano-Messwert, keine reale Speicherzuteilung. Die separate Vierzustands-Tail-Gate-Prüfung mit Fehlerbereinigung bleibt bestanden.

### 2027-01-01 — Document45/AFSM5 reale Generatorausgabe und nächstes Timing-Gate
- Reale Qsys-Ausgabe geprüft: 26 Fabric-Taktfelder 45 MHz; DDR400/25 MHz unverändert, 36 AXI-Leitungen und 256-Bit-DDR. Tatsächlicher System-PLL mit 50→45 MHz, 0 Phase/50% Duty. Exakt geprüfte standalone QIP/Verilog-Paarung explizit im QSF gebunden (QIP allein enthält keine HDL-Dateizuweisung). Fit-only Paket 250 Manifest-Einträge, keine SOF. Reale Map/Fit/STA weiterhin offen.
- Separates nachfolgendes CDC-Detailpaket und Reviewer sind logisch vorbereitet; nur vorhandene unveränderte Fit-Datenbank mit tatsächlich ermittelten Clock-Namen, 43 Detailoperationen über vier Modell-Corners, Source-/Report-Hashes vor und nach TimeQuest. Positive Reportvollständigkeit ist keine Ausnahme-/HPS-/Boardfreigabe.

- Reales Document45-HID Fit/STA eingegangen: Map/Fit/STA Exit 0, 172 Pins exakt, 16.643 ALMs, 294 RAM-Blöcke, HID 155+66 Register erhalten. HPS DDR aggregierte Margin-Tabelle positiv. Timing-Gate nicht bestanden: Setup Pixeltakt −7,213 ns, System −5,410 ns, Pixel-Recovery −8,272 ns (100 °C); Hold +0,076 ns. Same-clock-Fmax System 47,25 MHz, Pixel 72,35 MHz unter erforderlichen 74,242424 MHz. 33.495 bekannte System→Pixel-RR-Transferpfade und 107 umgekehrt; erst konkrete Endpunkte und Reset-/CDC-Pfade bewerten, keine pauschalen Ausnahmen. Exaktes Detailpaket erzeugt; keine Assembler-/Boardfreigabe.

- Tatsächliche Document45-CDC-Berichte: 43 Operationen erfolgreich, 46.824 fitted Register, sechs MTBF-Ketten je Corner, Design-MTBF nicht berechnet. Ausschließlich beobachteter Quartus-QSF-Metadatenanhang; unabhängiger 322-Dateien-Hashcheck direkt auf Build-PC vollständig bestanden. Setup-Schwerpunkte Sprite-Cache-Metadaten/FIFO-ähnliche Frame-Mailboxen; vier negative Pixel-Recovery-Pfade zu zwei expliziten Reset-Synchronisierern. R2: eigener Sprite-Metadaten-Pixelcapture, 28 eng begrenzte Steuer-/Reset-Beziehungen, neun zeitlich begrenzte stabile Datenbündel, 52 Sync-Register-Zuordnungen. 10 Clock-Ownership-Testfälle, zwei erkannte Mutanten, 18.561.148 vollständige 720p-Sprite-Testprüfungen; generische 1.056-bit Capture-Grenze. Reales R2-Fit auf dem nun verbundenen Build-PC beauftragt, keine Hardwareprogrammierung.

- R2 tatsächlicher lokaler Map Exit 3 (52 illegale alte Alias-Zuweisungen für Kettenlänge und ein Projektfehler), Quellenintegrität PASS, Fit/STA nicht gestartet. R3 ausschließlich QSF-Synchronisierermetadaten auf 26 erste Stufen mit numerischer Kettenlänge 2 korrigiert; RTL, SDC und Boarddaten identisch. R3-Lauf auf lokalem Atlas16-Build-PC beauftragt.

## 2027-01-01 — Document45 R8 internal RC1 hardware basis and HPS diagnostic
- Actual vendor 45-MHz R8-Seed3 Map/Fit/STA and 202 independent CDC reports pass. All four max-skew corners positive; minimum +0.021 ns, setup +0.282 ns, hold +0.076 ns. 172 matched pins; 16,898 ALMs, 294 RAM blocks, 2 DSP. Same logical R7 CDC scope. External I/O, vendor constraints, HPS provider and physical RC remain open.
- Exact file-only SOF/RBF and 15 HPS handoff files generated and independently checked; QTS converted from actual HIOF/XML; rebuilt isolated ARM preloader and fixed two-file Linux boot chain. Separate 67-MiB regular-file diagnostic image, fsck and exact FAT readback pass. No actual board boot or media write performed by this stage.
- HPS source work: exact five named resources; minimal LW/F2SDRAM register scope, ordered transition gate and actual Linux bridge adapter compiled to ARM object. Independent physical witness and revoke still required; nothing is registered or invoked.
- Next: separate spare-media HPS cold-start diagnostic followed by protected provider/loader; no full RC claimed. Details in Spec/atlas_document45_r8_fit_observed.md, Spec/atlas_document45_r8_assembly_handoff.md, Spec/atlas_document45_r8_pinned_isolation_boot.md and Spec/atlas_hps_bridge_readback_v1.md.

## 2027-01-01 — R8 geschützter Provider: exakte Fenster-Lease (Quellcode)
Die fünf QMR3-Registerfenster werden nach exakter Hash-/Profil-/Ressourcenprüfung geordnet reserviert und abgebildet; Teilfehler räumen in umgekehrter Reihenfolge auf. Unabhängige Eligibility vor/nach Erwerb und vor Freigabe; bei verweigerter Freigabe bleiben die Referenzen erhalten. Hosttest PASS (zehn Fehlerpositionen, zwei Eligibility-Verluste, fehlerhafte Ressourcen, einmalige Lease); tatsächliches ARM-Kernelobjekt mit Linux-Region-/Mapping-API PASS, kein Register-I/O und keine automatische Treiberbindung. Keine physische Ausführung oder Freigabe. Der isolierte Testboot steht noch aus.

## 2027-01-01 — erster physischer R8-Kaltstart: SPL tatsächlich erreicht
UART auf realem DE10-Nano liefert vier identische `U-Boot SPL 2017.03`-Banner; keine `Trying to boot from`, keine zweite U-Boot-Stufe und keine Isolations-/Kernelmarker. Dies ist **kein PASS** der Bootabnahme; keine FPGA-/DDR-Brücke freigegeben. Ursache noch offen. Die genaue ARM-Disassemblierung zeigt nach dem Banner SDRAM-MMR-Initialisierung, PHY-Kalibrierung und RAM-Größenprüfung vor dem nächsten Bootloader-Schritt. R2 ergänzt 12 kurze UART-Tracepunkte ohne Änderung der vorhandenen Hardware-/Resetbefehle. Exakten Quellstand/QTS rekonstruiert und ARM-Build geprüft; neues SD-Diagnoseimage identisch außerhalb vier SPL-Kopien. 33 Trace-/Quellprüfungen und fünf veränderte SPL-/Headerbilder abgewiesen. R2 reale Prüfung ausstehend.

## 2027-01-01 — R2 physisch: Board-Initialisierung vollständig beobachtet
20/20 vollständige SPL-Durchläufe erreichen alle zwölf Tracepunkte, einschließlich DDR-Kalibrierung, Größenprüfung und Rückkehr aus Board-Init; keine MMC-Bootmeldung. Kontrollkarte startet Linux und meldet 1 GiB RAM. R3 instrumentiert GD-/Stack-Relokation, DM-Fixup, BSS und Bootauswahl; echte ARM-Kompilation und Marker-Quellvergleich PASS. Unveränderte Isolation und U-Boot-/Linux-Bytes; reale R3-Ausführung offen.

## 2027-01-01 — R3 physisch: exakter 1 GiB HPS-DDR; `spl_init` begrenzt
20/20 vollständige Durchläufe auf 16-GB-Testkarte melden 1073741824 Bytes DDR und Marker 21, kein Marker 22. GD-Kopie, Stackwechsel, BSS und `board_init_r` erreicht. R4 misst FDT-Setup, DM-Bind/Probe und Scan samt Rückgabewerten; tatsächlicher ARM-Build verifiziert, übrige Medienbytes unverändert. Physischer R4-Test offen.

## 2027-01-01 — R5 physischer isolierter HPS-Kaltstart PASS
R4 realer Stillstand nach korrekt gebundenem Root-Treiber in leerer Driver-Info-Liste. GCC 14.2 hatte trotz gleicher Linker-Start-/Endadresse die Eingangskontrolle entfernt; SPL und Haupt-U-Boot betroffen. R5 korrigiert ausschließlich die Listengrenzen, tatsächlicher ARM-Code prüft beide Stufen vor Zugriff, sieben Host-Guard-/Fehlerfälle PASS. Physischer R5 startet MMC, Haupt-U-Boot, zwei exakte Isolationsmessungen und gepinntes Linux 5.15.1 bis isoliertem Userspace; strikte UART-Review erwartete Sequenz TRUE, null Probleme. Kein FPGA-Load und keine Gerätefreigabe; externe vollständige RC1-Abnahme weiter offen. Nächster Schritt unabhängige Kernel-Isolationsbeobachtung und qualifizierte Provider-Lifecycle.

## 2027-01-01 — nach realem R5-Boot: Kernel-Isolationsbeobachter (Quellcode)
Explizite Diagnoseoption standardmäßig aus; einmaliger Kernelworker erfasst nach Bridge-Probes die vier exklusiven Rohzustände und Handoff, klassifiziert, gibt nur Referenzen frei. Keine Bridge-Aktion, FPGA-Programmierung, Fabric-MMIO oder Providerregistrierung. Tatsächliches gepinntes ARM-5.15-Kernelobjekt kompiliert, Symbolprüfung und 107 Konfigurations-/Staging-Gruppen bestanden. Neuer Bootimage-/Boardtest ausstehend.

- 2027-01-01 R6: 128-GB SDXC isolated Linux boot passes; post-probe observer refuses admission (roles 1–3 reset API 0, F2SDRAM ports 0). R5 SPL unchanged, R6 image readback exact; 2 valid/12 rejected UART variants. Investigating reset API polarity vs raw BRGMODRST before any provider admission.

- 2027-01-01 R7 source: exact exclusive Cyclone V BRGMODRST raw witness; general reset API unchanged; 24 raw states, 12 refusals, eight source profile tests and eight raw UART refusals. Actual ARM object checks +12 register load and two API reads, no reset/write/map calls. Physical evidence pending.

- 2027-01-01 R7 hardware: strict actual UART replay PASS, six raw BRGMODRST values 7/raw1/API0, three reset bits asserted, SDRAM ports zero, scope ISOLATED (2), rc=0. R6 status hypothesis confirmed. Isolated cold-boot register-inventory gate closed; no FPGA load or provider admission, next qualified board-lifecycle stage.

- 2027-01-01 passive FPGA-manager observer source: exact R8 RBF 7,007,204 bytes independently reverified; 41 state classification cases, 110 staging/config groups, four pinned-source cases, 10 UART refusals and actual ARM object verified. No provider or programming action; full isolated image compilation in progress.

- 2027-01-01 manager physical readings stable STAT 0x50/CTL 0x200/MON 0xb01, MSEL 0xA, original scope0 refusal. Twelve raw isolation measurements correct. Separate opt-in first configuration candidate (no bridge release/provider), exact cold tuple 194 negative cases, actual compiled pin required; static pin typo corrected before programming.

- 2027-01-01 explicit one-shot isolated FPGA config candidate: exact 7,007,204-byte private RBF embedded/linked and compressed kernel verified; corrected ARM pin and exact manager enum state waits 1/2/4 (24 host checks and real ARM comparisons), 115 config groups, 11 UART refusals. No bridges released and no live provider. Physical trial pending.

- 2027-01-01 R8 first isolated FPGA trial: write-complete failure after transfer, guard0 only, rc=-5/image witness0; no provider or bridge release. Explicit completion polling diagnostic now logs raw CONF_DONE/nSTATUS/error, DCLK and USER modes; separate bounded test candidate, no physical retry yet.

- 2027-01-01 R8 second isolated configuration measured CONF_DONE low in all 100 polls, nSTATUS high and all bridges still reset. Quartus verified original uncompressed RBF vs MSEL 0xA compression-enabled FPP32; exact compressed RBF generated from unchanged SOF, new guarded diagnostic candidate built offline. No physical retest or provider admission yet.

- 2027-01-01 physical R8 isolated configuration PASS with compressed FPP stream: CONF_DONE first poll, DCLK/USER rc0, two guards, image witness1, raw reset 7 and ports zero throughout. Strict UART replay passed with no issues. R8 fitted logic unchanged; HPS/fabric transaction, clock/drain/continuity and RC1 device qualification remain open.

- 2027-01-01 R9 GP diagnostic source and Map PASS: preserves R8 fallback, 304 existing generated Qsys connections byte-identical, 43 RTL and 61 portable C checks, hard-manager ARM objects compiled. Map 0 errors/217 warnings; GP witness entity 9 logic cells/31 registers, both stages retained. Exact 252-source manifest verified after Map. Fit/STA in progress at unchanged 45 MHz and 74.242424 MHz; GP physical timing and board observation not yet qualified.

- 2027-01-01 R9 Seed3 Fit/STA exit 0; 16,886 ALMs, 26,041 registers, 294 RAM blocks, 172 pins. Standard four-corner timing nonnegative (hot slow setup +0.838 ns). Independent 202-report scope rejected hot Sprite Cache max skew −0.005 ns (two violations); all old logical endpoint counts remain 2,648/472. New GP exact hard paths all four models passed: 28 responses each, maximum 7.254 ns vs four 45 MHz cycles; one request path, sync setup ≥21.045 ns, hold ≥0.256 ns, MTBF >1B years. No physical release. Seed4 fit-only in separate directory, identical constraints. R9 kernel profile and exact-pin source derivation validated in offline fixture only.

- 2027-01-01 R9 Seed4 (placement only) Fit/STA exit 0; pin report byte-identical to R8; DDR timing margins all positive (minimum +0.076 ns), hot slow setup +0.690 ns. Independent full check rejected sprite-cache max-skew in slow cold (−0.010 ns) and hot (−0.075 ns), two violations each. Logical CDC/reset endpoints 2648/472 and physical reset pairs 496. GP all-model checks PASS, maximum response 7.932 ns, 28 paths per model, setup >=20.981 ns, hold >=0.293 ns. No assembly or physical operation. Evidence SHA-256 6740cd601e9b1747fca6cc1e746a79ca3e1366c9e88b86f2a87f7fa3df2665bd. Seed5 identical constraints, only placement seed changed; fit/STA/detail checks pending.

- 2027-01-01 R9 Seed5 45 MHz file-only diagnostic: Fit/STA exit 0, standard minimum +0.076 ns, max skew all four models positive (slow cold +0.107 ns, hot +0.094 ns), all 202 detailed reports verified, exact normalized prior CDC and reset endpoint sets (2648/472), 172 identical pins, 16,863 ALMs and 294 RAM blocks. GP exact four-model paths pass, maximum response 7.852 ns, synchronizer setup >=21.059 ns / hold >=0.258 ns. Assembly on verified copy (646 DB files) exit 0; FPP compression exit 0, 3,406,608-byte RBF SHA-256 49da72cfc89c4f681d78a7389b9d3d0b7bf6c45c56dc025dacca5270cdf7942d. All 15 final HPS handoff files byte-identical to R8; prior exact converter inputs and pinned QTS outputs reverified, no claimed rerun. Fit and assembly proof hashes 418582c877bdd360b919e1c64298d391313d161f4abae9dd64754fdd34943eb7 and 67e5d4a4a2e445c49a57544d5e77f8c00a86b52b1f7219e63e331dbfc29719d7. ARM kernel linked; exact RBF and protected initramfs independently read back, GP hard-offset instructions verified. Four exact physically proven R5 SPL copies, re-pinned U-Boot, regular 70,254,592-byte FAT/A2 image verified (FAT fsck/readback + six mutations), image SHA-256 7209d1970adab5fb7bf99ffe75aac793fca545b276379a1398f51407280ed237. No physical programming, bridge or provider admission. R9 physical GP result pending separate user approval; UART replay verified only with synthetic GP extension (six mutations refused). R8 fallback remains intact.

- 2027-01-01 DOS2aj3e: read-only host status adapter binds retained FAT32 intent summary to the already admitted internal directory witness (exact matching descriptor; sticky loss), redacted versioned 16-byte C fields, always unknown outcome/do not retry, no names/receipts/digests or replay authority. 12 actual unprivileged Linux observations; 8 mount-witness groups, 9 creation-intent groups, 11 summary descriptions and existing diagnostic groups PASS. Independent internal storage provisioning, ARM/target integration and native presentation still open; no real media touched. See Spec/atlas_vfat_retained_status_v1.md.

- 2027-01-01 media layout proposal (file-only): from exact R9 diagnostic prefix, preserve existing 64 MiB FAT/A2 entries/payload and plan aligned 8 GiB internal ext4 + 108.09 GiB FAT32 for 243,597,312 × 512 sector geometry. 3 planner groups (10 altered boot bytes and 6 invalid geometries rejected), exact FAT32 sparse volume (3,541,052 clusters, 60 sector tail padding) and exact 8 GiB ext4 sparse volume both pass independent 4 MiB readback and read-only fsck. Root-owned 0700 empty internal intent directories, explicit ext4 feature masks 0x2c/0x2c2/0x46b verified with pinned tools. No actual media, partition table, mount, journal admission, target or release changes. See Spec/atlas_sd_data_partition_plan_v1.md.

- 2027-01-01 DOS2aj3f: pure internal ext4 mount scope reuses strict complete-table parser with exact trusted device/id, fixed internal path, root, rw/nosuid/nodev/noexec, no aliases/nested mounts or propagation. 26 cases, 6 compiling mutations rejected; external release/device/admin regressions (31/9/26/185/17 groups; 13+12 mutations), actual native broker enter/native RTL regression using exact pinned FreeSans PASS. Existing retained-status C adapter + internal scope now yields exact x86 / emulated Cortex-A9 results, 12 actual regular-directory observations and 6 synthetic scope cases, SHA-256 4eda4a37a7d2944c6002435a01e23cc83b7f56074525c3d2dafa1414bf7ee1dd. QEMU explicit exact ARM loader and real root directory semantics, no witness bypass. Target provisioning/live journal admission/native status presentation remain open. No physical device or mount acted on. See Spec/atlas_internal_mountinfo_v1.md.

- 2027-01-01 DOS2aj3g: live read-only privileged internal ext4 journal scope binds root inode2, private UID/GID0 0700, exact independently supplied mount/device ID, fixed root/child mount witnesses and complete private proc mount table on every status guard; identity loss sticky. Host real identity pin and ordinary refusal, existing 8 mount and 12 status groups and paired Cortex-A9 userspace replay PASS. Actual QEMU vexpress-a9 Linux 6.12.117 mounted disposable ext4 regular volume: wrong device/owner refused; actual durable retained creation read, real bind alias/nested mount/permission loss/read-only remount fenced; clean unmount/e2fsck and independent 184-byte record SHA-256 8474a6b5a87eb30d1003e4f74ac3c5d3baa2e6b9929baa474cdc5cc54d16f0bb. Three compiling mutants refused in actual VM. No host/physical media access, external write authority or target admission. See Spec/atlas_internal_journal_scope_v1.md.

- 2027-01-01 DOS2aj3h: pure C canonical 512-byte MBR/partition evidence check independently matches the Python R9 data layout, all four measured partition start/count and parent/device IDs, sector geometry and disk sequence. x86 and emulated Cortex-A9 outputs identical (512 one-bit mutations, 36 identity/geometry refusals, aligned tail, 5 compiling weakening mutations; SHA-256 3d90b714075f19d0e66a0c799c8d2466eaf2ca19600f5ca7c400514fe7877f45). Existing 3 planner groups and live scope host test pass. Synthetic evidence only; actual privileged boot descriptor/sysfs capture and recheck still required; no physical media or mount authority. See Spec/atlas_sd_layout_evidence_v1.md.

- 2027-01-01 DOS2aj3i: actual generic Cortex-A9 Linux 6.12.117 VM with three read-only sparse 128GB-class regular-file layouts, two identical and one altered MBR. Live descriptor check duplicates read-only FD, confirms block device major/minor, diskseq, sector size and capacity, raw MBR + canonical complete kernel inventory twice; actual matching internal/exchange partition IDs pass, wrong identical disk, wrong sequence/device, partition/regular/invalid descriptors and altered MBR refused. All three boot prefixes unchanged; 2 compiling VM mutants rejected. Existing whole-device 26 groups/12 mutations, unmounted 185 and privileged unmount 17 groups pass. Target Linux 5.15.1 source contains diskseq ioctl/sysfs, no target execution claimed. Independent actual boot source binding, provisioning and mount admission remain open; no physical media accessed. See Spec/atlas_sd_layout_evidence_v1.md.

- 2027-01-02 UTC / 2027-01-01 Natal: approved physical R9 Seed5 isolated trial passed. Exact 70,254,592-byte start prefix read back after bounded FAT/A2-only update (MBR and remaining card unchanged); target boot reports 1 GiB DDR3 and SDXC p1/p2. CONF_DONE first poll/DCLK/USER rc0; two config guards, image witness1. GP 3 challenge responses result0 flags 0x0006fb each, 47 safe snapshots / total 165 raw reset rows; independent UART replay 0 issues, no protocol fault, both file domains remain reset and several quiescent flags false, no bridge/provider/DDR access. Raw private log SHA-256 119d7146002ee3939379bf90cc0f6a1d09f63b04d69023b984c361d84a662d18; public redacted observation Spec/atlas_r9_gp_physical_observation_v1.json. Observer-reported power cycle only, parser cold_power_proven false. Next: separately qualified bounded HPS transition; full RC1 still open.

- 2027-01-02 R9 continuity follow-on: experimental GP epoch policy preserves unmodified physically tested fresh observer, accepts exact 0x6fb held profile, verifies prior ack and 3 fresh alternating challenges on each continuation with same callback/context and 47 guarded callbacks. 104 x86/emulated Cortex-A9 groups identical SHA-256 1dfdb799c20f87601d0af34b422197aad7e5abf4907c55175f4d4bcd95034857; all 23 status-bit changes per initial/continued profile, six compiling weaknesses, original 61 fresh protocol tests pass. Sticky failure, no automatic retry, no bridge/window/provider authority. Target scope integration and actual full drain remain unqualified. See Spec/atlas_r9_gp_continuity_v1.md.

- 2027-01-02 proposed R10 one-shot LW-only control diagnostic policy (no aperture mappings/read/write, DDR/full H2F/F2H never enabled): independent 8-prerequisite check around 4 fresh held GP epochs and exactly simulated open/close; 795 x86/emulated A9 groups, 195 independent observations, 188 GP callbacks, paired SHA-256 1caab79da4f20ff04c5f488837ddf8ceef0b11959975fb1ecc400c679546afa4, six compiling weaknesses rejected. Existing full R8 transition policy tests unchanged. Sticky fence, no retry/unsafe forced close; actual boot-source/owner/no-other-master/no-aperture/empty-LW prerequisites remain unqualified. No physical operation or target release. See Spec/atlas_r10_lw_control_diagnostic_v1.md.

- 2027-01-02 R10 source-only candidate DTB derived from exact R9 (15 optional active nodes disabled including AMBA DMA/MMC/USB/Ethernet, original reserve map and disabled providers preserved), SHA-256 4efb9809857307f2136c5d4e9e15ca6ab2e545c6cf953cdf405454e0d47e87a2; exact compiled tree check + 12 mutants pass. Actual ARM kernel adapter/epoch/policy/owner/image objects compile using pinned R9 5.15.1 headers; explicit opt-in object SHA-256 309f12988ba457e5a33851448a4beab9fae4d1538b8f5b70cdce354784fc9aa1, disassembly single bridge[0] enable/disable calls, no aperture/load/provider. Default stub inert. Runtime marker and disabled-node checks, owner/image hold prevents ordinary release or full transition on uncertain diagnostic. Existing 795 groups / 6 mutations pass unchanged. Independent boot qualification issuer, actual alternate-master/empty-LW/no-aperture proof and linked candidate remain open. No physical effect. See Spec/atlas_r10_lw_control_diagnostic_v1.md.

- 2027-01-02 R10 independent source audit: exact U-Boot final SD/MMC read clears historical DMA_EN but may retain IDMAC enable indicators; DTB disable alone not physical master idle. Official Altera RC11 register archive SHA afc6f8802107a525a66db29771c22844943eee29018efca4e343369aefed0805 privately checked for 42 fields and exact PERMODRST mask 0x1040001f. Pure stable MMC idle classifier distinguishes internal DMA enabled vs disabled; separate raw peripheral-reset evidence excludes SDR/UART/watchdog/timer effects, all 8 DMAIF and bridge reset bits and ports zero. 72 native x86/emulated A9 groups identical SHA b0e7857befe97a2327f0e305d7cd3350aa73b40d50e02ff0b21e872b85571aac; six compiling mutations rejected. ETR/DAP/MPU and actual controller idle/reset/alternate-master proof still open; no registers accessed or reset. See Spec/atlas_r10_master_idle_v1.md.

- 2027-01-02 user-requested Hack Classic audit: exact fitted R9 Seed5 GP binding, R8 source kit, post-fit source verification show INSTRUCTION_OVERLAY=1 deliberately gates CPU reset on !hack_plus, disconnects legacy flat ROM writes and resets typed HID in Classic. Classic CPU and 720p scanout source present/unchanged, but integrated R9 Legacy is NOT runnable. Fresh reference 12, CPU 41,155 x2, RAM/Screen/KBD 73,769, sync classic frame 864,581, normal/stallable fetch 677/1,726, 3 generic mode tests 285,718/285,714/285,718, native 720p Classic scanout 3,712,503 checks all passed. Separate required integrated SW0 Classic protected loader/keyboard/flat execution and physical acceptance before full 1.0; R9/R10 diagnostic preserved. See Spec/atlas_classic_mode_rc1_gate_v1.md.

- 2027-01-02 Classic release correction first RTL step: default-off ALLOW_CLASSIC_FLAT opt-in reuses exact 32,768-word physical page0/common overlay, mode-bound verified publication and blocked/revoked mode changes, no duplicate ROM or extension IRQ/bank side effects. Actual original Hack CPU fixture 98,356 checks / 13 retirements including high PC, KBD-to-SCREEN, RAM marker and PC wrap. Six compiling mutants rejected. Opt-in Hack+ eight-page + IRQ actual CPU 270,568 checks/105 retires pass; prior four-bank 762,205 and eight-bank 1,990,788/270,568 checks unchanged. Full preceding generic Hack RTL regression exit 0. Still no fitted board opt-in/protected Classic host loader/typed keyboard or hardware mode qualification. See Spec/atlas_classic_mode_rc1_gate_v1.md.

Classic RC1: original .hack offline ROM builder PASS, canonical
32K-word zero-padded payload and SHA-256; generated program
executes in real opt-in CPU/store RTL, not yet in fitted board.
See Spec/atlas_classic_mode_rc1_gate_v1.md.

Classic RC1 ATC1 isolated protected transport PASS 721,057
checks / 131,088 commands; exact original ROM executes on
CPU after full SHA readback, wrong payload rejected. Actual
board supervisor/typed HID and full mode routing still open.

Classic RC1 full core opt-in RTL PASS: 328,025 checks and 101
retirements; SW0 reset selection, ATC1, Classic keyboard/Screen,
native isolation. Native HID guest also PASS with opt-in.
Current fitted R9 remains diagnostic only; no HPS/FPGA changes.

R10 restricted SPL source stage holds unused HPS masters in
their early reset state; nine exact source/config groups and
three actual ARM objects pass. Final MMC idle/disable and
additional independent physical scope checks remain open.

R10 final MMC internal-DMA disable policy PASS 54 cases each
on x86/Cortex-A9, eight mutants; actual target adapter and
independently measured physical state still open.

R10 actual U-Boot MMC quiesce adapter and both policy objects
compile with exact pinned R9 flags; disassembly verifies the
bounded two-register path. Not linked or physically executed.

R10 final SDMMC reset gate: 55 x86/A9 policy groups and actual
five-object U-Boot adapter build PASS; no link or physical
effect yet. Restricted preflight kernel build in progress.

R10 isolated reset preflight physically PASS on DE10-Nano:
new linked SPL/U-Boot + Linux, restricted DTB, actual SDMMC
DMA shutdown, peripheral reset unchanged in Linux, all GP
checks passed, independent UART replay zero issues. All
FPGA bridges remain reset, no LW effect or RC1 qualification.

R11 restrictive file-only preflight: exact R10 DTB with CPU1/PMU
disabled passes six mutations, actual resolved kernel config
passes 73 mutations. R10 physically booted both CPU cores.
R11 must prove CPU1 reset, ETR/DAP and cold/empty evidence
before any bridge effect. No actual R11 kernel link yet.

R11 file-only linked CPU1-reset observer kernel PASS, 7,371,736
bytes, no LW effect caller. Exact fitted R9 Qsys/SOPCINFO map
checked with twelve nonoverlapping leaf windows. Physical CPU1,
ETR/DAP and cold-empty qualification remain open.

R11 CPU1-reset isolated boot candidate regular file PASS.
Actual SPL/U-Boot linked, CPU1 check before startup and
through launch compiled; exact FAT image readback and six
mutations pass. R11 UART synthetic replay eight mutations
pass. No physical test; ETR/DAP and runtime scopes stay open.

R11 combined CPU1/ETR diagnostic image PASS offline. 443
native/A9 policy cases, eight compiling mutants, eleven
synthetic UART corruptions; actual linked object map reviewed.
Both CPU1 and ETR physical observations still pending. No LW
bridge effect caller, no hardware permission or RC1 gate.

R11 physical CPU1/ETR isolated preflight PASS on DE10-Nano;
actual UART independent replay zero issues, 47 GP guard
snapshots and 30 ETR reset measurements. CPU1 held, ETR
disabled/drained. No actual LW transition or provider.

R12 linked offline fixture: seven mapping hooks, independent
ARM short-descriptor walk, scoped boot receipt and one-shot
authority implemented, tested and linked in pinned ARM Linux
and SPL/U-Boot. The fixture is explicitly not for boot;
operator conditions and distinct physical challenge pending.
No FPGA, bridge or media change. See Spec/atlas_r12_lw_control_v1.md.

BASIC batch crosscompiler 0.3 candidate: word multiplication now
supported, including the existing COUNT.BAS example. Baseline
native guest and CPU RTL tested; no new ROM opcode or platform
change. PC crosscompiler only, not yet a native BASIC compiler.

BASIC batch crosscompiler 0.4 candidate: literal multiplication
optimized without changing evaluated operands or guest ROM. Paired
CPU-RTL measurements show 25.52% fewer retired instructions for
COUNT.BAS; literal-only expressions save up to 98.60% in the tested
fixture. Both optimized and baseline crosscompiler output available.

BASIC batch crosscompiler 0.5 candidate: signed division/MOD
and conditional EXIT; shared 16-round divider, exact return
dispatch and transactional zero-divisor fault. DIVDEMO.BAS
and MOD.BAS now compile unchanged. PC compiler only.

BASIC batch crosscompiler 0.6 candidate: bounded FOR/NEXT with
signed inclusive ranges, frozen bounds and step, four nested
loops, preserved last control value. FORDEMO.BAS compiles unchanged.
No hardware, ROM or on-device compiler change.

BASIC compiler 0.6 standalone offline kit PASS: reproducible ZIP
with preserved SDK32 emulator and seven compiled programs.
Actual Chrome guest ran five successes, two safe faults and a
freshly compiled WELT.BAS added to a new disk copy. No FPGA
operation or device/media write.

Fresh distinct-challenge R12 supervised candidate linked offline:
ARM Linux, SPL/U-Boot, exact regular-file SD image and payload
verification PASS. Fixture remains frozen. No authorization, no
physical media/bridge operation. Await supervised cold cycle and
external DAP disconnect before any test.

Classic ATC1 independent typed host loader: x86 and simulated
Cortex-A9 PASS on exact original Hack and synthetic payloads,
lease/digest/word/ACK guards, no MMIO map or real provider.

Classic ATC1 actual C-to-RTL co-simulation PASS: 65,540 commands
matched and original CPU executes confirmed RAM/screen/keyboard
program. Real mode/pin/lease-loss fixtures hold CPU with zero
retirements. No fitted or physical provider claim.

Optional mode-bound Native/Classic source candidate: one shared
transport and SHA engine, separate typed endpoints and proof/lease
scopes. Full Native eight-bank upload via actual relative ATB2
board bridge, plus actual Classic C-to-RTL CPU execution verified.
Mode and board-ready changes fence grants; no physical HPS mapping
or new fit. Existing 45 MHz R8 hardware profile unchanged.

BASIC batch crosscompiler 0.7 candidate: literal top-level DIM
and checked dynamic numeric indices, balanced local-slot dispatch,
existing ARRAY.BAS and ARRERR.BAS supported. Exact older scalar
bytecode and reproducible 0.6 testkit preserved. PC compiler only;
no new hardware/ROM or native compiler.

BASIC 0.7 offline test kit packaged reproducibly, preserving all
91 prior disk entries and 0.38 guest ROM; two array examples added.
Exact JavaScript guest runtime core passed nine examples plus fresh
CLI array program and fault recovery. 0.7 actual Chrome run pending;
no target/FPGA change.

DOS2aj3j candidate: canonical SD parent/partition identity joined
to the existing read-only internal ext4 journal status scope.
Actual generic ARM VM with two identical 128-GB-class sparse
virtual cards accepts only the intended p3 mount, fences MBR
or journal identity loss and retains the exact record; boot
prefixes restored/unchanged. No real SD mount or permission.

DOS2aj3k candidate: stable independent SD CID/type/device binding
combined with canonical layout. Actual generic ARM PL181/MMCI
SDHC and identical virtio layout verified; wrong CID, wrong
sequence or changed MBR refused independently. No target boot
origin or media access grant.

DOS2aj3l: opt-in independent SD CID guard composed with canonical
layout and actual internal journal mount scope. Real generic
MMCI SDHC VM ext4 p3 and identical alternate disk, exact retained
record; wrong CID/non-MMC mount and subsequent scope loss refused.
No actual boot receipt, target storage activation or physical write.

DOS2aj3m source-only future boot-card receipt: ordered MMC CID
observations before/after both pinned boot payload reads, exact
challenge/image pins and one-shot wire. Portable ARM/x86 tests
and freestanding object pass. Actual U-Boot descriptor binding,
same-boot provenance and separate target qualification remain
open; frozen R12 unchanged.

DOS2aj3n: optional future boot receipt joined with actual
SD/card layout/internal journal scope, independently pinned
challenge and payload hashes plus observed capacity checked.
Host oracle and real generic ARM SDHC p3 VM support synthetic
receipt; wrong challenge/capacity rejected. No real receipt
provenance or physical activation.

Atlas BASIC App 0.11/Sheet 0.1: compact range checks (opt-in)
and shared DRAW BOTH, with exact previous default SDK bytes.
Native nine-cell spreadsheet, integer values and +/- formulas,
dependency/cycle/error handling, common TEXT/GUI state. Native
oracle, four-state CPU RTL, banked synchronous RTL and exact
offline JS core kit tested; volatile worksheet only. Persistence,
ODS import/export, browser DOM and physical qualification open.

SheetX1: offline committed Sheet 0.1 state decoder, canonical
62-byte ASH1 worksheet model and bounded ODS export. Exact
native/functional state agreement, independent graph calculation,
rejection of corrupted state, unresolved ODS refusal. No guest
save/open, office application verification or live capture yet.

SheetX3: strict core ODS import complements offline export;
200 seeded roundtrips and fail-closed archive/XML/formula checks.
General LibreOffice re-save, native app open/save and board still
not qualified.

SheetX4: offline fresh private staged worksheet reconstruction
via existing native edit events; both functional cases and
banked RTL cyclic case passed. Combined four-state long fixture
rerun passed after host timeout (74 events, 56,671,412 retires). No existing worksheet altered,
no guest file open/save API.

AtlasDB 0.1 / DBX1: native two-table numeric fixed-key prototype,
parent-key restriction, CRUD and live join; dual frontend test
kit, pure bounded CSV and ADB1 exchange model, filtered host
join and actual C regular-file journal store tested. Not a
general database or guest save API; GUI/RTL and board limitations
documented separately.

BASIC App 0.12: opt-in fast and compact decimal formatters.
Fast paired native application fixtures reduce retired steps;
compact saves 86 ATX3 instructions per Sheet/DB at increased
runtime cost. Default and prior kits preserved; no hardware change.

AtlasDB 0.2: separate native bounded foreign-key query (J),
same data model and exact 4,096-byte ATX3 limit. CPU RTL,
banked RTL and exact offline package tested, graphical error
visible. The 0.1 image and all 95 disk entries preserved.
Guest persistence and physical testing still open.

AppStateC1: portable C typed conversion of committed Sheet/DB
snapshots to ASH1/ADB1, independently checked on x86 and ARM
Cortex-A9 QEMU. Exact layout/hash/semantic admission; no RAM
capture, media or guest file authority.

AppStateC2: typed validated app bytes flow through existing
owner/generation-bound immutable capture and durable C file
fixture. Actual native source model, exact three saved files,
sticky authority and fault behavior tested, host/ARM fault
fixtures. No new native RAM or device authorization.

OfficeStateN1: exact native isolated split-code identity covers
Sheet/DB1/DB2; read-only committed projection excludes locals/
scratch and binds owner/bank/version. Actual 13 CPU/bridge RTL
projections feed typed C capture and real durable file fixtures;
x86/ARM exact 33 response frames. Per-app proof ROM too large
for existing overlays; production save/open, authorized transport
and actual board remain open.

OfficeIngest1: bounded private HPS-side executable witness and typed
projection receiver, exact fixed profiles, owner/generation, sequential
chunks and sticky revocation. Real RTL fixtures -> C receiver -> typed
durable file fixtures verified on x86 and ARM emulation. It avoids an
oversized native literal ROM identity proof; trusted native sender and
production SAVE/OPEN are still open.

OfficeSliceN1: isolated 128-word native fixed-copy primitive for the
private witness stream. Real split loader + frozen projected state,
62 slices across three profiles, 9,427 bounded reads. This reduces
native copying code, not identity or authority requirements. No
production link, sender freeze/ACK or physical testing.

OfficeSenderN1: actual native sequential chunk sender/ACK
fixture, 617 ROM words per profile. 321 operations across three
profiles; 27 chunks collected from actual CPU staging and
persisted through host/ARM C test service. Actual loader/source
freeze enforcement, real HPS transport and guest SAVE/OPEN
not yet integrated.

OfficeFreezeN1: actual isolated banked loader/event exclusion
during cold committed projection + private sequential sender,
native metadata handoff and thaw. 35 ordinary events incur
exact +4 retires, six full cold streams, three delayed read
faults fail closed, durable host/ARM 33 matching frames.
1,243 words per profile, source GUI ROM pages measured; no
actual production overlay/RAM allocation or physical gate.

OfficeSharedN1: single 1,381-word shared freeze/sender fixture
plus 60 loader words; exact same ROM across all three Office apps.
Load-time shape latch prevents current-header reselection; active
shape drift revokes. Actual cold RTL -> durable ARM/x86 repeated.
Typed import: ASH1/ADB1 -> validated candidate native state,
2,730 host/ARM/Python cases (1,224 valid), prior export regression
unchanged. Actual native OPEN publication and production transport
still open.

OfficeRestoreN1: actual C typed candidate -> isolated native
inactive state/frame transaction, same-mode TEXT and GUI redraw
on real CPU/bridge RTL. Six successful imports, six rejected
bad candidates, three actual inactive-write faults; ordinary
START/KEY retires unchanged, MODE +6. No production OPEN UI,
file receipt link or physical transport.

OfficeRoundTripN1: one shared isolated native ROM for actual
typed OPEN -> visible TEXT/GUI state/frame -> freeze/SAVE
round-trip. Six successful restores and six complete streams,
54 actual CPU chunks, 33 matching durable host/ARM responses.
Both opposing staging ownership attempts rejected. Shared
office span 1,641 words. Production command/UI, protected
transport and staging allocation/physical board remain open.

OfficeWire2/Route2: private ADC1-v2 frames on existing AFSB and
job-only route on actual C supervisor, typed canonical SAVE via
existing durable store. 963 wire exchanges, exact host/ARM/Python,
93 actual RTL mailbox results incl replace/error/recovery; no
automatic replay or ordinary guest AFW. Native frame sender and
integrated privileged witness remain open; no board/media access.

OfficeNativeWireN1: isolated native Hack+ assembler emits exact
ADC1-v2 requests through actual CPU/AFSB guest frontend RTL and
validates replies. Retired scope witness differentiates release ACK
from actual delivered return; real C supervisor and durable test
store wait for the latter. All fixture addresses and ROM PC bindings
remain test-only. Native GUI ROM integration, inverse OPEN wire,
physical HPS CDC and real board/file system qualification remain open.

OfficeNativeCompactN1: optional 512-word exclusive stage candidate
(previously 768) maintains exact live CPU/AFSB/C Office saves, with
512 bytes less temporary RAM and 5,632 fewer modeled clocks. Exact
protected GUI inventory documents the address collisions; page4 has
arithmetic ROM headroom, not yet a gated link. No physical release.

OfficeLinkN1: actual protected GUI ROM opt-in cold SAVE gate fits
common 23,996/24,576 and page4 7,522/8,192. Separate owner-phase
11/23; temporary metadata relocated outside persistent Writer and
modal/FS words. Three profiles in both modes, repeated versions and
actual owner revoke/relaunch verified against real C journal and
RTL file mailbox. Exact GUI screen and old normal event counts
preserved. No menu entry or real board access; linked retired RTL
and coherent HPS observation, request path and inverse OPEN remain.

OfficeLinkRTL/AOW2: actual exact 90,112-word linked image loaded and
read back in 8-page overlay RTL; real CPU/AFSB and retired role monitor
through a separate CPU/HPS clock-domain witness and compiled C provider.
All three typed SAVE results exact; 100 precise timer IRQ returns in
two GUI cases. Corrupt reply or witness access loss fences without
writing. Physical HPS authority, address mapping and joint reset/drain
observation, UI request and inverse OPEN remain separate.
Managed AOW2 repeat: actual same loaded ROM, native versions and grant
epochs 1/1 and 2/2, exact terminal ACK and joint drain, 46 monotonic
queries. Identical document replacement avoids a new filesystem
generation, without treating native version as a storage generation.

OfficeOpenWire1: private inverse ADC1/ADR1 v3 host direction, guarded
canonical ASH1/ADB1 read and immutable typed state in five bounded chunks.
Six read-only OPEN jobs exercised through actual synchronous RTL AFSB
and C guarded regular-image store; volume generation unchanged. Native
bank-switch, CRC and scrub witnesses still modeled, not actual CPU OPEN.
Separate physical HPS, native receiver and ordinary UI remain outstanding.

OfficeOpenN1: isolated native inverse receiver with actual CPU/AFSB and
retired PC/stage/CRC/ACK/scrub witness, and full protected ROM cold OPEN
gate on page2. All six linked sheet/DB1/DB2 text/graphics jobs returned
exact typed state/frame via C guarded read and real synchronous AFSB.
The ordinary GUI redraw completed without text fallback; prior SAVE
and ordinary event cycle counts retained. Distinct full-ROM digest
07d551942327dc7a998f78cbc0df73733c4eaf343799f13027c44e70c3d4b57a;
common 24,405/24,576, page2 6,907/8,192. Native overlay retired witness,
HPS CDC publication, ordinary OPEN/SAVE UI and physical board still open.

- AOW3: actual full protected ROM inverse Office OPEN offline RTL/C
  observation, coherent dual-clock witness, managed same-ROM repeat and
  fail-closed/uncertain delivery tested. Physical registration and
  ordinary UI admission still open. See Spec/atlas_native_office_open_witness_v3.md.

- OfficeIntent1: F6 OPEN/F7 SAVE typed request markers in a separate
  experimental full ROM, independent retired-source scope, tested in
  all three Office projections. Intent only, not file chooser or access;
  prior AOW3 code pin deliberately unchanged. See Spec/atlas_native_office_intent_v1.md.

- AOI1: OfficeIntent1 now has coherent source-only CPU/HPS observation
  and an exact-ROM-pinned C client. Real complete-ROM input, independent
  retired witness, asynchronous relative window and C exercised offline;
  file selection/admission and physical qualification remain open.

- OfficeSelection1: guarded immutable file catalog and one-shot trusted
  choice proposal with explicit overwrite confirmation. Full-ROM keyboard
  through AOI1/C and actual disposable image tested in three profiles.
  No actual file operation, native dialog or target hardware test.

- OfficeDialog1: real native ROM GUI file chooser rendered from guarded
  four-row catalog fixture, three Office profiles, independent pixel
  oracle and keyboard/restore tests. Common 24,546, page0 8,191 words.
  No native HPS page delivery, actual file action or hardware test.
  See Spec/atlas_native_office_dialog_v1.md.

- OfficeDialogChoice1: independent actual retired modal key/row/display
  witness and one-shot C binding to the exact issued guarded page.
  OPEN proposal only; ordinary SAVE cannot authorize overwrite.
  Native page delivery/HPS coherent observation and actual grant/dispatch
  remain pending.

- ADP1: ordered private catalog page producer and bounded CPU-clock staging
  RAM with exact host readback, nonce-bound CDC and relative HPS source window.
  Stage/CDC/C co-simulation passed; actual native capture and trusted
  supervisor integration remain open. No physical MMIO assignment or new
  image. Specification: Spec/atlas_office_dialog_page_transport_v1.md.

- ADPC1: cold native CPU copies actual HPS-staged 104 words with independent
  retirement proof and executes the existing page0 GUI validator. Thirteen
  integrated C/RTL cases across three clock ratios passed, including partial
  writes, owner loss, IRQ and timeout. Host/ARM QEMU parity passed. Normal
  F6/F7 admission, live metadata, modal lifetime and physical integration
  remain open; no RC or physical image change.

- ADM1: persistent native-page proof survives stage scrub until actual
  native cleanup and exact result ACK. Seven prior verified renderer
  traces jointly replayed, 3,498 checks plus 440 unit checks.
  New ADPC1 full-render regression caught non-identical restoration
  after closing (90,077 differing pixels), while prior OfficeDialog1
  passes; investigate before accepting the new profile. No physical test.

- ADPC1 renderer regression resolved: test-harness variable shadowed the
  framebuffer oracle with prior ROM words. Red type/length assertion,
  corrected names, eight exact renderer cases and 4,174 joint trace checks
  PASS on the unchanged ADPC1 ROM. No actual framebuffer defect observed.
  Ordinary F6/F7 admission still pending.

- ADPH1 ordinary key path candidate: actual native F6/F7 KEY_POLL through
  independent AOI1 C notice, protected ADP1 C stage, metadata/readback
  and claim witness to the actual GUI parser. Ten integrated RTL cases
  and host/ARM parity passed. Native functional model displays and closes
  selection correctly. Common ROM 24,576/24,576; no physical map/fit/boot
  change. Repeated lifecycle, user-visible failure and file dispatch remain.
The three ADPH1 native selection results also reach the guarded C proposal
binder (OPEN plan / SAVE-existing refusal / cancel), no file mutation.

- ADR1 source-only lifecycle supervisor: release, actual native cleanup,
  choice ACK, exact intent ACK and scope rearm independently ordered.
  106 unit + 7,479 actual functional trace replay checks. Two clean
  synthetic lifecycles preserve serial/ticket high-water. Actual repeated
  key with all scopes rearmed remains to integrate.

## 2027-01-02 — ADR2 (source-only)
Clean repeated ordinary F6/F7 modal lifecycle verified for Calc, DB and
DB2: actual synchronous CPU/ROM, AOI1/ADP1 C and RTL CDC, exact capture,
independent functional video, native choice/scrub/restore and result
then notice ACK/rearm. Six dialogs, 4,875,488 checks, 5,292,423 retired
instructions. Monotone serial/ticket and C nonces without reset. Exact
protected close context uses two value-bound read exceptions before
scrub; old projected trace omitted these actual reads. 3,383 lifecycle
unit and 1,165 legacy-default checks; previous ADPC1 and ADPH1 real CPU
chains pass. No real file dispatch, board, GPU or physical timing
qualification. See Spec/atlas_office_dialog_repeat_v1.md.

## 2027-01-02 — ADR3 guarded choice integration (source-only)
Single guarded store and actual C catalog/choice broker per two-dialog
CPU/C run; fresh actual AOI1 C/CDC observations for each revalidation.
Native independent result snapshot at the held clean boundary feeds
real binder; three correct OPEN proposals, three existing SAVE refusals,
six rejected replays, same receipt/images, continuous nonces.
4,875,688 co-sim checks/5,293,159 retires, prior binder 56 checks.
Direct result snapshot is an explicit fixture, not actual HPS result
crossing. No job, file effect or physical hardware. See
Spec/atlas_office_dialog_guarded_repeat_v1.md.

## 2027-01-02 — AOR1 exact result CDC (source-only)
Real read-only CPU→HPS native result via relative AOR1 window and C
client replaces direct test snapshot. 10,863 CDC unit checks, 261
C/RTL checks, seven mutants rejected, x86/QEMU Cortex-A9 exactly
matching 762 callback events each. Six full native guarded dialogs
4,876,040 checks/5,293,159 retires, four continuous AOR1 nonces per
profile; separate native terminal ACK only after closed joint drain.
Original result context and exact ADPH1 ROM unchanged; no physical
MMIO/Quartus or file operation. Next exact cold OPEN receiver
revalidation and one-shot separately authorized file job binding.

## 2027-01-02 — AOD1 native selection to guarded OPEN (source-only)
ADPH1 exact cold OPEN actual CPU/AFSB/C/AOW3 revalidated, two jobs per
profile, 90 queries/205 timer IRQs total; old pin preserved and three
fault cases pass. One-shot trusted proposal-to-bound-job controller:
3 component OPEN jobs, 18 AFSB frames, 24 invalid proof/replay cases,
7 mutants rejected. Actual native AOR dialog now chains into that
same guarded C file route, on the very same synthetic volume, after
actual rearm and separate fixture grant: 3 real selected read-only
jobs/18 frames, 3 refused existing SAVE, 4,876,043 checks/5,293,159
retires. Cold receiver witness is modeled in the chained fixture,
exact native cold CPU separately verified; continuous CPU handoff,
production control/physical I/O and native SAVE remain open.

## 2027-01-02 — AOD2 continuous native OPEN (source-only)
Three actual native Office selections followed by real guarded file
reads and imports in the same CPU and pixel-exact ordinary redraw.
4855043 checks/10331460 retires, 18 AFSB frames/6192 words,
45 AOW3 queries; exact ADPH1 same ROM and prior split regression pass.
Explicit synthetic cold PC and native grant remain fixture inputs.
Next typed native scheduler handoff and independent grant admission;
SAVE and physical RC1 acceptance remain open.

## 2027-01-02 — AOL1 exact scheduler entry (source-only)
245 isolated one-shot admission checks, 23 compiling mutants rejected;
131072 range-equivalence checks and three actual pinned CPU branch
runs with 270382 exact overlay/state checks. Valid offer enters the
fixed cold gate directly from ordinary KEY_POLL, no forced cold PC.
No offer or refusal resumes keyboard read. New candidate common
24575/24576 words, old pins preserved. Actual C/CDC admission and
dedicated native read grant remain open; no physical/file operation.

## 2027-01-02 — AON1 actual ordinary native OPEN (source-only)
Same CPU exact ROM selects and imports real guarded Office file with
no forced cold PC or synthetic legacy grant RAM writes. Three
profiles, 4855077 checks/10331457 retirements, 6192 actual AFSB words,
45 independent AOW3 queries, pixel-exact redraw; separate actor proof
98 checks/10 mutants, fixed new C pin. Host selected-job offer is
still a CPU-domain fixture; actual offer CDC and production physical
grant/receipt adapter, SAVE and board testing remain open.

## 2027-01-02 — AOF1 exact selected job CDC (source-only)
Actual C atomic selected offer across HPS to CPU handshake: three
full ordinary native OPEN imports, 4855092 checks/10331457 retires,
6192 actual AFSB words and 45 AOW3 queries. Incorrect crossed owner
refused before actor or AFSB and exact old app retained (1191481
checks). Unit 1395 checks/9 mutants; earlier C route still passes.
Physical host register window and production owner/receipt/grant
adapter, same CPU repeated jobs, SAVE and board acceptance remain.

## 2027-01-02 — AOG1 selected OPEN relative HPS register window (source-only)
Actual C selected job now staged via 12 exact identity words, GO and
ACK, through actual RTL gate and AOF1 CDC into ordinary native OPEN.
Three profiles, 4855297 checks/10331457 retirements, 65 register
reads/42 writes, 6192 AFSB words/45 AOW3 queries. Invalid staged
owner rejected before GO, 1191505 checks and unchanged old app.
Unit 5165 checks/8 mutations, C producer 11 fault cases and exact
ARM compilation. Physical register mapping, grant/receipt adapter,
same CPU repeat without reset, SAVE and board acceptance remain open.

## 2027-01-02 — AOP2 repeat native OPEN with retained lifetime (source-only)
Two distinct files selected and imported consecutively on each actual
native CPU without reset. Three profiles, 8186276 checks/19826617
retirements, 36 AFSB frames/12384 words, 90 AOW3 queries and 93 AOG1
register reads/84 writes. Both redraws exact; grant withdrawal, new
lease/epoch/version and monotonically increasing witnesses verified.
Earlier split and single import regression pass, legacy SAVE refused.
Physical integration and native SAVE remain open.

## 2027-01-02 — AST1 / ASV0 native SAVE foundations (source-only)
Separate explicit existing-file overwrite confirmation and typed
new-name proposal, 83 guarded C checks/11 mutations, old row binder
56 checks unchanged, no actual file write. Native UI/authority still
open. Exact fixed-token SAVE/OPEN branch fit retains 24575 common
words and 67 gates, six idle keyboard retirements unchanged; 196608
exhaustive token/range comparisons and six actual CPU branch cases.
The probe ROM is not authorized, repinned, bootable or a tested
SAVE controller. Actual native selected SAVE job, confirmation UI,
grant/actor and physical acceptance remain open.

# Atlas-16 Architektur — Baseline, keine Abnahmespezifikation
* Ziel: Terasic DE10-Nano, Cyclone V 5CSEBA6U23I7, 50 MHz Boardtakt, SystemVerilog-2005. Manual Kap. 2 nennt 110K Logikelemente, 5570 Kbit eingebettet, HPS-seitiges DDR3. Externe FPGA-seitige 128 MiB nicht mit HPS DDR3 gleichsetzen.
* Hack: Harvard, 16-Bit Wörter, 15-Bit PC/A-Instruktionsliteral; A-Register 16 Bit. Adressbit 15 am bestehenden mem_addr-Port muss für klassische Hack-Adresssemantik überprüft werden. A-, D-Register und ALU bestehend; keine unangekündigte ISA-Erweiterung.
* Stage A: Hardware/stage_a/hack.qsf TOP_LEVEL_ENTITY hack_top_a; HPS Platform Designer + ROM-Loader; UART-Fallback. Bildschirmfenster mit MLAB, 512×256 bei 1 bpp eingebettet in 640×480; aktuell CPU-seitig write-only, KBD an Null, keine Schalter-Moduswahl. Das ist kein bestätigter vollständiger Hack.
* Erweiterter Entwurf: Hardware/atlas16_top.sv verbindet MMIO-Teilmodule, aber SDRAM-Acknowledges sind Platzhalter und Framebuffer-Schreibsignale nicht vollständig mit einem Lesepfad verbunden. Nicht als funktionsfähiges System deklarieren.
* Boot: HPS kann ROM/SD/Dateitransfer und Eingabe vermitteln; später OS, Writer, Desktop, BASIC auf Hack+ ausführen. HPS unterstützt Druck, PDF-Rendering/Glyphenkonvertierung, nicht versteckte Ausführung der Atlas-Software. ABI versionieren.
* Sichere Hardwaregrenze: keine GPIO-SDRAM Pinbelegung, Spannung, Busbreite oder Timing annehmen. Board-Manual und exaktes Zusatzmodul/Schematic prüfen. Hardware-Abnahme erst nach nachvollziehbarer Quartus-Synthese und sicheren Constraints.

## M1a — klassische Referenzsemantik (Host)
`Tools/hack_ref.py` ist ein instruktionsgenaues Modell unabhängig von FPGA-RTL und Assemblertabellen. 16-Bit-A/D/ALU-Werte, niedrige 15 Bit als Speicheradresse sowie Sprungziel; simultane C-Ziele referenzieren altes A. 15-Bit-PC inkrementiert modulo 32768. A-Literal nur 0–32767; striktes Diagnoseverhalten für ungültige C-Präfixe. Das Modell unterstützt alle 64 ALU-Steuerwörter, nicht nur die dokumentierten Mnemonics. RAM/Screen sind lesbar und schreibbar, KBD nur lesbar. Initialwerte Null sind Testkonvention, keine physische Zusage. `reset_pc()` ist ein Host-Helfer, keine Aussage über Hardwareflanken oder A/D-Reset. Bounded ROM execution besitzt keinen erfundenen HALT-Befehl.

## M1b — Assembler-Vertrag
Keine neuen Opcodes oder MMIO-Adressen. Jeder A-Operand (Literal, Label, Variable, vordefiniertes Symbol) muss 15-Bit-unsigned bleiben; Symbolgrammatik `[A-Za-z_.$:][A-Za-z0-9_.$:]*` und Dezimalliterale aus ASCII-Ziffern. ROM maximal 32768 Instruktionswörter, Label bei 32768 ungültig. Implizite Variablen ausschließlich RAM 16–16383; reservierte Register und Screen/KBD/MMIO bleiben geschützt. Die Erweiterung PAD_CONNECTED bleibt als 16-Bit-Maske definiert, ist aber nicht direkt als A-Operand kodierbar. Legale Befehlsfolge unten (D erhält 0x8000):

```asm
@32767
D=A
D=D+1
```

## M1c — verifizierter CPU-Kern (isolierte RTL-Simulation)
CPU-Portbreite 16 Bit bleibt zur Integration erhalten, Portwert mem_addr = {0,A[14:0]}; ALU und A-Register bleiben 16 Bit. PC/Sprungziel unverändert 15 Bit, Speicherwrite während synchronem Board-Reset unterbunden; vorhandener Board-Reset löscht A/D/PC. Referenzmodell ist instruktionsgenau, kein Flankenmodell; Reset-Sperre wird separat in RTL-Bench geprüft. Nicht mit Reset-PC-Helfer des Hostmodells verwechseln. Der Vektorvergleich ersetzt weder Speicher-/ROM-Testbench noch FPGA-Synthese.

## M1d — Speicherpfad (logische RTL-Simulation)
Stage A erhält zweites Spiegelarray mit identischem CPU-Schreibport: ein unabhängiger Lesepfad für CPU, einer für VGA. Nutzinhalt 16 KiB Screen, physisch im Entwurf zwei Kopien (zusätzlich 131.072 Bits); RAM 32 KiB. Ressourcen- und Timingbeurteilung erst nach Quartus-Fit/Timing, insbesondere MLAB-Adressregister und Read-during-write. `ATLAS_BEHAVIORAL_RAM` ist nur für die logische Simulator-Fixture gedacht, nicht als Ersatz für Vendor-Simulation oder Synthese. Der bestehende erweiterte Decoder besitzt ein CPU-Mono-Screen-Array und meldet Schreibzugriffe wie zuvor; spätere gemeinsame Grafik-/DMA-Speicherung und Kohärenz noch zu entwerfen. Reset sperrt Schreibfreigaben, löscht aber keine RAM-Wörter. KBD-Port liefert Eingabewert unverändert und ist read-only; Stage A Top muss noch aus dem HPS mit Eingabe versorgt werden. Nicht mit fertiger Tastaturhardware verwechseln.

## M1e — synchroner Instruktions-ROM
Bestehender `hack_rom` behält synchronen Leseport. `hack_cpu` hat optional `SYNC_ROM=1`, aktiviert in Stage-A- und erweitertem Top. FETCH-Flanke liest ROM[PC] und hält CPU-Zustand; nach der Flanke ist EXECUTE freigegeben. Nächste Flanke übernimmt geladenes Wort, inkl. Sprung; während FETCH erneut lesen und keine Speicherwrite-Freigabe. PC-Änderung wird erst in folgendem FETCH gelesen. Damit keine unbedingte oder bedingte Branch-Delay-Slot-Instruktion. Reset verwirft anstehenden EXECUTE, sperrt Speicherwrites und setzt Phase/A/D/PC zurück; ROM-Loader-Schreibstrobe wird in beiden Tops zusätzlich in CPU-Reset einbezogen. Instruktionsdurchsatz maximal ein Wort je zwei Boardtakte; Timing/Fit nicht gemessen. Isolierter direkt gespeister CPU-Modus bleibt Standardparameter 0, um Kern- und ALU-Tests unabhängig zu halten. Diese Phasenlogik betrifft den Instruktions-ROM, nicht die bislang nur logisch verifizierten asynchronen MLAB-Datenports.

## M1f — HPS-Tastatur Stage A
Bestehende Stage-A-Avalon-Slave-Fenstergröße 16 Byte, HPS-LW-Offset 0x8000 laut maßgeblichem Qsys-Projekt. Vier Wörter CTRL, LOAD_ADDR, LOAD_DATA, neues KBD_KEY an +0x0C. KBD schreibt ausschließlich Datenwort, beeinflusst CPU-Reset/ROM-Lader nicht. RTL-Conduit `rom_ctrl_kbd_key` in Komponentenbeschreibung und Top verbunden, aber die generierte Platform-Designer-Entity benötigt Regeneration; kein altes `sopcinfo` als Nachweis des neuen Ports. Bestehender erweiterter Mailbox-Offset bleibt unverändert und ist eine andere ABI. Linux-Daemon verlangt explizit `--stage-a` (nur Keyboard, LW+0x800C, neu generierter passender Bitstream) oder `--extended` (bisheriges Mailbox-Protokoll); ohne gültige Auswahl kein /dev/mem-Zugriff. Nicht auf laufender Hardware erprobt. KBD-Register des klassischen CPU-Speicherdecoders unverändert RO, Host über Avalon RW. Der Daemon liefert letzte gehaltene erkannte Taste mit Shift-/Caps-Zustand, nicht eine Ereignisqueue; aktuelles US-Layout, weitere Layouts später.

## M1g — gemeinsamer Pixel-Takt/Reset
Beide Tops instanziieren `atlas_video_clock` mit 50 MHz; freilaufender Teiler, deklarativer FPGA-Initialwert 0; Pixelreset-Pipeline mit zwei gesetzten Flops, asynchrone Assertion vom Board und synchrone Deassertion nach zwei Pixelflanken. Daher erhält der synchron resetbare VGA-Controller Reset-Flanken auch bei gehaltenem Boardreset und nach dem Konfigurationsstart ohne Tastendruck. ROM-Loader-Reset/Write/Halt betreffen CPU, nicht Video; I2C-Reset und externe HDMI-Taktpolaritäten bleiben unverändert. Stage-A-Timing arbeitet nominal bei 25 MHz, 800 × 525 Pixel-Takte/frame = ca. 59,524 Hz (nicht 25,175 MHz/echte 60 Hz). Stage A: monochrome 512×256 Pixel im aktiven 640×480-Bild, LSB links, Pixel/Sync/DE gemeinsam registriert. Erweiterter Controller: Resetblanking und Sync/DE ebenfalls registriert, aber SDRAM-Fetch/Pixeldaten noch nicht zuverlässig; keine Sprite-/DMA-Kohärenz. Stage-A-Clockdefinition zielt auf hierarchisches `*clkgen|clk_div`-Register, Quelle CLOCK_50, /2; keine pauschale asynchrone Clockgruppe zwischen verwandten Takten. TimeQuest-Zielauflösung und Timing (einschließlich vorhandener I/O-Ausnahmen) müssen geprüft werden. Kein Nachweis des physischen Power-up, der PLL-/Netzführung, Reset-Synchronisierer-Fittererkennung oder realen HDMI-Kompatibilität.

## M1h — Reset-exklusive Moduswahl und Isolation
Stage A bleibt unveränderter klassischer Referenz-Top. Der erweiterte `atlas16_top` erhält SW[3:0], verwendet ausschließlich SW[0]: 0 Hack, 1 Hack+. Manual DE10-Nano, 09.08.2023, Kap. 3 S. 22–24, Tab. 3-6: DOWN=LOW, UP=HIGH, nicht entprellt; SW[0] PIN_Y24, 3,3 V. Das ist eine dokumentierte Schnittstelle, keine zugewiesene oder validierte Board-Pinbelegung. `atlas_mode`: zweistufige DIP-Synchronisation, dreistufiges Resetfenster (Initialwert gesetzt, Boardreset setzt asynchron), übernimmt genau auf dritter 50-MHz-Flanke nach Release den stabilen synchronisierten DIP-Wert. Modus bleibt bis zum nächsten Boardreset/FPGA-Neustart konstant. Systemreset bleibt bis zur Übernahme aktiv; CPU-Loader-Kommandos resampeln den Schalter nicht. Schalter vor Reset stabil einstellen; kein garantierter Entprellalgorithmus. Pixelreset bleibt über Systemreset-Pipeline abgesichert.
Klassische Datenadresse 0x6001–0x7FFF definiert im Projekt als inerte Erweiterungszone (read 0, write ignoriert); direkter RAM/KBD/Screen-Vertrag unverändert. Memory-Decoder sperrt per_write und per_read in Classic, Top sperrt alle Selects und verbindet Device-Writes mit per_write. Erweiterungsgeräte dauerhaft in Reset, Audio-Pins logical 0 und UART TX logical idle 1, erweiterter VGA-Controller in Reset. HPS-Mailbox bleibt für ROM-Loader und KBD aktiv. Klassischer HDMI-Pfad: `vga_ctrl_a` liest unabhängigen CPU-Screen-Array-Port; Video-Mux wechselt ausschließlich beim Boardreset. RAM/Screen nicht gelöscht; kein Versprechen bezüglich Read-during-write und Power-up auf Hardware. In Hack+ bleibt bisheriger (noch unvollständiger) VGA-/DMA-Pfad verfügbar. Keine externe SDRAM-Zugriffe (Platzhalter). Mode-/Top-Simulation ist kein Ressourcen-/Timing-PASS; spätere M2/M3-Busarchitektur muss dieselben Isolationsregeln wahren.

## M2a — gemeinsame CPU-Map und externe Speichergeometrie
JSON-Karte v1 trennt CPU-Wortadressraum, Modus, Decode-Apertur, MMIO-Register mit Zugriff/Reset/Status und Assembler-Symbole inkl. Datenkonstanten. Tools/memory_map.py prüft lückenlose disjunkte Karte, klassisches Layout, Registersymbolwerte und Bankgeometrie. Generator hält Python/Java standalone und erzeugt Top-Selects; ungültige hohe 16-Bit-Portwerte wählen kein Gerät. Unbenannte Slots in breiten Aperturen bleiben reserviert, Rechte/Reset nicht vollständig umgesetzt. HPS-Bridge bleibt eigene Byteadress-ABI. Bank-Control gemäß MEMORY_MAP.md; 26-Bit-Backend-Wortadresse ist logischer Vertrag, keine SDRAM-Pinbreite. M2b Bankregister/Request-Response-Handshake; CPU-Stall, Arbiter, DMA, Refresh und SDRAM-Initialisierung separat.

## M2b — asynchron zur Instruktionslatenz, synchroner Bankadapter
`atlas_bank_window` ist eine synchrone 50-MHz-Logikschnittstelle ohne physische SDRAM-Annahmen, vier Zustände IDLE/SEND/WAIT_RSP/RETURN_RSP. CPU-Port req_valid/ready + 16-Bit Wortadresse, write, wdata; rsp_valid/ready + rdata/error. Backend entsprechender Handshake mit 26-Bit-Wortadresse. Transfer nur bei valid&&ready auf positiver Systemtaktflanke. Adapter speichert Requestdaten bei Frontend-Annahme, hält sie stabil bis Backend-Annahme, akzeptiert genau eine Response und hält CPU-Antwort bis Annahme; kein weiterer Request, solange ein Vorgang aussteht. Backend muss jede angenommene Read/Write-Operation genau einmal quittieren, auch Fehler, und Response-Valid/Payload bis ready halten (auch bei sofortiger Antwort). Keine Garantie für unendlich wartenden Backend-Partner; Timeout-Policy später. Lokales BANK_CTRL, Classic, WP-Writes und Fehlrouting brauchen keinen Backend-Transfer. Boardreset synchron setzt Zustand/Bank/WP zurück; Handshakes während Reset gesperrt. Backend/Arbiter müssen selben Boardreset erhalten und verbleibende Antworten verwerfen; kein Rollback von bereits physisch ausgeführten Writes. CPU-Loaderreset darf nicht auf Adapter-Reset verdrahtet werden; CPU-Adapter muss ausstehende Vorgänge sauber drainen. Modus stabil außerhalb Boardreset. M2c/d müssen C-Instruktionen mit M-Operand und M-Destinationsfolge exakt einmal abschließen; A/D/PC vor letzter Completion unverändert. Keine Aktivierung des Adapters im bestehenden Top vor geprüftem CPU-Stall.

## M2c — CPU-Hold und Retirement-Vertrag
`hack_cpu` erhält optional STALLABLE=1. Default STALLABLE=0 ignoriert Hold, beide bestehenden Tops halten den Port auf 0. Bei gesetztem Hold bleiben A/D/PC und synchrone FETCH/EXECUTE-Phase konstant, synchroner CPU-Reset hat Priorität. `instruction_valid = !rst && (direct || EXECUTE)` bleibt auch beim Hold in EXECUTE wahr. `mem_read_intent = instruction_valid && C && a`, `mem_write_intent = instruction_valid && C && destM`; beide beschreiben genau die Instruktion, nicht einen wiederholt zu sendenden Busrequest. `retire = instruction_valid && !effective_hold` signalisiert die nächste Commit-Flanke, `mem_write = retire && mem_write_intent`. Keine architektonische Änderung oder Store-Freigabe beim Warten. Alter A bleibt Adresse und Sprungziel auch bei simultanen A/D/M-Destinationsbits; PC wird genau einmal aktualisiert. Direkter Instruktionslieferant muss Wort stabil halten; synchrones ROM liest bei gehaltenem PC weiter dieselbe Adresse, ROM-Write während CPU-Loaderreset separat. ALU bleibt kombinatorisch: bei erst noch unbekanntem M-Input kann mem_out wechseln; künftiger Adapter muss bestätigtes M-Readback bis Retirement stabil halten, Write-Payload bei Request in Adapter speichern. M2d steuert Read/Write-Handshake, verhindert Doppelwrite in normalem Speicher, behandelt CPU-only Reset/Drain und Backend-Fehler. Keine neuen ISA-Opcodes oder Behauptung einer bereits integrierten externen Speicheroperation.

### M2d1 — CPU-Bank-Bridge (gleicher CPU-Takt)
IDLE übernimmt nur Hack+-Instruktionen mit M-Intent und Bank-Adresse; Hold wird schon in der betreffenden EXECUTE-Phase gesetzt. READ_SEND/READ_WAIT halten Request und warten Completion, WRITE_PREP übernimmt den ALU-Wert erst nach bestätigtem Read (falls nötig), WRITE_SEND/WRITE_WAIT warten auf genau eine Write-Completion. DONE liefert den gepufferten Read-Wert und lässt einmalig Retirement zu. Der Top muss bei bank_owned die Datenmuxquelle wählen und Legacy-Memory-Write sperren. CPU-Reset ist synchron, löscht nicht Bankzustand; nur noch nicht angebotene Writes werden storniert, bereits gültige Requests bleiben bis zur Annahme bestehen, danach wird die Antwort verworfen. Hold blockiert dabei auch den neuen CPU-FETCH. Der gemeinsame Boardreset setzt Bridge, Adapter und Backend zurück. Fehler ohne ISA-Fehlervektor führen zum Fail-stop mit explizitem fault-Ausgang bis CPU-/Boardreset. Keine Zusicherung von transaktionalem Rollback oder atomarem RMW gegenüber späteren DMA-Mastern. Isolierter echter CPU/ROM/Bankadapter-Test, keine Board-Top-Aktivierung.

### M2d2 — erweiterter Top und fehlender Speicher
atlas16_top instanziiert Bridge/Bankadapter und stallbaren CPU-Core. Bei bank_owned kommt M vom Bridge-Register statt lokalem RAM/MMIO; Legacy-Write gelangt ausschließlich bei !bank_owned in hack_ram. BANK_CTRL lokal, WP-Write ohne physische Speicheranforderung. Für jede tatsächliche externe Anforderung bietet der vorläufige Responder genau eine registrierte Fehlerantwort bis zur Annahme; es wird niemals Speicherdaten oder Schreibabschluss vorgetäuscht. CPU-Fehler stoppt die Instruktion, bank_fault internes Signal für spätere Diagnoseschnittstelle, kein neues MMIO/HPS-ABI. Boardreset setzt CPU/Bridge/Adapter/Responder gemeinsam zurück, Loaderreset bleibt CPU-only und drainbar. Classic und Stage A bleiben kompatible lokale Pfade. Physische SDRAM-Ausgänge bleiben bisherige inaktive Platzhalter, keine Aussage zu elektrischer Sicherheit oder tatsächlicher Board-Pinfunktion. Übrige DMA-Pfade sind noch nicht verbunden.

### M2e1 — logischer Mehrmaster-Arbiter
Gemeinsamer CPU-Takt, keine CDC-Funktion: MASTERS>=1 (Default 5). Master i belegt req_addr[i*26+:26], req_wdata/rsp_rdata[i*16+:16] und jeweils Bit i für valid/ready/write/error. IDLE sucht ab Round-Robin-Zeiger den ersten gültigen Request (bei nicht-potenz-zwei N mit Wrap), signalisiert nur diesem Ready und speichert Owner/Adresse/Richtung/Daten. SEND hält Backend-Request stabil bis Annahme. WAIT_RSP quittiert genau eine Backend-Completion, RETURN_RSP hält diese exklusiv an den gespeicherten Owner bis Annahme; keine Mehrfachtransaktionen, nichtgewählte Antworten/Fehler/Daten Null. Write-/Fehler-Rdata Null. Reset suppresses all handshakes und setzt Zeiger auf Master 0; Master, Arbiter, Backend müssen gemeinsam resettiert werden. CPU-Loaderreset bleibt im Drain-Controller und wird nicht zum Arbiter-Reset. Fairness ist Anzahl der Grants, bei endlichen Handshakes höchstens N−1 weitere Grants für dauerhaft wartenden Master, keine Echtzeitlatenz oder garantierte Refresh-Bandbreite. RMW besteht aus zwei getrennt arbitrierten Transfers, kein Lock/atomarer DMA-Ausschluss. Geplante Master CPU, VGA, Audio, Sprite, Blitter, Zuordnung/CDC/FIFOs und Deadline-Policy erst mit Integration. Standalone-RTL, keine Top-/SDRAM-Aktivierung.

### M2e2 — simulationsspezifisches Speichermodell
Hardware/sim/atlas_sparse_memory.sv ist ausschließlich Simulationspartner, kein DRAM-Chipmodell und kein Synthesizer-Backend. Vollständige 26-Bit-Tags in SLOTS begrenzen nur die Anzahl gleichzeitig beschriebener Testworte, nicht den logischen Adressraum. Unbeschriebene Testworte lesen Null; bei erschöpften Tags scheitert neue Speicherung ausdrücklich, bestehender Tag bleibt beschreibbar. Injektionsfehler werden mit Request übernommen, kein Datenwechsel beim Fehler. Service nach LATENCY freigegebenen Takten, künstliche periodische REFRESH_CYCLES-Blockade für Request-Annahme und Service, Antwort bei Stau gepuffert. Keine reale SDRAM-Timing-/Refresh-/Kapazitätsaussage. Storage-Commit bei Generierung erfolgreicher Write-Completion; gemeinsamer Boardreset cancelt wartenden Transport und noch nicht abgeschlossene Verarbeitung, nicht bereits erfolgte Datenänderungen. CPU-only Reset drain unabhängig vom Arbiter/Modell.
Echte CPU/ROM/Bridge/Bankadapter/Arbiter + Testmaster lesen/schreiben dieselben Worttags. Die deterministische DMA-Zwischenschreibung während CPU-RMW zeigt bewusst den nichtatomaren Vertrag; korrekte spätere Software-/DMA-Ownership-Regeln erforderlich. Board-Top bleibt beim Unavailable-Responder. Per-Gerät-DMA-Adapter (Puls-/Level-Request, Fehler, latched Payload), VGA-CDC, FIFO/Deadline und physischer SDRAM-Controller gesondert.

### M2f1 — same-clock DMA-Wortbridge
Ein Device-Request wird an dev_req && dev_ready übernommen (kein unbedingtes Akzeptieren von Pulsen bei busy). Die 27-Bit-Legacy-Wortadresse wird vor Übergabe an den 26-Bit-Bus geprüft; Bit26=1 führt zu lokaler Fehler-Completion und keinem Backend-Transfer. Keine implizite Byte-/Wortkonvertierung. SEND/WAIT_RSP stabilisieren Payload und Completion. dev_done ist eine Flanke (genau eine Cycle-valid-Phase) mit dev_error; Consumer muss Fehler auf dieser Flanke auswerten, nicht als Erfolg behandeln. dev_rdata hält bestätigten Wert über die folgende Store-Phase hinaus bis zur nächsten präsentierten Completion, bei Fehler/Write Null. LEVEL_REQUEST=0 für Pulse nach Ready, LEVEL_REQUEST=1 für Req bis Done und anschließendes Low vor neuer Operation (WAIT_LOW verhindert Doppelannahme). Local dev_rst blockiert Ready/Done, lässt einen schon angebotenen Backend-Request gültig und draint dessen Antwort, ohne sie neuem Request zuzuordnen. Producer muss Reset-/Re-Arm-Vertrag erfüllen; Boardreset setzt alle Partner gemeinsam zurück. Keine CDC, kein Echtzeit- oder Timeoutversprechen. Blitter/Sprite benötigen passende Fehlerbehandlung, Audio zusätzlich stabilen Kanal-Owner, VGA wegen separatem Pixelclock einen andersartigen CDC-/Prefetch-Pfad. Noch kein Physik-/Top-Backend angeschlossen.

### M2f2 — erster DMA-Consumer Blitter
Blitter nutzt Ready/Completion/Error-Vertrag, Request bleibt im REQ-Zustand bis ready; WAIT wertet echten Fehler aus. Konfiguration im Busy eingefroren. Rechteck-Endadresse in 28-Bit-Arithmetik: Start-Wortadresse + (Höhe−1)*256 + Wortbreite−1; beide relevanten Rechtecke vor Transfer auf <=0x3FFFFFF prüfen, so kein 27-Bit-Wrap. FILL schreibt ganze 16-Bit-Worte mit zwei gleichen Farbbytes, COPY liest Quellwort und schreibt Zielwort, vorwärts mit 256-Wort-Stride, keine Überlappungs-/memmove-Garantie. Derzeit nur gerade Pixelbreiten und FILL/COPY; STAMP/odd-width erfordern echte Ziel-RMW und werden bis dahin explizit abgewiesen. BLIT_BUSY Bit0 busy, Bit1 sticky error bis nächstem gültigem Start/Boardreset; Backendfehler abortiert die Operation, keine Rückabwicklung früherer Writes. Erweiteter Top bindet Bank-Master 0 und Blitter-Master 1 (same clk) an den gemeinsamen Arbiter, der bewusst nur den Unavailable-Responder bedient. Bank-Error hält CPU, Blitter-Error beendet Job separat. Keine Video-/Sprite-/Audio-Anbindung; physische Pins unverändert.

### M2f3/M3a — Blitter-Pixelvertrag
8bpp Wortformat kanonisch: Pixel 2n im High-Byte, Pixel 2n+1 im Low-Byte; Rechteckstart wortausgerichtet. Wortbreite = ceil(Pixelbreite/2), Bereich 1..256. Im letzten Wort ungerader Breite bleibt dessen Low-Byte unverändert. FILL ganze Worte ohne Read; COPY alle Source-Worte lesen; STAMP alle Source- und Zielworte lesen. Odd Tail zusätzlichen Ziel-Read bei FILL/COPY. READ_SRC→READ_DST (wenn nötig)→WRITE, gepufferte Read-Daten werden nach erfolgreicher Completion gemischt; ein COLORKEY-Byte im Source bei STAMP übernimmt das entsprechende Destination-Byte. Tail-Maske hat Vorrang vor Op/Key. Fehler bei beliebigem Read/Write bricht ab, bisherige Writes bleiben; RMW ist nicht atomar gegenüber anderen Mastern. 1bpp klassisch bleibt LSB-links. VGA-Scanout muss diese Byteordnung und Rasterpositionen explizit übernehmen, bisheriger Shift-Fetch ist noch nicht gültiger 8bpp-/1bpp-SDRAM-Scanout. M3b trennt Pixeldekodierung von adressgetaggtem Prefetch-/Buffer-Vertrag und definiert Unterlauf, anschließend CDC und Bandbreite; keine durch M3a implizierte Display-Abnahme.

### M3b — Scanout und Puffervertrag im Pixel-Takt
Der neue vga_controller hat feste Rastercounter (800×525, 640×480 DE, zentriertes 512×256 Bild). Am Frame-Start (vor Flanke h=0,v=0) übernimmt er ausschließlich im Pixel-Takt stabile/coherente Konfigurationswerte und erhöht 16-Bit-frame_id. Endadresse = base + 65535 (8bpp) bzw. +8191 (1bpp), 28-Bit-Rechnung, config_error bei >0x3FFFFFF. Active base/mode/Palette bleiben für gesamten Frame fest. word_needed/word_addr ist ein Lookup des Bildpixels, **kein** DMA-Handshake: row*256+x/2 (8bpp) bzw. row*32+x/16 (1bpp). Puffer liefert word_valid, word_tag (absolute Wortadresse), word_frame und 16-Bit-Daten vor Pixelflanke. High-Byte-links bei 8bpp, Bit0-links bei 1bpp; vom Rasterkoordinatenindex direkt gewählt. Kein Shiftregister zählt Daten statt Pixelposition. Miss/alte Adresse/alte Frame-ID ergibt schwarzes Hintergrundpixel, registriertes pixel_miss und per-frame sticky underflow, kein Rasterstall/kein nachfolgender Pixelversatz. Sprite nur wenn Raster-X/Y und Frame-ID exakt übereinstimmen, kann fehlenden Hintergrund korrekt überdecken (Diagnose bleibt); außerhalb Bild/bei ungültiger Konfiguration schwarz. RGB/Sync/DE derselben Vorflankenkoordinate registriert. Frame-Tag allein ist wegen 16-Bit-Wrap und Reset nicht hinreichend für dauerhafte Puffer-Gültigkeit; Eigentümerwechsel/Invalidate erforderlich. Frame-Commit-CDC und Puffer-/DMA-Pfad sind noch nicht da: Top schaltet bisherige unsynchronisierte VGA-/Sprite-Quellen ab, hält erweiterte Ausgabe schwarz und programmiert nur CPU-Shadow-Register. Stage A/classic bleibt unabhängiger lokaler 1bpp-Pfad.

### M3c — Frame-Commit-Mailbox
Neue VGA_COMMIT/VGA_STATUS-ABI. CPU fasst Mode, Base und beide Paletten beim akzeptierten Commit in ein festes 44-Bit-Bundle zusammen (Shadow bleibt separat beschreibbar). Request-Toggle über zwei Pixel-Flipflops synchronisiert; held-Bundle bleibt bis zum zurücksynchronisierten Ack unverändert. Destination erfasst es in pending, Renderer sieht pending statt active exakt an Frame-Start, aktive Mailbox wird gleichzeitig aktualisiert und Ack-Toggle übernommen; neu erfasster Pending-Eintrag auf derselben Flanke wartet bis nächster Frame. Kein Ack bei bloßer Capture. Sys verarbeitet Ack nach zwei Sync-Stufen und aktualisiert Invalid-Status aus dem unveränderten Snapshot, Busy fällt dabei gleichzeitig. Annahme nur bei Busy=0 vor Flanke (Commit gleichzeitig mit Ack-Verarbeitung wird noch abgewiesen). Shared Boardreset muss beide Domains halten; unterschiedliche Freigabe erlaubt, CPU-only Reset nicht beteiligt. Keine asynchronen Statuspulse; Underflow bleibt Pixel-Domain-intern. Physischer Timing-Nachweis erforderlich: Synchronizer identifizieren/platzieren und die gehaltenen mehrbitigen Datenpfade bis Capture auf Laufzeit/Skew gegenüber dem synchronisierten Request prüfen, keine pauschale False-Path-Freigabe des Bundles. Noch keine Quartus-Abnahme. Renderer nutzt nun tatsächlich Frame-Konfiguration, aber Wort-/Spritevalid bleiben 0.

### M3d1 — Dual-Clock-Slot
Ein Slot enthält 256 × 16 Bit, ein System-Write-Port und ein registrierter Pixel-Read-Port, ohne Reset des RAM-Arrays (für spätere Dual-Clock-BRAM-Inferenz). Sys-Producer besitzt Slot während Idle/Fill, start_ready nur wenn nicht filling und Request-Toggle gleich zurücksynchronisiertem Ack. Start erfasst {base[25:0], frame[15:0], y[7:0], color} und prüft base+31 bzw. base+255 in 27-Bit-Arithmetik. Ungültiger Start setzt fill_error, kein Publish; gültiger Start löscht Error. put_valid && put_ready schreibt nächste lineare Wortposition; letzter Store 31/255 toggelt Request und beendet Fill. abort_fill vor Publish verwirft Teilzeile und hat auch beim letzten Put Priorität; publizierter Slot kann nur vom Consumer freigegeben werden. Pixel-Capture des gehaltenen Descriptors nach zwei Synchronizerstufen, available danach; read_enable mit gültigem Index und available führt zum synchronen Read, Wort/absolute Adresse/Frame-Tag nach Pixelflanke (kein combinational RAM, keine Latenzbehauptung für SDRAM). read_valid qualifiziert, alle Response-Daten ohne Valid null. Release verhindert Read auf derselben Flanke, invalidiert Ownership und setzt Ack. Producer darf frühestens nach Rücksynchronisation neue Zeile starten. Kein gemeinsamer Zugriff auf denselben Slot, kein Read-during-Write-Verhalten vorausgesetzt. Shared Boardreset invalidiert Ownership/Read ohne Inhalt zu löschen; CPU-only Reset darf nicht daran beteiligt sein. Physische RAM-Inferenz, CDC-Bundle-Delay und Reset/Timing durch Quartus separat nachzuweisen. Ein Slot allein ist keine Scanout-Lösung: Consumer muss stale Zeilen aktiv entsorgen (Frame-ID-Wrap), mehrere eigenständige Instanzen für Ping-Pong/Pool, nächste Stufe Read-Lookahead und sichere Auswahl. Für 8bpp bei 25 MHz Pixelclock: 12,5 Mword/s innerhalb Bild, 65.536 Worte/Frame, ca. 3,9 Mword/s im Frame-Mittel. 800 Pixeltakte/Zeile = 1600 Systemtakte bei 50 MHz, 256 Worte/Zeile => max. 6,25 Systemtakte/Wort im nachhaltigen 8bpp-Zeilenmittel inklusive Konkurrenz. Der jetzige einzelne ausstehende Bus ist nicht als genügend schnell abgenommen; weitere Puffer/Bursts/Servicepolitik ggf. nötig, messen statt voraussetzen.

### M3d2 — Zwei-Slot-Pool mit registriertem Read-Lookahead
Zwei eigenständige Line-Slots, Sys-Interface je Slot (flache Vektorslices 26-Bit Base, 16-Bit Frame/Daten, 8-Bit Zeile, Bit i für Start/Ready/Mode/Put/Abort/Error). Pixel-Pool akzeptiert nur verfügbare Descriptoren für aktuellen Frame und aktive Konfiguration; berechnet erwartete Zeilenbasis = active_base + y*32/256 mit erweiterter Adressprüfung, relative Zeile 0..255. Framestart entlässt alle vorhandenen Slots, falsch getaggte (inkl. zukünftiger Frame-ID), ungültige Config, bereits vergangene Zeilen und Duplikat der ausgewählten Zeile werden sofort entlassen. Noch bevorstehende Zeilen desselben Frames bleiben gültig. Erster passender Slot (bei Gleichzeitigkeit Slot 0) wird beim ersten Lookahead-Read für die restliche Zeile gelockt. Späteres Duplikat mit anderem RAM-Inhalt darf nicht übernehmen. Pixel-Lookahead h=63..574, Index=(h-63)/2 bei 8bpp bzw. /16 bei 1bpp, eine registrierte RAM-Antwort pro Pixel und exakter Tag; erster sichtbarer Pixel h=64 nutzt vorherige Antwort, letzter h=575 nutzt Lookahead h=574, Release h=575 verhindert neuen Read, lässt aber Renderer die vorherige Antwort konsumieren. Kein Buffer-/Rasterstall; bei verspäteter vollständiger Zeile kann die nächste passende Antwort tatsächlich kommende Pixel füllen, keine Verschiebung. Nur ein Read pro Pixelflanke; wenn dennoch beide Response-Valid gesetzt, liefert Mux invalid/Null. Eigentumsfreigabe erlaubt gleichzeitiges Lesen eines anderen Slots und erneute Füllung. Keine zukünftige Frame-Vorfüllung vor aktivem Frame (112 top-blank Zeilen bis Bildbeginn); System-Scheduler muss alte offene Writes/Reads bei Framewechsel drainen, keine alte Descriptor-Generation über Frame-ID-Wrap tragen. Noch kein System-Descriptor-CDC, keine DMA-Füllung im Top. Physischer RAM-/CDC-/Deadline-Nachweis unverändert offen.

### M3e1 — Renderer-Frame-Descriptor-Mailbox
Pixel→System-Transport ohne Stall für Raster. Delay-FF `capture<=frame_start` sorgt für Snapshot der NACH Frame_Start übernommenen aktiven Renderer-Register {frame_id[15:0], active_mode, active_base[25:0], config_error} (44 Bit). Ein in-flight `held` bleibt bis zurücksynchronisiertem Ack stabil; Request-Toggle zwei Sync-Stufen, Sys erfasst Bundle in received und setzt sys_valid, hält bis sys_ready. Ack nur auf tatsächlicher valid/ready-Annahme; sys_descriptor ohne valid Null. Während Busy kann eine weitere Frame-Version als Pixel-lokales `latest` warten. Weitere Frame-Grenze ersetzt nur latest, niemals held, sticky Overrun meldet Verlust. Wenn genau beim freien Sendefenster ein neuer Frame-Capture stattfindet, gewinnt dieser über queued (Overrun, falls queued übersprungen). Sys bekommt somit geordnete, aber bei Überlauf ggf. nicht lückenlose Descriptoren; Overrun-Level wird separat zweistufig synchronisiert und ist bis Boardreset sticky. Kein exact-once-Versprechen für übersprungene Frames, kein Rückstau in Renderer. Invalid-Flag bleibt Teil des kohärenten Snapshots, abgeschnittene aktive Base bei Invalid niemals als gültige Adresse verwenden. Shared Boardreset invalidiert beide Endpunkte; unterschiedlich freigegebene Domänen getestet. Physische Bundle-Laufzeit/Skew/Synchronizer-Placement erforderlich.
System-Prefetch soll sys_ready unabhängig von gerade laufendem Fetch halten, neuer Frame beendet alten Fill (bereits angebotenes Request nicht zurücknehmen, dazugehörige Completion drainen). Keine zukünftige Frame-Vorfüllung. Overrun muss kontrollierten Prefetch-Fault/Abort bis Boardreset auslösen; alter Descriptor ist keine Lizenz, bei stillstehendem Bus unendlich weiterzuarbeiten. Frame-ID allein beweist bei Wrap keine Lebensdauer; komplette Drain-/Timeout-/Reset-Strategie noch zu testen. Module in Fixture mit echtem Renderer, Top bisher nicht angeschlossen.

### M3e2 — System-Prefetch-Scheduler
Same-clock read-only Master, Descriptor-Format M3e1. Frame-Ready immer außerhalb Shared Reset; auf jeden Descriptor neuer Frame-Kontext, volle 27-Bit-Vorprüfung Base+8191/65535 und Invalid. IDLE wählt einen bereitstehenden Slot (Slot 0 bei Gleichzeitigkeit), Start-Descriptor aus Frame/Mode/Zeile/Base+row*32 oder *256, von Slot bestätigt. Eine aktive Fülloperation; SEND hält 26-Bit-Wortadresse und Valid bis Ready, WAIT_RSP nimmt exakt zugehörige Completion, PUT hält bestätigtes Read-Wort bis Slot-Ready. Nächster Read erst nach Put; letzte Wortposition 31/255 schließt Zeile (Slot publiziert), Scheduler erhöht Zeile nur nach vollständigem Put, bei 255 Frame fertig. Beide Slots owned: kein Read. Vollständig vorab geprüfte Adressarithmetik verhindert 26-Bit-Wrap. Der Bus wird als read-only mit req_write=0/wdata=0 an Arbiter angeschlossen.
Neuer Descriptor, Overrun oder Slot-Error unterbricht alte Teilzeile: bei SEND/WAIT_RSP sofort Slot-Abort, cancelled Flag bis Drain, bereits angebotenes Request niemals zurücknehmen (auch vor Annahme), dazugehörige Antwort inkl. Error verwerfen. PUT wird bei Cancel unterdrückt, Abort gewinnt auch am letzten Wort. Aktueller Frame-Kontext kann während Drain mehrfach aktualisiert werden; nach Drain startet nur jüngster Descriptor, kein altes Data-Put. Memory-Error für noch gültigen Job abortiert Teilzeile und restlichen Frame, Frame-Error bis nächstem Descriptor. Fehler eines alten Jobs nach Cancel berührt neuen Frame-Status nicht. Overrun sticky Fault bis Boardreset, blockiert neue Fetches, draint aber offene Operation. Shared Reset nur gleichzeitig mit Bus-/Slot-Partner, bereits publizierte Zeilen bleiben Consumer-owned bis Freigabe bzw. Shared Reset. Kein Timeout eines nicht antwortenden Busses (keine stille Wiederverwendung); Wrap-Sicherheit setzt Drain und Fail-stop des Mailbox-Overrun voraus, weitere echte End-to-End-Absicherung erforderlich. Ein einzelner Read pro 3 FSM-Phasen plus Arbitration/Backend-Latenz begrenzt Durchsatz, deshalb keine 8bpp-Deadline-Garantie. Noch keine produktive Top-Anbindung.

### M3e3 — Logischer Video-Master und Durchsatzmessung
`atlas_vga_pipeline` kapselt Pixel→Sys Frame-Mailbox, Prefetch und Pixel-/Sys-Line-Pool. Renderer bleibt außen (Frame_Start, aktive Config, Rasterkoordinaten hinein; word_valid/tag/frame/data zurück). Gemeinsamer read-only 26-Bit-Wortbus (beim Arbiter req_write=0/wdata=0), Fehler/Fault/Busy intern. Keine physische Speicherimplementierung. End-to-End-Fixture mit echtem Zweimaster-Round-Robin, tatsächlichen 50/25 MHz, Read-Daten deterministisch aus voller Adresse; minimale registrierte Antwort oder künstliche drei zusätzliche Systemtakte plus periodische Request-Stalls. Konkurrierender unabhängiger Read-Master prüft seine eigenen Antworten. Fünf natürliche Rasterrahmen, unabhängiges Scoreboard pro Pixel.
- 512×256×1bpp, schnell + Konkurrenz: 8192 Video-Reads/Responses, 163.072 konkurrierende Responses, 0 Misses.
- 512×256×8bpp, schnell ohne neue Konkurrenz: 65.536 Video-Reads/Responses, 0 Misses (eine auslaufende konkurrierende Response).
- 512×256×8bpp, langsam + Konkurrenz: 47.630 Video-Requests/47.629 Responses, 68.836 konkurrierende Responses, nur 1.024 Hits/130.048 Misses. Durchsatz ~2,835 Mword/s Video bei 16,8 ms Rasterzeit; Bedarf 65.536/16,8 ms ≈3,901 Mword/s im Frame-Mittel bzw. 8 Mword/s im 800-Pixel-Zeilenmittel (256 Worte/32 µs). Datenpfad bleibt korrekt, aber sequenzielles Nachholen bereits verfehlter Zeilen verschwendet Servicezeit. Zwei Slots reichen nur mit geeignetem Service. Künftiger Scheduler braucht kohärenten Rasterfortschritts-/Deadline-Vertrag (beim Zeilenwechsel stale Fill abbrechen/drainen, alte Zeilen überspringen), dann Burst-/Arbiter-/Speicherstrategie messen; reiner Round-Robin mit Einzelausstand garantiert keine Frist.
- Fehlerframe: erster gültiger Request an Fehlerbereich quittiert Error, keinerlei erfolgreiche Pixel, der frühere in-flight Read wird sauber gedraint; folgender Mono-Frame ohne Fehler wieder vollständig sichtbar.
Die Messungen sind ausschließlich Modellresultate; weder realer SDRAM-Controller noch physische Mindestbandbreite/Arbitration/Refresh gemessen. Top noch ohne Pipeline-Instanz, M3e4 bindet dritten read-only Master mit bestehendem kontrolliertem Fehler-Responder ein.

### M3e4 — Video-Master im echten erweiterten Top
`atlas16_top`: Renderer liefert frame_id/active_mode/active_base/config_error/hcount/vcount/frame_start an `atlas_vga_pipeline`; Pixel-Word-valid/tag/frame/data von dessen Pool zurück, kein asynchroner Speicherwert. Video-Master auf Arbiter-Slice 2 (26 Bit Read-Adresse, Write=0 und Wdata=0), CPU-Bank Slice 0, Blitter Slice 1 unverändert. System reset ext_rst=rst|!hack_plus, Pixel reset pixel_rst|!hack_plus; beide auf Boardreset und Modewechsel via Boardreset, kein CPU-only Loaderreset. Classic lokaler 1bpp-Pfad und Stage A unverändert. Der gemeinsame Board-Backend-Responder bleibt ausdrücklich unverfügbar: akzeptiert einen Read/Write und liefert fehlerhafte Completion; Video-Error beendet Frame ohne erfolgreichen Slot-Put, CPU bleibt unabhängig. Ein neuer gültiger Frame darf erneut versuchen, ungültiger Frame kein Request. Prefetch Busy/Error/Fault sind Sys-Domain intern; Scanout Underflow Pixel-Domain intern. Commit-Status 0x6007 sagt nichts über erfolgreichen Speicher-/Displaybetrieb. Sprite/Audio nicht an gemeinsamen Bus angebunden; bestehende ungeprüfte Sprite-Ausgabe weiterhin nicht an Scanout.

### M3e5 — Raster-Watermark und adaptive Rückstandserholung
`atlas_vga_progress`: coalescing Mailbox {frame_id, floor[8:0]}, hält einen in-flight Snapshot bis nach zwei Ack-Sync-Stufen; wenn neue Position während Busy, nach Ack aktuelle Quelle statt Ereignis-FIFO lesen. Sys erfasst komplettes Bundle nach zwei Request-Sync-Stufen in dauerhaft gültige Register, quittiert. Floor: 0 im oberen Rand, y=v−112 im Bild bei h<576 (letzter Bildpixel h575), y+1 ab h576, 256 nach Bild. Am Frame_Start hat der Renderer noch alte frame_id bei h/v=0, diesen Snapshot unterdrücken, erst neue Epoche übernehmen. Shared Reset wie Frame-Mailbox, kein Metastabilitäts-/Skew-Nachweis. Scheduler nutzt ausschließlich Watermark des eigenen Frame-Tags (kein signed Wrap-Vergleich). Wenn floor>row bei aktivem Frame, alte teilweise gefüllte Zeile abortieren, alte Busanfrage/Antwort drainieren, Zielzeile vorziehen auf min(floor+2,255); Floor256 beendet Job. Zwei Zeilen Vorlauf nur nach Rückstand, nicht normales Prefetch: bei langsamem Fill länger als eine Zeile würde stets die aktuelle Zeile neu beginnen und wieder verfallen. Neue Floor-Werte während Drain können Ziel erneut vorziehen; neuer Descriptor hat Vorrang. Wenn zum Descriptor bereits passender Floor>0 vorliegt, Recovery-Ziel direkt wählen. Keine Datenausgabe für abgelaufene Zeilen, bereits publizierte werden allein Pixel-seitig released. Frame-Mailbox-Overrun bleibt Fail-stop gegen verlorene Framegenerationen; keine unbegrenzte Tag-Wrap-Sicherheitszusage.
M3e3 identische Stress-Fixture bei nominal 50/25 MHz: korrekte Treffer steigen 1024→33280 (32,5×), Misses 130048→97792, Video-Responses 47629→29656 (weniger obsolete Arbeit), Competitor-Responses 68836→81674. Das ist Graceful Degradation, keine 8bpp-Freigabe. Servicebedarf 256 Worte/1600 Sys-Zyklen (<=6,25 Sys-Zyklen/Wort einschließlich Konkurrenz); aktueller One-word-Arbiter samt First-Word-Latenz kann selbst mit Priorität unter künstlicher Last nicht zuverlässig die Zeilenfrist garantieren. Nächste Stufe: finite read-only Bursts/Streaming-Beats mit begrenztem Quantum, eindeutigen Owner/Last/Error, Drain bei Cancel (kein selbst erfundener DDR/SDRAM-Betriebsparameter), CPU/Blitter-Legacy-Single-Word erhalten. Messen unter gleicher Rasterlast, ggf. Burst-Länge/Arbiter-Servicepolitik an nachgewiesene Latenz anpassen. Physischer Controller/Quartus/FPGA offen.

### R0.1 — Classic Runtime für den Host
Separater instruktionsgenauer Browser-Emulator, nicht Zyklusmodell. Selbständiges HTML enthält CPU mit 15-Bit PC/Adresse, 16-Bit ALU/A/D, alte A-Adresse für M und Jump, Classic-RAM/Screen/KBD und reservierten Adressraum RAZ/WI gemäß Atlas-RTL. Strict Invalid-C-Encoding und PC außerhalb geladenen ROMs bleiben Host-Diagnosen. Standard-Hack-Assembler (Tabellen aus Python), 32K-ROM-Lader für ASM/HACK/BIN, UI mit Schrittmodus, Breakpoint, Tastatur, sichtbarer lokaler Framebuffer und RAM-Inspizierung. Kein Hack+-DMA/IO oder SDRAM emuliert, keine Hardware-/Timing-Zusage. Siehe Software/simulator/README.md.

### M3e6 — Bounded Read-Burst-Vertrag
Separates Modul `atlas_mem_burst_arbiter` mit früherem flachen Master-Payload plus 6-Bit `req_len[i*6+:6]` (Wortzahl, 1..MAX_BURST, Default32) und `rsp_last[i]`, Backend dieselben Sidebands. Legacy CPU/Blitter werden später mit Länge 1 und einer terminalen Antwort adaptiert; Writes nur Länge 1. Wortadressen 26 Bit; 27-Bit Endadressberechnung base+len−1, ungültige Länge inkl. 0/zu groß, Multiword-Write und Überlauf erhalten genau einen lokalen terminalen Error/Last, kein Backend-Kommando. Round-Robin Zeiger bei angenommenem Kommando, Owner und Kommando-Payload gehalten, SEND bleibt valid bis ready. Nur ein Kommando im Flug, keine Interleaving-Beat-IDs. Ein elastischer Antwort-Registereintrag mit gleichzeitiger Annahme neuer Backend-Antwort und Consumption des vorherigen Beats (sofern nicht Last). Bei gestalltem Owner hält Buffer valid, data, error, last stabil und blockiert nächsten Backend-Beat. Antwort ausschließlich Owner, andere Outputs Null. Write-/Error-Data Null. Backend muss N erfolgreiche Read-Beats und genau am N-ten Last liefern; Error+Last darf Burst zu jedem Zeitpunkt vorzeitig beenden. Erwartete Restanzahl wird bei angenommener erfolgreicher Nichtterminal-Antwort dekrementiert. Error ohne Last/frühes Last ohne Error/fehlendes Last am erwarteten Ende sind Protokollfehler: terminaler Fehler an aktuellen Owner und sticky protocol_fault, nach dessen Annahme keine weiteren Grants oder Backend-Annahme bis gemeinsamen Reset einschließlich Controller. Keine fremde Completion nach malformed Command. Round-Robin-Fairness in maximal MASTERS−1 weiteren Kommandogrants bei endlicher Completion und begrenztem Quantum; kein harter Zyklus-Deadline-Nachweis bei beliebigem Stau. Ein Beat pro Takt möglich bei lieferndem Backend/bereitem Owner, nicht bewiesene reale Speicherleistung.
Noch standalone, früherer Atlas-Top bleibt Single-Word. Nächste Stufe read-only Video Prefetch bis 16/32 Worte pro Chunk mit direktem ready/valid Put (oder elastic Puffer) und garantiertem Abort/Drain sämtlicher verbleibender Beats bis Last/Error; stale Slot darf nicht publizieren, Chunk nicht größer als verbleibende Line. SIM-Backend als abstrakter Burst (initiale Serviceverzögerung + sequenzielle Datenbeats getrennt), Legacy Einzelzugriffe und Fehler-Responder im Top erhalten. Erst danach Rasterdeadline unter repräsentativer Konkurrenz messen.

### M3e7 — Video-Burst-Consumer
Alternativer `atlas_vga_burst_prefetch` mit `BURST_WORDS` (Default 32, 1..32) neben bisherigem Einzelwort-Scheduler. Gleiche Frame-/Watermark-/Slot-Schnittstellen, plus Length[5:0], Response-Last und bus_protocol_fault. Nach Slot-Start line_left[8:0]=32/256, chunk_len und Restbeats=min(Quantum,line_left). SEND hält absolute Startwortadresse/Len bis Annahme, STREAM konsumiert erfolgreiche Daten direkt im selben Systemtakt wie Slot-Put (valid bei good beat; ready von Slot). Keine Per-Word-PUT-Zustandsblase; Backend/Arbiter hält Response bei Stau. Nach erfolgreichem Terminalbeat: wenn line_left==1, komplette Zeile publiziert und row++/Frame-Ende; sonst Adresse+=chunk_len, neues Quantum=min(Quantum,line_left−1). Vollständiger Frame-Preflight bleibt Pflicht. Kein Cross-Line-Burst selbst bei nicht teilendem Quantum.
Bei neuem Descriptor/Watermark-Stale/Overrun/Slot-/Busfault sofort Abort-Teilslot, cancelled, unterdrückter Put auch auf letztem Wort; bereits angebotenes Kommando wird nie zurückgezogen. STREAM bleibt bis angenommenem Terminal-Last (selbst wenn mehrere neuere Frames während Drain eintreffen); konsumiert und verwirft alte Beats unabhängig Slot-Ready, neue Arbeit erst nach Drain. Gültiger Error+Last bricht aktuellen Frame ab, alter Fehler während Cancel vergiftet neuen Descriptor nicht. Malformed Last/Error führt Fault bis Shared Reset, Abort, bei fehlendem tatsächlichem Last weiter drainen (kein Freigeben falscher Completion); bus_protocol_fault ebenfalls sticky Fault. Shared Boardreset gleichzeitig mit allen Bus-/Slot-Partnern. `atlas_vga_pipeline` parameterisiert BURST_WORDS; default 1 bleibt Legacy-FSM und mem_req_len=1, ignoriert Last/Fault-Sidebands (alter Single-Word-Bus). Burst-Variante >1 verwendet neuen Scheduler und Sidebands. Top und bisherige Raster-Fixture bleiben default1. Burst-Variante elaboriert; noch keine physische oder simulierte End-to-End-Deadline-Freigabe.

### M3e8 — Burst-Rasterlastprüfung
M3e7 Burst-Variante mit Quantum16 an M3e6-Arbiter (3 Master) getestet. Zwei dauerhaft anstehende unabhängige Single-Word-Read-Konkurrenten mit eigener Antwort-/Datenprüfung; Video hält bounded Burst-Owner, beide Konkurrenten erhalten Grants. Sim-only Pattern-Backend: normale registrierte Antwort, Stress: 3 zusätzliche Systemtakte vor erstem Beat, periodische Request-/Interbeat-Gaps (7-Takt-Periode), Beat-Valid und Daten unter Backpressure gehalten. Kein SDRAM-Chipmodell. 50 MHz Sys / 25 MHz Pixel, vollständige 800×525-Rasterframes. Stress-Color: 4.096 Commands ×16 = 65.536 Video-Datenbeats, 43.854/43.853 konkurrierende Responses, 131.072/131.072 korrekte Bildpixel, 0 Misses bei dieser Last. Gegenüber dem alten 1-Wort-Stress mit 33.280 Treffern ist dieser Modelltest missfrei, obwohl ein zusätzlicher Konkurrent und periodische Beat-Lücken hinzukommen. Keine allgemeine Deadline-, Controller- oder FPGA-Timing-Garantie. Q16 ausgewählt als getestetes begrenztes Quantum (gegenüber Q32 kürzere mögliche Konkurrenz-Serviceunterbrechung). Physische Controller-Servicezeiten müssen später gegen denselben Rasterbedarf gemessen werden.

### M3e9 — Burst-Top-Integration
Gemeinsamer Top-Arbiter ersetzt durch `atlas_mem_burst_arbiter`, drei Master mit gebundenen Slices CPU 0, Blitter 1, Video 2. Legacy req_len=1, Last auf deren einziger Completion (vorhandene Geräteempfänger weiterhin Einzelwort). Video req_len aus Q16 Pipeline, mem_rsp_last und memory_protocol_fault zurück zum Prefetch. Unavailable-Responder verwendet genau eine terminale Error+Last-Antwort je Kommando, ausdrücklich auch bei len16; somit legaler früher Burstabschluss statt vorgetäuschter Datenfolge. Fehlerzustände bleiben gerätebezogen. Shared Boardreset/Classic-Gate unverändert. Kein physisches externes Backend, Q16 greift auf logischen Top-Bus zu; realer Farbbildaufbau im Top erst mit echtem Speicher.

### M3e18 — optional integriertes XSD-Backend des Hack+-Top
`atlas16_top #(.USE_XSD_V25(1))` aktiviert explizit den logisch
geprüften XSD-Backend/PHY hinter dem Drei-Master-Burst-Arbiter.
Default 0 bewahrt genau den alten expliziten Unavailable-Responder
und inaktive SDRAM-Ports. Im XSD-Pfad steuert einelastiger
Response-Puffer die stabilen Beats und erzeugt terminale Fehler bei
sticky Deadline-Fault; bereits angebotene Beats werden nicht unter
Stall zurückgezogen. Physischer Worker wird bei Fault weiterhin
gedraint, keine neue physische Anforderung. Gemeinsamer Board-/
Modusreset reinitialisiert XSD, CPU-/Loader-Reset dagegen nicht.
Classic isoliert alle Erweiterungsmaster. CKE und separate DQM-
Legacy-Ports ungebunden; GPIO0-Audiopaar logisch stillgelegt, weil
XSD den gesamten Header belegt. Audio muss später konfliktfrei
physisch zugeordnet werden. Kein vollständiges Quartus-Gesamtprojekt
oder physisches Pin-/Timing-Signoff.

### M4a3 — tatsächlicher Hack+-IRQ-Pfad
Erweiterter Top verbindet CPU IRQ_EXT=1 mit Controller bei 0x6470..
0x647F, Classic mode gated. Quellen: Timer (2) Ablaufpuls, VBlank
(3) pixel→sys Toggle bei h=0,v=480, Blitter (4) Error/Invalid-Start
und (5) letzter erfolgreicher Word; Audio und spätere IO (0/1/6/7)
bleiben Null. CPU-/Loader-Reset löscht Kontext und Controller
gleichzeitig, nicht den board-reset-basierten VBlank-Toggle.
Nonnested Entry nach Retire speichert post-retire A,D,nextPC;
IRQ_RETURN-MMIO write retires and restores. Software ACK explizit.
Timer/Blitter-Status unabhängig. Physische CDC-Synchronizer-/
Timingabnahme weiterhin offen.

### M4b1 — Sound und vierter Speicherbus-Master
Audio PCM nutzt vier 4-Wort-FIFOs mit byteweisem high/low
Decode und stabilen Read-Offers, lokaler Round-Robin zwischen
vier Stimmen und gemeinsamer Q16-Busarbiter-Master 3. Rate in
Systemtakten, volle Ranges prüfen, Stop drain bereits angebotene/
angenommene Reads. Stale Antwort nicht konsumiert, underrun
explizit neutral und IRQ, Blockende/Loop-Refill eigener IRQ.
PSG+PCM signed 16-bit Mix mono dupliziert, kein überlaufender
4-bit Summenwert. MIDI RX-ready mailbox, read-to-clear,
framing/overrun. HDMI-Transport getrennt: vorgesehener MCLK
12.288MHz und I2S (BCLK/MCLK=1/4, 32 Bits/Channel, 48kHz),
coherenter sys→audio snapshot; echte PLL/Clock/Pins/I2C noch offen.
Die physische XSD-GPIO0-Audiokollision wird damit konstruktiv vermieden.

M4c1 UART 8N1 TX and generic two-flop RX receiver, one-byte mailbox,
retirement-time side effects (no instruction-address-only clearing),
sticky RX framing/overrun and TX dropped status; IRQ6 on events.
Logical real top HPS-loaded ISR test PASS; physical GPIO pin gate open.

M4c2 RTC lives in 50MHz core domain, HPS stages date/time and performs
atomic validated command update. CPU RTC addresses unchanged; live
binary words, software repeat seconds for coherent multiword read.

M4c3a storage design: DE10-Nano microSD physically attached to HPS;
use HPS sector service backed by explicitly selected regular disk image,
not boot/media block device. CPU owns OS/filesystem, HPS only I/O helper.
Isolated on-FPGA 256-word transport with session/ID and ownership tested,
MMIO adapter and HPS service separate subsequent steps.

### HPS image backend
The HPS service owns access to an existing, dedicated regular disk
image; Hack+ is the sector requester, not the Linux filesystem or raw
SD driver. Host media layer exposes bounded 512-byte read/write,
exclusive writer lock, synced completion and uncertain-write state.
Transaction service consumes the separately tested session-tagged
indexed CPU/HPS MMIO transport; no automatic replay.

## M6p1 — bounded interpreted programs
ATX1 is a versioned guest program contract, not executable RAM or a
new CPU opcode. A 16-byte fixed header and fixed 4-byte instructions
fit the verified AtlasFS v1 4 KiB staging buffer. Logical private
stack/locals/output have explicit bounds. No direct MMIO/host/device
calls. The reference model is independent of the future native
interpreter. The shell can publish an application's buffered text and
return value only on verified HALT. See Spec/atlas_program_v1.md.

M6p2 implements the ATX1 contract in native Hack assembly as an
opt-in ROM suffix. Trusted caller owns immutable verified staging
and continuation; program workspace is 9216..9663 only. Result
metadata are published after HALT, with output staged privately
until success; no MMIO or host address can be computed by ATX code.
Actual CPU RTL and independent oracle tested separately. The next
integration is the serialized RUN command.

M6p3: the serialized guest RUN dispatcher uses the existing native
file lookup/read implementation, invokes bounded ATX on immutable
staging, and streams successful output through the console mailbox.
No host interpreter or hidden rendering of program results. RUN
tail reports exact 16-bit return value and distinct guest faults.

M3h4k: independent dedicated diagnostic profile uses matching FPP x32
compression format and a pinned configuration-specific host runner.
Rechecks actual boot/window/owner/digest before writable mailbox;
physical memory remains gated.

M7a1: Atlas Graphics Library starts with a bounded 512x256 RGB332
rectangle fill contract; two candidate dedicated 65536-word surfaces
at word bases 0x10000/0x20000, distinct from Classic/Hack+ mono.
Clip before address arithmetic, preserve neighboring pixels and
serialize odd-left bank RMW with aligned blitter FILL. No implicit
frame flip: native ownership, busy/error and frame commit follow.

M3h4l dedicated guarded HPS DDR3 path verified on actual hardware
with four zero-error patterns and successful revoke. M3h5e full
profile transport distinct from scanner: image/boot/owner pinning,
stable read-only ATD1 probe, fixed native guest ROM, explicit
hold and revoke; no generic DDR mapping. Full-board fit pending.

## M6n — planned native network interface
AtlasOS keeps application and terminal execution on the guest CPU.
The existing HPS Ethernet and maintained OS socket stack implement
network transport through a bounded, versioned, separate request/
response protocol. Reuse the proven ownership/session/backpressure
principles of the sector path, not its storage operation register
semantics. No raw device or arbitrary host command passthrough;
network-facing host service disabled outside its authorized session.
TCP/DNS and later validated TLS/SSH use HPS libraries. The terminal
is guest software, with native assembler/disassembler, RUN, text
editor and file commands; no separate hardware terminal. SSH client
uses HPS transport with host-key verification. Classic has
no visible extension or external network access. No hardware MAC
duplication, pin changes, address assignments, or implemented API
are implied by this design plan.

### M6n1a — NE2000-compatible device reference
The period-appropriate FPGA NIC replaces the earlier pure socket-only
proposal. Host Ethernet is a future bounded frame transport, not a
second physical MAC/PHY. Eight IRQ sources already allocated; proposed
0x6500–0x651f aperture not yet assigned. Offline DP8390 probe/register/
remote-DMA reference tests cover all 16,384 packet RAM byte addresses,
duplicated station PROM, aligned little-endian word transfers and
byte mode, interrupts, abort and strict out-of-range rejection.
See Spec/atlas_ne2000_v1.md. TX/RX rings and synthesizable RTL remain
future work, with no live interface or MMIO changes.

### M6n1b packet SRAM and frame boundary
The NIC has an independent 16 KiB SRAM; its logical TX partition
precedes the page-bounded RX ring. The bounded RX producer conserves
guest-owned pages and appends the Ethernet FCS; the HPS endpoint
will transport only complete FCS-free frame snapshots. TX retains
ownership until a matching completion or explicit cancellation.
Remote DMA and packet SRAM arbitration will be explicit in RTL.
This reference is offline and retains the full system timing gate.

### M6n1c1 standalone NIC synchronous probe
One clock-domain ready/valid port / held response, explicit error,
8,192x8 two SRAM byte lanes, synchronous data fetch stage (no
array reset/async read). 17-bit widened descriptor check, tightly
qualified accepted byte/word strobe, no partial write or alias.
RAM retained on reset, pending response discarded, reset-port
read clears only registers. No host memory or MMIO integrated.
Frame arbitration and TX/RX ownership remain separate.

### M6n1c2 internal frame ownership and layout
Optional private frame-byte lease arbitrates the same two 8-bit
SRAM lanes; CPU requests have idle claim priority, no lease when
DMA active, CPU fully blocked while frame owns, release only
after response drain. Internal frame engine still to be built;
must bound its own lease duration, publish complete packets only
after write completion, reset both peers together. Pure RX layout
helper rejects invalid geometry/length/overflow, yields next page
and up to two contiguous byte spans. No connection to HPS/network
or guest register map yet.

### M6n1c3a receive staging
Private 1514-byte synchronous staging RAM accepts a length descriptor,
snapshots the filter, explicitly checks LAST/abort and computes reflected
CRC32 per accepted octet. Filtered/malformed frames cannot be read;
accepted metadata and payload persist until result release. Independent
indexed synchronous read gives the future ring writer complete validated
bytes without exposing guest SRAM. Ring geometry/ownership is still a
separate decision; the writer and atomic CURR/RSR/ISR publication are
not connected. Stalled sources require a bounded scheduler timeout.

### M6n1c3b RX sequential SRAM writer
Complete staged frame -> acquire byte-granular SRAM lease ->
sample leased ring geometry/filter identity -> plan -> write
header/payload/little-endian CRC32 one byte/response at a time ->
hold atomic commit descriptor -> release lease -> consume stage
and report completion. The actual probe SRAM is exercised by
the test, which verifies full contents via CPU DMA. Register/
ISR commit consumer and ring/filter ownership are still fixtures,
not a new CPU-visible device. Error/reset leaves possible partial
data only in uncommitted free pages; no commit follows an error.

### M6n1c3c1 — internal receive publication boundary

The optional NIC register bank accepts a single trusted RX
commit only with exclusive drained packet SRAM ownership.
The writer computes/executes the packet; the CPU-visible
CURR/RSR/ISR.PRX update shares one edge, before lease release.
Ring and filter outputs are actual probe configuration, not
external HPS pins. An offline test scheduler connects those
blocks; the synthesizable scheduler and error-event handling
are the next integration. This is separate from the Atlas
main bus and its eight interrupt sources; canonical memory
map and global IRQ assignment unchanged.

### M6n1c3c2a — composed RX ingress
The new atlas_ne2000_rx_frontend connects the actual stage,
writer/planner and RX-enabled probe without fixture-injected
metadata. One descriptor at a time; initial admission from
real lease-ready and ring state, snapshot actual filter,
bounded source and claim wait, explicit source result.
Error-register publication still separate, followed by TX
and external HPS/CPU/IRQ integration. No physical change.

### M6n1c3c2b1 — receive fault boundary

A separate private ready/valid event port on the RX-enabled probe
shares the same exclusive drained-lease publication latch as success.
RXE clears RSR and sets ISR[2]; OVW preserves RSR and sets ISR[4].
Neither changes CURR or SRAM. Both require valid frozen ring state;
OVW requires monitor off. Release wins, conflicting event/byte
offers are blocked, no CPU access or W1C races publication. This
is a register-bank proof; current frontend still ties fault
inactive pending c2b2 integration.

### M6n1c3c2b2a — optional writer fault scheduling

ENABLE_FAULT selects a leased decision for all completed staging
outcomes except intentionally suppressed malformed/aborted stage.
Current geometry, cancellation, malformed, filter snapshot and
filter, then exact ring capacity determine publication. RXE/OVW
uses the actual new guard with a stable FAULT state until ack;
no packet byte transfer occurs on these outcomes. CPU register
faults are verified in the integrated writer fixture, not yet
wired in the production frontend. Default writer behavior kept.

### M6n1c3c2b2b — complete composed local ingress fault policy

Production NIC ingress enables the opt-in fault writer and wires
its exclusive drained-lease handshake to actual ISR/RSR.
Intentional abort and idle timeout labeled separately from wire
malformation; STOP remains sticky preclaim. Bounded claim timer
applies every nonsuppressed outcome, including malformed and filtered.
Actual ring/filter recheck inside ownership; RXE only valid
leased malformed, OVW only capacity rejection after filter.
No external endpoint, live Ethernet or Atlas MMIO/global IRQ.

### M6n1c4a — standalone TX partition and immutable snapshot

Pure TX planner validates actual ring and widened exclusive end
within [0x4000,PSTART<<8). Snapshot helper latches descriptor,
claims sole NIC SRAM lease, revalidates current frozen ring,
reads all accepted frame bytes into independent 1514x8 private
memory, releases drained SRAM, exposes immutable indexed snapshot
until release. Trusted scheduler bounds claim; no abort mid-copy
except coordinated shared reset. CPU TXP acceptance must reserve
ownership immediately in future integration; this fixture proves
immutability only after actual lease acquisition, no register or
host connection.

### M6n1c4b1 — command-time TX reservation and distinct owner

Exact TXP command validates actual ring and register descriptor;
reservation starts at the CPU accept edge, not its response.
After independent response drain, the internal TX claim is
independent of held CPU/RX requests. Shared byte-lane SRAM has
one address mux and one read/response FSM, selected by exclusive
RX or TX ownership. TX is read-only and full-width range-checked
against its frozen packet. No RX publication or response may use
TX ownership. End after drain clears copy reservation but not TXP.
TX remains opt-in only, with no production frontend, external
endpoint, completion or global IRQ mapping.

### M6n1c4b2 — composed offline TX stage
Probe admits exact command only if private snapshot stage is
idle. Reservation directly offers the frozen descriptor,
dedicated byte lease drains independently of consumer; result
valid follows actual copy release. The wrapper gates result
and indexed data on pending and actual accepted cancel-now,
consumes canceled result even without readiness, and allows
concurrent RX lease or guest DMA after release. Existing RX
frontend unchanged. Local raw RX port remains trusted, no
host/physical endpoint or send status.

### M6n1c4c1 — ticketed completion in real probe
Saturating nonzero sequence allocated on actual TXP acceptance;
pending ticket invalidated by STOP/reset, counter reset only
with shared hardware reset. Trusted snapshot report after
drained lease either arms or fails local copy. Later matching
completion publishes real register status atomically. Free
status edge excludes guest accepts and owners, but not frozen
CPU response, so polling cannot indefinitely block completion.
Consume mismatches without mutation; no copy-release success.
Snapshot wrapper ports tied off until next integrated step.

### M6n1c4c2 — actual closed local TX lifecycle
Raw stage report offers associated pending ticket only before
arming; successful report exposes result and indexed bytes on
later edge. Stage waits for report regardless of consumer ready.
Local report failure publishes TXE and discards private result.
Completion uses separate matching ticket, and accepted completion
or actual legal guest cancel suppresses result/read on that edge.
Consumer can release result before send completion. Raw RX lease
retained for next real RX/TX composition, no external endpoint.

### M6n1d — combined local RX/TX frontend
ENABLE_TX=1 replaces the RX scheduler's bare probe instance with
the actual local TX frontend; both paths share one NIC register
bank and two 8192x8 packet SRAM lanes. Two separate 1514x8 stage
RAMs permit source staging and immutable result consumption
without owning NIC SRAM. CPU wins a coincident RX claim, TX
reservation/lease is exclusive, RX claims after TX releases, and
completion waits for RX to drain. Default claim budget 8192 clocks
when TX enabled, 4096 otherwise; held CPU response can still
cause bounded cancellation. Default RX-only ties TX interface off.

### M6n2a — host-link functional reference

Host boundary has two direction-specific 128-bit keys (64-bit
supervisor session plus RX sequence or NIC TX ticket). One
bounded FCS-free frame of 60..1514 bytes per direction, ordered
capture and explicit terminal acknowledgement; model has separate
RX source/claim timeout events. On TX, exact capture/release
precedes trusted sink, terminal completion held across backpressure.
Definitive sink result never retries the same frame; exception
or ambiguous return quarantines TX until new session. Link loss
disables current session without inventing guest status.
Untimed independent NIC model is not a hardware transport.
See [host-link contract](Spec/atlas_ne2000_host_link_v1.md).

### M6n2b1 — local session fence
Standalone synchronous guard keeps 64-bit unsigned high-water
and two state bits (active, armed). A closed low-valid edge arms
one administrative offer; fresh ID permitted only with both
trusted opening proofs. Reject consumes offer without changing
history; quiesce/reset masks match predicates before the accepting
edge. Active-session ID exposed only while active, three full-width
comparators for RX/TX/completion. Quiesce retains history; hardware
reset clears it and requires fresh external provisioning. Not yet
wired to actual NIC, local drain and peer reset proof remain
supervisor contracts, not actual verified hardware signals.

### M6n2b2a — RX envelope and ownership fence
One host offer channel with explicit BEGIN/BYTE/COMMIT/ABORT/ACK,
current session and nonzero sequence, full index and LAST proof.
Sends all nonfinal data to existing intended NIC private stage;
stores only last byte before matching COMMIT. Separate actual NIC
terminal code and transport-cause bits, exact held result/ACK.
NIC terminal beats host offer, internal done_ready persists when
revocation masks external handshakes; abort incomplete source only,
after final forwarding drain actual terminal, no fabricated status.
Standalone controlled-peer acceptance, actual NIC connection next.

### M6n2b2b1 — real RX-only host composition

atlas_ne2000_host_rx_frontend directly connects session guard
to actual host RX guard and NIC RX frontend (ENABLE_TX=0).
Session activation awaits RX guard IDLE plus actual frontend
start-ready/no outstanding terminal. Guest register accesses and
DMA remain on the existing local port, not session-authorized
host messages. An accepted RX result owns no guest SRAM lease;
exact host ACK releases its slot. Before LAST, revoke aborts the
private stage; after LAST, actual NIC writer may complete and
publish PRX even while host result is invisible. This boundary is
not equivalent to a full NIC reset or undo. CPU port/DMA can still
be in use while host is closed. No TX owner exists in this wrapper;
do not generalize its drain predicate to ENABLE_TX=1.

### M6n2c1 — ordered host TX capture fence

atlas_ne2000_host_tx_guard sits after a trusted immutable
snapshot peer. Descriptor carries exact session/ticket/length.
Read index must equal current position; one synchronous peer
read outstanding, one held byte returned with identity/index,
position advances on host byte handshake only. After all bytes
host RELEASE permits exact peer snapshot consumption, leaving
guest pending ticket intact. Matching COMPLETE passes trusted
definitive outcome only after release; peer accepted, distinct
from ready, authorizes terminal mutation. Fault/revoke masks
external results, discards only an owned snapshot, waits for
authoritative peer drain. Cancel-masked pending identity and
true local drain are required to avoid stale completions and
premature session open. Real NIC binding still separate.

### M6n2c2a — actual optional TX admission and local abort

TX frontend ENABLE_HOST_CONTROL=1 gates guest TXP admission and
normal trusted completion with host_admit. Default 0 preserves
old standalone behavior. host_pending/host_ticket expose actual
guest TXP and 64-bit ticket even after snapshot release.
host_cancel is the actual accepted-edge legal STOP/reset or
matching local administrative abort. host_drained requires no
pending/reserved/owned TX, private stage IDLE, no stage read
pulse or TX byte response. This is TX-only, not guest bus or RX
drain. An unrelated held guest response can remain intact.
Trusted host_abort requires admission closed and exact ticket;
only accepted on free status slot, after exclusive leases drain.
Matching local abandonment sets TSR.ABT and ISR.TXE, not PTX;
no claim about whether any external traffic occurred. Guest
request and RX owner retain priority. A held TXP guest response
must actually drain before copy and cancellation can progress.

### M3h5h — actual timing path partitioning

Register accepted command fields before range preflight; CHECK
adds one system cycle per command, not per response beat.
One-hot fixed-index circular priority banks avoid dynamic
chosen*26 and chosen*6 selector arithmetic. Logical full-range
rejection precedes backend offer. Pixel mode is a stable DIP-
latched system level sampled by two pixel flops; video reset
extends one pixel edge beyond existing synchronized reset,
allowing mode to settle before the active raster runs. No
direct system-mode mux of RGB/HS/VS/DE in normal operation.
Both clock periods, phase relationship and constraints unchanged.

### M6n2c2b — actual TX-only host session
atlas_ne2000_host_tx_frontend binds existing synchronous
session guard and ordered capture guard to real TX frontend
ENABLE_HOST_CONTROL=1. Session active gates guest TX admission,
local abort is separate trusted supervisor input. RX lease
tied off (TX-only), guard drain includes actual pending ticket,
reservation/copy and private snapshot. Terminal offer equation
is independent of snapshot visibility: real NIC hides old
snapshot on accepted terminal edge. Static structural feedback
through mutually exclusive priority branches was removed by
separate read, release, completion offer expressions and ready/
accepted verdicts. Flattened zero combinational SCCs verified.

### M3w2 — opt-in 27 MHz full-board clock profile
The full board wrapper now takes WIDE_720 (default 0), binds
a generated Cyclone V PLL in the wide branch, qualifies lock
on the 50 MHz system clock (four-edge pulse stretch, two-stage
synchronizer), passes the qualified clock to the core and host
control. Loss revokes and drains both the actual DDR guard and
client bridge without resetting the HPS Avalon transport. No
automatic guest restart after relock. A fresh stage/ARM/START is
needed. Separate wide QPF/QSF/SDC derives actual PLL and inverted
HDMI clock. Video-only HDMI profile selects 4:3 and automatic VIC;
no physical clock, audio or full-system timing signoff.

### M3w3 service characterization (no synthesized change)
The current HPS data adapter fetches one native 256-bit (16-word) line
at a time, returning 16-bit beats. A 360-word row at aligned bases
alternates native offsets 0 and 8. Fixed Q32 boundaries duplicate reads
in offset-8 rows; optional initial shorter aligned burst is an
optimization candidate, not part of the current hardware. The test
fixture now measures separate wait and read-response latency with a
strict per-frame deadline; 9/13 synthetic profiles pass, 4 observed
video deadline misses, no true HPS service bound.

### M5-EXCHANGE1 — host-to-guest read-only file bridge

A PC folder is a regular, standard-filesystem source owned by the HPS;
its bounded validated AtlasFS snapshot is a separate immutable host file.
The host full-profile lifecycle gives a successful RUN a fresh logical
run epoch. The media binding is single-owner, pinned to that epoch and
a read-only existing regular file, and checks active profile/ABI/RUN
before and after each ordered restricted sector transaction. Native
Hack+ sees only the existing sector MMIO and KBD, not host paths, raw
SD, or Linux filesystem internals. Physical host CLI remains gated;
no unreviewed full profile activation or network configuration.

### M5-API1 — shared language-neutral application ABI
AtlasPython / Atlas C / Atlas BASIC / Jack should target one bounded
guest ABI. The first implemented opt-in ATX2/2 format adds SYS18
without changing the real Hack+ opcode set or any MMIO register.
Native Assembler interpreter validates the entire executable before
dispatch. Four API services use only private stack/output workspace.
The Python dialect host compiler parses a restricted AST and emits
ATX2; an eventual on-machine compiler uses the same service contract.
Earlier ATX1 and physical ROMs remain unchanged. Other language
compiler bindings and I/O services are explicitly future milestones.

### M5-TEXT1 — dedicated fixed-cell text plane
Independent experimental 854 logical display with 106×34 cells, each
16-bit word char/fg/bg. Two 3604×16 dual-clock banks and a 4096×8
synchronous font ROM, strict ownership and frame-latched publication.
Native text shadow/terminal driver uses four provisional MMIO words,
not integrated into production hardware map yet. New full functional
OS text profile keeps old Classic/Hack+ ROMs untouched. GUI/graphics
may use proportional fonts, separate from fixed text system font.

### M5-TEXT2 — optional full-top text port

The top exports an explicitly gated four-word CPU aperture to the
separate experimental renderer. The mode latch and complete CPU word
address participate in select; an existing retired, non-bank CPU
MMIO strobe qualifies all writes. Default-off or reset deselects
the port, zeroes output address/data and holds the external device
in reset. Loader/reset/halt resets text publication metadata.
The external pixel reset must assert together with that reset
and release synchronously to its own clock. Existing physical HDMI
mux, PLL and shipping legacy ROM/profile are unchanged. The logical
co-simulation instantiates the actual text MMIO and raster with a
separate 74.25 MHz simulated clock and no physical DDR.

### M5-TEXT720-FIT — isolated 854 text to native 720p60

A new fit-only board wrapper uses a separate vendor PLL, requested
50 MHz reference / 74.250 MHz output, 0-degree phase, 50% duty.
Four qualified reference edges release system reset after LOCKED;
two pixel edges independently release pixel reset. Loss asserts
reset even for a short pulse, suppresses RGB/DE/sync; clock is
forwarded inverted, not gated in fabric. The ADV7513 needs actual
external HS/VS/DE to detect the input mode; black RGB until the
single I2C owner finishes. New 37-write HDMI video-only sequence
disables AVI/audio while programming, selects RGB 16:9 full-range,
automatic VIC/pixel repetition with 0x3B reserved bit preserved,
and enables AVI only at the end. Existing legacy 25/27 MHz profiles
are unchanged. Actual synchronous Hack CPU+ROM+RAM runs the native
diagnostic text driver and publishes two banks. No HPS/DDR/audio
pins. Logic-only 74.25 MHz fixture excluded from physical package.

### M5-EXCHANGE2 — versioned, private HPS snapshot catalogue

A regular flat FAT32/host source folder is separate from a private
publisher-owned Linux catalogue (0700, native hardlink/fsync support).
The Linux `publish` command pins directory and regular-file identity,
bounds the inventory and validates the finished AtlasFS image.
A SHA256 filename names immutable content; a fully written,
fsynced 0444 staging inode is linked under the final name atomically,
without replacement, then staging is removed and directory synced.
Existing versions are reused only after exact byte verification.
The publisher does not send MMIO, rearm media or select an active image.
The C service retains its pinned descriptor for the current RUN epoch.
Trusted configured parent paths, paused source edits and a trusted
private catalogue are prerequisites, not a hostile-admin security claim.

### M5-API2 — second bounded source-language client

Atlas BASIC 0.1 uses an independent ASCII line lexer and recursive
descent parser (not Python AST). Case-insensitive local identifiers,
strict grammar, initialized local slots, word expressions and literal
PRINT emit the existing AtlasProgram ATX2 operations. Source never
executes on the host. Existing API IDs, ROM, instruction decoder and
physical HPS launcher unchanged; GFA-inspired syntax is not compatibility.

### M5-TEXT720-FIT-R2 — real-report-driven timing correction

Actual R1 post-fit negative setup paths: five data paths to first
synchronizer stages across the 50/74.242424 MHz domains; two
recovery paths to asynchronous preset of the pixel-reset release
chain. Exact endpoint-scoped exceptions preserve downstream timing,
and explicit Quartus synchronizer identification is enabled.
A synchronous common RGB/HS/VS/DE output stage with asynchronously
asserted blanking (release already pixel-synchronized) removes the
fabric output gate from the external half-period timing path.
Request actual fast-output FF placement for the 27 signals, not clock.
Precise derived output-counter clock selection distinguishes VCO.
R2 is simulation-verified only until the replacement fit is reviewed.

M5-TEXT720-FIT-R2-ACTUAL: actual fitted isolated profile retains
74.242424 MHz PLL and inverted HDMI clock; all 27 video output FFs
packed by the Fitter. 395 ALMs, 371 registers, 132 M10K and one PLL.
All 44 timing values in four PVT corners positive. The physical
scope is the isolated FPGA-only diagnostic; a temporary JTAG
monitor test is permitted after manual review, not a production
board/SD/full HPS design release.

M5-TEXT720-DISPLAY: actual isolated JTAG monitor showed native
second published bank. Keep the existing accepted physical variant
separate. Proposed direct 1280×720 text grid 106×34 (12×21 native
cell) can preserve the existing 3,604-word text MMIO contract
while eliminating glyph resampling; not yet implemented or fitted.

M5-TEXT720-NATIVE-GRID1: separate experimental atlas_720_cell_coords
implements 12x21 physical cells, 106x34 grid, horizontal border
4+4 and vertical 3+3, incremental glyph counters and row base.
No synthesis-time divider/multiplier required for critical raster
path. Registered sync/DE preserve legacy raster alignment; native
cell addresses use same 3,604-word contract. Not connected to
fit/board profile; font glyphs and bank integration next.

M5-TEXT720-NATIVE-FIT1: native 12×21 direct text plane, original
two-bank protocol and MMIO unchanged. Native coordinates produce
a cell address and 4-bit glyph X / 5-bit glyph Y; synchronous
cell RAM supplies char/attribute, synchronous 8192×12 font ROM
indexed by 8+5 bits and palette produce RGB; same sync pipeline
and shared R2 output FF. Font is a distinct 1-bit Atlas Native
Bold conversion of Liberation Mono Bold 2.1.5 under OFL; no
resampling. Separate fit project and ROM; accepted scaled R2
profile remains exactly intact. Real timing/device acceptance
must be repeated for the new native profile.

M5-TEXT720-NATIVE-FIT1-ACTUAL: physical isolated text fit passed;
this is not full HPS board integration. Keep qualified scaled
854×480 text fallback isolated. The upcoming source-selection ABI
uses one fixed 720p raster, not a dynamic clock mux or PLL change.

M5-MODE720-EXPERIMENTAL: `atlas_720_display_select` uses held
single-bit request/ack with two FF in each direction and frame-boundary
source selection. Both sources share reset and timing; RGB332 graphic
scanout is two stages shallower than native text, so delay RGB two
cycles and keep native HS/VS/DE canonical. Separate optional
display MMIO aperture at 0x6084..0x6085 only in opt-in Hack+.
No clock switch/PLL mux, memory access authorization or production
physical timing claim. Software/os/shell_mode720.asm reads capability,
waits for ack in foreground state 10 and reports actual mode or error.

M3p-BLITTER854: blitter opt-in `NATIVE_854` selects 427-word
pitch, 854 maximum pixels, 480 lines; shift-add range check
427=256+128+32+8+2+1. Retain 26-bit address-domain guard
and 9-bit word/row counters. The existing 720×480 and original
512×256 geometries are unchanged.

M3p-NATIVE720-SHARED: one common qualified pixel clock and
raster, actual native text plus 854 DDR scanout/3-row buffer/
Q32 master/mode mux in atlas_720_shared_display. Keep GPU
read requests and bank ownership consistent across source
switch; VGA source is fixed 854 RGB332, Classic original
screen rendered at exact 2x to 1024×512 centered. CPU-only
hold gates MMIO and aborts partial text ownership; if graphics
is active, request text at next safe frame, without separate
graphics/DDR reset. Board-domain reset still coordinates all
domains. Optional core parameter NATIVE_720P=1 uses qualified
CLOCK_720P/LOCKED; normal 25/27 MHz defaults unaffected.
Native sprite pipeline sees actual scaler current/next logical
coordinates including repeated pixels, exact frame tags, and
physical first-active marker. Blitter stride 427; VBlank
interrupt from common frame-start, not logical scaled y.
Physical board PLL/AV/constraints remain separate.

M3p-NATIVE720-AV-BOARD: separate opt-in HPS board firmware combines
native 720p and HDMI PCM. Two vendor PLLs (50 MHz reference; nominal
74.25 MHz pixel and 12.288 MHz audio) supply independent domains.
Native output bank registers 27 video signals coherently and blanks
on raw/qualified pixel-lock loss; forwarded clock is inverted, never
fabric-gated. HPS admission remains qualified in the system domain,
drains accepted operations and requires explicit re-arm. Single AV
I2C owner uses 50 writes for HD+Audio; configure after both PLLs
qualify; pixel relock reconfigures while audio PLL remains running.
Legacy video-only and older AV profiles keep their exact sequences.
HPS generated guard/agent and electrical assignments unchanged.
Separate review-only native-fit QSF requires both vendor QIPs,
font ROM file and real TimeQuest/pin/DDR/monitor/sink evidence.

M7a-NATIVE854-PLAN: retain legacy planners; native desktop
candidate logical back surfaces above reset scanout, bank-aligned,
427-word rows, 204,960 words/surface. Future trusted OS driver
owns bank/MMIO/blitter and frame commit; untrusted ATX programs
must stage typed bounded drawing commands, executed only after
successful HALT. Candidate API remains a draft.

M7a2a-NATIVE854-CLIP: real Hack assembly preflight uses private
kernel scratch, split 4096-word bank address with fixed constant
shift-add (no new ISA operations). It never accesses MMIO or
framebuffer; the separate future renderer enforces back ownership.

M7a2b/M7a3/M7b: trusted native clip/FILL driver owns bank and
blitter writes, protects active front. Presentation candidate waits
coherent config and MODE acknowledgements plus conservative distinct
VBlank events; post-request errors quarantine ownership. ATX stage
queues 32 typed drawing records without MMIO, commits metadata
only on valid HALT; future shell defers result until trusted
executor completes. Actual queue stage verified real CPU RTL.
No new hardware MMIO or application raw pointer; boot linkage pending.

M7b2 graphics ownership bootstrap: VGA config/scanout are board-clock
state and do not reset when HPS halts/reloads the CPU. The native source
selector automatically requests TEXT during hold, but the old graphics
base and read pipeline persist. Trusted init quarantines first, confirms
TEXT, waits old writer/commit idle, commits RGB332 base zero, observes
two distinct post-ACK VBlanks and verifies TEXT again before declaring
both A/B available. It writes no framebuffer. Candidate explicit
--graphics-api boot linkage executes this before ready; default profiles
remain byte-identical. Graphics stage reports runtime ownership and
valid native capability, RUN publication waits for trusted executor.
Only the exact installed timer mask/vector is permitted while foreground
graphics runs; VBlank is masked for independent foreground polling.
The actual concurrent timer/DDR/AtlasFS integration is a separate test.
Atlas C 0.1 frontend parses one C main(void) AST (pycparser,
modern host) and emits the same 16-bit ATX2 ISA/SYS as BASIC
and Python. No host execution, preprocessor, file or pointer
access. Graphics profile explicitly opt-in; code parity verified.

M7c native graphical glyph is a bounded 16x16-or-smaller transparent
mask, bit0 left. It validates all active rows (bits beyond width zero)
and dimensions before writing any pixels, enumerates maximal
foreground runs per row, calls verified FILL for each. Existing bank
selector preservation, clipped bounds, packed byte and failure
semantics reused. Proportional metrics (bearing, baseline, advance)
are independent of the fixed text ROM. Local TTF input is rasterized
on modern host, checked against cmap and mask bounds. No new MMIO/SYS.

M7d desktop scene builder emits actual trusted guest rect/glyph calls,
full CLEAR first, then frame PRESENT after all success. Display-only
scene includes current CPU/RAM/video/language facts and retro chrome.
Opt-in shell selects non-front, runs same guarded timer contract, and
guards ordinary CLI keyboard while GUI is displayed. Esc invokes
existing acknowledged MODE TEXT and only success releases guard.
No general window manager, interactive button semantics, arbitrary
application pointers or public physical bitstream yet.
First interactive input planning: existing raw daemon's 512x256
mouse clamp must not be reused for native 854×480. Protected exchange
explicitly admits Esc140; no broad MMIO/key expansion. Pure pointer
model shares logical desktop hit regions, waits left press/release
same region and cancels any uncertain drag/disconnect/invalid
sample. Native mouse snapshot, cursor sprite ownership and app
routing are new independent gates.

### M6 native monitor conversion

The optional shell dispatch recognizes ASM/DISASM and MONITOR.
The guest parses bounded input in Hack assembly, validates length and
separators before constructing the destination, ALU and jump bit
fields. The reverse path checks the prefix and canonical control fields,
then writes a bounded NUL-terminated mnemonic. Assembly is generated
from the project ISA tables; runtime execution is on the guest CPU.
The private 128-word program buffer adds append, indexed disassembly,
count and logical clear. Count checks precede address calculation;
append validates the mnemonic before writing exactly one word.
No arbitrary memory access, instruction execution, or storage writes
are authorized by the monitor. Verified file/loader ABI remains separate.

### Monitor symbol relocation

An opt-in 16-entry name table and parallel 128-entry fixup table
separate symbolic names from machine words. PUT of an unknown name
reserves a symbol and stages a zero placeholder with nonzero tag.
LABEL records the current word count and patches only matching valid
indices, clearing their tags. LIST refuses unresolved entries;
CLR logically drops both tables. The classic predefined names are
reserved. The offline browser can export only a fully resolved,
canonical and bounded buffer as ASCII binary .hack, reading the
fixed RAM region once on an explicit download click; no guest file
or instruction execution changes.

### Validated hex ingress and browser exchange

The optional native PUTHEX stage shares the canonical disassembly
validator. On success it appends one already encoded word and
sets tag zero, otherwise all staged words remain unchanged.
The browser exchange profile validates all lines before keyboard
input and requires an empty program/symbol buffer; it cannot
silently replace a program. Each word enters via ordinary shell
key events and is verified against the guest's returned result,
count, word and resolved tag. Cancellation leaves a confirmed
prefix. Physical media writes and execution remain separate.

### SDK 0.2 control flow and formatted output

All four host front ends emit existing ATX2. Branch fixups are
absolute instruction indices; serialization rejects dangling or
out-of-range targets. IF/WHILE compile to EQ/LT/NOT, JZ and JMP.
Decimal formatting uses three private ATX local slots and existing
console SYS4 with power-of-ten subtraction, not an OS syscall or
native CPU divider. Jack's restricted front end is separate from
its original VM/Hack compiler. Runtime budgets and transactional
publication unchanged.

### Optional NE2000 local host readout

The shared local NE2000 word-command frontend has two inbound
assembled word lanes and three outbound coherent snapshot view
lanes (RX terminal, TX descriptor, TX byte). All share the same
trusted epoch and NIC packet SRAM. Only the TX byte readout's
successful RELEASE consumes a real byte; passive view release
never advances packet ownership. With ENABLE_VIEWS=0 the prior
direct typed interface remains. With ENABLE_VIEWS=1 all five
lane drains and both NIC drains qualify fresh session opening.
See `Spec/atlas_ne2000_host_view_lane_v1.md`. This is synchronous
offline RTL, not a physical interconnect.

M6n2d4a adds an optional transport-neutral single-slot local
envelope, not yet wired to the real NIC. Five selected word/view
lanes, one immutable request and response, exact full identity,
passive result lookup by full session/token and protocol fault
latch. See `Spec/atlas_ne2000_host_envelope_v1.md`. A single
slot deliberately trades parallel lane throughput for ownership
clarity; measured physical performance remains open.

Actual M6n2d4b envelope frontend forces ENABLE_VIEWS=1,
ENABLE_EXTERNAL_DRAIN=1 on one shared NIC. Its ordinary host
ports expose only the registered envelope; no unkeyed direct
byte consumption. Actual guard's accepted open installs the
envelope epoch; the eighth owner (envelope drain) participates
in the actual local admissibility condition. Privileged
quiesce, peer reset confirmation and trusted ticket abort
remain separate, outside the ordinary transport.

A transport-neutral bounded CDC mailbox (M6n2d5a) has a
183-bit immutable launch/capture request and 186-bit
response, synchronized control toggles and coordinated
async-assert/sync-release reset in each domain. The host can
inhibit new admissions and drain its one outstanding reply;
destination's local drain alone cannot prove unseen source
requests are absent. No independent bit synchronizers on
payload; physical bundle constraints and separate trusted
supervisor handoff remain to be designed. See
`Spec/atlas_ne2000_cdc_mailbox_v1.md`.

M6n2d5b `atlas_ne2000_host_cdc_frontend` connects complete
183/186-bit ordinary envelope across host and NIC clock domains.
Four-phase supervisor control: run through two host flops,
ACK high for observed run and held until host admission stopped
AND its final reply consumed; ACK through two NIC flops.
START must observe ACK high before withdrawing run, even if
stop requested early. STOP_WAIT must observe ACK low before
STOPPED; destination local drain and actual NIC/envelope drain
also required for fresh open. The trusted admin/guest interface
remains NIC-clock local. Transport reset revokes actual session
without erasing pending NIC ticket or high-water ID; exact
abort, fresh confirmed-peer level transition and newer session
are required. No physical HPS interface or timing claim.
See `Spec/atlas_ne2000_host_cdc_frontend_v1.md`.

M6n2d5c uses registered NIC run launch (no decoder crossing),
six exact single-bit stage-0 synchronizers and stable direct
183+186-bit launch/capture paths. Generic full-profile
dependency inventory is exactly 375 registered cross-clock
edges, including enable/reset input audit, excluding external
inputs. Four independent local release chains; reset downstream
recovery/removal remains timed. Review-only candidate in
Hardware/ne2000_cdc_fit, no board integration; see
Spec/atlas_ne2000_cdc_timing_candidate_v1.md.

M6n2d6a proposed NE2000 control plane: optional NIC-domain
`atlas_ne2000_supervisor` independent of the ordinary envelope.
One command/reply slot keyed by epoch and full-width command ID;
loss and explicit reset/revoke invalidate administrative epoch.
Separate trusted peer proof and exact ticket abort gate recovery.
See `Spec/atlas_ne2000_supervisor_v1.md`. No HPS/guest address.

M6n2d6b `atlas_ne2000_supervised_frontend` composes actual
ordinary two-clock NIC with the local administrative endpoint.
No raw privileged inputs in the ordinary port. Actual drain,
session, ticket, acceptance and ready feed back directly to
the supervisor. Its one-slot administrative reply survives
ordinary transport reset; actual TX ownership persists too.
See `Spec/atlas_ne2000_supervised_frontend_v1.md`.

M6n2d6c1 optional `atlas_ne2000_admin_cdc`: independent
trusted administrative clock, request 195 bits, reply 397
bits, reuse single-transaction mailbox; ordinary loss fences
NIC-domain offer through one post-loss low-valid edge but
does not reset administrative transport. No raw admin state
bus crosses; STALE zero-ID epoch query provides keyed snapshot.
See `Spec/atlas_ne2000_admin_cdc_v1.md`.

M6n2d6c2 actual `atlas_ne2000_three_clock_frontend` combines
two distinct bundled mailboxes with NIC-local supervisor.
Trusted admin uses a_clk, ordinary data h_clk, NIC/guest clk.
Epoch query is keyed STALE snapshot, not raw epoch bus.
Ordinary reset cannot reset admin transport nor real TX
pending ticket. See `Spec/atlas_ne2000_three_clock_frontend_v1.md`.

M6n2d6d exact generic three-clock audit: 961 data + ten
control functional paths; ten separate reset-related generic
sink entries via ordinary mailbox_reset. Six local release
chains, 51 nonclock/nonroot-reset port domains; no foreign
raw output except intentional ordinary reset mask. Review-only
candidate has ten scalar cuts and four full data budgets.
See `Spec/atlas_ne2000_three_clock_timing_candidate_v1.md`.

M5-APP2a/b isolated ATX3 native execution: serialized loader
validates complete staged packed image before copying exact
words to immutable execution staging. Native event core reads
only validated copy; writes inactive private locals/memory
state bank; publish bank/mode/status only on empty-stack YIELD
after sealed frame. No application address escapes bounded
memory/stack. Typed UI items explicitly not implemented yet
and native code not included in combined ROM.

M5-APP2c full native copied UI: paired state and 3,764-word frame
banks select together at YIELD. Fixed eight-word typed descriptor,
relative string offsets, 3,504-word copied payload. Geometry,
ASCII/LF, one viewport, unique action IDs and prior-frame action
authorization checked in actual Hack assembly. Host preview
emulates Hack CPU; Canvas only interprets committed data, no
host ATX3 instruction execution in native option.

M8-BASIC-APP03: host scanner/parser + checked compiler targets
unchanged native ATX3 event/typed UI ABI. Declared array accesses
checked before bytecode MLOAD/MSTORE; whole event rolls back
fault. Shared per-executable numeric formatting routine, no host
evaluation or raw I/O. Host programming preview reads guest text
for configurable lexical coloring; actual insertions occur via
native guest KEY events. Native renderer/lexer/FS still separate.

M5-APP2d1 compact cursor candidate: 60 fixed word runs,
shared sequential write/readback and unchanged fail/restore path;
temporarily reuse dead previous-position and shape continuation
scratch only during serialized hidden initialization.

M5-APP2d2 shares static render callbacks and groups identical
literal stores; caches only ABI-preserved inputs and active glyph
masks, invalidating rectangle arguments after glyph calls. Static
shell messages use common newline/prompt suffix. Both opt-in.

M5-APP3a keeps active native app state/frame in read-only selected
external bank during a serialized event. Copies state to protected
local work area; only inactive banks written, validate restore of
original bank selector before committing paired snapshot and mode.
Separate staged and executable image; see Spec/atlas_atx3_banked_profile.md.

M5-APP3b renderer performs defensive copied-frame validation
before touching shadow, ordered label/view drawing, wraps and
scrolls to caret, restores saved bank, and delegates publication
to existing whole-frame text flush. User programs never access
native shadow/MMIO directly. Caller still owns shell lifecycle.

M5-APP3c links native ATX3 TEXT launch behind verified file
dispatch; renderer retries busy, key events remain serialized,
and shell transcript is restored from reserved bank 212.

M5-APP3d: AFN1 4,006-byte local font resource checks all glyphs
before inactive-bank copy/readback. Native GUI frame is validated
in full; shared ROM FILL/GLYPH draws only non-front surface and
sets ready token after restore. Existing PRESENT confirms frame
and source. Dynamic hit uses protected committed frame, half-open
bounds, last button wins, view overlays. Coherent mouse state
cancels drag/gaps and dispatches native ACTION after release.
F1 dispatches genuine MODE for BOTH, preserves same app state;
ESC acknowledges TEXT before shell transcript restoration.

### Protected NE2000 relative host endpoints (M6n)
Two independent 32-bit word-relative register ports: retained
administrative owner in a_clk and ordinary packet envelope in h_clk.
Each stages complete immutable requests, captures a coherent snapshot
and consumes a reply only through an exact retirement/ACK. Holding
the ordinary mailbox result is observable by the real supervisor:
normal STOP cannot falsely finish. Hardware loss can erase a
transport result, recorded locally as LOST; only actual greater
session authority and observed empty mailbox allow bookkeeping
recovery. The wrapper does not implement external proof or raw
bridge authorization. No absolute MMIO map. See
`Spec/atlas_ne2000_admin_mmio_v1.md` and
`Spec/atlas_ne2000_packet_mmio_v1.md`.

### Isolated native BASIC interpreter (M8-BASIC-NATIVE1)
Three Hack assembly routines parse a bounded source stream, classify
a line, and evaluate arithmetic using bounded value/operator stacks.
Assignment commits only after a fully valid expression; batch PRINT
collects numeric words in a private buffer and publishes count only
on success. No new CPU instruction, ATX opcode or MMIO service.
The experimental work area overlaps OS file staging: see
`Spec/atlas_basic_native_01.md`; do not link in full ROM without
relocation/ownership proof. This numeric interpreter complements,
not replaces, the existing ATX3 app crosscompiler.

M8-BASIC-NATIVE2: source index and block matching prepass, structured
IF/ELSE/ENDIF and WHILE/WEND with reached-line execution budget.
Compact 7-word records below text shadow, exclusive BASIC shell reuses
verified file/ATX staging, result metadata disjoint. Signed decimal
formatter uses private numeric buffer and cooperative output.
Union ROM with GUI is opt-in: ROM-owned cold banner table in already
cleared kernel workspace, immutable static desktop scene table in
exclusive file staging, folded command copy preserving original.
All GUI/ATX3 widget code remains resident. No new CPU instruction,
physical port, or privilege. See Spec/atlas_basic_native_01.md.

M7-EDIT-LEX2/INDENT1 data-only staged source lexer and indentation
planner execute existing configured literal rules on the Hack CPU,
with transactional class/plan publication. Comment and string
masks feed native indent; extension detection selects exact profile.
Independent JS editor reference and actual CPU RTL compared.
Native UI integration requires immutable setup and source identity,
shared class spans, and current ROM/RAM budget work.

M7-EDIT-SETUP1: single editable language JSON compiles to ASE1 and
six ASP1 data bundles. Isolated native protected loader validates
all four sections, stages inactive candidate bank, verifies every
word under write protection, restores selector and commits one word
last. A new stage snapshots the active bank for native lexical and
indent services, preserving committed document and result state.
No resident editor binding, physical allocation or live I/O.

M8-BASIC-NATIVE-FOR/TEXT: foreground program index retains matching
FOR/NEXT links with per-loop frozen step/limit. Literal PRINT is a
validated source descriptor in an atomic output list, not dynamic
string storage. Shell streams only successful published records.
An opt-in exact tail merger creates shared static foreground code
ends, clobbering no live register or reordering writes; fixed
bootstrap excluded. SDK0.10 union ROM 32572 words. Native BASIC
and PC app compiler remain separate execution paths.

M9-WRITER1/PRINT1: distinct ATX3 BOTH program, shared editor
document and event engine, plain profile. Published state/frame
is verified against exact Writer code before explicit PC export.
A4 reference uses same cell/row layout and AFN1 bitmap data,
no substitute host fonts, no printer/network access. Native
graphics compositor remains common; no new hardware.

M10-ROMBANK1/2: isolated Harvard instruction store, PC15 and A15
unchanged. 24576 fixed words + up to four 8192-word upper pages;
16-bit physical instruction offset only. Host hold invalidates
publication until sequential exact data write/readback commit.
One synchronous read port shared between fetch and held verification;
one write port only under trusted hold. Relative selector commits
only in common Plus foreground code, reset to page0, IRQ vectors
common and context may not switch. D-preserving common far gates
with candidate non-reentrant scratch redirect static cross-page
branches. Separate exact SDK0.11 partition proof, not integrated in
physical top/legacy loader. No change to canonical map.

### SDK0.12 functional desktop and boot path
An explicit boot adapter supplies a one-use marker indicating a prepared
read-only image; the guest dispatches its ordinary filesystem/font
services. The native history ring is shared with the host's input field
by read-only inspection. Desktop events dispatch validated existing
RUNGUI entries and restore the origin on app exit. Writer font choices
are validated in the ordinary font loader; foreground busy state
protects document and frame. Candidate instruction overlays contain
the added services and preserve the original flat-ROM build.
See Spec/atlas_sdk12_desktop_v1.md.

M10-ROMBANK3 adds optional monitor page2 after isolating its complete
assembly, disassembly, symbol and fixup control region. All direct
cross-page transfers are guarded by common gates; normal monitor
indirect callbacks remain in the same page. Common boot, kernel and
device scheduling are unchanged in behavior.

### SDK0.13 native data types and isolated source test
Arrays use a bounded count and fixed 32-word slot per single-letter
name; an encoded shunting-yard barrier represents each nested array
index. String variable descriptors point into immutable source and
carry raw length tag plus decoded length. PRINT snapshots immutable
descriptors; no mutable string heap or raw source-address operation.
The editor test adapter validates the native committed document and
actual editor code identity; it constructs a canonical independent
single-file image and drives actual native MOUNT/BASIC in another
CPU model. Native console entry is read for full output. No primary
guest mutation, host BASIC evaluation, or filesystem writes.

### Optional logical instruction overlay full top
INSTRUCTION_OVERLAY=0 preserves flat top behavior and hierarchy.
Opt-in connects the verified held instruction store to actual fetch
and common-only IRQ forwarding; foreground retirement owns selector
write to a test fixture address in the reserved unmapped region.
Normal local/data-bank/peripheral path is isolated. IRQ vector outside
common or a prohibited selector traps the CPU until trusted recovery.
Logical system-clock loader ports are deliberately not physically
mapped. Production wrapper still selects the flat default.

### M10-ROMBANK5: typed logical loader and actual readback SHA

The opt-in ATO1 controller accepts exactly one typed command and returns
one immutable acknowledgement. A trusted HALT selects a fresh volatile
epoch, then ordered WRITE and CHECK cover the exact image extent. The
store exposes the actual synchronously read and compared word; the SHA
compressor hashes its LE bytes, not the incoming request. Only the
independently pinned 256-bit digest permits COMMIT; RUN is distinct,
accepted only while the published image is still held and released
only on response consumption. Lease loss holds/revokes even at RUN
acknowledgement; stale epoch/sequence cannot mutate live memory. The
host client independently validates canonical image, true readback
digest and all phase/identity results. The fixed SHA rounds are a
logical implementation, not a Cyclone V fit or timing estimate.
No canonical HPS allocation, CDC, physical binding or new programmer
file. Existing flat boot and QSF source inventory preserved.

M10-ROMBANK6 ATB1: same-clock relative 32-bit slave bridges the ATO1
typed protocol using explicit 12-field staging, completeness mask and
atomic GO. Stable responses are read-only until exact epoch/sequence
ACK fields and doorbell are written; reading RUN cannot release.
The logical host backend checks identity before ACK and brackets
multiword status. Lease loss clears unsubmitted and outstanding data
and overrides even correct ACK. Relative offsets only; absolute HPS
mapping, CDC, reset and supervisor remain unbound. Default physical
source inventory remains unchanged.

SDK0.14 native BASIC adds immutable character slices LEFT$/RIGHT$/MID$
and numeric ASC. Reuse existing numeric parser for top-level arguments
by bounded source-record delimiter scan, restoring length/handler,
then scan immutable original source to actual decoded boundaries,
keeping doubled quote pairs intact. No string arena or physical
address change. Syntax profile only extends SDK14, SDK13 exact image
and disk are reproducible unchanged.

SDK0.15: native BASIC IF/WHILE string relations. Quote-aware
top-level comparator scanner, strict string/numeric type probe,
bounded variable or immediate literal operands, decoded ASCII
comparison with quote-pair handling and existing relation outcomes.
No source/descriptor mutation; old numeric path retains semantics.
Original SDK14 candidate reproduces exactly.

SDK0.16 opt-in cooperative native BASIC INPUT: signed 16-bit single scalar,
suspend status12 and explicit resume/cancel; shell state19 holds exclusive
source/index ownership. Prompt and echo are interactive native text I/O,
transactional PRINT remains deferred until success. Native HAL event count
and console shadow commit interlock at phase7/6. The direct editor uses a
second copy guest, waits for input asynchronously, feeds only actual keys.
See Spec/atlas_basic_native_input_v1.md; no board release.

SDK0.17 opt-in INPUT literal label: immutable validated source descriptor
resolved only at suspension; native shell phase10 echoes decoded
literal, then prior phase7/6 prompt commit barrier. No dynamic heap,
no change of PRINT transaction semantics or native numeric parsing.

SDK0.18 opt-in native MOD reuses the 16-round restoring division,
selecting signed remainder instead of quotient. Contextual word
operator on the existing expression stack, no extra native opcode,
no extra physical MMIO or host arithmetic.

SDK0.19 opt-in native string INPUT: existing BASIC foreground
exclusive RAM reused, immutable per-program append-only arena
5932..6143 with 32-word raw input buffer. Descriptors/alias/PRINT
snapshots preserved, source/committed arena bounds disjoint.
Native keyboard and console state19 remains cooperative;
no dynamic host evaluator, new MMIO or physical DDR writes.

SDK0.20 VAL(A$) adds a numeric conversion to the native expression
parser. A bounded immutable source/arena descriptor is checked,
then an ALU-only signed decimal scanner accumulates 8x+2x+digit
with checked limits. No host eval, heap mutation or new hardware.

SDK0.21 STR$ shares numeric expression parsing with slice
functions and formats signed decimal by bounded repeated
subtractions in temporary input buffer. Publishes an immutable
descriptor only after capacity check; no new hardware.

Native BASIC concatenation uses a transactional two-phase
descriptor list and copy. No allocation until all source/arena
spans, decoded/raw lengths and final capacity are checked.

M10-ROMBANK7 logical relative ATB1 CDC places a single outstanding
44-bit request/32-bit response mailbox below unchanged same-clock
ATB1/ATO1. Trusted device-clock lease request is fresh-low-before-high
after coordinated reset; spent lease cannot regrant without reset.
Host must observe fresh idle, holds access through waitrequest, and
protocol fault revokes effective lease. Physical address/profile not assigned.

SDK0.23 experimental numeric expression evaluator moved intact
to common instruction ROM; page1 remains selected for indirect
continuations. CHR$ reuses bounded STR$ staging/capacity copy, one
decoded printable ASCII character, quote pair raw length2.

## SDK 0.24 – Offline-BASIC-APP-Vorschau

Runtime 0.30 compiles the editor snapshot to ATX3 in the browser host, using identical Python-compiler semantics. TEXT/GUI/BOTH previews boot a separate actual Hack+ guest, with native ROM widgets and isolated AtlasFS; explicit ATX/IMG export never overwrites existing data. APP mode and guest batch BASIC remain distinct. SDK23 ROM and memory map unchanged. No native compiler or new physical FPGA programming file; full physical board acceptance and Quartus/HPS integration remain open. See [spec](Spec/atlas_basic_browser_app_preview_v1.md).

## M10-ROMBANK8 — separate source-only LW ingress

The `atlas_overlay_hps` Platform Designer derivative places the
unchanged relative ATB1 CDC directly under the LW HPS master,
outside the existing 256 KiB `mm_bridge_0` span. It does not alter
the protected DDR or native-pointer component. A 6-bit word-address
Avalon slave, 32-bit data, byte enables and held-access waitrequest
are the only host-side interface. The independent device clock,
relative target bus and trusted supervisor request are distinct
exports. Both external and HPS reset sources feed the CDC reset
sink. The actual generated AXI/Avalon and reset fabric remains
subject to review; no physical board binding yet.

## SDK 0.25 — mutable APP strings in the existing ATX3 guest

The host APP compiler (Python and offline browser JavaScript) now
declares fixed-capacity string regions in app-local memory. Each has
one length word and capacity character words. The shared copier uses
reserved local scratch, validates capacity before writes, and
publishes the new length last. Existing native transaction banks
provide rollback. LABEL/BUTTON/TEXTVIEW consume the same dynamic
string in TEXT and GUI; keyboard editing in TEXTIN.BAS is an APP
event handler, not host text rendering. No new ROM/service code.

SDK0.26 preview reads the settled native guest shell status and
VM status before reporting closure. The independent guest is
discarded on failure; no host rendering or changes to the main
editor/AtlasFS image and no new native API are involved.

SDK0.27 APP slices produce a checked source pointer and length
after evaluating numeric operands. Existing shared string copier
publishes the new length last; native transaction protects the
complete event. LINEEDIT.BAS uses a temporary suffix and common
cursor state; TEXTVIEW is ROM-rendered in both presentations.

SDK0.28 APP STR$ reuses existing numeric formatter as a scratch
pointer/length return, and VAL uses checked ATX3 decimal parser
before publication. Both use serial reserved locals; no new ROM
or native API. NUMFIELD uses shared LABEL/TEXTVIEW and button.

SDK0.29 APP string condition emits two source spans and a shared
ATX3 lexical comparison returning -1/0/1. Then ordinary relation
against zero. Existing numeric condition paths unchanged.

SDK0.30 emits bounded two-span string concatenation with a
shared ATX3 helper. It validates capacity, moves suffix backwards,
copies prefix forwards and publishes length last. Existing
transactional event rollback and ROM widgets remain unchanged.

SDK0.31 APP includes signed MOD via the shared divider; only
programs containing MOD receive an extra output branch. High
bit of return token selects remainder, saved dividend sign
applied after 16 rounds. No new native services/opcodes.

M6n2d10a adds an independent host packet operation runner over
existing C driver. BEGIN capture+single submit, WAIT exact live
reply, ACK once, ACK_CHECK retired exact history under continuous
exclusive ingress, DONE or sticky FAULT. Bounded steps; no new
MMIO addresses, hardware, socket or authorization provider.

M6n2d10b/c/d composes the packet runner into one serialized lane
service (five independent 64-bit token ledgers), then a bounded
frame service with a 1514-byte private buffer. Exact view identity
before consume, true RX terminal before result ACK; TX snapshot
release before explicit local handoff and a single recorded outcome.
M6n2d11a explicit one-slot offline loopback provides a deterministic
local queue, no physical interface or authorization provider.

M6n2d11b/c adds optional source-tagged ordinary ingress gate before
relative packet adapter. Every request and separately response
reader binds coherent h_clk lifetime/lease/session, one owner;
observed revoke fences adapter and prevents same grant reopening.
Default MMIO frontend unchanged. Portable C guard wraps trusted
provider observation and per-word expected tag, no raw MMIO.

M6n2d12a: optional retained synchronous h_clk lease allocator ahead
of the existing tagged gate. Trusted boot/session/fence remain
independent inputs; explicit exact grant handshake allocates a strictly
monotonic token, disarms on every attempt, fences during settle and
on withdrawal. Managed frontend does not alter default profiles.

M6n2d12b separate protected relative h_clk observation slot captures
the whole managed identity atomically, sticky invalidation on source
change, exact status at release. Portable C observer returns no torn
or stale identity; a distinct fence masks and clears local observation
state only. Optional observed frontend leaves ordinary packet path
and all default physical profiles unchanged.

M6n2d12c retains one exclusive coherent view for one lease and observes
actual status instead of rereading six identity words for every guard
check. Sticky invalidation and exact accepted request/reader tags
remain unchanged. Explicit release only after known view ownership.

M6n2d13a optional source-domain full-frame staging, contiguous
little-endian 32-bit words and exact byte mask; seal publishes only
complete local snapshot. No NIC submission or wire effect, no
default profile changes. One clocked-read/clocked-write 379x32 RAM.

M6n2d13b optional RX-only bulk handoff wraps the existing host RX
frontend with exclusive tagged stage-port borrowing, sealed status
preflight, sequential word/byte scheduler and exact terminal/ACK.
Session bound to full lifetime/lease/session at opening; changed
identity quiesces real guard, not just uploader. No NIC data path
bypass, no default profile changes.

M6n2d13c optional ENABLE_TX selects the existing full-duplex frontend
under the same local scheduler. No new NIC register bank, writer or
packet SRAM. Independent full authority tags on TX request and
descriptor/byte reader; wrong reader masks all metadata/data and
byte consumption. Shared session quiesce plus actual RX, TX and
transport drain; local supervisor cancellation distinct from TX op.

M6n2d13d optional atlas_ne2000_bulk_duplex_word_frontend combines
same bulk RX scheduler and a local 32-bit TX accumulator over the
unchanged guarded snapshot. Exact request/reader tags, contiguous
word order, final byte mask, only real RELEASE/COMPLETE acceptance.
Extra private word drain is additional, never substitute, for all
actual owners/peer proof. Registered offer evidence separates
completion from its own snapshot visibility (flattened SCC fixed).

M6n2d14a optional stage CDC bridge: 315-bit tagged request and
302-bit exact echoed response use existing coordinated one-owner
mailbox. Destination separately checks local authority before stage
accept. Sticky source invalidation quarantines old grant, old raw
reply privately drained, mismatched echo sticky fault. Status
distinguishes no acceptance from accepted pre-effect but lost
observation. No NIC launch or physical addressing.

M6n2d14b actual combined NIC stage CDC wrapper: distinct source/
NIC clocks, four-phase run/ack/independent startup idle proof,
no additional packet RAM: one 193-bit healthy stop-grant bundle
captured after falling ack. Matching destination authority and real
round-trip drain required for local launch. Transport reset fences
rather than resets actual NIC; retained accepted writer/TX owner
and separate peer/drain evidence. Local TX/terminal not cross-domain.

M6n2d14c optional separate 267/276-bit launch/terminal mailbox:
exact two-domain authority and reader, actual existing launch
gate before acceptance, actual terminal ACK only matching held
identity and frame. No-accept status2 vs accepted but observation
lost status3, true terminal status0 historical. Source loss
quarantines; corrupted frame/echo local sticky fault, no fabricated
terminal or replay. Control lifecycle integration separate.

M6n2d14d remote RX top combines stage mailbox and independent
launch/actual terminal mailbox under common actual NIC. The two
run/ack/idle stop protocols and actual core drain independently
gate fresh local session, with true raw peer evidence tracked
before extra local control-drain gate. Shared local authority,
separate request and reader identities. Common transport reset
fences actual core, not actual reset. TX word service remains local.

M6n2d14e atlas_ne2000_bulk_tx_cdc: independent one-owner
268-bit request, 386-bit echoed response. Opcodes 0 read next
word /1 release /2 complete /3 side-effect-free descriptor query.
Local lifetime/lease/session and independent reader, actual
owner/ticket/index/final byte mask checked before take. Status
0 coherent observation or actual accepted edge; 1 local reject;
2 no acceptance; 3 accepted/read observation lost. Data not
yet launched is masked if authority or actual read owner lost.
Actual accepted release/completion stays historical even on
later revoke. Echo fault sticky, malformed word not taken,
source quarantine on loss; reset is transport only. Bound to
unchanged actual duplex NIC in test; common remote lifecycle
and physical addressing are not supplied by this module.

M6n2d14f atlas_ne2000_bulk_remote_frontend binds existing
dual-RX wrapper and actual TX CDC (same single actual NIC).
Independent TX four-phase run/ack/idle stop proof plus destination
drain gates session open through optional ENABLE_TX_DRAIN on the
existing dual RX wrapper; default disabled retains prior behavior.
No synthetic peer proof: optional TX gate is after real raw peer
confirmation tracker. Independent RX-stage/launch and TX word
requests/reader identities, one shared local authority in each
domain. Common coordinated transport reset fences actual NIC
instead of resetting it; real old RX writer and exact TX owner
retained. Timing candidate separately preflights all 21 scalar
controls and seven bundled vectors, 2,007 bits total.

M6n2d15a atlas_ne2000_grant_handoff: separate trusted
prepare/echo/commit/withdraw handshake, two 192-bit bundles
(lifetime, lease, session). Source uses retained allocator;
destination captures into a coherent local record, echoes
exactly before source commits; local grant needs independently
trusted quiescence and fresh raw peer low/high. Source new
request permission requires synchronized registered active mark;
historical reader may remain for exact old local grant after
destination withdrawal, never admission. Source observed loss
sticky; destination local fence immediately masks local grant.
Remote loss propagation is synchronized, not instantaneous.
Both monotonic floors and destination provisioning lifetime
fault survive common transport reset, only coordinated boot
reset clears floors. H/D drained are transport-only, not NIC
owner proof. Candidate endpoint inventory seven scalar controls
and two 192-bit bundles. Actual NIC binding remains separate.

M6n2d15b optional composition atlas_ne2000_authorized_remote_frontend:
one retained h_clk authority allocator -> coherent bidirectional
grant handoff -> one actual three-lane NIC. Three ordinary input
valids AND admission, three returned readies AND admission, denied
on offered request without admission. Historical reader gate and
exact tuple feed the underlying mailbox response reader, not the
ordinary admission gate. clk-domain grant activation depends on
actual combined core drained (three proven stops plus NIC owners).
Grant raw peer and NIC raw peer are independent trusted synchronous
sidebands. The common transport reset does not reset allocator or
actual NIC owners. Digital audit 2,391 bundle bits, 28 exact scalar
chains and 20 reset-release names; no other host/NIC crossings.

M11a Atlas C 0.3 extends the existing ATX2 PC crosscompiler,
not the hardware: typed scalar values and exact signed/unsigned
relational ordering, expression-level C truth normalization
0/1, short circuit, scalar assignment/update, C89-style for
with per-loop break/continue fixups. Literal text expands to
PUSH/SYS4, no pointer/string storage or OS change. Actual guest
interpreter remains native Hack assembly. ATX3 GUI API and
native C compilation are separate subsequent milestones.

M6n2d15c timing review candidate for the authorized composition
combines core and grant endpoint plans without emitting during
selection. Exact identity/clock/width and all first/second
synchronizer plus reset release stages validated in one aggregate.
Only known grant echo capture-as-launch and eight specific reset
release peer-up launch identities may overlap cross-role sets.
28 scalar first cuts and nine full receive-clock budgets; no cut
through data banks, second stages or reset. Candidate source only,
actual TimeQuest endpoint mapping and physical fit still required.

DOS1b is a source-only co-resident native parser+search fixture.
The trusted mount revokes old handles before cache refresh, and captures
validated header, ordered names and 32-word maximum metadata CRC table.
Matching STEP reuses actual LOOKUP, compares the full immutable name
snapshot and metadata fingerprint, and publishes typed internal metadata
only after complete validation (status last). CRC is a corruption check,
not authentication; an immutable-media lease is required. No exposed
raw LBA/address, no data writes. See Spec/atlas_dos_metadata_native_v1.md.

M6n2d15d portable host C operates the three typed authorized
lanes, not the old five-lane MMIO: stage BEGIN/WORD/SEAL,
actual independently proved stop, exact launch/terminal; TX
QUERY/WORD/RELEASE, one local handoff, explicit real COMPLETE.
Provider checks actual offer/peek/consume edges and identity.
A Linux private-ledger candidate reserves monotonic cold lifetimes
using lock, exact state, fsync/rename/fsync/readback, never exposes
uncertain value. Both tested with actual RTL and simulated
privileged independent peer proofs; no physical bus or wire.
See Spec/atlas_ne2000_bulk_service_v1.md.

DOS1c mount-private directory snapshot candidate: actual parser
produces 256 maximum fixed 16-word records in one private external
bank (exact nine name words, five metadata words, two CRC words).
CRC covers identity + metadata + retained 64-bit lease/index.
Trusted mount stages write then protected exact readback; actual
full directory validation publishes handles only at completion.
Matched STEP reads one checked record, revalidates exact name,
CRC, size/extent and lease; status last. Scope selector restore
and interrupted-access recovery; physical bank ownership, lease
supplier and public full-ROM dispatch still pending.

DOS1d1 connects six fixed hooks in the real common SDK32 directory
parser to an opt-in fourth ROM page. The common gate saves D and
prior instruction page, checks BUSY, enters the verified far gate,
then validates fixed event and restores/readbacks exact page on
common return. Actual common timer ISR preserves gate state. Only
fixture lease may stage DOS1c metadata; final parser checks precede
private READY, header/lookup/failure revoke. Legacy public status
unchanged; no reader or public dispatcher yet. Candidate cold
bootstrap disarms stale state and lease. See
Spec/atlas_dos_snapshot_integration_v1.md.

DOS1d2 integrates the actual DOS1a four-slot iterator into page3,
with private fixture-only QUERY fixed common return. Actual parser
stage commit sets mounted/count; header, ordinary lookup and failure
revoke all tokens, preserving the high-water generation until cold
boot. QUERY validates private state, exact retained header/lease and
count before/after dispatch; bounded cursor and normalized saved-mask
validation precede traversal. Matching STEP reads one protected
16-word exact DOS1c record, validates name/index/lease CRC/extent,
then checks readiness again before private result status-last. No
writes to legacy raw parser output or sector/directory cache and no
read of file data. See Spec/atlas_dos_snapshot_reader_v1.md.

Atlas C 0.5 division is a host compiler lowering into existing ATX2
operations, not a hardware divider or new SYS. Both operands are
fully evaluated before scratch; 16 restoring binary rounds process
one dividend bit each, with sign restoration afterward. Prior
remainder <= prior input prefix <= 32767 before each round,
therefore no 17-bit intermediate. Unsigned order uses xor 0x8000
then existing signed comparison. See Spec/atlas_c_05.md.

DOS1d3a uses the unchanged native sector HAL and the actual
FILE_WORD checksum/padding loop from the existing complete-file reader
(relocated private operands). One trusted owner slot stages at most
eight sectors in candidate bank219. Each write is compared by exact
WP readback while the sector buffer remains exclusively owned;
selector returns to its prior setting before the next HAL submission.
After full checksum and size verification, publish handle/status.
FETCH revalidates owner, token, exact header and lease plus
2*word_index < byte size, checks odd padding again, and publishes
only one word. The old file buffer and metadata/status are untouched.
No public binding or global privilege proof; see
Spec/atlas_dos_file_data_v1.md.

DOS1d3b binds the bounded file-data reader to the exact prior
checked STEP. The four-word internal proof records owner, iterator
token, directory index and valid flag; a fresh query invalidates it.
OPEN consumes it, re-reads the protected record and independently
checks retained name/index/metadata/lease before deriving private
file inputs. A fixed checked common gate switches ROM page3 and
restores D/selector. During staging, normal FS_STEP defers legacy
commands and only the existing SECTOR_STEP plus supervisor RESUME
service the pending operation. Same-owner teardown invalidates the
file; other owner survives. No actual privilege or scheduler proof.
See Spec/atlas_dos_file_integration_v1.md.

M11d local array dispatch maps a fixed size to consecutive existing
ATX2 local slots. Each access compares its once-evaluated index to
fixed legal positions and uses direct LOAD/STORE; no indirect memory
access, new VM opcode, syscall or hardware. Compound operations retain
the index beneath operands on the stack; arithmetic scratch is disjoint.

GFX1a compares the four header words, eight per used record and
used text payload of two ATX3 frame banks with WP selectors.
Pixel surfaces are distinct from descriptor banks. Match means
only bounded byte equality; full frame validation, ownership and
same render context with proven visible front are separate.

GFX1b guard records acknowledged front, committed descriptor bank,
font bank and metrics for the unpatched fixed-mode serialized GUI.
Consumed before the key/action event and before compare; successful
opposite-bank commit and exact equality plus post-read context check
can retain front. The normal input/cursor lifecycle still runs. All
unknown/failure paths use full redraw or error/quarantine.

GFX1c moves the generic receipt and exact comparator into fourth
instruction page, guarded by fixed common BEGIN/TRY/ARM dispatch.
Both instruction and protected data selectors must restore before
shell continuation. Only common timer ISR may interrupt; other IRQ
configuration bypasses the candidate. Editor/Writer/TEXTVIEW always
use full draw. See Spec/atlas_gui_reuse_banked_candidate_v1.md.

M11e Atlas C: acyclic inline helper expansion in host compiler.
Evaluate arguments once left-to-right in caller context; allocate
disjoint parameter slots, pop reverse order, compile body with
private name/loop maps, leave one return word on existing ATX2 stack.
Only main emits HALT. No new instruction or runtime ABI.

M6n2d15e builds all ten source-level NE2000 host C modules as a
deterministic static ARMv7 hard-float archive. Actual typed fixture
and lifetime allocator execute under QEMU Cortex-A9 against real
authorized RTL over fixture-only pipes. This is a linkable library,
not an HPS driver, supervisor, reset controller or physical provider.

GFX1d: cold sprite upload is page2 code with two explicitly
allowed common continuations, validated source and destination,
timer-only IRQ, and checked exact prior selector/D restore.
Hot movement and hide remain common; unsupported sprite returns
without overlay. ROM-cycle profiles distinguish cold capacity
tradeoff from hot path speed, and actual logical RTL from board.

GFX1e: plain Writer mode identity and prior instruction page0
are receipt dependencies in addition to prior GFX1c font/front/
context. Writer view flag1 only, no syntax table consumption.
Exact native descriptor/payload equality checked on protected
banks before keeping previous front; other TEXTVIEW modes and
changed frames use full draw/present. Guard remains native ROM.

DOS1e: real ATX3 loader issues a nonzero owner once per validated
launch, key-wait scheduler state and exact live generation bind
private query/file request; owner argument is overwritten. Native
lifecycle exit and mount revoke handles. Pending transition
fail-stops preserving active file/HAL state, not asynchronous
cancellation. Cold resets local generation and disarms lease;
external persistent session identity still required.

M11f Atlas C 0.8: compiler maintains one return-fixup list per inline
expansion (or main), separately from the callee's loop frames.
Nested returns evaluate to exactly one stack word, branch to the
callee's join and preserve outer operands. Top-level final return
falls through; main's join emits the sole HALT. An if merges definite
return only when both arms return; loops conservatively fall through.
No execution-time return address, VM opcode, ROM or hardware changes.

DOS1f0 common cleanup: normal lifecycle and nonpending terminal DOS
fatal share the exact 53 fixed private zero stores; D identifies
normal vs terminal continuation, precise timer IRQ preserves D.
Global FAIL's checked post-owner continuation invalidates mount and
GFX receipt without repeating those zero stores. Existing pending
HAL fault-path checks precede the shared section. No new RAM,
selector write, caller PC or public service.

HPS-PERF1: pure ordinary-RAM NE2000 wire codec uses one to three
conditional uint32_t word slices, unsigned masks and bounded shifts.
Every field offset/width remains fixed by typed packet definitions;
no MMIO callback, ordering, authority, reserved-bit validation or
public ABI changed. The ARM target's compiler emits Thumb-2
shifted ORR/UBFX. Versioned QEMU trace-unit budgets are distinct
from logical Hack+ cycle fixtures and physical PMU cycles.

M10-ROMBANK9a adds opt-in MAX_PAGES=8 to the synchronous
instruction store. Common remains 24 KiW; each overlay is 8 KiW.
The 15-bit PC is zero-extended before adding the selected page
offset; physical addresses and exact terminal counts are 17 bits.
The full guest selector value is validated before taking bank
bits. Candidate write/readback and publication remain atomic
under trusted hold. The default 4-page instance and every
current top-level port retain their existing contract.
See Spec/atlas_instruction_overlay_v2_core.md.

M10-ROMBANK9b: ATLAS-IR2 is explicit caller-selected profile 8,
not autodetection from a manifest. Layout unchanged per page;
additional width/capacity fields and format/version distinguish
IR2 even when payload fits IR1. Both profiles use fixed common
checked gates and existing foreground D-preserving scratch.
Current ATO1/ATB1 paths retain IR1 and reject mismatched profiles.
See Spec/atlas_instruction_image_v2.md.

M10-ROMBANK9c: ATO2=0x41544F32 only when MAX_PAGES=8,
physical word address/count 17 bits and page count 4 bits.
ATO1 remains default, exact previous width and clocks.
Actual synchronous readback populates SHA blocks, full
64-bit length encodes 16×word_count. Trusted lease controls
hold and wins over pending RUN acknowledgement. No address
allocation or change to the default physical top.
See Spec/atlas_overlay_transport_v2.md.

### M10-ROMBANK9d: host profile boundary
Python `load_pinned(...,profile=8)` requires IR2 and exact ATO2
capability; the default remains IR1/ATO1. Both independently hash
actual word echoes, check exact typed status and hold on COMMIT.
Explicit RUN is a separate acknowledged operation. Failure requires
revocation of the external lease and proof of a held, unpublished,
drained state. The new isolated CPU/store/transport co-sim is not
a physical interface or a change to the default system top.

### DOS1f1: immutable emulator media owner
Opt-in source-only candidate wraps actual sector READ in the
functional SDK. Private owned bytes, generation/identity bound
to full LBA from request to completion, copy-only exports and
independently verified SHA pin, no guest lease. Common mount
entry rotates generation; reset/media replacement retires
the old object. Ordinary executable lookup retains provider
identity, but the native metadata snapshot still revokes.
No guest/physical address mapping or hardware ABI changes.

GFX2a isolates a reference partial-render plan for the plain Writer.
Each A/B surface needs its own exact static-frame identity and saved
masked caret underlay. PRESENT acknowledges the new front and drains
the retired one. A back holding the exact target caret needs only
PRESENT; a different static scene needs full draw. Never derive back
ownership from the active front receipt. The masked-word primitive
has only a test ABI, no new RTL or linked kernel authority.

ERR1 introduces versioned diagnostic domain + raw result + lifecycle
context; stable code, reason/certainty, recovery and data integrity.
The shell's raw 188 status repeats across commands. Exact ROM-site
map is an offline fixture, not a trusted status producer. Native
BASIC error formatting is an opt-in cold-path candidate with same
status/raw line, bounded queue and no normal-path work; remaining
domains still need actual protected result/diagnostic publication.

DOS1f2 separates a verified immutable content receipt from the
host mount evidence receipt. Explicit one-use arm plus actual
shell request, fresh generation, canonical independent metadata
and native parser/response observation required. LOOKUP suspends
the host receipt, then restores it only on exact revalidation of
all records and match/no-match result. No native marker, no guest
or physical permission; native staged bank publication remains open.

GFX2b groups the two-pixel caret restoration into one bounded strip.
The existing clip helper calculates a split bank/offset; 427-word row
stride advances the address, with two byte masks for odd X. A bank is
selected only upon actual crossing. The previous selector including WP
is read back before success. An error stops the bank bridge or leaves an
uncertain result; only the trusted renderer can own/publish receipts.

M11g opt-in shared helper lowering: a statically checked acyclic graph,
one disjoint word-local frame per function and positive return-site ID.
All arguments evaluate before parameter and return slots change; each
body initializes locals on entry, returns one stack word, and branches
through a finite code-generated equality/jump table. No indirect guest
jump, new opcode or hardware calling convention. Main skips bodies to
the sole final HALT. Invalid ID enters bounded transactional fault path.

HDL-NAME1 changes only the instance identifier of four existing mailboxes
to mailbox_inst and the corresponding canonical exact hierarchy selectors.
No module/logic/payload/control/reset changes; all timing-candidate
matched clocks, vector widths and exception roles retained. Full
TimeQuest hierarchy resolution remains required on real synthesis.

M10-ROMBANK9e ATB2 relative word bus 32 bits and six-bit address,
distinct magic, ATO2 capability gate. Two separate 17-bit count
registers and separate 17-bit request address/16-bit word fields.
Thirteen explicit staging fields; identical ordered one-outstanding
semantics and identity-checked ACK gating RUN. No automatic ATO1/ATB1
fallback; local profile gate only, outer supervisor owns lease/revoke.

DOS1f3 separates native AtlasDOS staging (RAM3254=2, RAM3521=3)
from legacy publication (marker1/state2). A trusted emulator verifier
compares independently derived metadata against protected bank218,
including every entry and the completed native stage; it never
writes bank data or grants native reader/public SYS authority.

ROMBANK9f: the separate ATB2 host adapter uses only ordered relative
word-register I/O. It validates explicit ATB2/ATO2 identities, double
samples the split counters/digest under status/epoch/sequence brackets,
checks all 13 mandatory fields before GO and binds the exact reply
to ACK. The pinned IR2 loader owns recovery through the trusted
outer lease; no physical access path or protocol downgrade.

ERR2a: the exact ERR1 functional CPU adapter observes actual shell
dispatch, direct status/BASIC detail stores and a drained completed
response. Private immutable host receipt identity is revoked on new
events/lifecycle; native guard traps/quarantine use separate terminal
codes. This observer is not a native producer, guest-accessible
interface, recovery authority or physical supervisor.

DOS1f4a: distinct one-use trusted functional provider request through
the completed shell response boundary, then exact native protected
bank read/CRC and status-last preflight. Host witnesses actual decoded
effective reads and exact native marker/state stores, then compares
full occupied bank and current immutable mount. Checked state is
evidence only; native owner reader and public SYS remain denied.

ROMBANK9g: the existing relative access CDC envelope remains 44 bits
(address6, strobes2, byte enables4, data32) and reply32. An explicit
ATB2 target binds ATO2 and the actual isolated eight-page CPU in the
device clock; no new width at the crossing or implicit ATB1 upgrade.
The destination lease gates both typed modules and overrides a
simultaneously crossed matching RUN ACK. Clock-domain simulation
does not qualify physical bundled-data timing or the board top.

ROMBANK9h adds explicit IR2 AtlasOS candidate selection, never an
implicit wider default. Bank4 holds the real cold DOS check plus a
private same-page CRC copy for its indirect return. Checked linker-
generated common gates enter from bank3 and return to existing
bank3 success/error paths; no arbitrary far return or owner grant.
Bank5–7 have reserved FAIL entries and no far gates. The isolated
functional adapter refuses their selectors; actual physical
privilege and full board integration are not implied.

### DOS1f4b1: one-use checked lookup return

The isolated IR2 candidate redirects the two legacy lookup completion
tails to a common cold boundary. Private host suspension cannot be
used as a new MOUNT or read authority. Real legacy parser metadata and
success result stores are independently observed before marker5. Native
event10 reads protected bank218 and checks CRC in bank4; common far
return is verified through bank3. State4/marker4 remain nonauthorizing,
with a distinct host receipt withdrawn as the normal loader progresses.
See [recheck specification](Spec/atlas_dos_native_lookup_recheck_v1.md).

### GFX2c capture-only receipt (separate IR2 candidate)

Full native Writer renderer stores two masked underlay buffers in a
phase-local 224-word area; a captured target is pending until the
existing native PRESENT completes VGA ACK, two separate VBlank pending
events and mode ACK. Bank4 revalidates metadata, then common return
restores instruction selector and publishes valid last. No repair
consumer or public API. Actual long BASIC line indexing exposes older
DOS scratch collision; fix lifetime before any combined release.
See [proof and lifecycle](Spec/atlas_writer_dirty_receipt_v1.md).

BASIC1PHASE: explicit exclusive foreground phase before native BASIC
execution; idle HAL and drained service/GUI authority verified before
index writes can overlap shared workspace. INPUT suspension retains the
phase. Terminal exit validates backup integrity and drained context,
sweeps only the known shared region and restores monotonic high-water
counters before marking free. Cold service gates and active HAL paths
deny phase-local bits as authority. Isolated DOS1f0 and GFX2c profiles
only; DOS1f4b1 host derivation awaits integration.

Atlas C 0.10 adds optional direct checked shared return branches.
16-bit SUB identifies an exact token match without the separate EQ
and unconditional JMP; existing JZ consumes only the difference and
branches to a statically compiled continuation. Unknown token falls
through to the existing bounded transactional stack-error path.
Same ATX2 interpreter, opcodes, ABI, ROM, local frames and call graph;
inline and legacy C09 shared paths remain byte-identical.

### DOS1f4b1-PHASE checked metadata and foreground ownership

The host-derived candidate's immutable-media proof and native checked
state have distinct lifetimes from the foreground BASIC index. At
actual `BP_PHASE_ENTER` the host retires all arms/receipts and rotates
its capture token, without writing any shared guest proof word. The
native guard accepts only a drained zero state or inert checked state4
with matching bounded legacy counts and zero live marker/lease/event.
The original exclusive phase holds through INPUT, and reader, storage
and GFX consumption are denied. Terminal sweep restores high-water
numbers first; the host observer reactivates only on the exact native
marker-clear continuation. A new proof must be obtained independently.
See `Spec/atlas_dos1f4_basic_phase_v1.md`.

### DOS1f4b2a: application payload proof, not capability

Explicit host arm binds the current checked mount receipt to the exact
canonical app name and mode. Real lookup recheck is followed by a
separate immutable expected record/payload; the old check is revoked
only at the actual decoded file command transition. Trusted host
observer requires ordered native READ requests/strobes/completions,
exact staged word reads/stores and checksum/status, actual ATX3
validation/copy and native monotonic owner/initial render publication.
It can issue only a frozen host data receipt, checked against current
owner/mode, protected metadata and code; all native markers/ABI remain
unchanged. See `Spec/atlas_dos1f4_app_proof_v1.md`.

### DOS1f4b2b: private native owner/mode authority

An explicit separate app-publication arm consumes the earlier exact
host app proof at actual state14, then supplies a bounded marker6
request including the actual owner. Native cold event11 checks all
conditions before/after protected CRC reread; commits owner, mode,
count/mounted, marker1 and READY2 last. Every private reader readiness
check binds authority to live owner and committed mode. Host verifies
actual reads and seven commit stores, independent records/header/cache,
and exact record reads inside private gates. Ordinary same-owner mode
events retain lease; mode toggle/owner exit invalidates; pending HAL
fail-stop still preserves request. No public SYS or raw fixture access
for ordinary apps. See `Spec/atlas_dos1f4_owner_publish_v1.md`.

### ROMBANK9i explicit cold static message overlay

Common entries retain original labels, reject BASIC phase or overlapping
DOS gate before touching shared scratch, and acquire BUSY2 with fixed
ordinal and saved page. One generated checked gate enters page4. A
balanced direct-branch dispatch moves only literal display preparation
and copies static tails; the original hot common renderer stays in place.
Return validates BUSY, ordinal, selector and saved page; restore/readback,
clear scratch and restore D, then fixed renderer continuation. IRQ
preserves interrupted context and does not touch selector or gate fields.
Missing page fails via linker readback to common FAIL. Existing four-page
and prior eight-page profiles remain pinned; explicit ROMBANK9i only.
See `Spec/atlas_cold_messages_v1.md`.

### DOS1f4b2c exact private-file host witness

A separate one-use arm consumes a current owner grant and exact
selected STEP ticket/record. Independent immutable provider bytes
are compared against decoded HAL index/read/stores, actual staged
bank219 writes and protected readback and FETCH effects. Ordered
commit/status stores and common return bind a frozen current
receipt; reset, mode/owner loss, close or corruption revoke it.
No data served or native authority created by arming; failure
withdraws the existing lease via nativeDrop and allows native HAL
drain. Same-sum corruption counterexample reproduced in prior
fixture. Native/physical/public interface qualifications remain
separate. See `Spec/atlas_dos1f4_file_proof_v1.md`.

### DOS2a host persistent generation store

Compatible Linux regular filesystem only (not FAT32): immutable
AtlasFS v1 whole images, cooperative lock, exact expected CURRENT
receipt, staged sector writes with bounded retries, fsync, independent
reopen/readback, exclusive generation link and directory sync,
atomic CURRENT replacement and final directory sync plus reopen.
Prior generation retained read-only; unverified or stale commit
cannot report success. UNKNOWN after replacement attempt requires
read-only reconciliation. Explicit logical blocked LBAs reject
packed v1 placement, no transient bad-sector marking. Existing
C read-only provider may keep old generation open while next
becomes current; actual host C fixture verifies old/new/old.
No guest or HPS mailbox writes enabled. See
`Spec/atlasfs_generation_v1.md`.

### CODE1: four execution mechanisms in three domains

FPGA custom logic for real-time scanout/audio/IRQ/Blitter and
bounded hot repeated bit arithmetic; fixed HPS hard DDR/SD/MAC
and VFP; Hack+ OS/GUI/language policy; ARM HPS storage/network/
math service software. Compare whole service latency and
availability; preserve authority and data checks around any
coprocessor, and use optional capabilities/fallbacks without
altering the Hack ISA. CODE1 is a test-only CRC/integer experiment,
not the production top or CPU address map. See
`Spec/atlas_codesign_review_v1.md`.

CODE2a: isolated serial CRC arithmetic endpoint has no bus
master/IRQ/authority. One fixed 19-word session; capability,
full expected status/count, bounded software polling/fallback,
abort on failure, immutable original input. No production top
binding yet. `Spec/atlas_crc32_optional_v1.md`.

CODE2b: explicit CRC_MMIO_CANDIDATE top parameter defaults off,
research word addresses 0x6600..0x6607 otherwise reserved; Classic,
reset and IRQ context see zero/inert. In-flight word continues
during IRQ, but handler cannot modify session. RMW illegal.
Eight-page owner fixture and actual functional host remain separate
from the actual flat board top. All protected checks are mandatory,
and CRC-valid tampering is independently rejected.
`Spec/atlas_crc32_integration_v1.md`.

AES1a candidate: a single modal lifecycle serializes validated fixed
message data into the existing copied ATX3 LABEL/BUTTON frame shape. The
inactive external frame is written, read back under write protection, and
selector restored before issuing a generation/bank-bound receipt. A
separate opt-in chrome adapter reuses native fill/glyph rendering after full
frame validation, with no change to default renderer or app ABI. Existing
PRESENT and pointer state/hit-test demonstrate the app→alert→app flow in
functional fixtures. A trusted shell must own and bind these transitions;
never conflate temporary renderer selection with committed app state.

AES1b opt-in actual linked shell: F2 intercept at unsupported-key tail
for unarmed generic GUI only, instruction page5, serialized foreground;
preflight denies existing lease/HAL/gate/BASIC ownership before selector
where relevant. Stage receipt binds generation and inactive descriptor
bank. Validate/render/present using shared services, exclusive key/mouse
poll, restore exact app scene and selector, rearm and invalidate old reuse
receipt before ordinary shell dispatch. Unknown presentation/restore or
bus failure quarantines; no file operation. Four added panel fills use
shared primitive; full redraw remains and common 21 words free.

### ROMBANK9j / AES1c opt-in desktop launch boundary
The static desktop scene initializer is moved as a checked cold segment to
instruction page6; common renderer/hot routines stay in resident space. Page7
fixed native report draw streams share rectangle/glyph drivers. Native launch
preflight verifies mounted resources and file bytes while graphics remains
visible; reuse staging after confirmed mode transition, no second lookup.
Errors before that transition render a private modal in the actual desktop,
use the normal presentation receipt, exclusive coherent input, then redraw
and restore old front. A deeper ATX3 validation error is still a separate
future path. No new public ABI or physical address allocation.

### AES1d direct GUI origin
Checked desktop file read precedes app admission. The native loader accepts
already-graphics only for trusted pending GUI origin and proven mode. Hidden
console backup/restore remains the same memory operation; display request
0 is not needed to load or close GUI. Normal explicit app frontend F1 remains.
Desktop menu event11 is the sole CLI transition; old Escape/X are no-action.
Static scene page6 data contains updated visible menu and status bar, common
renderer logic unchanged except table bounds. Native fixed Files placeholder
and deep loader errors after owner revoke reuse the private desktop alert.

### BOOTMODE1 native startup selection
The adapter passes a preference only. Actual ROM consumes coldboot markers,
mounts verified AtlasFS, checks ATLAS.CONF using the native checksummed reader,
validates the bounded one-line grammar and chooses TEXT or existing native
desktop. Valid native file wins; missing preserves preference; malformed or
unreadable forces safe TEXT with explanation. No new hardware authority.

### ROMBANK9k cold boot helpers
Private one-gate bank6 dispatch for boot setup, ASCII parser and fixed
notices; phase/idle owner checks, fixed return target, original selector
readback, timer-only IRQ. No public ABI. Window properties planned in one
compact typed object table shared by language bindings, not a mandatory
object runtime in each language.

### AES2a Window object fixture
Four typed 16-word records; monotone handle, authenticated owner, flags,
revision, actual/saved geometry, one active; no background tasks. Native
chrome compares exact active snapshot, uses existing fill and mask glyphs
with close/max/restore, and trusted inactive-surface presentation. Actual
current app frames still absolute full-screen, linked allocation and
content clipping/translation pending. MenuBar typed tree follows, shutdown
is a system-owned safe lifecycle, not a generic app action.

### AES2b isolated Window drag/property fixture
Movable/Resizable flags and programmer-defined min dimensions (record
words14/15). Separate captured owner/handle/revision, original rectangle,
preview, pointer sequence, fixed-edge mask; preview never commits Window.
Release validates and commits both rectangles once, cancellation discards.
Read-only native control/drag probes, exterior 5px resize frame before
interior title buttons. Native outline and unchanged-preview swap suppression.
No physical pointer claim or linked current apps; ABI remains private.

### AES2c private Window transport
Candidate data banks220/221 each carry 66-word Window state + additive
checksum. Load protected authoritative bank, execute native core in
exclusive staging, write/verify inactive bank only on real object
mutation, restore prior selector before publication/status. Rejected,
preview, read-only calls never write external table. Backend error
failstops and old table remains selected. Exact live browser pixels
unchanged; no actual combined allocation or physical qualification.

### AES2d actual Calc client boundary
Only trusted desktop origin3, ordinary GUI and Calc identity use the
fixed first window: outer [200,640)x[80,340), client [204,636)x[104,336).
The common AG_RECORD decoder validates local label/button extents before
adding origin; render and native hit-testing share this mapping. Labels
have explicit conservative bounds and per-glyph client clipping. After
complete valid frame, native AG_FILL/GFX_NATIVE_GLYPH draw chrome on
inactive surface. Private close hit32767 uses coherent existing release
and owner revoke/desktop return; not an app event. F2 draw AND pointer
phases are separate; restored ordinary app frame translates again.
No desktop compositing, dynamic descriptor or public ABI yet.

### DOS2b staged file-write host reference
Trusted admission exact owner identity/current generation, only one
staged file with sequential bounded chunks and exact SHA-256. Last
identical chunk retransmit is passive; stale/foreign/gap/overlap blocked.
COMMIT latch before actual DOS2a update, terminal reply retained, no
duplicate backend commit and no automatic unknown recovery writes.
Idle timeout/revoke fences staging; exact prior/proposed/other read-only
reconciliation after uncertainty. New generation does not alter pinned
read mount. Python reference only; transport/ARM and FAT32 separate.

### DOS2c/d file-level transport
Separate AFW1 564-byte request and AFR1 124-byte reply, canonical LE
and CRC32, not sector WRITE. Trusted ingress owner/lease/boot supplied
outside guest bytes; exact independently observed admission receipt,
checked staged length/SHA-256 and one backend save. Separate current
read verifies claimed completion; uncertainty latched, never retried.
A 282-word synchronous port transfers request then reuses the RAM for
62 response words only after full host capture. Claim/response/publish
and ACK are separate; postclaim cancel/revoke/fault fences the
transport. C compiled host/ARM QEMU and actual RTL word strobe tests
connect to POSIX reference via callbacks, not raw storage.

DOS2e–g candidate: separate pure-retired CPU file endpoint protects
the DOS2d word buffer. Explicit FETCH then one consumed DATA read;
reject RMW, speculative/held/IRQ/foreign service accesses, partial
or unread ACK. Live external boot/lease/owner loss suppresses both
ports and fences postclaim. Trusted functional host adapter requires
exact prior DOS1f4b2c owner-object identity and separately observed
durable receipt, one-use recovery/owner and separate C confirmation;
old pinned image may observe terminal reply, no implicit remount.
Diagnostic native software validates AFR1 echoes and IEEE CRC32
before ACK. Actual two-core co-simulation and generic shape only;
not a new privilege mechanism, assigned MMIO or physical driver.

DOS2h–j: private regular-image AtlasFS store uses canonical CURRENT receipt,
sealed immutable generation and independently re-read candidate; native C
adapter records exact prior/proposed before pointer replacement and resolves
against separately observed receipt before reporting success. Durable AEJ1
journal survives process restarts with a nonwrapping boot and serial;
one active controller per boot, no guest RELEASE as trusted drain. Actual
same-source x86/ARMv7 reference validated without Python persistence.

DOS2k alternate IR2 owner profile: shared BUSY=6/EVENT=12, fixed common
entry/continuation, explicit bank5 readback and selector restoration.
Preflight excludes BASIC and pending HAL/read-handle; typed native
parameters and fixed payload stage generate AFW1 (no raw pointer),
including zero padding and whole reflected CRC. Existing retired
transport and AFR1 echo/CRC check extended with semantic state/outcome
and length validation before ACK. Scrub input, publish status last.
External trusted boot/opaque lease/owner association remains separate;
the fixture executes real owner publication and new gate on one CPU.

DOS2l optional reflected file CRC: separate 0xc3f2 capability, fixed
280/60 little-endian word modes, retired pure control/data stores,
status exact count/ready/busy/done, bounded polls and idle proof.
Independent trusted live loss scrubs entire session; IRQ only gates
access. Native optional same-bank driver preserves exact software
fallback, abort+verified idle before fallback/result, wrong reply CRC
recomputed independently, failure to prove idle fail-stop with reply
transport cancel. Existing normal 19-word capability and software ROM
unchanged. Actual C persistence independently checks every frame.

DOS2m trusted host controller: `atlas_file_supervisor` owns the
serialized lifecycle above durable C. No frame-supplied ingress.
Startup revoke and separate coherent drain; exact mount receipt
admitted independently; fresh live owner is checked before/after
capture and save/publication. One transport ID consumed per
full private request, all 282 words verified before single C
exchange, 62 reply words before PUBLISH. ACK does not confer
authority and shutdown without ACK retains recovery evidence.
The physical adapter must supply coherent accepted-edge status,
bounded waits, real bridge drain and independently live witness.

DOS2n relative AFSM bridge: staged complete sequence-checked
HPS command through bundled CDC, CPU side one execution edge,
capture coherent result before next guest edge, immutable
response until exact bridge ACK. Separate STOP level and
independent CPU-domain owner/recovery witness, both CDC domains
drained and CPU quiet sample. C adapter uses bounded ordered
full-word callbacks; no device mapping. Per-word transfer is
a correctness baseline; autonomous bulk capture and native
async wait needed for actual persistent latency.

DOS2o AFSB separate cap: full autonomous CPU-domain capture
282×16→141×32 CPU-write/HPS-read RAM; full response HPS-write/
CPU-read 31×32→62×16; exact count/identity/phase and accepted-edge
publish snapshot. Shared retired frontend keeps legacy semantics.
C supervisor explicit bulk callbacks never fabricate per-word
status. Separate STOP and drain/recovery. Actual linked CPU
works; native polling delay case proves async continuation needed.

Opt-in DOS2p candidate: common fixed continuation restores caller bank
before PENDING, then validates exclusive gate, event, marker, arm,
selector/owner and phase on resume. Page 5 enforces deadline from ISR
RAM21/22 coherent samples and bounded resume budget. Existing cancellation,
scrub and journal recovery still used; actual scheduler not integrated.

DOS2q explicit candidate uses the actual app-render boundary and existing
KERNEL_START timer/IRQ settings; independently qualified exact pending
PC may be held by the small atlas_file_wait_gate. Sticky wake on IRQ,
response, invalid scope or watchdog until the PC leaves; no new CPU opcode,
MMIO, clock gating or general multitasking. Existing native gate verifies
owner and reply before fixed return to KEY_POLL. Production trust adapter
and actual app input/receipt remain open.

DOS2r candidate cold loader moved to bank6 with independent exclusive
gate 7/event13. Fixed SHELL_APP_LOADED only; saved selector and inverse,
validated scope and known timer-only IRQ config at entry/page/return,
readback restore and scrub. Original code validator and split copy
remain, no new address allocation. Existing native browser observer
requires a separately qualified bounded phase adapter before deployment.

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

### External exchange release: disk scope and admin boundary
The verified original vfat/namespace witness is paired with an
independent read-only sysfs disk inventory. Scope and release ticket
share a process-local admission serial. All known block members must
be unchanged and neither sibling mounts nor holder/slave relationships,
active swap or mount propagation may qualify. This scoped observation
is not a physical-device lease. The separate root-only normal-unmount
adapter cannot link into a standalone broker without the real,
independent administrator guard provider. It issues no force/lazy
unmount and treats any attempted call as one-shot. The actual broker,
board authority and controller-level physical acceptance remain open.

### External exchange release lease and broker
The administrator-only broker now owns a native C service release
lease for the complete scope/preparation/ordinary unmount sequence,
instead of passing a standalone ready callback as authority. A real
lease rechecks both STOP/drain ports and durable journal, suppresses new
native binds and normal service close, and fences on any uncertainty.
The dedicated root process creates and pins a distinct mount namespace,
makes propagation private and checks the complete fixed mountinfo at
each guard. Actual external media admission, hardware management and
physical controller/remove qualification remain distinct.

### Managed native file owner
The managed host profile generates proposed boot/lease/owner from the
actual guarded journal boot and locally consumed lease number, with
immutable independently observed receipt and journal serial. Direct
caller-supplied bind is disabled; the proposal must be published by
the separate authenticated board provider and actual independent live
readbacks must agree before one-shot native activation. Pending plan
and exclusive external release lease are mutually exclusive. Hardware
provider, privileged mapping and physical acceptance remain separate.

### DOS2au: isolated document digest
A separate fixed-slot 16-bit SHA-256 stream candidate can accept exact
byte counts from 0 to 4 MiB, synthesize padding, and reject malformed
length/keep/command sequences. The previously pinned ROM verification
compressor remains independent. This candidate is not connected to the
memory bus, owner grants, existing FPGA tops, or native file API; HPS
OpenSSL hashing is still the deployed host-reference path.

### DOS2av: generated merged reset
Quartus 25.1 actual lightweight fabric shares the combined board/HPS
reset across the ROM overlay and three file/admin endpoints. Named
translator/agent/FIFO connections in the actual fabric establish the
reported structural reset binding; this does not prove AXI completion,
drain, CDC timing, or privileged ownership.

### DOS2ax synthesis resource evidence
Actual R2 Quartus Map shows the 90,112-word overlay in inferred block
memory, total 1,441,792 bits. Sprite and scanline dual-clock RAM
ownership contract prohibits producer and consumer sharing a bank;
new RTL monitors exercise concurrent different-bank accesses. Vendor
memory packing and physical CDC/STA remain independent gates.

DOS2az separates native source serialization from the HPS SHA/FWR
transaction. The isolated candidate packs the fixed ATX3 local document
only after frozen-source checks and publishes a complete-copy marker.
Kernel scheduler source-bank/owner/version admission and protected
consumption are still separate requirements. No FPGA resource or
physical addressing changes; see the native snapshot specification.

DOS2bg–DOS2bi: native cold capture has a typed whole-frame private wire,
a separately pinned retired-PC scope monitor, and a source-only
coherent HPS query CDC. Two independent grant associations and exact
mailbox identity qualify sampled metadata; verified scrub and exact
native return are distinct from transport ACK. The storage authority
remains independent. No CPU-local RAM address crosses the host boundary.

DOS2bj introduces a source-only relative ADW1 witness window and C
client; HPS can query a nonce and read verified metadata only, not
stage access tags or receive source addresses. The actual CDC response
is not consumed until exact ACK. AFSB status/live snapshots and exact
ROM/mount authority independently validate every query. Capture remains
separate from storage mutation, with native return distinct from ACK.

DOS2bm adds a host-only SAVE coordinator: actual native return/ACK,
then consume the attached route's one-shot verified capture, then
canonical private FWR exchange against the existing durable service.
No separate storage authority and no caller-supplied arbitrary data.
The durable journal survives uncertain transport/commit and is cleared
only after independent drain/recovery. The guest wire remains capture-only.

### DOS2bq managed three-port document service
The WNS1-enabled AFSB host controller accepts only a zero-staged
metadata SNAP between complete private capture and response encoding.
The service-owned ADW1 client checks a fresh AFSB snapshot on both
sides of the ADW1 query, preserving nonces across leases. Durable
journal release/recovery requires the pinned supervisor post-drain
gate with independent AFSB, AFGE and both ADW1 drain outputs, exact
reset generation and withdrawal; no replay. Default WNS1 off.
See [contract](Spec/atlas_native_doc_managed_adw1_v1.md).

DOS2br: authenticated AFGE revoke independently fences AFSB. The
trusted supervisor freezes new operations after exact pre-withdrawal
IDLE/last-ID readback; it must still prove post-withdrawal joint drain
before clearing persistent evidence. Real native CPU and three-window
co-simulation passed. No physical trust from the fixture.

DOS2bs: HPS-side ADW1 context originates only in acknowledged
actual AFSB WNS1 return payload; grant activity is independently
synchronized through AFGE. All context words masked on invalid
state, stage, transfer, withdrawal or disabled profile. ADW1 still
uses native CPU scope/current metadata independently.

DOS2bt `atlas_native_doc_hps_service.sv` owns the authenticated
three relative ports, exact native retired monitor and synchronized
CPU-domain ADW1 drain. Requires independent trusted inputs; no new
physical addresses or pins. Distinct proposed Qsys source extends
the prior map with only the audited ADW1 conduit; board profile
integration still required.

DOS2cg3b: the protected HPS character-device backend is now rooted in
a single built-in kernel-boot anchor (see
`Spec/atlas_hps_kernel_lifetime_v1.md`). Board provider observations
cannot mint boot/event/session fields; staged reset/loaded image and
release precede one binding of the pinned reviewed QMR1 resources.
A stale ticket or unproven withdrawal cannot re-open the transport.
The actual manager/bridge/reset ownership and physical witness remain
an explicit, unimplemented platform dependency.

DOS2cg3c1: only the kernel-owned dedicated-worker Cyclone V manager
load can contribute IMAGE evidence to the protected boot anchor.
The exact private raw-image buffer and pinned length/SHA are checked
before and after the single guarded operation; direct hardware state
is sampled through the manager driver. Raw board witnesses still
establish independent reset, bridge/map ownership, continuity and
drain/fail-safe, not bitstream identity. See
`Spec/atlas_hps_pinned_image_v1.md`.

DOS2cg3c2b–d: protected target kernel and separate DTB source profiles
are independently pinned/buildable; actual ARM linked candidate now
has exact bridge register witness queries. Acquisition of the four
bridge references is read-only and same-worker; HPS raw reset status
and advisory remap shadow are not physical evidence, and SDRAM
partial/unexpected bit masks are not "disabled." No alternate
automatic bridge action, existing 128 MiB no-map reservation remains
with disabled prospective owner. Physical boot/preloader isolation,
target sticky reset/loss, drain and bounded MMIO are not implemented.

AFSM v4 (source-only candidate) inserts the configuration-lifetime
monitor into the protected document supervisor. Actual native service
and CPU resets are read-only witnesses from `atlas16_top`; admin/ADW
share a generated reset controller. The existing typed ROM loader is
allowed to bootstrap while CPU held, but manager/owner require fresh
one-shot guard arm after verified release. Unexpected raw reset/loss
immediately fences manager/owner and sticky loss withdraws loader.
A separate relative diagnostic read path does not depend on service
reset, but underlying bus/clock/reset availability remains an external
condition. No guest map or absolute physical address change.

The protected v4 core and typed admin client now use the same
five relative apertures and public ioctl envelope as v3, but QMR2
and the exact map digest distinguish the profile. The kernel anchor
carries that private selection into the chrdev; the core observes
CFG4 through its bounded backend and owns a per-event continuity
policy. The only internal ARM4 write occurs on the validated manager
start route, followed by exact independent status check. Existing
v3 observation/access sequence is unchanged. The new target kernel
links the complete path, but no real provider binds it yet.

The first isolated HPS diagnostic userspace is now compiled into
a separate Linux kernel initramfs. ARM EABI write to inherited
stdout and pause loop only; no shell or file/device operations
in init itself. Only dev directory, console and init are in the
archive. The full HPS service root filesystem and actual bridge
provider are separate future stages; lack of userspace device
access does not rule out underlying kernel peripheral activity.

### FAT32 read-only exchange path (DOS2aj2s–x)
Exact independent administrator selection -> exclusive O_RDONLY scope -> header and full restricted checker -> detached RO VFS object -> bounded root catalog or immutable full-file snapshot (<=4 MiB and SHA256). For explicit AtlasFS creation only, a separate already-authorized host service accepts the snapshot through the existing canonical AFW1 BEGIN/CHUNK/COMMIT and guarded journal/store; no FAT32 write, no new owner/epoch, no release/replay or guest path selection. All five packaged ARM CLI modes/cases and actual native import on generic Cortex-A9 VM use separate trusted synthetic media. Target 5.15.1 ABI is linked but minimal init is inactive; no board operation. Physical target entropy readiness is mandatory before internal writes; early unavailable kernel randomness is a distinct pre-BEGIN refusal.
- AFSM5 HPS kernel integration is linked-only (Linux 5.15.1 ARM, built-in evdev/HID + seccomp, same isolated initramfs as R7). The profile-bound transport is present in the real ELF but has no qualified provider; actual board generation and boot remain separate gates.

Protected Document GUI integration note: the full file/Writer authority profile currently uses separate pages and scratch from the PC direct-launch profile. The opt-in protected-menu prototype retains the checked DOS scene staging gate (including all live-owner/IRQ guards) and common renderer; only the static reviewed table/bounds and hit/dispatch targets change. Native modal and app launch/return integration must preserve the protected protocol. It is not a new qualified physical image.

The isolated Terminal modal prototype uses the original protected scene-stage ownership rather than the separate AES phase. A fixed immutable dialog tail follows the normal scene records; only a validated private phase allows continuing into this tail. The same native presentation/ACK and cursor path renders and restores the full scene. Modal hit testing exposes only the OK rectangle and consumes fresh keyboard close events without falling back into TEXT. This is a functional model result; actual physical release or full modal RTL proof is not implied. The full baseline/menu raster was separately verified with a randomized two-state timing simulation, while four-state proof remains pending.

Protected GUI bank recovery: the native GUI renderer is now available as a guarded page0 experiment beside the editor syntax lexer; the common AG_RECORD reader remains available to both hit testing and rendering. Four fixed renderer exit sites enter a checked selector restore and return to the sole caller. The prior physical image remains unchanged. This provides 1,322 words of common budget for the remaining direct GUI launcher and shared error interface.

Protected GUI source-only experiment: direct graphical app entry retains the validated file lookup/CRC/loader and owner lifecycle. Error reporting shares the exclusive static scene stage with a fixed title/reason ordinal pair and phase; no untrusted dynamic table address, no implicit TEXT mode on launch/error/close. F1 changes the frontend explicitly without losing the same app state, Escape restores the desktop. Under uncertain ownership, existing fail-stop remains. Actual randomized two-state RTL reads the immutable Editor disk via published HPS sector MMIO (session/request/claim/index/data/complete), not fake guest RAM; cold mount and font loading execute in guest ROM. This extended GUI profile is separate from the exact four-state cold-clear baseline, whose full raster passed independently.

The immutable reference boot-media composition holds one sealed image descriptor, one typed sector guard and one read-only sector service for an independently supplied epoch. Expected bounds/write-denial guest responses may continue, uncertain transport and stop permanently close the local descriptor; hardware retirement is exclusively the independent platform provider's responsibility. The QMR3/QSR1 source boundary is unchanged.

- 2027-01-01 DOS2aj3h: pure C canonical 512-byte MBR/partition evidence check independently matches the Python R9 data layout, all four measured partition start/count and parent/device IDs, sector geometry and disk sequence. x86 and emulated Cortex-A9 outputs identical (512 one-bit mutations, 36 identity/geometry refusals, aligned tail, 5 compiling weakening mutations; SHA-256 3d90b714075f19d0e66a0c799c8d2466eaf2ca19600f5ca7c400514fe7877f45). Existing 3 planner groups and live scope host test pass. Synthetic evidence only; actual privileged boot descriptor/sysfs capture and recheck still required; no physical media or mount authority. See Spec/atlas_sd_layout_evidence_v1.md.

- 2027-01-01 DOS2aj3i: actual generic Cortex-A9 Linux 6.12.117 VM with three read-only sparse 128GB-class regular-file layouts, two identical and one altered MBR. Live descriptor check duplicates read-only FD, confirms block device major/minor, diskseq, sector size and capacity, raw MBR + canonical complete kernel inventory twice; actual matching internal/exchange partition IDs pass, wrong identical disk, wrong sequence/device, partition/regular/invalid descriptors and altered MBR refused. All three boot prefixes unchanged; 2 compiling VM mutants rejected. Existing whole-device 26 groups/12 mutations, unmounted 185 and privileged unmount 17 groups pass. Target Linux 5.15.1 source contains diskseq ioctl/sysfs, no target execution claimed. Independent actual boot source binding, provisioning and mount admission remain open; no physical media accessed. See Spec/atlas_sd_layout_evidence_v1.md.

- 2027-01-02 UTC / 2027-01-01 Natal: approved physical R9 Seed5 isolated trial passed. Exact 70,254,592-byte start prefix read back after bounded FAT/A2-only update (MBR and remaining card unchanged); target boot reports 1 GiB DDR3 and SDXC p1/p2. CONF_DONE first poll/DCLK/USER rc0; two config guards, image witness1. GP 3 challenge responses result0 flags 0x0006fb each, 47 safe snapshots / total 165 raw reset rows; independent UART replay 0 issues, no protocol fault, both file domains remain reset and several quiescent flags false, no bridge/provider/DDR access. Raw private log SHA-256 119d7146002ee3939379bf90cc0f6a1d09f63b04d69023b984c361d84a662d18; public redacted observation Spec/atlas_r9_gp_physical_observation_v1.json. Observer-reported power cycle only, parser cold_power_proven false. Next: separately qualified bounded HPS transition; full RC1 still open.

- 2027-01-02 R9 continuity follow-on: experimental GP epoch policy preserves unmodified physically tested fresh observer, accepts exact 0x6fb held profile, verifies prior ack and 3 fresh alternating challenges on each continuation with same callback/context and 47 guarded callbacks. 104 x86/emulated Cortex-A9 groups identical SHA-256 1dfdb799c20f87601d0af34b422197aad7e5abf4907c55175f4d4bcd95034857; all 23 status-bit changes per initial/continued profile, six compiling weaknesses, original 61 fresh protocol tests pass. Sticky failure, no automatic retry, no bridge/window/provider authority. Target scope integration and actual full drain remain unqualified. See Spec/atlas_r9_gp_continuity_v1.md.

- 2027-01-02 proposed R10 one-shot LW-only control diagnostic policy (no aperture mappings/read/write, DDR/full H2F/F2H never enabled): independent 8-prerequisite check around 4 fresh held GP epochs and exactly simulated open/close; 795 x86/emulated A9 groups, 195 independent observations, 188 GP callbacks, paired SHA-256 1caab79da4f20ff04c5f488837ddf8ceef0b11959975fb1ecc400c679546afa4, six compiling weaknesses rejected. Existing full R8 transition policy tests unchanged. Sticky fence, no retry/unsafe forced close; actual boot-source/owner/no-other-master/no-aperture/empty-LW prerequisites remain unqualified. No physical operation or target release. See Spec/atlas_r10_lw_control_diagnostic_v1.md.

- 2027-01-02 R10 source-only candidate DTB derived from exact R9 (15 optional active nodes disabled including AMBA DMA/MMC/USB/Ethernet, original reserve map and disabled providers preserved), SHA-256 4efb9809857307f2136c5d4e9e15ca6ab2e545c6cf953cdf405454e0d47e87a2; exact compiled tree check + 12 mutants pass. Actual ARM kernel adapter/epoch/policy/owner/image objects compile using pinned R9 5.15.1 headers; explicit opt-in object SHA-256 309f12988ba457e5a33851448a4beab9fae4d1538b8f5b70cdce354784fc9aa1, disassembly single bridge[0] enable/disable calls, no aperture/load/provider. Default stub inert. Runtime marker and disabled-node checks, owner/image hold prevents ordinary release or full transition on uncertain diagnostic. Existing 795 groups / 6 mutations pass unchanged. Independent boot qualification issuer, actual alternate-master/empty-LW/no-aperture proof and linked candidate remain open. No physical effect. See Spec/atlas_r10_lw_control_diagnostic_v1.md.

- 2027-01-02 R10 independent source audit: exact U-Boot final SD/MMC read clears historical DMA_EN but may retain IDMAC enable indicators; DTB disable alone not physical master idle. Official Altera RC11 register archive SHA afc6f8802107a525a66db29771c22844943eee29018efca4e343369aefed0805 privately checked for 42 fields and exact PERMODRST mask 0x1040001f. Pure stable MMC idle classifier distinguishes internal DMA enabled vs disabled; separate raw peripheral-reset evidence excludes SDR/UART/watchdog/timer effects, all 8 DMAIF and bridge reset bits and ports zero. 72 native x86/emulated A9 groups identical SHA b0e7857befe97a2327f0e305d7cd3350aa73b40d50e02ff0b21e872b85571aac; six compiling mutations rejected. ETR/DAP/MPU and actual controller idle/reset/alternate-master proof still open; no registers accessed or reset. See Spec/atlas_r10_master_idle_v1.md.

- 2027-01-02 user-requested Hack Classic audit: exact fitted R9 Seed5 GP binding, R8 source kit, post-fit source verification show INSTRUCTION_OVERLAY=1 deliberately gates CPU reset on !hack_plus, disconnects legacy flat ROM writes and resets typed HID in Classic. Classic CPU and 720p scanout source present/unchanged, but integrated R9 Legacy is NOT runnable. Fresh reference 12, CPU 41,155 x2, RAM/Screen/KBD 73,769, sync classic frame 864,581, normal/stallable fetch 677/1,726, 3 generic mode tests 285,718/285,714/285,718, native 720p Classic scanout 3,712,503 checks all passed. Separate required integrated SW0 Classic protected loader/keyboard/flat execution and physical acceptance before full 1.0; R9/R10 diagnostic preserved. See Spec/atlas_classic_mode_rc1_gate_v1.md.

- 2027-01-02 Classic release correction first RTL step: default-off ALLOW_CLASSIC_FLAT opt-in reuses exact 32,768-word physical page0/common overlay, mode-bound verified publication and blocked/revoked mode changes, no duplicate ROM or extension IRQ/bank side effects. Actual original Hack CPU fixture 98,356 checks / 13 retirements including high PC, KBD-to-SCREEN, RAM marker and PC wrap. Six compiling mutants rejected. Opt-in Hack+ eight-page + IRQ actual CPU 270,568 checks/105 retires pass; prior four-bank 762,205 and eight-bank 1,990,788/270,568 checks unchanged. Full preceding generic Hack RTL regression exit 0. Still no fitted board opt-in/protected Classic host loader/typed keyboard or hardware mode qualification. See Spec/atlas_classic_mode_rc1_gate_v1.md.

Classic package path: original assembler output → bounded
file-only builder → 32K words, verified SHA-256 → future
separate protected loader. No native OS file service privilege.

R10 verified isolated boot chain: pinned RAM kernel/DTB,
unused HPS masters held in early reset, final SDMMC DMA
disable and reset, Linux read-only reset witness plus R9
manager/GP evidence. All fabric bridges remain reset.

OfficeLinkRTL/AOW2 separates the private Office v2 capture lifecycle
from Writer ADW1: the cold gate uses 11/23 and a 512-word temporary
stage; an independently retired witness is sampled through a separate
coherent 12-word relative HPS interface. Exact captured code/data and
owner/version/session/epoch are checked by the C provider and typed
file service. Native ACK alone can never commit an Office document.
No physical MMIO location is assigned to AOW2 at this stage.

ADPH1 source-only GUI key path: genuine retired F6/F7 intent → independent
AOI1 notice → guarded catalog stage ADP1 → hot metadata/claim scope → ADPC
capture and native GUI validator. Expected metadata is independent of
page bytes. After capture, persistent ADM1 provenance binds decision
until exact native scrub and result ACK. The separate file authority
and dispatch are not implicit. See Spec/atlas_native_office_dialog_hot_v1.md.

ADR1 source-only lifecycle supervisor: actual capture+modal admission
allow one stage release, then verified native cleanup and accepted
choice result precede exact intent ACK; joint transport drain and
observed notice clear precede scope rearm. The supervisor keeps
serial/ticket high-water; no guest rearm. Integration of the control
pulse with actual capture/hot/admission reset/rearm remains open.

ADR2 uses optional release/rearm-aware capture, metadata and modal
scopes coordinated by ADR1. The stage proof retires before native
cleanup; modal provenance survives until exact result ACK, joint
drain and exact notice retirement. High-water and epoch survive
rearm. The no-reset synchronous CPU/C test attaches independent
functional video MMIO (not the actual GPU/DDR timing path) and a
scheduler-boundary hold fixture. No production MMIO or ROM change.

AOR1 source-only read-only result CDC: 226-bit independent exact
context plus 10-bit result. Relative window and pinned C client
observe twice and spend query nonce/serial/ticket including denial;
no native result ACK. Optional ADR1 supervisor requires synchronized
closed-and-drained, non-fenced HPS result path and local CPU drain
before terminal result ACK and through notice retirement/rearm.

AOD1 source-only OPEN dispatcher retains the actual C binder's
one-shot proposal privately, then spends it after two exact
independently qualified post-rearm/grant observations. The prebound
route must match the exact ROM/profile/receipt/ingress/epoch.
Derived serial:ticket job ID, no caller filename/overwrite flag.
ADPH1 cold OPEN receiver and AOW3 explicit fixed pin verified
separately; original pin preserved. No production physical approval.

AOD2 same-CPU co-simulation connects actual native dialog selection,
AOR1, guarded C dispatcher and actual AFSB/AOW3 native OPEN receiver;
the ordinary redraw uses the imported state in that same CPU.
Cold entry PC and legacy-native grant words are explicit fixture
inputs, not production logic. No native app state or data-bank pair
is fixture-substituted; bank/videopath is still a functional model.

AOL1 isolated CPU-domain typed scheduler admission consumes a matched
post-rearm OPEN offer and exact independently bound grant once. A
pure retired status read and two exact consecutive branch instructions
permit the fixed cold-entry retirement. Highwater, loss, timeout,
delivery and withdrawal/drain gate checked reuse. New pinned ROM
hook fits common region by compact exact range guards. Production C
offer CDC and legacy-grant replacement remain separate.

AON1 fixed native actor pin connects the actual ordinary scheduler
branch and independent grant to the actual read-only receiver. Two
exact retired actor reads and live grant gate flow; no old native
grant words, no cold PC fixture. The selected C job offer remains
CPU-domain synthetic; separately physical mapping and host offer CDC.

AOF1 trusted C export returns the selected exact offer atomically
with native job selection. Separate HPS/CPU bundled-data offer CDC
(386 request bits, 33 reply bits), exact independent context/grant,
monotone nonce, actual scheduler acceptance, loss and drain masks.
Historical response is not grant authority. Ordinary CPU remains
normal scheduler through actual native import.

# Memory Map — v0.0 beobachteter Stand
Wortadressen, Wortbreite 16 Bit. Bereiche aus Lehrbuch und RTL, keine neue Belegung.
| Bereich | Wörter | Byte | Zweck | Verifikation |
|---|---:|---:|---|---|
| 0000–3FFF | 16384 | 32768 | klassisches RAM | Stage A RTL MLAB; ungetestet |
| 4000–5FFF | 8192 | 16384 | klassischer Screen 512×256×1 | RTL write-only für CPU: Kompatibilitätsblocker |
| 6000 | 1 | 2 | Tastatur | Stage A hardwired null |
| 6001–600F | 15 | 30 | Grafikregister | atlas16_top Decoder vorhanden |
| 6100–617F | 128 | 256 | Sprites | Entwurf |
| 6200–620A | 11 | 22 | Blitter | Entwurf |
| 6300–6331 | 50 | 100 | Sound/MIDI | Entwurf |
| 6400–6401 | 2 | 4 | UART | Entwurf |
| 6410–6415 | 6 | 12 | RTC | Entwurf |
| 6420–6423 | 4 | 8 | Timer | Entwurf |
| 6430 | 1 | 2 | Bank-Control | nur Decoder |
| 6440–6442 | 3 | 6 | Maus | RTL und Assembler |
| 6450–6457 | 8 | 16 | HPS-Mailbox | Decoder; nicht vollständig verifiziert |
| 6460–6463 | 4 | 8 | Gamepad | RTL und Assembler |
| 7000–7FFF | 4096 | 8192 | vorgesehenes SDRAM-Bankfenster | nicht implementiert |

Unbelegte Adressen reserviert. Hack-Kompatibilitätsmodus muss neue Geräte isolieren.
Widerspruch: Research-Policy bietet 7000–74FF für neue MMIO, kollidiert mit bestehendem Bankfenster. Keine Vergabe. Lehrbuch bezeichnet 4K Wörter als 4KB und RAM 16K Wörter als 16KB; korrigierte Einheiten oben. 128 MiB = 64 MiW; bei 4096 W pro Bank 16384 Banken = 14 Adressbits (nur Designarithmetik, keine Modulannahme). 7 Bankbits aus altem Text reichen nicht aus. 
Nächster Entwurf: kanonische maschinenlesbare Karte mit RW/RO/W, Reset, Wortadressierung, reserviertem Bereich und Alias-/Kollisionstests; HDL/Python/Java daraus ableiten. Kein OPL-Register vor Abnahme dieser Karte.

## M1a Referenzvertrag (klassisch, noch kein RTL-Nachweis)
RAM 0000–3FFF RW, Screen 4000–5FFF RW, KBD 6000 RO (Schreibversuch ändert Eingabewert nicht). A bleibt für ALU 16 Bit, CPU-Speicheradresse und Sprungziel sind A[14:0]. Adressen 6001–7FFF sind klassisch nicht definiert; das Hostmodell diagnostiziert Zugriffe, statt Hack+-Geräte aufzurufen. Die Diagnose ist Modellkonvention und keine neue ISA-/Hardware-Zusage.

M1b: Implizite Assembler-Variablen werden in RAM[16..16383] vergeben und dürfen den Screen nicht überlaufen. Alle A-Operanden maximal 32767, unabhängig von der Quelle; PAD_CONNECTED = Datenmaske 0x8000, keine Adresse und kein A-Literal. Hardware-Registermap unverändert.

M1c: Klassischer CPU-Datenadressport jetzt null-erweitertes A[14:0]; A[15] bleibt bei ALU-Operationen erhalten. RTL-Vektorvergleich bestätigt Adressalias und alte A-Adresse für gleichzeitig schreibende Instruktionen. Vollständige Speicherdecoder-/Screen-/KBD-Integration steht aus.

M1d: beide Decoder liefern lesen/schreiben für 0000–3FFF RAM und 4000–5FFF Mono-Screen, 6000 KBD read-only (Test am Eingangsport); Stage-A-CPU/VGA erhalten gespiegelte Wortwerte. 6001–7FFF weiterhin Peripherie-Weiterleitung gemäß bisheriger Schnittstelle; klassische Modusisolierung offen. Bei Reset keine Speicher-/Peripherieschreibzugriffe. 8000–FFFF am physischen Decoderport liefern Diagnosewert 0xDEAD, reguläre CPU gibt solche Adressen nicht aus. Keine neue Registerbelegung.

M1e: ROM unverändert 32768 × 16 Bit, PC-Wrap 0x7FFF→0x0000 im synchronen FETCH/EXECUTE-Test bestätigt. Loaderregister (CTRL, LOAD_ADDR, LOAD_DATA) beibehalten; Adresszähler inkrementiert modulo 32768. ROM-Write-Strobe setzt CPU zurück, verändert weder RAM noch MMIO-Map.

## M1f: HPS-Bridge (separat von Hack-CPU-Wortadressen)
Stage A 0xFF200000 LW-Basis, ROM-Loader-Fenster +0x8000..+0x800F (16 Byte; Qsys/SOPCINFO). Byteoffset +0x8000 CTRL, +0x8004 LOAD_ADDR, +0x8008 LOAD_DATA unverändert; +0x800C KBD_KEY RW, untere 16 Bit, Reset 0, obere reserviert als Null. CPU liest weiterhin Wortadresse 0x6000, CPU-Write ignoriert. Erweiterter Mailbox-KBD-Byteoffset +0x14 unverändert, andere ABI. Stage-A-Daemon schreibt ausschließlich +0x800C; kein Rückschluss auf generierte neue Bridge oder Hardwarevalidierung.

M1g: Keine Änderung der Wort-/Byteadressen oder Loader-ABI. Board-/Pixel-Reset und CPU-/Loader-Reset bewusst getrennt; Screen-Inhalte werden durch die VGA-Takt-/Resetkorrektur nicht gelöscht. Stage-A-Leseadresse weiterhin 0–8191 Wortoffset im Screen, für sichtbare 512×256 Pixel row*32+column/16. Erweiterter SDRAM-Fetch bleibt M3-Aufgabe.

## M1h — Modusvertrag
- Klassisch: 0x0000–0x3FFF RAM RW, 0x4000–0x5FFF Screen RW und unabhängiger VGA-Leseport, 0x6000 KBD RO; 0x6001–0x7FFF read 0, write ignoriert. Diese inerte Zone ist Atlas-Kompatibilitätsrichtlinie für im klassischen Hack nicht definierte Adressen; die Hostreferenz bleibt strikte Diagnose. Keine Änderung der CPU-Wortadressierung.
- Hack+: bisherige MMIO-Dekodierungen wie oben, Bankfenster weiterhin nicht implementiert; keine neue Registeradresse. HPS-ROM/KBD bleiben unabhängig vom CPU-Modus, weitere Hostwerte nur via Hack+-CPU-Selects sichtbar. Physische Moduswahl SW[0] ausschließlich beim Reset, kein speicheradressierter Umschalter. Beide Modi teilen RAM und Mono-Screen. M2a muss kanonische Map mit Rechte-, Einheit-, Kollisions- und Modusprüfung festlegen.

## M2a — kanonischer Vertrag v1
Quelle: Spec/memory_map.json. Prüfen mit `python3 Tools/memory_map.py --check`; nach bewusstem Schema-Edit `--write` und Regression. Baseline oben historisch. 32768 CPU-Wortadressen à 16 Bit, Lücken explizit reserviert. Klassische Bereiche und Hack+-Aperturen unverändert. 150 benannte MMIO-Register inkl. aller 16×6 Sprite-Attribute; unbenannte Slots innerhalb breiter Decoder-Aperturen reserviert, nicht als öffentliche Register benutzen. Breite Selects der bisherigen Module bleiben erhalten; Rechte/Masken werden in M2–M4 abgesichert, bekannte Abweichungen als Status. HPS-Byteoffsets separat (M1f).

| Geplanter BANK_CTRL / Bankfenster | Vertrag M2b |
|---|---|
| 0x6430 Bits 13:0 | Banknummer 0–16383, Reset 0 |
| 0x6430 Bit14 | WP: CPU-Writes ins Bankfenster unterdrücken, Reads erlaubt, Reset 0 |
| 0x6430 Bit15 | reserviert; read 0, write ignore |
| 0x7000–0x7FFF | 4096 Worte RW außer WP; kein MMIO |
Wortadresse = Banknummer × 4096 + CPU-Adresse[11:0], 0x0000000–0x3FFFFFF = 26 Bit = 67.108.864 16-Bit-Wörter = 128 MiB. Der alte 7-Bit-Bankindex reicht nicht, WP deshalb Bit14 statt Bit7. Reset des Bankregisters löscht externen Speicher nicht. Bestehende 27-Bit-Grafik-/DMA-Adressen vor Backend-Zugriff auf <=0x3FFFFFF begrenzen/abweisen, keine Aliasbildung. Research-OPL 0x7000–0x74FF verworfen (Kollision); noch keine OPL-Belegung. Classic: Bankregister/Bankfenster read 0, write ignore, kein Backend-Request. Nur Decode-Select bisher implementiert, kein tatsächlicher Transfer.

## M2b — Bankadapter-Implementierung (isoliert)
BANK_CTRL und Bankfenster gemäß M2a als eigenständiges RTL implementiert. Word address {bank[13:0], offset[11:0]}, WP-Writes erfolgreich ohne Änderung/Backend, Classic-Bankregister/Bankfenster inert. Bit15 read zero/write ignore; Reads aus geschützter Bank erlaubt, Bankwechsel ändert weder Speicher noch WP außer explizitem Registerwrite. Fehlrouting anderer Adressen inkl. 0x8000–0xFFFF meldet Adapterfehler ohne Busaktivität. Backend-Error wird im Response gemeldet (read data 0), Write-Response data immer 0. Noch kein CPU-Fehler-/Stallvertrag integriert; Top-Selects bleiben bisher Platzhalter. Kein physisches SDRAM.

M2c: Keine Änderung der Adresskarte. CPU liefert während gültiger C-Instruktion M-Read-Intent (a=1) bzw. M-Write-Intent (dest M) unabhängig vom Hold, nur bei Retirement tatsächliches Legacy mem_write. Beide Intents sind Qualifikationen, keine Busstrobes. 16-Bit mem_addr bleibt null-erweitertes altes A[14:0], auch während Hold. M2d muss Bankadapter-Anfragen von normalen RAM/MMIO-Zugriffen trennen; keine Aktivierung des Bankfensters vor Integration.

M2d1: CPU-Bank-Bridge testet 0x6430 und 0x7000–0x7FFF mit tatsächlichem CPU-/ROM-/Adapter-Datenpfad. Bankregister-RMW nutzt dieselben zwei logischen Transfers wie Fenster-RMW; WP-Writes bleiben erfolgreiche No-ops. Kein weiteres Fehlerregister, keine neue Adresse. Bridge-Fault ist ein expliziter Integrationsausgang, noch keine Software-Diagnoseschnittstelle. Board-Top-Aktivierung bleibt M2d2.

M2d2: Bankregister 0x6430 in erweitertem Top lokal implementiert (Bitmaske/Reset wie M2a), Fenster integriert mit bewusst nicht verfügbarem physischem Backend. Geschützte Writes bleiben No-op; tatsächliche externe Reads/Writes melden Fehler, CPU bleibt vor Retirement im Fail-stop bis Reset. Kein neuer Registerplatz. Schema unterscheidet cpu_integrated_local_register und cpu_integrated_backend_unavailable. Physische SDRAM-Kapazität/-Timing weiterhin unbestätigt.

M2e1: Arbiter transportiert dieselben 26-Bit-Wortadressen, keine zusätzlichen CPU-Register und keine Änderung an Bankgeometrie. Legacy-DMA mit 27-Bit-Adressen muss Überläufe vor Konvertierung explizit als Fehler behandeln (bit26 darf nicht abgeschnitten werden). Standalone-Arbiter noch ohne DMA-/Top-Backend.

M2e2: Unabhängiges Simulationsmodell verifiziert Datenidentität in mehreren Banken mit gleichen Offsetbits und über Adressgrenzen 0/0x3FFFFFF (auch CPU-Maximalbank). Keine Erweiterung der MMIO-Karte; null-initialisierte unbeschriebene Testworte und begrenzte Testtags sind ausdrücklich nur Fixture-Verhalten und keine reale Speicherkapazitäts-/Initialisierungszusage.

M2f1: DMA-Wortbridge prüft Legacy-Adressen 0x04000000–0x07FFFFFF vor Buskonvertierung und liefert lokale Fehler-Completion, keine Aliasbildung in 0x0000000–0x3FFFFFF. Adressberechnung vor dem Bridge-Port in den Geräten (z.B. Überlauf vor 27-Bit-Verkürzung) bleibt separat zu prüfen. Keine neue MMIO-Adresse; Geräte-Fehlerstatus wird vor jeweiliger Integration definiert.

M2f2 Blitter-ABI: 0x6204 WIDTH (RW volle 16-Bit Eingabe, beim Start aktuell nur gerade 2–512), 0x6205 HEIGHT (RW volle Eingabe, 1–256, Reset 256 statt vorheriger abgeschnittener 0), 0x6208 OP (RW volle Eingabe, 0=COPY und 1=FILL, 2=STAMP derzeit Fehler), 0x620A BLIT_BUSY (RO) Bit0 Busy, Bit1 sticky Error; Bit15:2 Null. Reset/erneuter gültiger Start löscht Error, ungültiger Start oder Fehler-Completion setzt ihn. Unveränderte Registeradressen/Symbole, keine neuen Register. Quell-/Zieladressen wie bisher 27-Bit-Wortadressen; obere reservierte Bits der HI-Register ignoriert. Start preflight für alle relevanten Worte bis 0x3FFFFFF. Classic bleibt inert. Top ohne physisches Backend meldet Fehler statt erfolgreicher Speicherung.

M2f3/M3a: 0x6204 WIDTH 1–512 nun vollständig logisch unterstützt, 0x6208 OP 0=COPY, 1=FILL, 2=STAMP. 0x6207 COLORKEY für STAMP ist byteweiser Transparenzwert. Zeilenabstand 256 Worte, Wortbreite ceil(width/2), linker Pixel eines 8bpp-Worts = High-Byte, rechter = Low-Byte (bei ungerader Breite bleibt letzter Low-Byte erhalten). 1bpp klassisch LSB-links. 0x620A Status unverändert. Keine neuen Adressen; geometrische Grenzprüfung und nichtatomarer RMW-/Error-Vertrag wie M2f2. Display-/DMA-Bytepfad der anderen Geräte noch nicht abgenommen.

M3b: 0x6001–0x6005 bleiben CPU-Shadow-Register. Keine unsynchronisierte Übernahme in Pixel-Takt, kein wirksamer Framewechsel in aktuellem Board-Top. Scanout-Funktionsfixture übernimmt zusammenhängende Pixel-Konfiguration am Frame-Start, 8bpp 65.536 Worte und 1bpp 8.192 Worte, Endadresse vor Lookup geprüft. Fehler/Unterlauf derzeit interne Diagnosesignale; explizite Frame-Commit-/Status-ABI in M3c, keine neue Adresse in M3b.

M3c — Frame-Commit, nur Hack+ (alle Werte Wortadressen):
| Adresse | Symbol | Zugriff | Vertrag |
|---|---|---|---|
| 6001–6005 | VGA_MODE, VGA_FB_BASE_LO/HI, PALETTE_0/1 | WO | Shadow, Read 0; Bits wie bisher. |
| 6006 | VGA_COMMIT | WO | Bit0=1: bei Idle vollständigen Shadow-Snapshot anfordern, bei Busy nicht überschreiben und Reject setzen. Bits15:1 ignoriert, Read 0. |
| 6007 | VGA_STATUS | RO | Bit0 Busy, Bit1 Reject (sticky bis neuer akzeptierter Commit), Bit2 Invalid (letzte angewandte Config, gleichzeitig mit Ack/BUSY aktualisiert). Bits15:3=0; Writes ignoriert. |
| 6008–600F | reserviert | — | Read 0, Write ignoriert. |
Reset: 1bpp, Base 0, Paletten 00/FF, Status 0. Commit gilt ab nächster Frame-Grenze nach vollständiger Destination-Capture, nicht während eines Frames. Invalid bedeutet Base+8191 (1bpp) bzw. +65535 (8bpp) > 0x3FFFFFF; Frame bleibt schwarz und erzeugt keine Lookup-Anforderungen. Kein Speicherinhalt-/Unterlauf-PASS aus dem Status ableiten. Classic liest auch neue Adressen als 0, Writes wirkungslos. Kein CPU-only Reset des VGA-Zustands.

M3d1: Kein neues MMIO. Zeilenpuffer-Daten kommen später aus 26-Bit-Wortadressen der aktiven Frame-Konfiguration; Slot-Descriptor enthält absolute Basis, Frame-ID, relative Zeile 0..255 und Mode. 1bpp 32 Worte/Zeile (Bit0-links), 8bpp 256 Worte/Zeile (High-Byte-links). Vorprüfung base+31/255 vermeidet Überschreiten des Wortadressraums. CPU-Frame-Commit-ABI unverändert; Slot standalone.

M3d2: kein neues MMIO; Pool prüft Slot-Base gegen aktive Frame-Base + relative Zeile × 32/256 Wortadressen und Mode/Frame-Tag. 0x6006/0x6007 Frame-Commit-ABI unverändert, Unterlaufdiagnose intern. Alle Slotzugriffe bleiben im aktuellen Frame und geprüften Wortadressbereich.

M3e1: kein neues CPU-MMIO. Interner Frame-Descriptor trägt 16-Bit Frame-ID, Mode, 26-Bit aktive Wortbasis und Config-Error; nur mit Valid/Ready und ohne Invalid als Prefetch-Start nutzbar. Overrun als interner sticky CDC-Diagnoselevel, noch nicht CPU-sichtbar. VGA_COMMIT/VGA_STATUS unverändert.

M3e2: kein neues CPU-MMIO. Scheduler liest ausschließlich 26-Bit-Wortadressen aktiver Grafikfläche. Zeilenbasis = Frame-Base + row×(32/256), genau 32/256 Wörter je vollständiger Zeile und 256 Zeilen je gültigem Frame. Invalid-/Memory-Error-/Mailbox-Overrun-Diagnose bleibt intern; VGA_STATUS weiterhin bestehender Frame-Commit-Status, kein Speicher-/Prefetch-PASS.

M3e3: kein neues MMIO. Pipeline liefert den 26-Bit-Wortbus als ausschließlich lesenden Video-Master; die aktiven Bildbereiche einschließlich Maximalwort 0x3FFFFFF sind im nominalen Clock-Ratio mit abstraktem Read-Backend korrekt getestet. Unterlauf bleibt Pixel-intern, Prefetch-/Fault-Diagnose intern bis eigene ABI-Entscheidung. Keine physische Speicherzusage.

M3e4: keine neuen MMIO-Adressen. VGA_COMMIT/VGA_STATUS unverändert; gültiger aktiver Frame versucht jetzt echte logische Read-Anfrage über Video-Master 2. Ohne physischen SDRAM erhält dieser Error, nicht Speicherwert. Ungültige Config löst keinen Transfer aus. Prefetch-Error/Fault intern, nicht Teil von 0x6007. Classic bleibt Erweiterungen gegenüber inert.

M3e5: keine neue CPU-MMIO-Belegung. Interne kohärente Pixel→Sys Rasterposition {16-Bit Frame-ID, 9-Bit Floor}, Floor256 nach Bild; übersprungene Zeilen sind nicht als erfolgreiche Reads zu interpretieren. Adressraum und VGA_COMMIT/VGA_STATUS unverändert. Recovery-Zeile nur gültige 0..255 und vorgeprüfte 26-Bit-Wortadresse.

M3e6: kein neues CPU-MMIO. Erweiterter separater Speicher-Burst-Vertrag behält 26-Bit-Wortadressen / 16-Bit-Wortdaten. req_len zählt tatsächliche Worte (1..32 Default), Endadresse vorab geprüft; Write nur len1, terminaler Error bei ungültigem Request. Legacy CPU/Blitter-ABI unverändert.

M3e7: keine neuen CPU-MMIO-Adressen; Video-Prefetch bleibt read-only 26-Bit-Wortbus, intern bounded Chunks von 1..32 Worten ohne Überschreiten der Zeilengrenze. Last/Length sind Bus-Sideband, keine CPU-ISA. Interrupt-M4a soll später eigene kollisionsfreie Registerbelegung erhalten (noch nicht definiert).

M3e9: kein neues MMIO; Q16-Video-Burst am erweiterten Top, CPU-/Blitter-Wortzugriffe bleiben len1. Fehlender SDRAM quittiert alle real angeforderten Commands mit terminalem Error. VGA_STATUS unverändert (Commit), keine physische Anzeigeerfolgsmeldung.

## M3e18 — optionales XSD-Backend
Keine Adress-/Register-/Symboländerung. Das Bankfenster 0x7000–0x7FFF
nutzt im expliziten `USE_XSD_V25=1`-Top den logisch integrierten
XSD-Controller; reale CPU-Bank-Read/Write beider Chips und Blitter-
Readback in der Kommandofixture geprüft. In Default 0 bleiben
explizite Backend-Unavailable-Fehler unverändert. Classic und
Write-Protect bleiben isoliert. Kein physischer Speichernachweis.

## M4a3 — Hack+ Interrupt MMIO
0x6470–647F hinzugefügt im zuvor reservierten Bereich, Classic
inert. CTRL (6470), MASK (6471), PENDING (6472 RO), ACK (6473 WO
W1C), STATUS (6474 RO in_service/eligible/active source), RETURN
(6475 WO), 6476/6477 reserved R0/W ignore, VECTOR0–7 (6478–647F,
15-bit PC). 166 Register, 118 Symbols, alle alten Adressen/
Symbole unverändert und Legacy-Fingerprint bestätigt.

## M4b1 — Audio
Bestehende SQ0/1 und PCM0/1-Adressen; PCM2/3 je 6 Register
0x631C..6327, PCM0–3_STATUS 0x6328..632B RO (bit0 active,
bit1 busy, bit2 block_done, bit3 fault), PCM_ACK 0x632C WO
Maskenbits3:0 Status-clear. MIDI_RX 6330 read clears ready,
MIDI_STATUS 6331 read clears framing/overrun; CPU writes ignoriert,
bit1 TX_READY=0 (RX-only). LEN in Bytes, 26-bit Wortbase, RATE
Core-Takte, 8bit VOL, CTRL start/stop und loop. 183 Register,
135 Symbole, alte Adressen/Symbole erhalten.

### UART (`0x6400`–`0x6401`, M4c1)

| Adresse | Semantik |
|---|---|
| `6400` DATA | Schreibender, akzeptierter Zugriff startet TX wenn READY; echte retire-basierte Leseoperation konsumiert RX-Mailbox. Reset Datenwert 0, RX_AVAILABLE=0. |
| `6401` STATUS | Bits 0 TX_READY, 1 RX_AVAILABLE, 2 RX_FRAMING, 3 RX_OVERRUN, 4 TX_DROPPED. Reset 1. Bits 2–4 sticky bis echter Status-Leseoperation, gleichzeitiger neuer Fehler gewinnt. |

IRQ6: RX-Frame/Fehler, TX-Abschluss oder verworfenes TX-Schreiben. Software
liest Status/Daten und quittiert IRQ_PENDING bit6 über IRQ_ACK; Ereignisse
können koaleszieren. 8N1, nominal 115200 baud bei 50 MHz (434 Takte/Bit).
Keine GPIO-Pin-/physische UART-Abnahme bis Boardintegration. Alle früheren
Symbolwerte unverändert; fünf zusätzliche UART-Masken in kanonischer Map.

### RTC calendar (M4c2)
CPU live binary read-only `RTC_SEC`…`RTC_YEAR` at `0x6410`…`0x6415`
remain exactly the same. RTC maintains Gregorian 1–9999 with month and
leap-year rollover, 9999→1 at midnight; reset 2026-01-01 00:00:00.
No battery-backed time assumption. HPS lightweight word offset `0x04`
(byte `0x10`) holds [23:16]=hour, [15:8]=min, [7:0]=sec; old CMD `0x03`
commits time only. New HPS staging word offset `0x0D` (byte `0x34`)
holds [31:16]=year, [15:8]=month, [7:0]=day; CMD `0x05` commits both
atomically after validation. Invalid snapshots ignored completely;
valid commit restarts subsecond counter. CPU reads are live words,
so software should re-read seconds to avoid crossing a date rollover.

## M4c3b — HPS-vermittelter Sektortransport (Hack+)
Kanonische CPU-Wortadressen 0x6480..0x6486: CMD, STATUS, LBA_LO,
LBA_HI, INDEX, DATA, ERROR. HPS Bridge-Wortoffset 0x10..0x1A
(Byteoffset 0x40..0x68), strikt getrennt von Legacy 0x00..0x0D.
Genaue Bitdefinitionen und Besitzvertrag: Doc/HPS_STORAGE_PLAN.md.
Classic liest 0 und ignoriert Writes; CPU-/Board-/Modusreset disarmt
die Sitzung. 0x6487..0x6FFF bleiben reserviert. 190 Register,
147 Symbole; alter Assembler-Symbolhash weiterhin unverändert.

Opt-in ATX1 program ROM only: RAM9216 trusted return PC; 9217
status; 9218..9220 result/output count/step count; 9221..9279
private scratch/reserved; 9280..9343 operand stack; 9344..9407
locals; 9408..9663 private ASCII output words. Unreserved application
RAM starts at 9664. Prior ROM profiles and hardware MMIO unchanged.

Opt-in shell-run profile adds RAM9664..9667 private RUN-selection,
filename prefix, output index and hexadecimal digit scratch. RAM9668
onward is unreserved. In this profile RAM232 can also serve as the
HELP queue's final NUL terminator, never while name parsing is active.
No hardware map change.

M7a1 candidate software-only Atlas Graphics surfaces: external
word ranges 0x10000..0x1ffff and 0x20000..0x2ffff, each 128KiB.
Do not allocate until opt-in graphics profile owns them explicitly.
Monochrome external 0..8191 unchanged; no MMIO map changes.

### M6n1a candidate network aperture (NOT allocated)
0x6500–0x651F is currently reserved. Proposed NE2000-style 32
word-port view, one byte register per word except 16-bit data port
at offset 0x10; controller NIC byte-address space independent
of guest memory. IRQ routing/ABI extension still open; eight
existing IRQ sources already assigned. Canonical schema, decoder
and assembler symbols unchanged. Spec/atlas_ne2000_v1.md.

M6n1c3c2b1: optional standalone probe has leased internal RXE/OVW
publication; relative ISR bits 2/4, RSR clear/preserve respectively.
Frontend not yet wired to these event signals. No canonical Atlas
MMIO entry or IRQ source allocated.

M6n1c3c2b2a: opt-in writer now drives leased RXE/OVW in tested
standalone stage/writer/probe fixture. Production frontend still
default disabled. No actual Atlas address or IRQ assignment.

M6n1c3c2b2b: production local RX frontend now publishes relative
ISR.PRX/RXE/OVW and RSR with actual guest-port semantics. Candidate
Atlas aperture 0x6500..0x651F and global IRQ stay unallocated.

M6n1c4a: pure NIC-local TX descriptor and snapshot helpers only.
TPSR/TBCR are tested inputs in standalone fixture; existing CR
TXP still unsupported. No Atlas address/IRQ allocation change.

M6n1c4b1: opt-in probe-only exact byte CR=0x26 accepts valid
TPSR/TBCR when started, no active DMA or prior pending TX.
Relative CR bit2 reads pending, survives copy release and
non-STOP commands, clears on STOP/reset. No TSR/PTX/TXE
completion yet. TX disabled in actual RX frontend; no new
canonical Atlas addresses or global IRQ assignment.

M6n1c4b2: actual opt-in composed TX snapshot available through
local trusted interfaces, not an allocated Atlas address. CR
TXP remains pending after copy result release; accepted STOP
or reset-port read cancels private result. No TSR/PTX/TXE
or global IRQ allocated.

M6n1c4c1 TX-enabled standalone probe only: relative page0 read
offset 4 = TSR (0 on submit/reset, 0x01 PTX, 0x08 ABT), write
offset4 still TPSR. ISR bits1 PTX,3 TXE sticky and mask/W1C
independent; CR.TXP clears on matching completion, copy failure,
STOP/reset. 64-bit ticket strictly internal, not guest address.
No canonical Atlas MMIO/global IRQ allocation.

M6n1c4c2: actual local TX snapshot and matching completion now
drive previous relative CR.TXP/TSR/ISR.PTX/TXE semantics, no new
canonical Atlas addresses or global IRQ allocation. Ticket is
trusted local endpoint metadata, not a guest register.

M6n1d: RX/TX relative NIC ports now share one actual local register
bank and one 16 KiB NIC SRAM. No new or changed canonical Atlas
address or global IRQ assignment. Two local private 1514-byte
stages and 64-bit ticket are internal, not guest address space.

M6n2a: host-link logical envelopes have session/sequence or
session/ticket fields, length and ordered bytes. These are
transport metadata, not canonical guest addresses or a physical
HPS register map. No address or global IRQ assigned.

M6n2b1: standalone session guard uses internal 64-bit high-water
and two state bits, no allocated guest MMIO/HPS register address
or global IRQ. Three compare predicates are local contracts only.

M6n2b2a: RX bridge opcodes and 128-bit key are logical local
envelope metadata, no defined wire encoding or assigned Atlas
MMIO/HPS register address. One held last byte, no frame RAM.

M6n2b2b1 binds local RX host envelopes to actual RX-only register
and packet SRAM frontend; relative NIC ports unchanged. Session
metadata still not guest MMIO or physical HPS address allocation.

M6n2c1 TX host fence uses logical READ=0, RELEASE=1, COMPLETE=2
and exact session/ticket, 16-bit index, one held byte. Internal
transport metadata only, not a guest/HPS address allocation.

M6n2c2a no new addresses. Opt-in closed admission rejects guest
TXP command (existing port 0); trusted local cancellation of
actual pending ticket sets existing TSR.ABT (port 4 read, bit 3)
and sticky ISR.TXE (port 7, bit 3), not PTX. Separate internal
administrative handshake, no guest/HPS address reserved here.

M6n2c2b actual host TX-only local composition has unchanged
relative guest NIC ports and logical host envelopes; administrative
abort and pending ticket remain internal trusted supervisor
signals. No canonical address, IRQ assignment or physical transport.

M3w1 optional wide 720×480 RGB332 profile has no new MMIO
address. Frame length 172,800 words (345,600 bytes),
row pitch 360 words; highest legal base 0x3fd5d00.
Alternative candidate software surfaces 0x10000..0x3a2ff
and 0x40000..0x6a2ff, not simultaneously reserved with
legacy 0x10000..0x1ffff / 0x20000..0x2ffff. Sprite X/Y
use 10/9 bits and blitter size bounds 720/480 in the
wide compile-time profile. Physical board still default
legacy until timing/PLL/HDMI verified. Classic 512×256
SCREEN and KBD remain unchanged.

M3w2: no new guest/HPS addresses. Wide board host DDR
ARM/START is additionally inhibited until the pixel PLL
is qualified; lock loss clears staged capability, holds
guest and revokes through existing drain status. It does
not change bank-window capacity, allocation, or authorize
access to unreserved DDR. Legacy profile ready is tied high.

M3w3 service measurement changes no MMIO, RAM addresses, frame pitch
or production RTL. Native-line-aligned Q32 burst boundary selection is
a proposed optimization only; it must not change guest-visible words
or aperture bounds.

M5-EXCHANGE1: no new CPU or host register numbers. Read-only host media
binding uses existing HPS offsets 0x10..0x1A (writes only 0x14..0x18)
with active ATD profile and new software ROM run epoch; keyboard word
0x05 accepts allowed Hack keycodes with readback, guest KBD remains
0x6000. Native MMIO physical launcher whitelist remains unchanged.

M5-TEXT2 — experimental opt-in CPU text aperture (not allocated in
the canonical production map). `atlas16_top.TEXT854_MMIO=1` in
latched Hack+ only: 0x6080 W command (1 START, 2 COMMIT, 3 ABORT),
0x6081 R status (bits 0 ready, 1 put-ready, 2 pending, 3 reject),
0x6082 W cell word, 0x6083 R accepted count. Read CMD/DATA is zero,
reserved status/count bits zero. Default parameter zero and Classic
both isolate all four words. No host register or physical MMIO
whitelist change. Text renderer and pixel clock are separate.

M5-TEXT720-FIT: isolated diagnostic CPU uses the same experimental
0x6080..0x6083 text aperture and native shadow RAM 10000..13603,
scratch 13604..13618; 13618 stores a diagnostic completion marker.
All other experimental MMIO returns zero, no HPS/DDR/storage
or additional canonical register allocation. The diagnostic is
not the full Hack+ profile.

M5-EXCHANGE2: no new CPU/HPS addresses or activation command. The
content-addressed Linux catalogue is a host-filesystem producer only;
the existing read-only RUN-epoch service and physical whitelist remain
unchanged. A new snapshot is not a new guest media binding.

M5-API2: Atlas BASIC compiler adds no CPU/HPS register address, opcode
or SYS service. It emits the existing ATX2 16-bit words and uses the
same 64 interpreter local slots, stack and output window as AtlasPython.

M5-TEXT720-FIT-R2: no new CPU/HPS register address. One shared pixel
output register stage changes only the latency of all 27 video
signals together, not their format or guest memory map.

M5-TEXT720-FIT-R2-ACTUAL: no address changes. Only the isolated
text ROM/BRAM profile passed the actual R2 fit/STA; it provides no
physical HPS DDR address or MMIO access authorization.

M5-TEXT720-NATIVE-GRID1: independent physical grid coordinate
generator uses the existing 3,604 cell-word address space,
0..3603, and changes no MMIO or host address.

M5-TEXT720-NATIVE-FIT1: same 3,604 text cells/16-bit attributes
and same experimental CPU text MMIO 0x6080..0x6083. Font ROM
8192×12 bits internal to text renderer, no CPU/HPS address.

M5-MODE720-EXPERIMENTAL: opt-in 0x6084 W MODE (0 text, 1 graphics)
and 0x6085 R STATUS (15 capability, 2 acknowledged source,
1 reject, 0 busy; other bits zero). No production map allocation.
`atlas16_top.DISPLAY720_MMIO=0` default and Classic isolate both.
Reset returns to text; pending writes cannot overwrite in-flight
request. The existing text-bank and graphics-layout registers stay
unchanged. Native shell state 10 and RAM13623..13624 are reserved
in the experimental MODE ROM only. See Spec/atlas_display_720_v1.md.

M3p-BLITTER854: optional geometry parameter NATIVE_854 changes
only blitter width/height reset and allowed ranges to 854/480,
row pitch 427 logical words. Existing CPU register addresses,
byte order, IRQ, invalid-address and legacy profiles unchanged;
not yet enabled in the board top.

M3p-NATIVE720-SHARED: opt-in NATIVE_720P core binds experimental
0x6080..0x6085 text/mode internally (no new addresses).
0x6001 graphics layout default 1 (RGB332), exact 854×480
range base..base+204959; mode 0 or overflow yields invalid
status and no video DMA, not silent reinterpretation. Classic
screen/KBD/ISA unchanged; original 512×256 1bpp screen
uses DDR-free fixed 720p rendering at 2×. Legacy Hack+ 1bpp
and video profiles stay separately available. Native sprite
positions x10/y9 and limits 854×480; blitter reset width854,
height480, pitch427 words. No HPS physical whitelist change.

M3p-NATIVE720-AV-BOARD: no additional guest MMIO or memory
regions. Native board profile selects existing experimental
0x6080..0x6085 text/mode registers, fixed 854×480 RGB332 and
427-word stride. Existing sound registers/IRQ remain unchanged;
HDMI transport fault feeds existing audio IRQ path via a
registered event. HPS protected capability protocol unchanged.

M7a-NATIVE854-PLAN: software-only candidate exclusive native
surface ranges (logical word addresses) A=0x40000..0x7209f,
B=0x80000..0xb209f, each 204,960 words; reset scanout
0..0x3209f remains distinct. No new MMIO or physical allocation.
Do not mix prior 512/720 geometry candidate allocations.

M7a2a-NATIVE854-CLIP: proposed opt-in OS scratch 13700..13714,
not part of new MMIO. Inputs x/y/w/h/color, trusted return PC,
status, clip rectangle, relative bank and in-bank word with
byte parity; see Spec/atlas_graphics_v1.md. Current boot ROM
does not yet reserve or call this helper; no ATX heap access.

M7a2b/M7a3/M7b experimental private OS scratch (not default
boot allocation, no hardware MMIO): 13720..13740 FILL ABI,
13744..13753 presentation/retirement, 13762 trusted executor return,
13800..13959 32 five-word staged graphics commands,
13960..13969 count/seal/cursor/commit and staging temps,
13970..13973 executor loop/address temps. See graphics draft and
native geometry docs. Existing hardware bank/blitter/VGA/MODE
and IRQ addresses unmodified.

M7b2 candidate graphics bootstrap reuses 13745 (trusted return PC),
13746 (result 0/2/4/5), 13744 token, 13722 front state (3 unknown,
2 reset/scratch), 13747 quarantine and 13748..13753 bounded poll scratch.
No new hardware MMIO. The opt-in graphics ROM SYS1 reports 0x0101;
SYS3 reports 3 only for usable native ownership, otherwise 1.
SYS5/6 return 854/480 when available, else zero. SYS7..9 fail
closed on unavailable/unknown ownership. Shell RUN error 46 ATX GFX
maps interpreter/returned renderer result 7; MODE GRAPHICS rejected
on quarantined or invalid front. API1.0 normal ROM unchanged.

M7c glyph trusted RAM 14000..14004 x,y,w,h,color, 14005 return,
14006 status, 14007..14023 scratch, mask rows 14032..14047.
Mask LSB left, w/h 1..16, no application pointer. 14024 fixture
notification only. M7d desktop trusted draw return 14048, isolated
demo completion 14049 (0 running, 1 complete, ffff failure),
14050 result, opt-in shell input guard 14051 initialized zero.
Shell outcomes 47 DESKTOP OK, 48 DESKTOP ERROR - ESC. Key 140
escapes to confirmed MODE TEXT; other desktop keys ignored.
No new hardware MMIO or application SYS.

### Native monitor private RAM (optional `--monitor`)

| Decimal word(s) | Role |
|---|---|
| 14110 | Assembled instruction or input word for disassembly |
| 14111 | Success (1) or syntax/encoding error (0) |
| 14112 | Trusted internal return address |
| 14113..14119 | Parser, token and output pointer scratch |
| 14120..14131 | NUL-terminated canonical disassembled mnemonic (max. 11 chars) |
| 14132..14139 | Shell argument/hex conversion scratch |
| 14140 | Staged program valid word count (0..128); reset to zero |
| 14141..14142 | Shell mode and trusted internal buffer check return |
| 14200..14327 | Private staged program (128 words; only count-valid entries exposed) |

Existing line RAM 157/160..183 and response RAM 188/192..232 are
reused. Shell outcomes 52 ASM success, 53 DISASM success, 54 invalid
or noncanonical word, 55 usage, 56 PUT, 57 LIST, 58 CLR, 59 LEN,
60 full, 61 range/corrupt count. No new MMIO or executable mapping.

Optional `--monitor-symbols` extends the private monitor, not MMIO:

| Decimal word(s) | Role |
|---|---|
| 14143 | Valid symbol count (0..16) |
| 14144..14159 | Current tag, action, parser and patch scan scratch |
| 14464..14623 | 16 fixed 10-word entries: name length, 8 chars, value (-1 unresolved) |
| 14624..14751 | 128 fixup tags, one per staged word; zero resolved, 1..16 pending symbol index+1 |

A fixup never points to an arbitrary address: its physical RAM
address is derived from the validated staged-word index. Shell
outcomes 62 forward label, 63 defined, 64 undefined, 65 unresolved,
66 duplicate, 67 full symbol table.

SDK 0.2 adds no guest physical addresses or MMIO. Numeric printing
is inline ATX2 and reserves interpreter-local indices 61..63
only for programs using it (residue, digit and leading flag).
Programs not using decimal formatting retain all 64 local slots.
Branch operands are instruction indices, not native RAM addresses.

M6n2d4a lane IDs 0–4 and envelope operations are local transport
fields, not guest RAM addresses, HPS MMIO offsets or IRQ numbers.
No memory map changes; physical allocation follows actual
composition and CDC design review.

M6n2d4b confirms actual local lane 0/1 commands and 2/3/4
views, operation 8 passive numeric result lookup; this
transport numbering is not an HPS address or guest port.
No guest memory map change and no physical HPS mapping.

M6n2d5a opaque 183-bit request and 186-bit response mailbox
has no allocated HPS address, doorbell or guest port. Widths
are full future envelope fields, not a bus register map.

M6n2d5b binds all envelope fields to actual two-clock RTL;
packed bit ranges are documented in
`Spec/atlas_ne2000_host_cdc_frontend_v1.md`, not software
MMIO offsets. Trusted supervisor signals remain NIC-clock
local. No guest register addresses or HPS aperture assigned.

M6n2d5c changes only a control launch register and timing
candidate. No software-visible memory map, guest IRQ routing
or HPS register address assigned.

M6n2d6a isolated supervisor is a NIC-clock control interface,
not an ordinary envelope opcode or guest MMIO region. No
physical HPS address allocated; independent transport and
trusted authority must be designed and verified first.

M6n2d6b optional supervised frontend uses only local NIC-clock
control ports at this stage. No HPS register address, new guest
port or privilege mapping is established.

M6n2d6c1 independent trusted admin mailbox is a clock-crossing
interface, not an address or untrusted software-visible register.
No HPS MMIO binding or guest map allocation.

M6n2d6c2 actual three-clock profile exposes logical request/
reply ports only. No physical HPS address or new guest
MMIO allocation. Admin epoch discovery crosses the mailbox,
not a raw status bus.

M6n2d6d generic crossing inventory and review-only timing
candidate add no physical address or guest port. The three
clock objects and actual HPS mapping remain unassigned.

M5-APP2a/b test-only native application profile (decimal word
addresses; NOT simultaneously reserved in combined AtlasOS):
44 status, 131 actual size, 4096–6143 packed source,
6144–8191 validated image, 9000–9009 loader control/scratch,
9100–9149 event control/scratch, 9200–9263 stack,
10000–12111 and 12112–14223 two private state banks
(64 locals plus up to 2048 app words each).
Typed UI frame layout still to be designed; no physical
register-map change. See Spec/atlas_atx3_native_isolated.md.

M5-APP2c isolated profile supersedes M5-APP2a/b scratch addresses:
144–153 loader; 160–209 events; 256–4019 frame A; 4020–4083
stack; 4096–6143 source; 6144–8191 copied executable; 8192–10303
state A; 10304–12415 state B; 12416–16179 frame B. Frame
header 4 + 32×8 descriptors + 3504 copied text words. Pair frame
and state by one committed bank selector. This overlaps current
combined OS memory, NOT a global map or physical MMIO change.

BASIC App 0.3 uses only the existing isolated ATX3 private
state/memory: up to 52 scalar locals, four FOR bound slots
52–55, eight arithmetic/format scratch 56–63. Private memory
words 0–5 numeric formatting buffer, checked arrays then immutable
literal strings; declared total <=2048. No new physical or
combined ROM RAM mapping.

M5-APP2d1 opt-in cursor initialization temporarily reuses
14089/90 (previous x/y while invisible) and 14093 (serialized
shape return) as pointer/count/return, no new RAM/MMIO.

M5-APP3a isolated tested candidate: state work 256..2367,
image overflow 2368..2783, loader 2784..2793, event
2800..2849, stack 2850..2913, bank scratch 2914..2916;
reserved future renderer 2917..3839; sector 3840..4095,
staging 4096..6143, executable primary 14752..16383.
External banks 208/209 state, 210/211 frame. No physical
mapping release; precise profile in Spec/atlas_atx3_banked_profile.md.

M5-APP3b candidate reserves RAM 2928 return, 2929 status,
2930..2963 renderer scratch. Existing text shadow 10000..13603
and trusted flush scratch 13609..13613 unchanged. Active
committed frame bank 210/211 is read-only.

M5-APP3c candidate: exclusive bank 212 external words
0xD4000..0xD4FFF (3,604 shadow words), shell lifecycle scratch
2990..2999 and dispatch states 13/14/15.

M5-APP3d candidate font A/B banks 213/214, external words
0xD5000..0xD6FFF. Local 3000/3001 font ready/selector,
3002..3018 font load, 3020..3035 glyph ABI/metrics, 3040..3095
GUI draw/geometry scratch, 3100..3102 mode wait/hit fault.
Shell state16 bounded GUI-to-TEXT acknowledged transition.

### M6n host-only relative NE2000 register windows
The admin and ordinary packet adapters each expose six-bit **word**
offsets (not guest NE2000 ports, not a physical HPS base address).
Register controls and frozen multiword views are specified in
`Spec/atlas_ne2000_admin_mmio_v1.md` and
`Spec/atlas_ne2000_packet_mmio_v1.md`. These windows remain
unallocated in physical HPS address space until protected bridge,
lease provisioning and reset evidence are defined.

M8-BASIC-NATIVE1 uses a **test-only** local address profile 4096–4575
and 6144–8191; these addresses overlap current OS data staging and
are not reserved in the combined ROM. See the isolated exact ABI
in `Spec/atlas_basic_native_01.md`. Relocate or use an exclusive
phase/banked placement before normal runtime integration.

M8-BASIC-NATIVE2: optional combined foreground BASIC ownership:
4096..6143 verified file/line/scratch (packed file expanded first),
256..2303 immutable ASCII source, 2304..4095 compact line index,
4641..4672 structural stack, 4673..4707 shell decimal/unpack scratch,
9990..9993 published BASIC result metadata, 9994..9997 saved AFN1
ready/bank/ascent/lineheight. Reused closed-app and sector work
area only after verified read; no app/FS transaction simultaneously active; console
shadow 10000..13603 never overwritten. Static DESKTOP reinitializes
its table in 4096..6143 in exclusive phase; folded matcher copy
4708..4731 during shell dispatch. Compact cold banner uses already
cleared workspace 32..179 and zeroes it before ready. No physical
map allocation or live access.

M7-EDIT-LEX1 **test-only** ASW1 setup table 4096..6143, token
6144..6207, control/scratch 6220..6246; ASC1 theme uses first
20 table words. Overlaps BASIC/ATX staging, must not be linked or
allocated without exclusive protected setup placement. See
Spec/atlas_edit_native_setup_v1.md. No physical register allocation.

M7-EDIT-LEX2 test-only ASL1 rules6400..6499, lexer control6510..6559,
source7168..8191, classes working8192..9215 and committed9216..10239.
ASI1 rules6656..7167, plan control6560..6655; ASE1 extension table
4096..5119, filename6144..6207. Overlap normal ROM workspace and
text shadow; none allocated in normal AtlasOS until relocation
and protected immutable setup/profile ownership. No physical map.

M7-EDIT-SETUP1 isolated candidate only: banks 215/216 for ASP1 setup
A/B, metadata 3110..3120, scratch 3121..3190, stage ready/identity
3140..3145, raw load snapshot 8192..9983 (exclusive; overlaps former
lexer workspace), stage 4096..6143 and theme 6248..6267. No physical
bank allocation. Must relocate/assign all exclusive workspaces before
normal AtlasOS use. See Spec/atlas_edit_native_setup_v1.md.


M7-ROM3: trusted static text-run scene scratch 14097..14103 (pen,
baseline, count plus table pointers); records and shared glyph
metrics in exclusive staging 4096..6143. Native monitor compact
mnemonic codec uses existing private 14113..14119 and 14132..14135.
Packed shell responses and shared hexadecimal formatter reuse
157..159 and prefix cell192, all restored by ordinary output path.
No new physical register map.

M7-EDIT-SETUP2 shares ASP header/section validation; raw base3137,
trusted continuation3139. The loader stages theme at its final
6248..6267, the same as active-bank stage. Validation of the empty
document restores former committed class count/indent plan; setup
readiness remains invalidated by load. All addresses remain
isolated test-only until a separate resident mapping is qualified.

M7-EDIT-RESIDENT1 opt-in complete ROM candidate uses source256..1279,
class work1280..2303, ASW/ASP/ASE staging4096..5119 (resident max1024
words), committed classes5120..6143, ASL6144..6243, ASI6244..6755,
theme6756..6775, token6776..6839, word/extension scratch6840..6866,
setup metadata/scratch9668..9748, lexer/indent scratch9749..9904.
Directory, console shadow, committed code and font metadata
unchanged in guarded fixtures. SETUP profile loader bound to
existing verified read path; source/class binding to real editor
still pending. No new physical addresses; banks215/216 remain
candidate reservation only. See Spec/atlas_edit_native_setup_v1.md.

M7-EDIT-OPEN1 experimental reservation: external bank 217,
0xD9000..0xD9FFF (word addresses), private single-use editor seed,
first 1024 words maximum. Never a general allocator or writable
filesystem. Seed publication metadata RAM9917 (ready), 9918
(saved selector), 9919 (normalized length), 9920 (16-bit sum);
RAM9921..9925 safe packed-source unpack scratch, outside staging
4096..5119. References to old unpack 4481/4703..4707 overlapping
source are historical. Candidate only, no additional physical
DDR allocation or write approval inferred.

SDK0.10 M8-BASIC-FOR: optional record kinds 6/7 keep the
existing seven-word stride. FOR record 3/4 hold variable number
and expression start; matched NEXT 3/4 hold frozen bound/step
after entry. Scratch 4673..4687 is reused during exclusively
running interpreter, before subsequent shell formatting.
PRINT literal adds a 64-word tag list 4800..4863 in already
expanded, exclusive source-file workspace; output word 4512+i
holds a source RAM address when tag is nonzero (length+1).
RAM4688 is one interpreter scratch word. Original source
256..2303 remains read-only until successful streaming ends.
No new physical memory mapping.

SDK0.11 Writer: RAM9905 native seed identity 2 (1 = AtlasEdit);
existing command argument offset RAM9665=6 for WOPEN. RAM3095 is
foreground widget raster scratch (14-pixel Writer advance, other
apps retain 16). No new physical allocation or mapping.

M10-ROMBANK1/2 candidate instruction offsets, not data/MMIO:
PC0x0000..0x5FFF common unchanged; PC0x6000..0x7FFF maps to
PC + selected_page×0x2000, physical last 0xDFFF. Selector write
at a relative interface, fixture-only address 0x64A0 does not
allocate a canonical CPU register. Candidate RAM9998 for
D-preserving gate scratch only (source checks and modeled access
guard; not global approved reservation). Separate instruction store
does not consume or change data BANK_CTRL / 128 MiB DDR addressing.

SDK0.12 candidate-only foreground RAM: history slots 14328..14452
and 13625..13699; history/draft metadata 14170..14199; scratch
14453..14459; font pending 14460; desktop pending/origin 14461..14462;
explicit boot marker 14463. Glyph run scratch 14025..14026 in existing
candidate workspace. These are model/linked source allocations, not
new physical registers. Canonical physical map remains unchanged.

M10-ROMBANK3 logical instruction page2 (monitor): physical candidate
words 40960..49151; 2886 initialized. Common 21755/24576. Test-only
trampoline uses RAM9997; no new canonical RAM or MMIO assignment.

SDK0.13 candidate-only BASIC-exclusive data: 4864..4889 lengths
(A..Z, 0 unallocated), 4890..4895 LHS/index/return scratch,
4896..5727 arrays (26 * 32 words), 5728..5753 string pointers,
5754..5779 raw length+1 tags, 5780..5805 decoded lengths,
5806..5811 string parser scratch. This region is part of the existing
exclusive 4096..6143 staging workspace after verified source unpack;
it overlaps closed editor working/class staging, never active app
or file service. No new physical or guest-exposed register. The
decoder and BASIC language never accept caller-supplied raw RAM
addresses.

M10-ROMBANK4: opt-in logical top-only linker fixture selector 0x64A0
in existing reserved space. Default physical decoder and canonical
register map unchanged. Explicit SYSTEM clock loader ports do not
allocate an HPS address or physical pins. Noncommon IRQ and illegal
selector trap only when opt-in; data bank and flat ROM remain separate.

ATO1 is a **relative typed signal protocol**, documented in
`Spec/atlas_overlay_transport_v1.md`. Its 0x41544F31 capability word
identifies the logical protocol, not an address. The native 15-bit
instruction PC, reserved selector fixture and canonical guest I/O map
are unchanged. No HPS addresses have been assigned to ATO1; default
legacy board and actual MMIO remain unchanged.

M10-ROMBANK6 ATB1 is a **relative** 6-bit word-addressed, 32-bit slave
with defined word indices 0..35 and reserved 36..63; see
`Spec/atlas_overlay_register_bridge_v1.md`. These offsets are within
a hypothetical 256-byte local aperture only, not FPGA guest MMIO,
physical LW-HPS addresses or generated Platform Designer allocation.
Qsys and canonical addresses remain unchanged.

SDK0.14 native BASIC-exclusive slice/ASC scratch 5812..5829 extends
existing private interpreter workspace (descriptor tables unchanged).
Numeric argument temporary extent/restored return, decoded span and
raw cursor bounds are checked before updating immutable descriptors.
No physical or guest-exposed register changes.

SDK0.15 native string relation scratch 5830..5846 is private
BASIC-exclusive condition workspace, with validated literal spans
of line RAM4096..4223 consumed immediately and immutable variable
descriptors referencing source RAM256..2303. No persistent literal
descriptor or guest-exposed register added.

SDK0.16 BASIC-exclusive INPUT scratch: RAM5847 active, 5848 scalar index,
5849 validated signed word, 5850 isolated test caller only, 5851..5856 raw
ASCII, 5857 length, 5858 parse status, 5859 same-bank decimal return,
5860..5865 conversion scratch, 5866 shell phase, 5867 overflow,
5868 input pointer. Shell state155=19; RAM9664 stays owned until final
result. Public BASIC result 9990..9993 = 12,0,0,0 while waiting.

SDK0.17 optional INPUT label private RAM5869 absolute source pointer,
5870 raw length, 5871 line offset, 5872 decoded count, 5873 display
cursor, 5874 raw remaining, 5875 character scratch. No new physical
MMIO. Shell phase10 emits label before SDK16 standard question.

SDK0.18 MOD uses BASIC-exclusive RAM5876 for the original
dividend sign; final magnitude remainder remains at RAM4296,
quotient RAM4297. Internal operator token37; no external MMIO.

SDK0.19 BASIC-exclusive text INPUT scratch 5877 type, 5878
next arena word, 5879..5886 validation/encoding state. Raw
32-character buffer5900..5931, immutable encoded arena5932..6143
(212 words), resets per BASIC run. Native source256..2303 unchanged,
descriptors remain 5728/5754/5780 arrays. No new physical allocation.

SDK0.20 experimental BASIC VAL scratch 5887..5894: read cursor,
exclusive end, magnitude, sign, digit-seen, digit, double value,
raw length/quadruple value. No extra dynamic arena allocation.

SDK0.21 STR$ reuses exclusive input staging 5900..5920 during
native evaluation, then appends 1..6 words to arena 5932..6143
only when complete length fits. No extra permanent heap.

SDK0.22 concat reuses 5900..5931 for up to16 pointer/raw length
pairs; exclusive scratch 5887..5899, no concurrent VAL. Copies
validated spans into 5932..6143 arena only after complete check.

M10-ROMBANK7 async ATB1 crossing retains existing relative 64-word
window. No new canonical HPS address or guest MMIO. Device-clock
effective lease is shared by ATB1/ATO1 and external to guest registers.

SDK0.23 common instruction region 23115/24576 words;
page1 6621/8192 after CHR$, page0 5589, page2 2886, free overlay9480.
CHR$ uses existing staging and arena, no new permanent guest RAM.

## SDK 0.24 – Offline-BASIC-APP-Vorschau

Runtime 0.30 compiles the editor snapshot to ATX3 in the browser host, using identical Python-compiler semantics. TEXT/GUI/BOTH previews boot a separate actual Hack+ guest, with native ROM widgets and isolated AtlasFS; explicit ATX/IMG export never overwrites existing data. APP mode and guest batch BASIC remain distinct. SDK23 ROM and memory map unchanged. No native compiler or new physical FPGA programming file; full physical board acceptance and Quartus/HPS integration remain open. See [spec](Spec/atlas_basic_browser_app_preview_v1.md).

## M10-ROMBANK8 source-only address proposal

Relative LW offset 0x40000, 256 bytes / 64 32-bit words for the
separate `atlas_overlay_hps` ATB1 ingress. The source proposal
sits outside the checked-in Stage A bridge range. It is not a
canonical guest address or a physical MMIO mapping; all default
profiles and previous pointer mailbox addresses are unchanged.
The generated reviewer checks four expected LW/ARM maps,
absence of aliases through any other master, and the actual
word-address port. No host MMIO operation is authorized.

SDK0.25 APP fixed-capacity strings occupy only existing ATX3
app-local memory (one header + N character words, N=1..1024);
total APP memory remains 2048 words, reserved scratch 0..5 with
optional STEP slots and reserved VM locals 56..63. Numeric arrays
and literals allocated disjointly. No new MMIO or guest address
range; ROM and native batch BASIC layout unchanged.

SDK0.26 introduces no new memory or register allocation. The
existing shell response (RAM 188) and native VM result (RAM 2804)
are observed in the isolated PC guest after completion.

SDK0.27 does not allocate new guest addresses or services.
New slice validation uses existing reserved APP local scratch
56–58 only after both numeric expressions are evaluated, then
the existing shared copier. LINEEDIT uses normal app-local strings.

SDK0.28 uses existing APP formatter character words 0..5 and
reserved locals 56..63. No new memory/register allocation. Values
are signed 16-bit words and bytecode budget remains unchanged.

SDK0.29 allocates no new native RAM or services. String comparator
uses existing shared APP scratch locals 56–63 and checks
span lengths before reading compiler-owned characters.

SDK0.30 adds no guest addresses, registers or native services.
The concatenation routine consumes existing reserved scratch
locals and compiler-declared bounded string buffers only.

SDK0.31 APP MOD uses reserved local 63 for original dividend sign
and local 62 high return-token bit when MOD is compiled. Existing
serial scratch ownership and app-local bounds remain unchanged.

M6n2d10a host-side runner introduces no guest RAM or MMIO changes.
It uses the already specified relative packet register aperture.

M6n2d10b/c/d + M6n2d11a use existing relative packet/word view
registers; fixed host-side 1514-byte service and 1514-byte diagnostic
queue only. No new guest RAM, MMIO aperture or physical address.

M6n2d11b/c introduces source-side sideband tags only, no new guest
register/memory addresses or physical HPS MMIO aperture. Gate state
is control/owner identity; no additional packet RAM.

M6n2d12a source-side retained authority only; no new guest addresses,
packet SRAM or physical MMIO. Privileged grant and coherent observation
are separate synchronous sideband ports, not ordinary registers.

M6n2d12b optional privileged *relative* observer port (16 words):
word 0 probe/control, 1 snapshot status, 2–7 six little-endian
identity words, 8–15 rejected. No guest or physical HPS aperture
allocated. Snapshot is separate control/identity registers, not RAM.

M6n2d13a optional local 379x32 RX staging memory (1514 bytes rounded
to word). Not guest memory or a physical HPS aperture. High-level
relative operation port, no physical mapping.

M6n2d13b optional launch/terminal are local synchronous sideband
signals, distinct from guest NE2000 registers and stage operations.
No assigned HPS physical aperture, no additional packet RAM beyond
existing 379x32 pre-effect staging store. Existing guest ring
publication and register addresses unchanged.

M6n2d13c local TX per-byte guard envelope and supervisor sideband
are synchronous optional ports, not mapped into guest memory or
physical HPS aperture. Existing full-duplex packet and stage RAM
shapes unchanged, one optional 379x32 RX word stage.

M6n2d13d optional TX word envelope is local sideband, three full
identity tags, ticket and 9-bit word index, 32-bit data and 4-bit
byte mask. One register accumulator, no extra RAM or assigned
guest/HPS physical address. Guest NIC register/ring map unchanged.

M6n2d14a local cross-clock stage envelope uses 315-bit request and
302-bit response with independent identity/reader, not an actual
HPS address or guest register. Packet stage unchanged.

M6n2d14b optional stage CDC transports only pre-effect RX words;
the 193-bit stop-grant bundle is control evidence, not guest or
HPS address. Actual launch/terminal/TX local sidebands and all
guest registers unchanged.

M6n2d14c optional launch/terminal command envelope is local CDC
sideband, 267-bit request, 276-bit echo+status/actual result reply.
Not a mapped HPS/guest register. Existing NIC memory map unchanged.

M6n2d14d dual protected RX CDC stage/operation ports share local
authority; no physical HPS or guest address assigned. 315/302,
193 stop-grant and 267/276 bundled fields; actual registers/ring
unchanged. TX word path still local.

M6n2d14e optional TX CDC sideband: request [267:76] exact
192-bit authority, [75:12] ticket, [11:10] op, [9:1] word
index, [0] completion OK. Reply [385:118] request echo,
[117:116] status, [115] descriptor valid, [114] word fault,
[113] release ready, [112] complete ready, [111:48]
descriptor ticket, [47:37] length, [36:5] little-endian word,
[4:1] byte enable, [0] last. Data fields are zero for
non-success status. These are local bundled signals, not
guest or physical HPS addresses; existing guest map unchanged.

M6n2d14f combined optional remote sidebands preserve all
existing guest registers and SRAM map. RX stage/control 1,353
bundled bits plus TX request/response 654 = 2,007 bits;
TX run/ack/idle proof is local lifecycle, not new guest or
mapped HPS register. No fixed physical HPS address assigned.

M6n2d15a trusted grant sideband bundle [191:128] provisioned
lifetime, [127:64] monotonic lease, [63:0] session; exact 192-bit
return echo. Registered offer/commit/ACK/active/reject and peer
up synchronizers. These are privileged signals, not mapped
guest or HPS registers. No address map change.

M6n2d15b composition preserves the actual NE2000 register and
SRAM map. Grant (384 bundled crossing bits) plus three ordinary
lanes (2,007 bits) are internal CDC registers: none are new guest
MMIO or assigned HPS addresses. Physical routing remains open.

Runtime 0.39 optional native DIR filter: private 13763..13778
256-bit match bitmap, 13779..13795 decoded filename + NUL,
13796 extension-present, 13798..13799 matcher cursors;
13974..13994 validated mask + NUL, 13995 filtered flag,
13996 remaining match count, 13997/13998 bitmap pointer/bit,
13999 pending scan. Reused exclusive 238..243, 250..252, 254
trusted scratch. Directory cache 6912..9215 immutable; no
physical/MMIO allocation or on-media modification.

DOS1b test-only co-resident layout: existing directory parser/cache
20..245 and 6912..9215; fixture dispatcher 249; mode/index 250/260;
header snapshot 263..267; CRC scratch 280..290 and 32 retained words
320..351; staged result 400..416; relocated DOS1a words 1000..1088
and four records 1200..1327. Existing sector buffer 3840..4095.
These overlap real editor/app workspace; no real RAM or MMIO reservation.
Future protected external-bank metadata snapshot not yet assigned.

M6n2d15d does not alter NIC SRAM, local registers or any physical
address. Portable C carries typed fields over existing independent
stage/control/TX lanes; separate private Linux ledger format is
24 bytes, not a guest register or MMIO mapping.

DOS1c reviewed candidate only: data bank218 word offsets
0xDA000..0xDAFFF, 256 × 16 words. Actual existing name cache
6912..9215 unchanged. Proposed native kernel RAM3200..3517
between currently documented state and sector buffer:
3200..3207 dispatcher/header, 3210..3229 scratch,
3230..3246 result, 3250..3298 lease/record/selector/CRC,
3300..3388 iterator work, 3390..3517 search records.
Both fixture and relocated layout verified on native oracle;
relocated on actual CPU bank RTL. Current exact SDK32/0.39
source literal review and fourth-page capacity only; no
final global reservation/indirect write or IRQ proof.

DOS1d1 adds candidate local gate words 3521..3526: private stage/state,
staged count, saved D, saved instruction page, fixed event and BUSY.
No such direct literal in exact prior SDK32/0.39 source. Adjacent
previous DOS1c candidate 3200..3517 and private bank218 unchanged.
Still no global indirect-allocation/privilege proof. Source-only
common 23,908/24,576 words, page3 549/8,192 words; not a flash map.

DOS1d2 uses previously proposed private candidate RAM: 3203..3207
exact header snapshot; 3230..3246 result (status last); 3300..3324
private request; 3340 high-water generation; 3341..3342 mount/count;
3390..3517 four slots. Existing gate scratch 3521..3526 and
candidate external bank218 unchanged. Common 24,151/24,576 ROM
words, page3 2,800/8,192; no allocation or hardware privilege claim.

M11c Atlas C compiler-internal ATX2 local allocation: division or
remainder reserves slots 55..60 (within existing 64-word VM locals
9344..9407: RAM9399..9404), numeric output retains 61..63.
Multiply/shift-only programs retain slots 57..60. This is compiler
scratch, not a new mapped region; hardware and OS memory map unchanged.

DOS1d3a isolated candidate: private fixture request RAM3530..3539,
status/handle/length/word/valid-byte result RAM3540..3544,
slot and scratch RAM3545..3573, including saved lease/header and
selector/busy. Uses existing HAL control RAM27..42 and exclusively
owned sector buffer RAM3840..4095; does not write legacy
RAM44, 110..114, 131, 4096..6143. Candidate external data bank219
offsets0..2047 (eight sectors), WP during readback/fetch;
no actual allocation or global DMA/monitor/HPS ownership claim.

DOS1d3b private fixture-only linked candidate: file request RAM3530..3533
(op/owner/token/index); RAM3534..3539 derived internal metadata and
ARM, result 3540..3544; scratch/slot3545..3573 from DOS1d3a;
ticket3574..3577 (owner, iterator token, index, valid). Candidate
file bank219 offsets0..2047; snapshot bank218 unchanged. Common
24,310/24,576, page3 6,314/8,192 words. Actual allocation and
privileged access still require global proof.

M11d compiler-internal arrays consume 1..16 consecutive words in
the existing 64-word ATX2 local allocation. Total words, not
declaration count, obey numeric print (61), multiply/shift (57),
division/remainder (55) limits. No memory map extension.

GFX1a isolated predicate reads existing frame banks 210/211 through
selectors 0x40D2/0x40D3 with WP; offsets 0..3, used records from 4,
used payload from 260, maximum offset 3763. Fixture RAM3500..3507
must be reallocated for integration; no production memory map change.

GFX1b test-only RAM3500..3516 (3500..3507 comparator, 3508..3516
receipt and continuation) overlaps DOS1d3b proposed slots. Not a
production allocation. No new MMIO, no framebuffer mutation on reuse.

GFX1c candidate uses 3580..3596 for relocated comparator/receipt,
3597..3599 for saved instruction selector, busy and kind. Disjoint
from DOS1d3b 3530..3577 by static literal inventory of linked source;
no public or physical allocation yet. Common 24555/24576, page3
6822/8192; existing frame and pixel banks unchanged.

M11e: static allocation of one independent span per expanded call
site (parameters plus initialized scalar/array locals). A declaration
reserves its own span before nested initializer calls. Total words
remain in existing locals 0..63; numeric/arith/division private
scratch bounds unchanged. No new RAM or stack allocation.

M6n2d15e has no new hardware address or register allocation; the
host archive still receives independent typed provider callbacks.
Actual board-specific HPS address/privilege mapping remains open.

GFX1d opt-in candidate RAM3600..3602: saved instruction selector,
busy and saved D; disjoint from GFX1c and DOS scratch by linked
source inventory. Common free 496 words, monitor page2 3523
words. No new MMIO or production allocation.

GFX1e candidate RAM3603 stores the receipt's renderer identity,
cleared at cold reset, valid only with armed/in-flight receipt.
No new physical register, no change to cursor scratch 3600..3602.
Common 24082/24576, page3 6864/8192, other pages unchanged.

DOS1e candidate RAM3610..3615: active owner, local generation
high-water, fixed common continuation, saved D, lifecycle busy,
one-use validated-launch receipt. Static linked literal checks,
no global physical allocation. Common 24442/24576, page3 7528.
No new physical register or ABI.

M11f (Atlas C 0.8) early returns add no hardware/guest memory.
Each expanded call uses the existing fixed local words and operand
stack; its compiler-only branch fixup list is not resident in guest
RAM. Existing 64/61/57/55 local-word, 64-stack-word and 1020 ATX
instruction bounds are unchanged.

DOS1f0: no new RAM, MMIO or instruction-page allocation.
Common ROM 24,236/24,576, 340 free, 206 reclaimed from identical
sparse zero-store cleanup. Existing owner, file, ticket and mount
words keep addresses and semantics.

HPS-PERF1 changes no Atlas16 or HPS MMIO offsets, ROM/RAM allocation,
NIC packet SRAM or guest ABI. Only typed ordinary-RAM C field
packing/extraction is optimized; static ARM code size reduced.

M10-ROMBANK9a isolated profile, not a guest MMIO allocation:
common PC 0000–5FFF maps identically; window 6000–7FFF maps
to PC + 8192*bank (0–7 after full publication). Physical last
word 0x15FFF, count 0x16000; no change to 15-bit CPU data/PC
address space. Default last physical word remains 0xDFFF.

M10-ROMBANK9b IR2 file offsets are physical word addresses ×2,
not guest data addresses. IR2 page 5 begins word 0x10000, page
7 begins 0x14000, last word 0x15FFF. Five pages already reach a
terminal count of 0x10000. No new canonical MMIO assignment.

M10-ROMBANK9c ATO2 is a typed logical capability only, not a
register address. Physical requests 0x00000–0x15FFF,
exact count up to 0x16000. SHA bit length up to 0x160000;
word and echo still 16 bits. ATB1 and guest MMIO unchanged.

M10-ROMBANK9d: host profile 8 validates 17-bit physical address and
count without truncating; physical address 0..90111, terminal count
90112. This changes neither guest addresses nor physical HPS map.

DOS1f1 allocates no new guest words, registers or ROM sectors.
Native fixture lease RAM3254 remains disarmed. Emulator
generation/receipt are host objects and never guest addresses.

GFX2a is isolated: test-only RAM12000..12015 for the masked-word
helper, not reserved or linked in AtlasOS. The existing surface A
0x40000..0x7209f and B 0x80000..0xb209f ranges are unchanged.
Per-surface packed underlay needs at most 64 masked words each;
native allocation and lifetime audit remain open.

ERR1 keeps shell RAM188 status and native BASIC 9990..9993 result
fields. Same bounded queue RAM192..232 and existing formatter
scratch; no new RAM, MMIO or SYS. Test-only candidate page1 expands
6621→7256 words, common remains 24236/24576. Future persistent
diagnostic receipt needs audited allocation plus lifecycle invalidation.

DOS1f2 only observes the existing native header RAM45..49,
entry pointer RAM86, query 123/115..122, result 110..114,
cache/count/pointer RAM6912..9215/245/244 and shell state;
no guest memory writes added. RAM3254 and 3521 remain disarmed,
bank218 is not populated by this host evidence candidate.

GFX2b test-only RAM12000..12095 (status, scratch and 64-word underlay)
overlaps actual text memory and MUST NOT be linked unchanged. Existing
clip scratch 13700..13714 and surface locations are unchanged. Candidate
phase-local 3616..3839 overlaps BASIC index 2304..4095; no production
reservation until lifetime and all indirect accesses are audited.

Atlas C 0.9 shared lowering uses the existing 64-word ATX-local
address space only; one additional local word per distinct helper holds
the return-site ID, not an address. Parameters and all initialized
array/local slots remain disjoint. Existing numeric/arith/division
scratch reservations and 64-word VM operand stack are unchanged.

HDL-NAME1 renames four internal instances only; no register map, payload,
CPU-visible address, MMIO or overlay ROM layout changes.

ATB2 logical relative register aperture only, 64 words/256 bytes, not
assigned physical HPS address or guest MMIO. Word 5 written count17,
word 15 verified count17, word 19 address17, word 36 data16; CTL page
count4; status page count [16:13], fault17, pending18. ATB1 unchanged.
Full exact map: Spec/atlas_overlay_register_bridge_v2.md.

DOS1f3 candidate only: RAM3250–3253 generation, RAM3254=2 stage-only
(marker1 is not issued); RAM3521=1 capturing, 3 pending (not ready2).
Bank218 holds 16 words per index (14 metadata/extent words, 2 CRC32
words bound to generation and index). Native mounted/count remain
unpublished. Ordinary SDK32 mapping unchanged.

ROMBANK9f changes no address map. ATB2 host reads separate 17-bit
written/verified counters at relative words 5/15; address at word19,
instruction word36; requires mask0x1fff. Absolute HPS map unassigned.

ERR2a: unchanged 4-bank ERR1 ROM and guest RAM map. Existing RAM187/188
and committed BASIC RAM9990–9993 are observed only at pinned native
boundaries; no extra guest RAM, MMIO or raw trace. Receipt objects live
only in the trusted functional host. Native protected allocation open.

DOS1f4a candidate only: RAM3254 marker3 = one-use check request,
marker4 = consumed; RAM3521 state4 = checked, not ready2. RAM3341/3342
still zero; native private readers still require legacy valid1/ready2
and therefore reject. Event9 uses existing bank gate scratch; no added
guest allocation or physical map assignment. SDK32 unchanged.

ROMBANK9g adds no canonical address or board MMIO assignment. The
existing relative 6-word-address-bit / 32-data-bit viewport still
carries ATB2's split 17-bit counts/address and independent 16-bit word
through the same 44-bit CDC envelope. Absolute HPS mapping remains
unassigned for ATB2; old default QSF source inventory restored.

ROMBANK9h logical IR2 candidate: 24,576-word common + eight 8,192-word
physical banks (90,112 words/176 KiB), unchanged 32-KiW guest address
view. Cold DOS preflight and its private CRC now reside in bank4;
state/marker RAM3254/3521 and protected data bank218 unchanged.
Bank5–7 reserved; no new RAM, MMIO or physical placement allocation.

### Isolated DOS1f4b1 IR2 test profile

No additional RAM allocation. RAM3250–3253 are the provider's live
lease words; RAM3254 marker5 explicitly requests a one-use post-LOOKUP
recheck; saved generation at RAM3255–3258 remains read-only in this
transition. RAM3521 state0/3522 count0 after native lookup revocation;
count is derived from RAM245/47, then marker4/state4 on complete
checked return. RAM3525 event10 is private; state2/marker1 are never
published. Bank218 protected data read only, bank4 cold code. Existing
default IR1 and previous IR2 candidate allocations unchanged.

GFX2c isolated IR2 capture-only: RAM3616..3647 relocated strip scratch,
3648..3711 and 3712..3775 fixed A/B masked buffers, 3776..3791 and
3792..3807 metadata, 3808 pending1/2 or prepared3/4, 3809 serial,
3810..3812 gate saved selector/busy/kind. No permanent reservation:
actual 251-line BASIC index overwrites all 224 words and earlier DOS
scratch (RAM3277=834, 3598=185, 3614=5); next legacy LOOKUP fail-stops.
No capture/repair authority in BASIC or shell; fix foreground lifetime
before combined integration. Old text-shadow fixture RAM12000..12095
not linked, no new physical address or guest ABI.

BASIC1PHASE (isolated IR1 and combined GFX2c IR2): RAM9926 exclusive
marker (0/1); 9927..9929 exact unsigned high-water copies for
RAM3340/3546/3611; 9930..9932 complements; 9933 bounded sweep pointer.
Acquire before index overlap, persist through INPUT, release only terminal:
clear RAM3839..3200, restore counters, clear copies and pointer, marker0
last. No change to full BASIC index RAM2304..4095 or public ABI.

M11h changes no addresses, locals or scratch reservations: shared
call-frame token and parameters keep their exact previous layout,
and the direct return branch uses only the existing operand stack.
No ROM/FPGA resource change.

DOS1f4b1-PHASE uses the same exclusive RAM9926..9933 guard and backup
as BASIC1PHASE. Only during acquisition, zero live RAM3250..3254 and
3523..3526 are checked before accepting inert RAM3521=4 / RAM3522=n
with RAM47=RAM245=n<=256; otherwise only both zero are admitted.
During phase1 RAM3200..3839 are exclusively BASIC line-index data, not
DOS proof, handle or owner fields. The terminal sweep restores only
RAM3340,3546,3611 high-water values and withdraws phase last. No new
MMIO addresses or ABI.

DOS1f4b2a is host-only, introduces no guest fields. The exact file
payload uses existing RAM4096..6143 staging (8 sectors maximum), then
ATX3 image copy RAM14752..16383 (1,632 words) and RAM2368..2783 (up to
416 further words). Host receipt verifies the actual word operations
and live owner RAM3610/3611, not a guest-controlled pointer; native
STATE4 remains inert and marker/lease zero. BASIC phase and owner
scratch constraints remain unchanged.

DOS1f4b2b explicit candidate adds RAM3527 authorized owner, RAM3528
request owner, RAM3529 authorized mode (private gap between DOS gate
control and file fields). Marker6 is bounded one-use native publication
request; marker1/state2 only after actual cold event11 owner/CRC checks
and status-last publication. Count/mounted and selector rules retained;
AUTH fields clear on owner teardown/failure and must be zero before
BASIC exclusive entry. The existing terminal clear 3200..3839 covers
all new fields. No new MMIO or public ABI.

ROMBANK9i explicit candidate reuses RAM3523..3526 only with exclusive
BUSY=2 (cold message gate; DOS uses 1). 3523 fixed ordinal temporarily,
then final D; 3524 original instruction selector 0..3; 3525 fixed message
ordinal 1..29; 3526 BUSY. Prior phase/ownership guards remain, no new
RAM or MMIO address, selector fixture 25760 unchanged. Message stores
limited to RAM158,159,188,193..224,3615,9917; original shared renderer
does not move. This is a private trusted-code fixture, not user-writeable
dispatch parameters or a finalized hardware allocation.

CODE1 research fixtures use local test-only register windows,
not allocations in the Atlas16 memory map. No new production
register, ISA, RAM reservation or ABI is assigned.

CODE2a isolated optional CRC fixture proposes 0x6600..0x6607,
inside canonical reserved 0x6487..0x6FFF and separate from
earlier proposed NE2000 range. No production address allocated.
Never use the earlier research 0x7Fxx test addresses for real
MMIO: they belong to the bank window.

CODE2b actual top opt-in test aperture 0x6600..0x6607, default
disabled; collision with any optional overlay selector in that
range fails closed when enabled. Canonical word map remains
reserved, no released address allocation, ISA or public ABI.

AES1a fixture-only placement: local RAM32–120 request, 121–125 lifecycle,
126–139 scratch, 140 private chrome flag, 141–152 installer/result/scratch/
receipt, 512–875 staged frame. Not free in the combined ROM; allocate
and verify before any link. No new peripheral/MMIO allocation. Existing
frame banks 210/211 only in isolated inactive-bank ownership fixture;
no change to canonical reservations or authorization.

AES1b explicit modal candidate phase-local RAM3616–3736 maps old AES1a
32–152 request/control/receipt (121 words); 3737–3772 max36 header and
record words; 3773–3829 max57 text words; 3830–3839 trusted modal gate,
owner, original selectors/front, key rearm/snapshot. This overlaps BASIC
line index but only while no BASIC or private DOS/HAL/gate authority;
existing BASIC terminal sweep clears it. GFX2c capture-only profile not
combined. Actual instruction page5 is 2,063 words; common 24,555/24,576;
no canonical MMIO change. Existing inactive frame bank only, no app buffer
or permanent additional RAM reservation.

ROMBANK9j/AES1c explicit private IR2 test profile: RAM3523..3526 existing
DOS/cold gate scratch also used with BUSY=3 (scene page6), BUSY=4 (desktop
alert page7) strictly exclusive; 3524 original selector, common restore
readback, no new selector mapping. Old scene staging RAM4096..5435 and
14097 pointer unchanged. RAM14104..14109 new private desktop-only phase
(0 idle,1 drawing,2 visible,3 restoring), app ID (1 Editor,2 Writer,3 Calc,
4 Terminal), reason (1 missing,2 read/load,3 placeholder), original front,
key arm, reserved; clear at boot and normal close. Literal audit of prior
resident sources finds no preexisting references; no public ABI. Existing
RAM14461 pending launch and 14462 origin reused with private 14462=2
pre-mode file-read marker; pending6 resumes verified file staging after
TEXT ACK. No mutation of actual disk or new FPGA MMIO.

AES1d RAM14109 (previous reserved desktop alert word) becomes trusted
app ordinal 1..3 during the direct GUI origin lifetime; cleared on desktop
entry / modal close. RAM14462 origin1, verified pre-mode staging retained;
14461 clearing before direct GUI admission. No new public ABI/MMIO. Static
scene data RAM4096..5422 (end-exclusive 5423), command stream end4666;
menu logical hit [344,454)×[0,26), event11. Existing source selection MMIO
0x6084, acknowledged status 0x6085. Only explicit desktop menu requests 0.

BOOTMODE1 candidate: boot marker RAM14463 values 23130 TEXT+automount, 23131
DESKTOP+automount, 23132 manual DESKTOP, zero manual TEXT. RAM14109/14105
temporary preference/notice before desktop entry, staged file data 4096,
private selector9 and pending launch values5/7/8. No new public ABI/MMIO.

ROMBANK9k reuses gate scratch RAM3523..3526, BUSY=5 and EVENT=1/2/3 for
cold setup/parser/notice only. No additional RAM or MMIO. Original selector
restored and checked before common continuation. A denied pre-entry
request may retain EVENT but never acquire BUSY or access the file.

AES2a isolated-only fixture RAM32..40 request,41..59 output,60 last handle,
61 active handle,80..99 scratch,100 chrome status,101..109 chrome scratch,
512..575 four 16-word Window descriptors. These are NOT allocated combined
ROM RAM; private ownership and banked integration are required. No new MMIO.

AES2b private fixture additions: request62/63 minima, capture64..79
(active, handle, owner, revision, kind, initial x/y, original xywh,
preview xywh, 14-bit sequence), request110 sample, scratch111..119,
outline status121/scratch122..126. Window row words14/15 minimum geometry.
Old AES2a exact source and fixture unchanged. All addresses are isolated,
not combined RAM reservations or public MMIO. Need protected data-bank
transport or audited local allocation before real app linkage.

AES2c isolated transport fixture RAM148 ready state,149 active A/B,
150..161 adapter scratch/private status. Candidate external data banks
220/221 offsets0..63 records,64 last handle,65 active handle,66 sum16
check. Current local fixture table and capture retain separate lifetimes;
must allocate/protect real combined scratch. No physical reservation,
new public SYS or register allocation.

AES2d real Calc envelope uses existing private GUI record/scratch RAM
3051..3060, rendering 13700..14047, trusted origin14109, direct launch
14462, app kind9905, modal phases3706/3724. No new RAM reservation,
data bank or MMIO. Private sentinel 32767 denied as Calc app button
ID, reserved only for confirmed native close path. Shared table still
requires audited allocation and gate.

DOS2b does not allocate guest RAM, MMIO or SYS numbers. Host reference
bounds one staged file to 4 MiB, chunk 512 bytes, 32-bit monotone local
grant/transaction IDs. Exact immutable current and staging receipts;
future native transport requires authenticated boot epoch and owner.

DOS2c/d logical wire records only: AFW1 564 bytes (282 LE 16-bit words)
and AFR1 124 bytes (62 words), no assigned guest/MMIO or physical
HPS address. Candidate private 282x16 synchronous RAM, one read and
one write port under exclusive state ownership, reused for reply; 4512
bits, 234 other generic register bits. Boot/lease native authority
must be independently qualified. No new ROM instructions or address
allocation this cycle.

DOS2e–g isolated diagnostic **not assigned** aperture 0x66c0..0x66c7:
command/status/put/fetch/data/count; no changes to canonical map or
production decoder. Test-only RAM request4096..4377, reply4380..4441,
scratch4500..4512; future ROM linkage must audit exclusive phase-owned
scratch and bank placement. Generic 4512-bit RAM +253 other register
bits for flattened endpoint; native probe180 or software-checked444
ROM words, no actual FPGA fit or public SYS allocation.

DOS2h–j does not allocate a production MMIO address, native ROM bank or
guest scratch. AEJ1 is a 440-byte little-endian host journal record, not
guest RAM; bounded native backend uses host buffers (up to three 16 MiB
image buffers plus 4 MiB payload). Host memory budget is not FPGA LUTs.

DOS2k alternate cold-owner profile ONLY: BUSY=6/EVENT=12 uses existing
3523..3526; descriptor3616..3639 (BASIC phase excluded), request4096..4377,
reply4380..4441, scratch4500..4519 and payload4736..4991 use foreground
staging. All are candidate-only, no production allocation or raw pointer;
later modal/desktop candidate profiles rejected due overlapping scope.
Bank5 2,094/8,192 initialized words, common24,412/24,576. No new physical
MMIO decode; diagnostic aperture 0x66c0..7 remains unassigned.

DOS2l isolated reflected CRC fixture aperture 0x66c8..0x66cf, not
assigned; capability 0xc3f2, CTRL, packed STATUS, DATA, result low/high.
Old 0x6600 normal metadata CRC and 0x66c0 file-transfer fixture remain
unchanged. Reuses DOS2k scratch4500..4508, leaves CHUNK end4514/15
intact; optional bank5 2,335 initialized words, +241; common
24,412/24,576 unchanged, 81,920 other instruction words byte-identical.
No new production RAM/map/privilege.

DOS2m host-only supervisor introduces no CPU map, ROM word, RAM
allocation or HPS physical address. Prior candidate apertures
remain isolated; the future real HPS adapter must allocate and
qualify its coherent status/command bridge separately.

DOS2n relative HPS AFSM register window (word offset 0..27,
unallocated physical address). CAP0, STATUS1, NEXT2, MASK3;
stage8..15, GO16, exact ACK17, STOP18, CLR19; frozen reply20..27.
See Spec/atlasfs_hps_bridge_v1.md for bitfields. No change to
guest memory or assigned HPS physical map; actual Qsys/CDC
timing/owner and boot integration remain separate.

DOS2o AFSB relative HPS window 0..172 word offsets, unallocated.
Same 0..27 control/snapshot as AFSM; 28 capture count, 29 reply
count, 32..172 sequential capture reads and32..62 packed reply
writes in exact phase. No new guest ROM/RAM/MMIO address.

DOS2p opt-in fixture only: existing private RAM4501 resume budget;
4500 bounded sample scratch; 4510/4511 start low/high, 4512/4513 current
low/high. Existing IRQ timer words 21/22 are read only by candidate;
the existing precise timer ISR updates them. No public ABI assigned.

DOS2q opt-in: existing phase-local scratch 4506/4507 holds last coherent
tick low/high while waiting; 4508 counts consecutive stale wakeups.
No new physical register allocation. Exact ROM pending PC comes from
linked labels; the experimental hold gate has no public MMIO.

DOS2r opt-in loader phase: shared gate3526=7, event3525=13,
3524 saved page, 3523 one's-complement saved page (only during that
exclusive phase). No new MMIO or app-visible raw buffer. Bank6 holds
the relocated protected cold loader; common 24445/24576 words.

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

### DOS2au address status
No addresses or register bits allocated. The isolated stream has only
direct synchronous RTL signals; no guest MMIO, DMA descriptor, interrupt,
or implied access authority. Existing file and overlay maps unchanged.

### DOS2av actual generated relative map
AFSB 0x40400/1024 bytes, AFGE 0x40800/128 bytes, AFSM 0x40880/128 bytes
checked in the actual owner-generated SOPCINFO and top HDL. 36 native
AXI wires, native DDR 256 bits. No new map, no physical access grant.

DOS2az test-only document serializer uses the existing local ATX3 work
layout 256/257 (length/caret), 320..1343 ASCII words. Fixture trusted
freeze/version words 3732..3734, snapshot marker/metadata 3738..3744,
private scratch 3745..3752 and packed output 5500..6011. Not reserved
in a combined ROM; global phase/indirect access and trusted caller
proof needed before allocation. No new mapped hardware or external bank.

DOS2ba test-only request 3735=1 at successful native YIELD; 0 or 2 does
not enter capture. No production allocation: 3732..3752 overlaps AES1b
modal 3616..3772 and 5500..6011 remains inside loader/BASIC staging.

DOS2bb isolated cold candidate adds fixture scratch 3753 saved selector,
3754 expected selector and 3755 attempted selection. Source is the active
state bank 208/209 at protected window offsets 0, 1, 64..1087, no local
work-copy dependency. No new production allocation; modal overlap remains.

DOS2bc private C provider accepts offsets 0 and 256 of one fixed 512-word
snapshot slot; no raw guest/physical address, no production allocation.
Native metadata/foreground staging overlap and lifetime proof remain open.

DOS2bd test-only cold gate temporary 3760..3763 = result, owner,
mode, bank; clear before fixed return, no persistent grant. Code proof
reads fixed primary loaded image RAM14752..16231 (1,480 words), no RAM
writes within verifier. No new production allocations, modal conflict
remains. Explicit linked common 24,314, page6 7,389 words.

DOS2be opt-in native gate BUSY10/event22 spans pages6/5; counter
3764..3766 (low/high/owner), fixture ACK3767..3770, poll3771..3772.
Existing phase-local freeze/version 3732..3734, snapshot 3738..3755 and
5500..6011 retained only under cold gate until verified release or
fail-stop. No modal co-link or public physical map. Common 24,436,
page5 4,130, page6 7,551 words in explicit candidate.

DOS2bf host-only capture protocol uses existing fixed AFSB frame sizes
564/124, not a new mapped region or direct CPU-local RAM read. New native
sender and physical role/version witness still to be assigned and checked.

DOS2bg private opt-in words 3773..3806 carry native wire staging only
under BUSY10/event22. DOS2bh/bi use read-only retired-signal witness
and a private source-only coherent query interface, not a mapped region
or a public guest register. No address or physical pin is assigned;
the actual R4 map/ROM remains unchanged.

DOS2bj private relative ADW1 HPS word interface has capability 0,
status 1, nonce GO 2, echo 3, sample 4..14, exact ACK 15. No absolute
address, no CPU guest register, and no authority/sector/payload word.
R4/R5 physical memory map and constraints are untouched.

DOS2bm adds no guest-visible addresses, new IRQs or physical mappings:
the save coordinator runs in the trusted host service and calls
the existing durable FWR locally. ADW1 remains relative and read-only
with respect to source/authority. R6 board reset qualification changes
neither pins nor architectural address/decode/clock assignments.

### Opt-in WNS1 relative AFSB capability (source-only)
In the ADW1-integration candidate, AFSB relative **word 30** returns
0x31534e57 (WNS1) if the privileged host port is accessible and
WITNESS_SNAP is enabled. Otherwise zero. No guest address or new HPS
physical base assigned; R8 does not contain this capability.

Proposed (unmapped) ADW1 HPS-only relative byte range 0x40900–0x4097F:
32 words, separate 5-bit word-indexed window. Actual R8 generated
metadata collision check covers four views; not a new qualified
physical map. No guest address or external pin is assigned.

AFSM v4 source-only relative admin extension: word 20 CFG4 marker,
word 21 configuration-lifetime status, word 22 protected ARM4
one-shot write (reads zero). Existing AFSM v1–3 reserved word behavior
unchanged. No additional physical aperture, Qsys IP or guest address
assigned; current actual v3 kernel does not admit v4.

QMR2: exact canonical 160-byte source-generation map with distinct
v4 identity/inventory digest, same five relative apertures as QMR1.
The protected kernel now accepts only its explicit, digest-pinned
profile. Word 22 remains private; no userspace access exception or
new guest address mapping. Actual fitted addresses/boot handoff
remain unqualified.
- DOS2aj2s–x FAT32 preflight, catalog, snapshot and import are HPS software only. No new MMIO, native address, ROM bank or guest RAM allocation; existing AFW1 logical 512-byte chunks unchanged. HPS private candidate memory <=4 MiB per full capture plus existing transaction buffers (not guest RAM), no external disk pathname in native frames.
- Linked AFSM5 kernel proof changes no CPU address ranges, QMR apertures or ROM banks; the same source-only five-window QMR3 map must still be verified against actual generated hardware.

2027-01-01 opt-in protected direct GUI and per-app errors: RAM14104 existing modal phase, 14105 fixed title ordinal, 14106 fixed reason ordinal, 14109 direct-launch origin ordinal; all checked and cold-cleared, no public SYS or hardware aperture. Static scene table 4096..5687 bounded, existing exclusive stage retained. Common ROM 23,746/24,576, page7 6,950/8,192. Physical cold-clear candidate changes only early RAM16–16383 clear limit and earlier emulator-marker denial; no new MMIO or DDR ownership. Writer optimized tail damage remains an isolated plan; no new bank assigned because old RAM3616–3839 overlaps live protected DOS/document state.

2027-01-01 Writer damage storage proposal (not allocated): external bank222 = 0xDE000..0xDEFFF. Candidate 32-word header + three 56-word text slots + exact 2003-word font snapshot + 512×3-word packed damage operations = 3739 words, 357 reserved. Known fixed logical intervals and observed Editor/Writer/Calc paths do not collide, but generic BANK_CTRL exposes this bank and write-protect can be cleared by software. Therefore neither the bank nor the format is an authority boundary or ready for physical use. See Spec/atlas_writer_damage_packet_v1.json.

- 2027-01-01 DOS2aj3h: pure C canonical 512-byte MBR/partition evidence check independently matches the Python R9 data layout, all four measured partition start/count and parent/device IDs, sector geometry and disk sequence. x86 and emulated Cortex-A9 outputs identical (512 one-bit mutations, 36 identity/geometry refusals, aligned tail, 5 compiling weakening mutations; SHA-256 3d90b714075f19d0e66a0c799c8d2466eaf2ca19600f5ca7c400514fe7877f45). Existing 3 planner groups and live scope host test pass. Synthetic evidence only; actual privileged boot descriptor/sysfs capture and recheck still required; no physical media or mount authority. See Spec/atlas_sd_layout_evidence_v1.md.

- 2027-01-01 DOS2aj3i: actual generic Cortex-A9 Linux 6.12.117 VM with three read-only sparse 128GB-class regular-file layouts, two identical and one altered MBR. Live descriptor check duplicates read-only FD, confirms block device major/minor, diskseq, sector size and capacity, raw MBR + canonical complete kernel inventory twice; actual matching internal/exchange partition IDs pass, wrong identical disk, wrong sequence/device, partition/regular/invalid descriptors and altered MBR refused. All three boot prefixes unchanged; 2 compiling VM mutants rejected. Existing whole-device 26 groups/12 mutations, unmounted 185 and privileged unmount 17 groups pass. Target Linux 5.15.1 source contains diskseq ioctl/sysfs, no target execution claimed. Independent actual boot source binding, provisioning and mount admission remain open; no physical media accessed. See Spec/atlas_sd_layout_evidence_v1.md.

- 2027-01-02 UTC / 2027-01-01 Natal: approved physical R9 Seed5 isolated trial passed. Exact 70,254,592-byte start prefix read back after bounded FAT/A2-only update (MBR and remaining card unchanged); target boot reports 1 GiB DDR3 and SDXC p1/p2. CONF_DONE first poll/DCLK/USER rc0; two config guards, image witness1. GP 3 challenge responses result0 flags 0x0006fb each, 47 safe snapshots / total 165 raw reset rows; independent UART replay 0 issues, no protocol fault, both file domains remain reset and several quiescent flags false, no bridge/provider/DDR access. Raw private log SHA-256 119d7146002ee3939379bf90cc0f6a1d09f63b04d69023b984c361d84a662d18; public redacted observation Spec/atlas_r9_gp_physical_observation_v1.json. Observer-reported power cycle only, parser cold_power_proven false. Next: separately qualified bounded HPS transition; full RC1 still open.

- 2027-01-02 R9 continuity follow-on: experimental GP epoch policy preserves unmodified physically tested fresh observer, accepts exact 0x6fb held profile, verifies prior ack and 3 fresh alternating challenges on each continuation with same callback/context and 47 guarded callbacks. 104 x86/emulated Cortex-A9 groups identical SHA-256 1dfdb799c20f87601d0af34b422197aad7e5abf4907c55175f4d4bcd95034857; all 23 status-bit changes per initial/continued profile, six compiling weaknesses, original 61 fresh protocol tests pass. Sticky failure, no automatic retry, no bridge/window/provider authority. Target scope integration and actual full drain remain unqualified. See Spec/atlas_r9_gp_continuity_v1.md.

- 2027-01-02 proposed R10 one-shot LW-only control diagnostic policy (no aperture mappings/read/write, DDR/full H2F/F2H never enabled): independent 8-prerequisite check around 4 fresh held GP epochs and exactly simulated open/close; 795 x86/emulated A9 groups, 195 independent observations, 188 GP callbacks, paired SHA-256 1caab79da4f20ff04c5f488837ddf8ceef0b11959975fb1ecc400c679546afa4, six compiling weaknesses rejected. Existing full R8 transition policy tests unchanged. Sticky fence, no retry/unsafe forced close; actual boot-source/owner/no-other-master/no-aperture/empty-LW prerequisites remain unqualified. No physical operation or target release. See Spec/atlas_r10_lw_control_diagnostic_v1.md.

- 2027-01-02 R10 source-only candidate DTB derived from exact R9 (15 optional active nodes disabled including AMBA DMA/MMC/USB/Ethernet, original reserve map and disabled providers preserved), SHA-256 4efb9809857307f2136c5d4e9e15ca6ab2e545c6cf953cdf405454e0d47e87a2; exact compiled tree check + 12 mutants pass. Actual ARM kernel adapter/epoch/policy/owner/image objects compile using pinned R9 5.15.1 headers; explicit opt-in object SHA-256 309f12988ba457e5a33851448a4beab9fae4d1538b8f5b70cdce354784fc9aa1, disassembly single bridge[0] enable/disable calls, no aperture/load/provider. Default stub inert. Runtime marker and disabled-node checks, owner/image hold prevents ordinary release or full transition on uncertain diagnostic. Existing 795 groups / 6 mutations pass unchanged. Independent boot qualification issuer, actual alternate-master/empty-LW/no-aperture proof and linked candidate remain open. No physical effect. See Spec/atlas_r10_lw_control_diagnostic_v1.md.

- 2027-01-02 R10 independent source audit: exact U-Boot final SD/MMC read clears historical DMA_EN but may retain IDMAC enable indicators; DTB disable alone not physical master idle. Official Altera RC11 register archive SHA afc6f8802107a525a66db29771c22844943eee29018efca4e343369aefed0805 privately checked for 42 fields and exact PERMODRST mask 0x1040001f. Pure stable MMC idle classifier distinguishes internal DMA enabled vs disabled; separate raw peripheral-reset evidence excludes SDR/UART/watchdog/timer effects, all 8 DMAIF and bridge reset bits and ports zero. 72 native x86/emulated A9 groups identical SHA b0e7857befe97a2327f0e305d7cd3350aa73b40d50e02ff0b21e872b85571aac; six compiling mutations rejected. ETR/DAP/MPU and actual controller idle/reset/alternate-master proof still open; no registers accessed or reset. See Spec/atlas_r10_master_idle_v1.md.

- 2027-01-02 user-requested Hack Classic audit: exact fitted R9 Seed5 GP binding, R8 source kit, post-fit source verification show INSTRUCTION_OVERLAY=1 deliberately gates CPU reset on !hack_plus, disconnects legacy flat ROM writes and resets typed HID in Classic. Classic CPU and 720p scanout source present/unchanged, but integrated R9 Legacy is NOT runnable. Fresh reference 12, CPU 41,155 x2, RAM/Screen/KBD 73,769, sync classic frame 864,581, normal/stallable fetch 677/1,726, 3 generic mode tests 285,718/285,714/285,718, native 720p Classic scanout 3,712,503 checks all passed. Separate required integrated SW0 Classic protected loader/keyboard/flat execution and physical acceptance before full 1.0; R9/R10 diagnostic preserved. See Spec/atlas_classic_mode_rc1_gate_v1.md.

- 2027-01-02 Classic release correction first RTL step: default-off ALLOW_CLASSIC_FLAT opt-in reuses exact 32,768-word physical page0/common overlay, mode-bound verified publication and blocked/revoked mode changes, no duplicate ROM or extension IRQ/bank side effects. Actual original Hack CPU fixture 98,356 checks / 13 retirements including high PC, KBD-to-SCREEN, RAM marker and PC wrap. Six compiling mutants rejected. Opt-in Hack+ eight-page + IRQ actual CPU 270,568 checks/105 retires pass; prior four-bank 762,205 and eight-bank 1,990,788/270,568 checks unchanged. Full preceding generic Hack RTL regression exit 0. Still no fitted board opt-in/protected Classic host loader/typed keyboard or hardware mode qualification. See Spec/atlas_classic_mode_rc1_gate_v1.md.

Classic offline instruction image comprises precisely 0x0000–
0x7fff 16-bit words, little-endian serialized, zero padding.
Separate instruction space; no change to data RAM/Screen/KBD map.

AOW3 private HPS witness uses relative word indices 0–17 only, no physical
or guest mapping. Capability 0x33574f41; query nonce at 2, echo at 3, held
sample 4–16, acknowledgment 17. Exact ROM/epoch/owner-bound and independently
drained; never a file operation or grant in itself.

AOI1 experimental relative HPS-only notice window (not physical mapping):
cap 0=0x31494f41, status 1, nonce GO 2, serial staging 3, echo 4,
coherent 210-bit sample words 5–11, transport-only ACK 12.
No file commands or CPU notice acknowledgment.

OfficeDialog1 104-word private page fixture RAM3616..3719,
expected serial/first/profile 3720..3723, validator/renderer state
3724..3731. Gate16/event32 tested only as exclusive injected modal
fixture; overlaps existing file control/capture and cannot coexist
with file authority. Scrub/readback before releasing. No new MMIO
or production RAM allocation. Common ROM 24,546; page0 8,191.

ADP1 is a private source-only relative HPS seven-word window (see
Spec/atlas_office_dialog_page_transport_v1.md). No address allocation; no
guest-visible registers or deployed ABI change.

ADPC1 cold test fixture uses CPU word offsets 0x66e0..0x66e3 only inside
the isolated co-sim. They are NOT allocated in the canonical top. Native
page RAM 3616..3719; expected metadata 3720..3723 remains independent
fixture input, scratch 3725..3728, existing parser scratch through 3731.

ADPH1 candidate **fixture only** CPU word offsets 0x66e4..0x66e8:
STATUS, SERIAL_LO, SERIAL_HI, FIRST, PROFILE (read-only metadata).
Native RAM 3720..3723 holds independently delivered expected metadata;
3728..3729 bounded wait counters. No canonical address allocation.

AOR1 candidate relative HPS-only window (not a canonical physical
allocation), 32-bit words: CAP0 STATUS1 GO2 ECHO3 sample4..11 ACK12.
Payload 236 bits + 20 reserved zero, denied payload zero. ACK only
transport consumption; no native guest address or storage authority.

AOD1 adds no guest address or physical MMIO assignment. It is a
trusted host dispatcher between the private result/catalog binder
and previously defined AFSB OPEN route. AOW3 relative register
layout unchanged; explicit exact source-only ADPH1 witness pin.

AOD2 is an optional same-CPU simulation only. No production address
changes; the test applies and withdraws only the explicitly identified
synthetic native grant words from the existing isolated cold receiver
(3521, 3527, 3529, 3254, 3341). Existing private AFSB, echo and AOW3
relative fixture offsets remain unchanged.

AOL1 isolated fixture-only CPU word 26345 (0x66e9): read-only typed
OPEN scheduler status, 1 only on the independently admitted exact
retirement. No guest write or canonical physical allocation. Existing
overlay, AFSB and AOW3 fixture addresses remain unchanged.

AON1 fixture-only next CPU word 26346 (0x66ea): typed actor status
read only on exact protected page-2 entry and return PCs; never
a canonical allocation or guest-grant write.

AOF1 adds a source-only typed HPS/CPU bundled offer with no new
guest address, physical host window or canonical allocation.
AON1 scheduler and actor fixture-only offsets unchanged.

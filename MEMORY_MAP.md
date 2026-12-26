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

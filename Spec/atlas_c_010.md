# M11h — Atlas C 0.10: schnelle, geprüfte gemeinsame Rücksprünge

Die C-Sprache, Rahmen, ABI und bestehenden Optionen bleiben wie in
[Atlas C 0.9](atlas_c_09.md). Neu ist ausschließlich eine optionale
Codegenerierung: `--fast-shared-calls` bzw.
`compile_source(source, fast_shared_calls=True)`. Sie impliziert
geteilte Helfer ohne Rekursion und benutzt nur vorhandene ATX2-Befehle.
`--shared-calls` bezeichnet weiter den unveränderten C09-Verteiler;
ohne Option bleibt die Inline-Übersetzung unverändert. Die zwei
CLI-Optionen sind gegenseitig ausschließend.

## Wo Takte verloren gingen

Ein gemeinsamer Helfer benötigt eine Rücksprung-ID. Sie bezeichnet
eine **konkrete Aufrufstelle**, nicht eine beliebige Speicheradresse.
Der bisherige Verteiler testet je ID fünf ATX-Instruktionen:

| C09 (alt) | C10 (direkt) |
|---|---|
| LOAD Rücksprung-ID | LOAD Rücksprung-ID |
| PUSH bekannte ID | PUSH bekannte ID |
| EQ (liefert FFFF bei Gleichheit) | SUB (liefert 0 bei Gleichheit) |
| JZ nächste Prüfung | JZ feste Fortsetzung |
| JMP feste Fortsetzung | entfällt |

SUB bildet eine Differenz modulo 65536. Für zwei 16-Bit-Wörter gilt
exakt: `(a-b) & 0xFFFF == 0` genau dann, wenn `a == b`.
Vorzeichen und Überlauf ändern diese Eigenschaft nicht. JZ verbraucht
die Differenz, nicht das darunterliegende Rückgabeergebnis. Bei
Nichtgleichheit fällt die Ausführung zur nächsten Prüfung durch;
die letztlich gültige Fortsetzung ist ein vom Compiler festgelegter
Instruktionsindex. Jede Prüfung lädt denselben unveränderten Token.
Die nicht passende ID fällt nach der letzten Prüfung in den bereits
bestehenden begrenzten Stackfehlerpfad. Es gibt keine indirekte
Adresse, keine neue Befehlsberechtigung und keine zusätzliche ROM-Routine.

Die Reihenfolge der Argumentauswertung, Parameterplätze, statische
Rahmenkapazität, Aufrufgraph, lokale Initialisierung und Rückgabe-
Semantik bleiben unverändert. Die Ausführungsbudgetgrenze bleibt
4096 ATX-Schritte; weniger Schritte können ein zuvor am Budget
scheiterndes Programm erfolgreich beenden, daher ist nur der
vorhandene Fehlervertrag bei weiterhin überschrittenem Budget gleich,
nicht für sämtliche Programme eine identische Anzahl von Schritten.
Auch der 256-Byte-Ausgabepuffer, die 64-Wort-Stackgrenze, 1020
Instruktionen pro Datei und die transaktionale Fehlerveröffentlichung
bleiben bestehen. Keine Hardwareänderung.

## Praxis

Im separaten C10-Bausatz (identischer SDK32-Gast):

```text
RUN CFAST.ATX
OPEN CFAST.C
```

Der erste Befehl gibt Direkte Rueckkehr: 42 aus, Ergebnis 42.
Das Beispiel verwendet vier Aufrufstellen und nur einen Rahmen mit
einem 16-Wort-Array. Auf dem PC:

```sh
python sdk/atlas_c.py examples/CFAST.c FAST.ATX --fast-shared-calls
python sdk/atlasfs.py copy C10.IMG OWN.IMG FAST.ATX=FAST.ATX
```

Im Emulator OWN.IMG wählen, starten, RUN FAST.ATX. Die Originaldatei
wird nicht überschrieben; es ist kein nativer Compiler.

## Messung und Grenzen

Identische Quellen und erwartete Ergebnisse, jeweils drei Varianten.
Zahl der statischen ATX-Instruktionen und tatsächliche CPU-Takte:

| Fall | Inline ATX | Geteilt C09 ATX | Direkt C10 ATX | Inline Takte | C09 Takte | C10 Takte |
|---|---:|---:|---:|---:|---:|---:|
| C09 -7 | 100 | 76 | 72 | 12854 | 19626 | 18540 |
| C09 21 | 92 | 68 | 64 | 16470 | 23242 | 22156 |
| C09 73 | 92 | 68 | 64 | 14494 | 21266 | 20180 |
| Einzelaufruf | 8 | 20 | 19 | 2142 | 4099 | 3889 |
| 12 Aufrufstellen | 72 | 139 | 127 | 13382 | 67611 | 62385 |
| häufige letzte Stelle | 39 | 66 | 62 | 34496 | 75127 | 70994 |

Die direkte Variante spart exakt eine statische Instruktion pro
Rücksprungstelle sowie 4,67–7,73 Prozent Takte gegenüber C09 in
diesen sechs Fällen. Die Inline-Variante ist in allen sechs Fällen
schneller und bei kleinen Funktionen oft auch kürzer. C10 ist für
platzsparende gemeinsame Funktionsrahmen gedacht, insbesondere wenn
die Inline-Kompilation die lokalen Rahmen nicht mehr unterbringen kann.
Es wird **keine** Beschleunigung der CPU oder des OS-ROM behauptet.

Messdomäne: echte Hack-CPU-RTL, asynchrones RAM/ROM ohne Wartezyklen,
ATX_RUN bis KEY_POLL einschließlich Interpreter; keine physische
FPGA-Laufzeit. Der [feste Ledger](atlas_c_010_cycle_pairs.json)
enthält ferner ATX-Schritte, exakte ATX-SHA256 und Ergebniswerte.

C09-Option und Standard bleiben nachweislich byte-identisch:
71 bisherige Shared-Quellen mit festem Gesamt-SHA256, 553 vorherige
Inline-Quellen mit früheren Pin-Tests. 67 gültige Fast-Shared-Quellen
einschließlich CFAST, 6 Fehlerquellen und 15 verfälschte Rücksprung-
IDs (jede von drei Aufrufstellen mit 0, 4, 0x7FFF, 0x8000, 0xFFFF),
neun abgewiesene Quellen, vier gezielte Compiler-Mutanten. Tatsächlich
assemblierter Gast: korrekter Wert/Puffer und keine Veröffentlichung
einer Teilausgabe bei Fehler. Der echte CPU-RTL-Test führt alle Fälle,
danach gepaarte Varianten und allgemeine ATX-Formatfehler aus.

```sh
export PYTHONPATH=Tools:Software/tools:Software/sdk:Software/simulator
python -m unittest test_atlas_c_m11h.FastShared
python Tools/test_atlas_program_rtl.py --c-m11h-only --cycle-report report.json
python Tools/test_atlas_program_rtl.py --c-m11g-only --cycle-report c09.json
python Tools/package_atlas_c03.py SDK32.zip Atlas-C-0.10.zip --m11h
python Software/simulator/test_atlas_c03_sdk32_browser.py Atlas-C-0.10.zip SDK32.zip --chromium /path/to/chromium --m11h
```

Keine neue Spracheigenschaft, keine neue öffentliche Systembibliothek,
keine physische Abnahme, kein neues allgemeines SDK. Als nächstes
gemeinsame Systemdienstbindungen und die V1.0-ROM-/DOS-Integration,
bevor der Compiler höhere App-Funktionen freigibt.

## Abnahme dieser Entwicklungsumgebung

117 tatsächliche CPU-RTL-Fälle mit 2.526.228 Retirements, zweiter
Lauf erzeugt genau denselben festgeschriebenen Ledger. Der ursprüngliche
C09-RTL-Test (86 Fälle / 1.805.653 Retirements) behält exakt seinen
alten Ledger. Die browserlose SDK32-Core-Abnahme führt das tatsächlich
aus dem neuen ZIP extrahierte Runtime-JavaScript samt originalem
Guest-ROM aus: zehn C-Programme, genaues Öffnen von CFAST.C im
nativen Editor, ein mit der gepackten CLI erzeugtes eigenes Programm,
transaktionaler Fehler und anschließende Recovery, frische explizite
native Einbindung. Kein Datenträger geändert, keine unmodellierten
Zugriffe. Der neue DOM- und Vollbild-Browsertest ist in dieser
Cloud-Umgebung nicht ausführbar (Chromium benötigt gesperrte lokale
IPC-Sockets). Die Offline-Core-Abnahme ist kein Ersatz für diese
UI-Abnahme. Reproduktion ohne Chromium:

```sh
python Software/simulator/test_atlas_c03_sdk32_browser.py Atlas-C-0.10.zip SDK32.zip --m11h --core-only
```

# M11g — Atlas C 0.9: statisch geteilte, nichtrekursive Funktionen

Ergänzt die unveränderte Sprache aus [Atlas C 0.8](atlas_c_08.md).
Der Compiler bleibt ein PC-Crosscompiler. Standardmäßig wird dieselbe
Inline-Übersetzung wie in 0.8 verwendet. Mit `--shared-calls` (Python:
`compile_source(source, shared_calls=True)`) wird ein anderer, explizit
platzsparender Übersetzungsweg gewählt. Es gibt keinen neuen ATX2-Opcode,
ROM-Wechsel, SYS-Aufruf, extern linkbare Funktion, Zeiger oder Rekursion.
Die Option ist kein allgemeiner Geschwindigkeitsgewinn.

## Vertrag

Der Compiler prüft vor der geteilten Übersetzung den statischen
Aufrufgraphen einschließlich nicht ausgeführter Zweige. Erlaubt sind
main, höchstens acht erreichbare Helfer und höchstens acht gleichzeitig
aktive Helfer. Direkte und indirekte Rekursion und unbenutzte
Funktionsdefinitionen werden abgelehnt. Alle bisherigen Syntax-,
Typ-, Array-, Kontrollfluss- und Rückgaberegeln gelten weiter.

Jede Funktion erhält genau einen disjunkten, statisch zugewiesenen Rahmen
innerhalb der bestehenden ATX-Lokalen. Parameter, lokale Variablen,
Array-Wörter und ein zusätzliches Rücksprung-ID-Wort pro geteiltem Helfer
teilen sich das bisherige 64-Wort-Budget. Die Reservierungen für
Zahlenausgabe, Multiplikation, Verschiebungen und Division bleiben bestehen.
Lokale Initialisierungen werden bei jedem Aufruf ausgeführt.

Argumentausdrücke werden einmal in der gewohnten Reihenfolge von links
nach rechts ausgewertet. Erst nachdem *alle* Argumente auf dem
Operandenstack liegen, speichert der Aufrufer sie in umgekehrter
Pop-Reihenfolge in den festen Parameterplätzen. Danach schreibt er
eine kleine positive ID seiner konkreten Aufrufstelle und springt zum
einzigen Funktionskörper. So überschreibt ein verschachteltes
`f(f(x),g(y))` nicht den noch unvollständigen äußeren Parameterrahmen.
Die azyklische Struktur verhindert, dass ein aktiver Rahmen erneut
betreten wird. Andere Helfer benutzen eigene Rahmen.

Die Rückgabe legt genau ein Wort auf den Stack und springt in die
funktionsspezifische Rückkehrverteilstelle. Dort vergleicht der
ATX-Interpreter die ID nacheinander mit den erlaubten Aufrufstellen:
LOAD, PUSH, EQ, JZ und JMP. Alle Sprungziele sind zur Übersetzungszeit
bekannte Instruktionsindizes; die ID wird niemals als Adresse interpretiert.
Ein unbekannter Wert führt in einen begrenzten Stackfehlerpfad, der
das vorhandene transaktionale Fehlerverhalten nutzt. Der Fehler ist kein
Schutz gegen absichtlich manipulierten beliebigen ATX-Code; es wird
kein neuer privilegierter Aufrufmechanismus geschaffen.

Ein Hauptprogramm mit geteilten Helfern springt vor deren Code zum
einzigen HALT am Dateiende. Die Funktionskörper werden einmal ausgegeben;
später entdeckte Aufrufstellen werden vor der endgültigen
Assembler-Fixierung in die endliche Verteiltabelle aufgenommen.
Der Stapel bleibt auf 64 Wörter begrenzt, die Datei auf 1020
Instruktionen und die Ausführung auf 4096 ATX-Schritte. Die statisch
gebuchte Ausgabelänge einer einmal erzeugten Funktion kann bei mehrfacher
Laufzeitausführung überschritten werden. Der vorhandene Laufzeitpuffer
begrenzt effektiv auf 256 Byte; bei Überlauf wird keine Teilausgabe
veröffentlicht. Das wird ausdrücklich getestet.

## Beispiel und Abnahme

`CSHARE.C` nutzt vier Aufrufe derselben Funktion mit einem lokalen
16-Wort-Array. Die Inline-Variante benötigt mehr als 64 lokale Worte und
wird geordnet abgelehnt. Die geteilte Variante braucht nur einen
Funktionsrahmen und liefert Resultat 42 und die Zeile
`Geteilte Funktion: 42`.

```sh
python sdk/atlas_c.py examples/CSHARE.c SHARED.ATX --shared-calls
python sdk/atlasfs.py copy C09.IMG OWN.IMG SHARED.ATX=SHARED.ATX
```

Der bereitgestellte C09-Bausatz enthält die bereits kompilierte Datei
CSHARE.ATX. Damit kann man nach Start des Emulators unmittelbar
`RUN CSHARE.ATX` und `OPEN CSHARE.C` verwenden. Der PC-Compiler erzeugt
ausschließlich neue Dateien, kein Überschreiben des Originals.

Unabhängige erwartete Werte prüfen verschachtelte Argumente, zwei
Aufrufstellen, wiederholte lokale Initialisierung, achtstufige
Aufrufkette, Diamant-Aufrufgraph, frühe Rückgaben, Schleifen, signed/
unsigned, Kurzschluss, feste Arrays, Argument- und Ausgabereihenfolge.
Negative Tests: Zyklen einschließlich toter Zweige, ungültige Parameter,
fehlende Rückgabe, überschrittenes Rahmenbudget, lokale Sichtbarkeit,
Stack-, Budget- und Ausgabefehler. Eine absichtlich verfälschte
Rücksprung-ID wird durch den nativen Interpreter abgelehnt; sechs
gezielte Compiler-Mutanten werden erkannt.

## Gemessener Zielkonflikt

Vier Aufrufe derselben Begrenzungsfunktion, identischer Quelltext und
Eingaben, gleicher Ergebniswert. Die geteilte Variante spart 24 statische
ATX-Instruktionen (96 Bytes) pro den drei Testprogrammen, braucht aber
zusätzliche Ausführungstakte für Rahmen- und Rücksprungvermittlung.

| Eingabe | Inline-ATX | Geteilt-ATX | Inline-Takte | Geteilt-Takte |
|---:|---:|---:|---:|---:|
| -7 | 100 | 76 | 12854 | 19626 |
| 21 | 92 | 68 | 16470 | 23242 |
| 73 | 92 | 68 | 14494 | 21266 |

Der Test nutzt den echten Hack-CPU-RTL-Kern mit asynchronem RAM/ROM
ohne Buswartezeiten, vom Einstieg in ATX_RUN bis KEY_POLL. Somit
gleicht in diesem isolierten Test die Zahl der Takte den ausgeführten
Gastinstruktionen; keine FPGA-Zeitmessung und kein allgemeiner
Performancegewinn. Inline bleibt der Standard für häufig ausgeführte
kleine Funktionen. Shared ist die Option, wenn Codegröße oder Zahl
lokaler Wörter Vorrang haben. Separate echte CALL/RET-Hardware oder
ein nativer C-Compiler bleiben späteren Spezifikationen vorbehalten.

Reproduktion: `Tools/test_atlas_c_m11g.py` (Referenz und tatsächlicher
assemblierter Gast), `Tools/test_atlas_program_rtl.py --c-m11g-only --cycle-report report.json`.
Vergleich mit [festem Taktbudget](atlas_c_09_cycle_pairs.json).

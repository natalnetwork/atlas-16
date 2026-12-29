# Atlas BASIC APP: direkter Offline-Test (SDK 0.24)

## Abgrenzung
Runtime 0.30 erweitert ausschließlich den PC-Browserhost; der SDK23-ATO1-ROM-Stand bleibt byteidentisch. Der native BASIC-Interpreter verarbeitet weiterhin Konsolenprogramme. Für interaktive APP-Quellen gibt es einen getrennten Browser-Crosscompiler, der ATX3-Dateien erzeugt (identisches Format und dieselbe Sprache wie der Python-PC-Compiler). Weder ein neuer nativer Compiler noch ein physischer FPGA-Build wird damit behauptet.

## Datenpfad
1. AtlasEdit liefert einen unveränderten Snapshot des aktuellen Gastdokuments (maximal 1024 Zeichen). Das APP-Profil TEXT, GUI oder BOTH bestimmt mögliche Vorschauknöpfe. Ein fehlender DRAW-Block wird als Compilerfehler angezeigt.
2. Der JavaScript-Parser liest die Quelle als Daten, ohne eval, dynamische Skripte oder Netzwerk. Er begrenzt Quelle auf 16384 Zeichen, Code auf 1018 Instruktionen, lokale skalare Variablen auf 52, FOR-Tiefe auf vier und App-Speicher auf 2048 Wörter. DIM, ON START/KEY/ACTION/MODE, DRAW, IF/WHILE/FOR, signed STEP, Label, LabelU, LabelBuf, TextView und Button entsprechen dem Python-App-Compiler. Keine neuen Sprachfunktionen in dieser Edition.
3. Der Host prüft ATX3-Header, Profile, Einträge und Instruktionsoperanden; er baut eine separate AtlasFS-Kopie mit dem kompilierten Programm und dem vorhandenen ATLAS.FNT. Originalabbild und Editor bleiben unverändert. Download als ATX3 oder als neue IMG-Kopie (kein Überschreiben eines vorhandenen Dateinamens).
4. Eine zweite Hack+-Runtime bootet den identischen Gast-ROM, benutzt MOUNT, FONT und RUN beziehungsweise RUNGUI. Ereignisse werden dem Gast als Tastatur- und Mauswerte zugestellt. F1 wechselt die Darstellungsart einer BOTH-App; PLUS/MINUS verändern denselben Anwendungszustand.
5. Die Ausgabe ist der native Textspeicher bzw. RGB332-Framebuffer, nicht eine HTML-Nachbildung des App-Inhalts. Die Vorschau wartet auf den tatsächlichen nativen Renderabschluss (SHELL_APP_RENDER_OK) und die Rückkehr zur Eingabeschleife. Schließen verwirft den temporären Gast; der primäre Editor bleibt erhalten.

## Reproduzierbarer Test
Im frisch entpackten PC-SDK Runtime 0.30 starten. OPEN COUNTER.BAS, APP testen (TEXT). '+' und '-' ändern die Zahl, F1 zeigt dieselbe Zahl im Grafikfenster. Grafische Buttons auslösen und F1 zurück; Esc schließt die Gast-App. GUIHELLO.BAS erlaubt nur GUI, ARITH.BAS nur TEXT; APPBAD.BAS lehnt BOTH ohne DRAW GUI ab. Kein manueller Mount oder Terminal-PC-Crosscompiler nötig.

148 akzeptierte Quellprogramme erzeugen byteidentische ATX3-Dateien gegenüber dem Python-Crosscompiler; 18 fehlerhafte Quellen werden abgelehnt. Chromium prüft den tatsächlichen Gast im TEXT- und GUI-Modus gegen den unabhängigen Python-AppMachine-Oracle, Tastatur, Maus, Wechsel, Abbruch, Originalabbild und Editor. Die physische Abnahme von Quartus, HPS-Bridge/CDC, Timing und DE10-Nano bleibt offen.

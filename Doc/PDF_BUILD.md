# Atlas16 Systembuch – PDF-Ausgabe

Die [Markdown-Quelle](hack_plus_lehrbuch.md) bleibt für Versionskontrolle
und Korrekturen erhalten. Die PDF-Ausgabe ist der lesbare Buchstand mit
eingebetteten Vektordiagrammen, Seitenzahlen und PDF-Lesezeichen. Die
GitHub-Datei [Atlas16-Lehrbuch.pdf](Atlas16-Lehrbuch.pdf) ist eine
Entwicklungsedition, keine Freigabe der noch nicht fertig getesteten Hardware.

## Reproduzierbar setzen

Voraussetzungen: Pandoc, Python mit Playwright und PyMuPDF, Chromium und
eine lokale Mermaid-Browserdistribution (getestet: Mermaid 11.4.1).
Die Installation erfolgt getrennt vom Build; beim Setzen sind keine
Netzwerkzugriffe erforderlich. Beispielsweise:

```bash
npm install --prefix ./pdf-tools --no-audit --no-fund mermaid@11.4.1
python3 -m pip install playwright pymupdf
python3 Doc/figures/draw_nand_schematics.py
python3 Doc/build_book_pdf.py \
    --chromium /path/to/chromium \
    --mermaid ./pdf-tools/node_modules/mermaid/dist/mermaid.min.js \
    --output Doc/Atlas16-Lehrbuch.pdf \
    --ref atlas16-development
```

Der Build wandelt Mermaid-Blöcke in SVG um, passt breite Diagramme
in separate Querformatseiten ein und rendert alle vorhandenen
Schaltbild-SVGs. Die Dokumentseiten werden in zwei Durchläufen
gesetzt, damit die Seitenzahlen im Inhaltsverzeichnis stimmen.
Fehlgeschlagene Mermaid-Parser, fehlende Bilddateien, falsche
Lesezeichenanzahl oder instabile Pagination führen zum Buildfehler.
Das neben der PDF erzeugte `*.render.json` protokolliert die Bilder,
Abmessungen, Seitenziele und gegebenenfalls Renderfehler.

Vor einer PDF-Aktualisierung: Strukturtest
`python3 Doc/labs/check_book_structure.py`, Anzahl gerenderter
Diagramme mit der Quelle vergleichen, die PDF-Ansicht prüfen
(alle Seitenübersichten, große Diagramme im Detail), Seitenziele
und externe Linkpfade verifizieren. Die generierte PDF muss
als selbstständige Datei ohne Mermaid oder Internet lesbar sein.

Die Druckskalierung ist ausdrücklich auf 90 % festgelegt; auch
Pandoc-Bilder außerhalb von figure sind auf die Seitenbreite
begrenzt. So kann etwa das native 1280×720-Rasterbild nicht
versehentlich die Schrift des gesamten Buchs verkleinern.
Die Fließtextgröße beträgt in der aktuellen PDF nominell
9,27 pt. Die Seitenzahl darf sich mit dem Layout verändern.


## Separater Atlas-BASIC-Band

Die [Lehrbuchquelle](AtlasBASIC-Handbuch.md) ist ein eigenständiger
Einstiegs-, Referenz- und Entwicklungsband zum SDK 0.32. Sie übernimmt den
sprachspezifischen Entwicklungsweg aus dem Systembuch, ohne die vorhandenen
versionierten SDK-Handbuchquellen umzuschreiben. Das Systembuch enthält
weiterhin die gemeinsame Hardware, AtlasOS- und VM-Architektur.

```bash
python3 Doc/build_book_pdf.py \
    --chromium /path/to/chromium \
    --mermaid ./pdf-tools/node_modules/mermaid/dist/mermaid.min.js \
    --source Doc/AtlasBASIC-Handbuch.md --volume basic \
    --output Doc/AtlasBASIC-Handbuch.pdf --ref atlas16-development
python3 Doc/labs/check_book_structure.py --volume basic --source Doc/AtlasBASIC-Handbuch.md
python3 Tools/test_atlas_basic_book_examples.py
```

Die BASIC-Quelle behandelt Dollar-Suffixe als literale Textzeichen und nicht
als TeX-Mathematik. Beide PDFs nutzen dieselbe Layout- und Diagrammengine;
der Bandname, die Metadaten und laufenden Kopfzeilen werden getrennt gesetzt.
Die geprüften Beispiele stehen unter Doc/basic_examples. Für aktuelle
Screenshots und den ersten UI-Test kann der exakt ausgelieferte SDK32-ZIP
mit Software/simulator/test_basic_book_sdk32_browser.py im abgeschotteten
Offline-Chromium getestet werden. Das historische SDK32-Paket bleibt
unverändert; zukünftige SDK-Ausgaben sollten den separaten Band verlinken.

## Separater Atlas-C-Band

```sh
python3 Doc/build_book_pdf.py \
    --chromium /path/to/chromium \
    --mermaid ./pdf-tools/node_modules/mermaid/dist/mermaid.min.js \
    --source Doc/AtlasC-Handbuch.md --volume c \
    --output Doc/AtlasC-Handbuch.pdf --ref atlas16-development
python3 Doc/labs/check_book_structure.py --volume c --source Doc/AtlasC-Handbuch.md
```

Die eigenständige C-Entwicklungsedition umfasst elf
getestete Einsteigerlektionen und der ATX2-Systemdienstreferenz.
Die beiden bisherigen Bandprofile bleiben unverändert.

## Offline-Ersatz bei nicht verfügbarem Chromium

Der reguläre Aufbau bleibt der Browser-Renderer oben. Wenn dessen
lokale IPC-Sockets nicht erlaubt sind, kann die kleine, ausschließlich
aus Flowcharts bestehende C-Quelle mit Pandoc, Graphviz und WeasyPrint
66.0 offline neu gesetzt werden. Das Hilfsskript nutzt die gleichen
Schriftfamilien, Farben und Seitenränder, aber nicht denselben
Seitenumbruch. Für das Systembuch hängt es stattdessen nur den letzten
neuen Entwicklungsnachtrag an die vorherige, passende PDF an; die
vorhandenen Seiten, Lesezeichen und Links bleiben erhalten. Es
unterstützt absichtlich nicht das vollständige Mermaid-Repertoire.
Nicht unterstützte Diagramme führen zum Abbruch, keine leeren
Platzhalter. Kein Browser, keine öffentlichen Netzwerkzugriffe.

```sh
python3 Doc/build_book_offline_addendum.py \
    --volume c --source Doc/AtlasC-Handbuch.md --output /tmp/AtlasC.pdf
python3 Doc/build_book_offline_addendum.py \
    --volume system --source Doc/hack_plus_lehrbuch.md \
    --base-pdf /tmp/Atlas16-Vorgaenger.pdf --output /tmp/Atlas16.pdf
```

Der zweite Aufruf verlangt den passenden vorherigen Buchstand, nicht
die bereits erweiterte PDF. Kontrolliere Seitennummern, Lesezeichen,
Links, Diagramme und die alten Seitentexte. M11h wurde mit diesem
Ersatzweg erzeugt: Systembuch 343 Seiten/169 Diagramme (342 alte
Seiten unverändert), C-Band 24 Seiten/12 Diagramme (elf Lektionen).
Ein kanonischer Chromium-Neusatz bleibt zur nächsten Browser-fähigen
Umgebung ausstehend; der PDF-Inhalt ist unmittelbar lesbar.

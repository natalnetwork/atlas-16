# AtlasWriter 0.1
## Erste native Textverarbeitung

ATLAS 16 / Hack+ · SDK 0.11 · Entwicklungsstand Dezember 2026

AtlasWriter nutzt denselben nativen Textkern wie AtlasEdit. Ein Dokument, ein Cursor, zwei Ansichten: im TEXT-Modus eine feste Zeichentabelle, im GUI-Modus eine weiße Dokumentfläche. Es ist eine erste, bewusst kleine Textverarbeitung, noch kein vollständiges WYSIWYG-Seitenlayout mit Absatzformatierung und Druckertreiber.

**Start:** SDK 0.11 in ein neues Verzeichnis entpacken, Atlas16-Native-Editor-Runtime-0.17.html im Browser öffnen und Start drücken. MOUNT und FONT ATLAS.FNT eingeben. RUNGUI WRITER.ATX öffnet ein neues Dokument; WOPEN LETTER.TXT lädt die Beispielseite in TEXT und F1 schaltet um.

<!-- SCREENSHOT -->

Pfeiltasten, Home/End, Delete/Backspace und Enter bearbeiten die gemeinsame Zeichendatei. Home/End springt an den Dokumentanfang bzw. das Ende. F1 erhält Text und Position beim Wechsel der Oberfläche. Escape schließt das Fenster; vorher exportieren. Writer rückt im Gegensatz zum Programmiereditor nicht automatisch ein und verwendet keine Syntaxfarben. Text und GUI haben 56 Spalten.

<!-- PAGE -->
## Speichern und als A4-PDF ausgeben

1. Schreibe den Brief oder öffne eine vorhandene druckbare ASCII-Datei mit WOPEN NAME.TXT. Maximal 1024 Eingabebytes; CRLF wird als LF normalisiert. Umlaute und sonstiges UTF-8 sind noch nicht unterstützt.

2. Quelltext exportieren speichert atlas-writer.txt auf dem PC. Abbild-Kopie herunterladen erzeugt eine vollständige neue AtlasFS-IMG: Dateinamen BRIEF.TXT wählen, bei bestehendem Namen nur mit der ausdrücklichen Ersetzungsoption. Das alte Abbild bleibt unverändert. Neue IMG laden, Start, MOUNT, WOPEN BRIEF.TXT.

3. Wenn die native AFN1-Schrift mit FONT ATLAS.FNT geladen ist, erscheint der Button Writer: A4-PDF herunterladen. Ein Klick erzeugt atlas-writer.pdf aus dem exakten freigegebenen Gastdokument und der gerade aktiven Schrift. Der Browser speichert nur eine PDF-Datei, er kontaktiert weder Drucker noch Netzwerk. Du kannst die Datei später mit einem normalen PDF-Viewer drucken.

**Layout:** 56 Spalten, 14 logische Pixel Vorschub im Writer-Grafikmodus, mindestens 17 Pixel Zeilenhöhe. Der A4-PDF-Export verwendet dasselbe Zeichenraster und die originalen AFN1-Glyphenmasken. Er zeichnet Bitmap-Pixel als Vektorrechtecke, ohne andere PC-Schriften einzusetzen. Der Inhalt ist visuell reproduzierbar, aber kein auswählbarer PDF-Text. Die GUI ist ein scrollender Dokumentausschnitt, die PDF-Datei paginiert deterministisch. Seitenumbrüche werden noch nicht nativ im Editor dargestellt. Dynamische Fonts, Absatzlayout, Seitenränder im Editor, rich text und direkte USB-/Netzwerkdruckausgabe sind offen.

```text
AtlasWriter ATX3 (TEXT oder GUI)
          |
  identischer Dokumentpuffer
          |
    freigegebener Frame
       /             \
  ROM-Renderer      explizite PC-Kopie
     Bildschirm      Text / AtlasFS / A4 PDF
```

Der PC-Export vergleicht den geladenen Writer-Code, Dokumentlänge, Cursor und den tatsächlich veröffentlichten Frame. Eine beschädigte oder gerade bearbeitete Ansicht verhindert die Ausgabe. Die Schrift wird aus der aktiven nativen Fontbank gelesen und erneut geprüft.

Teststand: reale Hack+-Gast-ROM im funktionalen Modell; PDF-Pixelvergleich mit dem nativen GUI-Framebuffer, unabhängige Python-Layoutreferenz, Seed-RTL und Text-/GUI-Ereignistests. Kein physischer Hardware-, Browser- oder Druckertest. Weitere Testfälle findest du in TESTCHECKLISTE.md, Abschnitt E7.

# Atlas16 Resource Designer 0.3 und Bestandsaufnahme der OS-Steuerelemente

**Stand:** Ausführbarer Offline-Prototyp auf dem PC. Atlas BASIC APPs
mit den tatsächlich verfügbaren Steuerelementen werden kompiliert und
laufen im nativen Atlas16-Gast. Fenster, Menüs, Dialoge, Messageboxen
und weitere Widgets können im Entwurf gestaltet werden, verfügen aber
noch nicht über eine gemeinsame öffentliche OS-API. Kein neuer
FPGA-Bitstream, keine neue SYS-Nummer und kein nativer RCS.

## Historische Referenz

Olaf Meisiek: *Interface – Der Resource Editor*, 2. Auflage 1994,
no|Software GmbH, Prüm. Vom Benutzer zur Auswertung überlassen.
Besonders gedruckte S. 5–7 (PDF S. 12–14: Ressourcen und Objektbäume),
S. 18–26 (PDF S. 25–33: Menü/Dialog erstellen und testen, Speicherung),
S. 34–35 (PDF S. 41–42: Grundobjekte), S. 42–43 (PDF S. 49–50:
Alerts), S. 78 (PDF S. 85: sprachabhängige Ausgaben und Dateiendungen),
S. 90–94 (PDF S. 97–101: MyDials-Erweiterungen).

Das historische RCS trennt Ressourcendaten, symbolische Namen und
Programmlogik; es exportiert unter anderem sprachspezifische Header.
Wir übernehmen die Ideen Objektbaum, stabile Namen, relative
Koordinaten, grafische Palette, Testmodus und sprachabhängige
Erzeugung, nicht das Dateiformat, historische Funktionsnummern,
Originalgrafiken oder Quelltexte. Atlas 16 soll den erzeugten
Quellcode direkt in AtlasEdit weiterbearbeiten können.

## Steuerelement-Audit: 14 historische GEM-Grundtypen

Nachweis: [aktuelle BASIC-APP-Referenz](atlas_basic_app_11_reference.md),
[native ATX3-Spezifikation](atlas_atx3_native_isolated.md), tatsächlicher
Compiler, ROM-Renderer und native Testprogramme. Es existieren derzeit
**drei wiederverwendbare APP-Zeichendienste**: LABEL (SYS36), TEXTVIEW
(SYS37), BUTTON (SYS38). LABELU und LABELBUF sind Varianten von LABEL,
keine zusätzlichen Steuerelemente. Spezielle Desktop- und Writer-
Funktionen sind keine allgemein freigegebenen Widgets.

| GEM-Objekt | Bedeutung | Aktueller AtlasOS-Stand |
|---|---|---|
| G_BOX | Fläche/Rahmen | Private Grafikprimitive vorhanden; öffentlicher Box-Dienst fehlt |
| G_TEXT | Formatierter Text | LABEL teilweise: keine allgemeine Ausrichtung/Formatierung |
| G_BOXTEXT | Text mit Rahmen | Button und Textansicht enthalten Rahmen; passiver Boxtext fehlt |
| G_IMAGE | Monochrome Bitmap | Öffentlicher Bild-Dienst fehlt |
| G_USERDEF | Eigene Zeichenroutine | Eigene typisierte Erweiterungen geplant; kein fremder direkter Funktionszeiger |
| G_IBOX | Unsichtbare Gruppe | Designer-Gruppen bereits abflachbar; nativer Objektbaum fehlt |
| G_BUTTON | Schaltfläche | Grundfunktion vorhanden; Default/Cancel, deaktiviert, Fokus fehlen |
| G_BOXCHAR | Rahmensymbol | Teilweise über Beschriftung/Schaltfläche; separater Objekttyp fehlt |
| G_STRING | Einfacher Text | LABEL vorhanden (Text, Zahl, Puffer) |
| G_FTEXT | Editierbares Textfeld | TEXTVIEW und App-eigene Eingabe; allgemein editierbares Feld fehlt |
| G_FBOXTEXT | Umrahmtes Eingabefeld | Wie G_FTEXT; Formularfokus und Validierung fehlen |
| G_ICON | Monochromes Masken-Icon | Desktop-eigene Grafik; öffentlicher Icon-Dienst fehlt |
| G_TITLE | Menü-Titel | Writer-eigene Font-Auswahl; allgemeine Menüverwaltung fehlt |
| G_CICON | Farbicon | Öffentlicher Icon-Dienst mit Farbmaske fehlt |

**AtlasOS ist noch nicht widget-vollständig.** Der Unterschied
zwischen vorhandener Grafikgrundfunktion und öffentlich nutzbarem
OS-Steuerelement ist besonders wichtig.

## Erweiterte Steuerelemente/Verhalten

| Gruppe | Zielumfang | Stand |
|---|---|---|
| Fenster, Dialog | Handle, Titel, schließen, verschieben, Fokus, Clipping und modales Ergebnis | Einzelne APP-Fläche und Desktop; kein generischer Window Manager |
| Menü | Menüleiste, Untermenüs, Einträge/Trenner, Tastatur, deaktiviert/markiert | Dedizierte Writer-Aktionen; allgemeines Menü fehlt |
| Messagebox/Alert | Meldung, Symbol, Default/Cancel, eindeutig zurückgegebenes Ergebnis | Fehlt |
| Checkbox / Radio / Tri-State | Zustandsobjekt, exklusive Radio-Gruppe, Fokus und Aktion | Fehlt |
| Textfeld / mehrzeilig | Cursor, Auswahl, Editierregeln, Tab-Fokus, Zwischenablage | App-spezifische Editierung; allgemeiner ROM-Dienst fehlt |
| Liste / Dropdown / Popup | Begrenzte Liste, Eintrag wählen, scrollen, Tastatur | Fehlt |
| Scrollbar / Slider / Fortschritt | Wertebereich, Schieber, Schrittweite, Ereignis | Fehlt als allgemeines Widget |
| Gruppe / Rahmen / Textstil | Verschachtelung, Titel, Ausrichtung, Clipping | Grundlabel plus Designer-Gruppe; allgemeiner ROM-Dienst fehlt |
| Grafik / Icon | Geprüfte Ressourcen-ID, Maske, Farbformat, beschleunigtes Kopieren | Fehlt als öffentliche API |
| Default, Cancel, Help, Undo | Tastaturrolle, Fokus und Ereignis, ohne rohe Zeiger | Feste App-Tasten vorhanden; semantische Rollen fehlen |

## Ressourcenformat und Export

Eine .ARS-Datei enthält eigenständige versionierte JSON-Daten:
Version 1, Zieldatei, monotonen Objektzähler, Wurzel (Fläche,
Fenster, Dialog, Messagebox oder Menü) und geordnete Objekte.
Jedes Objekt besitzt ID 1..65535, symbolischen Namen, Eltern-ID,
Typ, Rechteck relativ zum Elternobjekt und Text. Maximal 64
Entwurfsobjekte, keine Zyklen, unbekannten Felder, ungültigen
Koordinaten, rohen Zeiger oder Ausführung importierter Daten.
IDs bleiben beim Verschieben erhalten und werden nach Löschen
nicht wiederverwendet. Eine Ressource pro Datei; mehrere
Ressourcen/Icons und native .ARS-Lader folgen später.

Zieldateiendung .BAS, .C, .PY, .JACK oder .ASM wählt die
Sprachfamilie. Der aktuelle BASIC-Backend unterstützt eine
GUI-APP-Fläche mit LABEL, BUTTON und einem TEXTVIEW sowie
unsichtbaren abflachbaren Gruppen. GUI 854×480 logische Pixel,
maximal 32 sichtbare Widgets, Einzelzeilenliteral im Export.
Er erzeugt APP GUI, Initialisierung, ACTION-Gerüst mit stabilen
IDs und DRAW GUI. Der PC-Compiler prüft den erzeugten Quelltext
vor dem Export. Anführungszeichen werden korrekt maskiert.
Die Bedeutung der Aktion programmiert der Benutzer selbst.
Andere Widgets oder Sprachen liefern eine klare Diagnose, keinen
scheinbar lauffähigen Fantasie-Quelltext.

Entwurfsfläche, Objektbaum, Palette, Drag-and-Drop einschließlich acht Größen-Ziehpunkten, numerische
Eigenschaften, Rückgängig, .ARS speichern/öffnen, Source- und
ATX-Download sind im PC-Prototyp verfügbar. Das visuelle
Editor-Rechteck eines Labels ist eine Layout-Hilfe; der native
LABEL-Aufruf setzt nur dessen Ursprung.

## AtlasEdit-Integration im optionalen SDK32-PC-Prototyp

Neue Schaltfläche neben den bestehenden AtlasEdit-Preview-Funktionen.
Der Dateityp wird vom echten Editor-Profil abgeleitet. Designer läuft
in einem eingebetteten, abgeschirmten Browser-Frame. Auf ausdrücklichen
Mausklick wird das Projekt erneut im Elternfenster validiert, BASIC
kompiliert und als neue Abbild-Kopie mit BAS- und ATX-Datei
gespeichert. Maximal 1024 ASCII-Quellzeichen für AtlasEdit.
Vorhandene Dateien werden nicht überschrieben; alter Editorpuffer,
geladenes Abbild, Originalimage und ROM bleiben unverändert.
Der Benutzer wählt die neue IMG und kann die erzeugte Quelle
in AtlasEdit öffnen und mit APP testen (GUI) ausführen.
Kein nativer RCS auf FPGA und keine direkte Guest-RAM-Injektion.

### Mausgrößenänderung (0.2)

Ein ausgewähltes Objekt zeigt vier Eck- und vier Kantenziehpunkte.
Die jeweils gegenüberliegende Kante bleibt beim Ziehen fest, während
X/Y/Breite/Höhe live im Eigenschaftsbereich aktualisiert werden.
Delta-Koordinaten werden auch bei verkleinerter Entwurfsfläche in
logische Pixel umgerechnet. Das Rechteck bleibt innerhalb des
Elternobjekts und darf nicht kleiner werden als seine direkten
Kindobjekte. Bei einer Gruppe bewegen sich die Kinder relativ
zur neuen Position mit. Ein vollständiger Mausvorgang wird als
ein Rückgängig-Schritt gespeichert; Abbruch verändert das Projekt
nicht. Geometrie fließt ohne Rundungsfehler in den BASIC-/ATX3-Export ein.

### Mehrfachauswahl, Ausrichtung, Zeichnungsreihenfolge (0.3)

Strg-, Umschalt- oder Cmd-Klick in Entwurf und Objektbaum markiert
mehrere Geschwister. Die sechs festen Ausrichtungsbefehle setzen linke,
rechte, obere oder untere Kanten bzw. horizontale/vertikale Mittelpunkte
anhand des gemeinsamen Auswahlrechtecks. Die Größen bleiben gleich;
bei halben Pixeln wird auf ganze Pixel gerundet. Ab drei Objekten können
die horizontalen bzw. vertikalen Zwischenräume gleichmäßig verteilt
werden, bei nicht ausreichendem Platz wird die Aktion abgelehnt.
Jede Anordnung ist eine atomare Undo-Aktion. Auswahl über mehrere
Container ist bewusst nicht zugelassen, da deren Koordinaten relativ sind.

Eigene Layer-Objekte sind für Formulare nicht erforderlich. Die geordnete
Liste der Geschwister bildet die Z-Reihenfolge; nach vorne/hinten bzw.
ganz nach vorne/hinten verändern diese Reihenfolge. Die Zeichnung
durchläuft den Objektbaum tiefenorientiert, Container und Kinder bleiben
zusammen. Auswahl verändert die Reihenfolge nicht. Stabile IDs bleiben
erhalten. Die native BASIC-Ausgabe berücksichtigt die Reihenfolge der
erzeugten Aufrufe; der aktuelle ROM-Renderer unterstützt noch keine
beliebige widgetübergreifende Z-Komposition. Das ist keine neue OS-ABI.

Die vorhandene .ARS-Syntax enthält bereits `kind` und `parent`.
Eine verbindliche Eltern-Kind-Matrix wird von Palette, Import,
Eigenschaften und Codeexport gemeinsam verwendet:

| Elternobjekt | Zulässige direkte Kinder |
|---|---|
| APP-Fläche, Fenster, Dialog, Messagebox, Gruppe, Rahmen | gewöhnliche Steuerelemente und Gruppen/Rahmen; keine Menütitel oder Menüeinträge |
| Menü | Menütitel |
| Menütitel | Menüeinträge und Trenner |
| alle übrigen Widget-Typen | keine |

Unzulässige oder zyklische Elternbeziehungen werden abgewiesen, auch
wenn eine Datei von Hand geändert wurde. Vorherige gültige v1-Dateien
mit diesen Beziehungen bleiben lesbar; fehlerhafte Altdaten werden nicht
stillschweigend umgedeutet. Weitere Container-Typen können bei der nativen
Widget-Implementierung explizit ergänzt werden.

Die ausdrückliche Zielvorgabe für AtlasEdit bleibt ein **nativer
visueller Assistent innerhalb derselben Editor-App**: Wechsel
Quelltext/Entwurf, aktuelle Dateiendung, einmalige Ressourcendatei,
getrennter generierter Bereich und eigener Code, keine automatische
Überschreibung. Der jetzige eingebettete PC-Frame ist ein
Bedienungsprototyp, kein Ersatz für diese native Integration.

## Reihenfolge vor dem ABI-Freeze

1. AtlasDOS Dateisystem und transaktionale Schreibunterstützung;
   zuverlässige Ressourcen-/Dateilebensdauer.
2. Gemeinsame typisierte ROM-Widgets, Fokus und Ereignisse,
   Window Manager, Menüs und Dialoge samt Alert-Ergebnis.
3. NVDI-inspirierte Beschleunigung: Clipping, dirty rectangles,
   Blitter, begrenzte Glyph-Caches, Messung unter echter Last.
4. Native Designer-Oberfläche innerhalb AtlasEdit. Sprachadapter
   gegen dieselbe versionierte OS-Schnittstelle; keine Kopie
   gemeinsamer Widgets in Programme. Getrennter generierter Code
   und eigener Programmcode; keine automatische Überschreibung.
   Erweiterungen wie Farbiconeditor später gezielt freigeben.

Die bestehende ABI bleibt unverändert. Neue Dienste und Ressourcen
werden über geprüfte Versions-/Capability-Verträge ergänzt statt
Systemnummern willkürlich zu vergeben oder das Betriebssystem
vorzeitig auf alle Zeiten unveränderbar festzuschreiben.

## Tests und Bau

- python3 Tools/test_atlas_resource_designer.py
- python3 Tools/build_atlas_resource_designer.py Designer.html
- python3 Software/simulator/test_atlas_resource_designer_browser.py Designer.html --chromium /path/to/chromium
- python3 Tools/package_atlas_resource_designer.py SDK32.zip Designer.html Designer.zip
- python3 Software/simulator/test_atlas_resource_editor_bridge.py Designer.zip SDK32.zip --chromium /path/to/chromium

Der Entwurf ist unabhängig von der historischen Atari-ABI.
Weitere technische Grundlage: [AtlasOS-Systembibliotheken](atlas_os_gem_libraries_design_v1.md).

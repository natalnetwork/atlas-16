# Entwurf: AtlasOS-Systembibliotheken nach dem Vorbild von GEM und TOS

**Status:** Architekturvorschlag, noch keine neue implementierte oder freigegebene API. Basis: Atlas16-Entwicklungsstand a66401ca, SDK 0.32, Atlas BASIC APP 0.11 und Runtime 0.39. Die native DIR-Maskensuche ist im Emulator bereits geprüft; die Übernahme in die gemeinsame App-API ist noch offen. Vor jeglicher ABI-Erweiterung sind Service-Verträge, Belegungsplan und Tests zu schreiben.

## 1. Was am historischen Vorbild sinnvoll ist

GFA-BASIC 3.0 arbeitet auf zwei Ebenen: Es bietet kurze BASIC-Anweisungen zum Zeichnen und Bedienen der Benutzeroberfläche, gestattet aber zugleich den Aufruf systemeigener Dienste. Seine Dokumentation behandelt:

| Historischer Bereich | Aufgabe | Fundstelle im Handbuch |
|---|---|---|
| GEMDOS | Dateien, Verzeichnisse, Konsole, Prozess- und Speicherfunktionen | S. 10-1; Tabellen 12-4 bis 12-14 (PDF S. 377, 528–538) |
| BIOS/XBIOS | Treibernahe Ein-/Ausgabe, Status, Sektoren, Maus- und Bildschirmfunktionen | S. 10-1; Tabellen ab 12-15 und 12-18 (PDF S. 377, 539, 542) |
| VDI (Teil von GEM) | Geräteunabhängige Zeichenoperationen, Attribute, Raster, Ein-/Ausgabe und Abfragen | S. 10-20 bis 10-23 (PDF S. 396–399) |
| AES (Teil von GEM) | Anwendungsregistrierung, Events, Menüs, Objekte, Formulare, Grafik-Hilfsoperationen, Zwischenablage, Fenster, Ressourcen, Shell | S. 11-1 bis 11-85 (PDF S. 427–511) |
| Einfache BASIC-Oberflächen | höher abstrahierte Ereignis- und Fensterbefehle; nutzen die gleichen Systemdienste | S. 9-1 bis 9-2, 9-23 ff. (PDF S. 339–340, 361 ff.) |

AES behandelt graphische Steuerelemente als objektartige Baumstrukturen mit Beziehungen, Typ, Flags, Zustand und Geometrie (11-4 ff., PDF S.430 ff.). Fenster haben getrennte Erzeugung und Anzeige, sowie Handle und Attribute (11-63 ff., PDF S.489 ff.). Menü und Ereignisbehandlung sind nicht mit der Zeichnung des Textes gleichzusetzen. Resource-Bibliotheken laden Oberflächenbeschreibungen und rechnen Zeichenkoordinaten in Pixelkoordinaten um (11-75, 11-79, PDF S.501, 505). Mehrteilige Beispiele verbinden diese Bibliotheken am Kapitelende (11-86 ff., PDF S.512 ff.).

Das Vorbild ist ein Schichtenmodell, keine Aufforderung zum Nachbau des Atari-68000-ABI. Insbesondere vermeiden wir rohe Speicherzeiger 32-Bit-basierter TOS-Programme, eine direkte Übernahme von alten Systemaufrufnummern und Lizenzrisiken durch Übernahme historischer Implementierungen.

## 2. AtlasOS-Zielarchitektur

```mermaid
flowchart TD
  B["Atlas BASIC"] --> ABI["Versioniertes, sprachneutrales AtlasOS-ABI"]
  C["Atlas C"] --> ABI
  P["AtlasPython / Jack"] --> ABI
  ABI --> A["AtlasAES: Ereignisse, GUI, Fenster, Ressourcen"]
  ABI --> V["AtlasVDI: geprüfte Zeichenaufträge"]
  ABI --> D["AtlasDOS: Konsole, Dateien, Verzeichnisse"]
  A --> V
  A --> D
  ABI --> H["AtlasBIOS / HAL: begrenzte Hardwaredienste"]
  V --> H
  D --> H
  H --> HW["Hack+ / Blitter / HDMI / Geräte / HPS"]
```

Arbeitsnamen, keine bereits vergebene ABI-ID. Bis zu einer geklärten Namensentscheidung verwenden wir beschreibend „Atlas16 Graphics & Application Services“ für die grafischen Schichten. GEM ist das historische Vorbild, kein Produktname oder Kompatibilitätsversprechen für Atlas 16. Alle allgemeinen Desktop-Steuerelemente bleiben im ROM. Die APIs arbeiten mit kontrollierten Handles sowie explizit begrenzten Datenpuffern, nicht mit Hardwareadressen. Der native Konsoleninterpreter und die verschiedenen Compiler bleiben getrennte Sprachclients, die nur dieselben OS-Semantiken verwenden, wenn implementiert. Die Hardware-Revision muss dafür nicht verändert werden.

### Bereits vorhanden, keine neue ABI versprechen

- SDK 0.32 (Spec/atlas_basic_app_11_reference.md, Doc/AtlasBASIC-Handbuch.md): APP TEXT/GUI/BOTH; Ereignisse START, KEY, ACTION, MODE; DRAW; LABEL, LABELU, LABELBUF, TEXTVIEW, BUTTON. Die dokumentierten Widgets kommen aus ROM. Die App besitzt maximal 2048 deklarierte Wörter, höchstens 32 Widgets, maximal eine TEXTVIEW je Frame.
- Spec/atlas_atx3_native_isolated.md: SYS 32/33/34 Ereignisart/Wert/Modus, 35 Beginn Arbeitsframe, 36 Label, 37 Textansicht, 38 Button, 39 Veröffentlichung vorbereiten. SYS35/39 und YIELD werden intern gebraucht und sind nicht als beliebige Benutzerbefehle gedacht. Frame und Zustand werden bei Erfolg gemeinsam übernommen; fehlerhafte Events lassen den letzten gültigen Zustand stehen.
- Spec/atlas_os_api_v1.md: historisches ATX2-ABI 1.0, Dienste SYS1..4 (ABI/OS-Version, Capability, CONSOLE_PUTC). Der optionale Grafikentwurf SYS5..9 ist ein ATX2-Testprofil, keine allgemeine Produktions-API. Nicht dieselben IDs unbesehen für ATX3 wiederverwenden.
- AtlasFS v1: flaches schreibgeschütztes Abbild mit kanonischen ASCII-Dateinamen 1..16 Zeichen, max. 256 Dateien, ohne Ordner. Shell-Funktionen und vorhandene Editor-/Exportpfade sind nicht gleichbedeutend mit frei zugänglichem Dateizugriff normaler BASIC-Apps. Spec/atlasfs_v1.md.
- Die physische FPGA-Abnahme ist separat; Emulator-/RTL-Resultate nicht als Hardware-Abnahme ausgeben.

### AtlasAES – Anwendungsumgebung

| Funktionsgruppe (Entwurfsnamen) | Vorschlag |
|---|---|
| Lebenszyklus | AES_APP_ID(), AES_APP_CAPS(); Registrierung/Abmeldung erledigt das OS automatisch, keine manuelle Doppelregistrierung. |
| Ereignisse | vorhandenes ON-Modell fortführen. Später ON TIMER, ON MENU, ON CLOSE, ON RESIZE, ON FILEDONE; Eventdaten als strukturierter, typisierter Kontext. Ereignisse nur vom OS bzw. gültigem Widget, kein fälschbarer Absender. |
| Fenster | AES_WINDOW_CREATE(flags,x,y,w,h) -> Handle, AES_WINDOW_OPEN, AES_WINDOW_CLOSE, AES_WINDOW_DELETE, AES_WINDOW_RECT. Ausgangspunkt zunächst genau ein App-Fenster und begrenzte Anzahl modaler Dialoge. |
| Objekte | WIDGET-Datensätze erhalten stabilen Objekt-/Aktions-ID; später AES_WIDGET_ENABLE, AES_WIDGET_TEXT, AES_WIDGET_VALUE. ROM zeichnet, verarbeitet Fokus/Tab, deaktiviert Hittest bei gesperrten Elementen. |
| Menüs und Dialoge | MENUBAR, MENUITEM, DIALOG, ALERT als BASIC-Deklarationen für DRAW bzw. transaktionale Aufträge; registrierte Menu-/Dialogaktion im ON-Handler. Keine blockierende zweite Ereignisschleife innerhalb eines Handlers. |
| Ressourcen | Später eigene validierte .ARS-Dateien oder kompakte eingebettete Beschreibungen; Objekt-ID und relative Koordinaten, Strings und Typdaten, keine beliebigen Zeiger. Auflösungsunabhängige Koordinatenumrechnung und gemeinsame IDs für TEXT und GUI. |
| Zwischenablage / Shell | Textpuffer mit begrenzter Länge und expliziter Aktion; Dateiauswahl/App-Start nur durch kontrollierten OS-Dialog, nicht per Host-Aufruf. |

Die niedrigere API kann unter späteren Bibliotheksnamen sichtbar werden, aber BASIC soll weiterhin das einfache deklarative LABEL- und BUTTON-Modell lernen. Die Ereignisverarbeitung in ON-Blöcken ist gegenüber manuell abgefragten AES-Arrays das passende Atlas-Pendant.

### AtlasVDI – Zeichenbibliothek

Erweiterung in Schritten: zuerst Rechteck, Linie und kontrollierter Text, später Kreis, Icons, Rasterkopie, Clipping und Fontauswahl. Vorschläge VDI_LINE x1,y1,x2,y2, VDI_FILLRECT x,y,w,h,color, VDI_TEXT x,y,text$, VDI_CLIP x,y,w,h, VDI_WIDTH(), VDI_HEIGHT(). Aufträge sind Teil eines validierbaren Frames oder eines separat spezifizierten Grafikpuffers. Farbwerte, Koordinaten, Rechtecke, maximale Auftragszahl und Font-/Bitmapressourcen prüfen. Keine Gastschreibzugriffe auf Framebuffer oder Blitter-Register. ROM kann für den Blitter intern optimieren und seinen Abschluss abwarten, ohne Programmiersprachen anzupassen.

### Historisches Performance-Vorbild: NVDI

Die Brüder Sven und Wilfried Behne entwickelten NVDI als schnelleren
Ersatz für Ataris VDI. Das [Interview mit Sven Behne von 1995](https://www.atarimania.com/mags/pdf/atari-world-issue-04.pdf#page=38)
beschreibt den Ausgangspunkt: Die vorhandene Text- und Grafikausgabe
nutzte die Möglichkeiten des Atari nicht vollständig. Die
[originale ASH-Produktseite](https://www.application-systems.de/nvdi/index.html)
beschreibt später die Grafikbeschleunigung, Treiber, skalierbare Fonts
und Druckausgabe. Das [NVDI-3-Handbuch](https://www.atarimania.com/st/files/NVDI-3-_2b_manual.pdf)
erläutert unter anderem das Font-Caching (PDF S. 7) und die beschleunigte
GEMDOS-Textausgabe (PDF S. 6). Die [TOS-Referenz](https://freemint.github.io/tos.hyp/de/VDI_fundamentals.html)
dokumentiert auch Offscreen-Bitmaps, Treibergrenzen und Koordinaten.

**Eigene Atlas-Entwurfsziele:** (1) Rechtecke, Rasterkopien und Scrollen
bei geeigneter Größe durch geprüfte Blitter-Aufträge; (2) nur ungültig
gewordene Regionen neu zeichnen, Clipping und Fensterüberlappung
berücksichtigen; (3) begrenzter Glyphcache mit eindeutigem Font-, Größe-,
Stil- und Generationsschlüssel; (4) gleiche Zeichenauftrags-Semantik für
Bildschirm und künftigen Druckpfad, aber getrennte Treiber; (5) messbare
Verbesserung unter echter Last. Benchmark jeweils gleiche Auflösung,
Font, Inhalt, Anzahl betroffener Pixel und Ereignisse: CPU-Instruktionen,
Blitter-Befehle, DDR-Transfers, Eingabe-zu-Darstellung und 60-Hz-Deadline
(16,67 ms). Referenzrendering und optimierter Pfad müssen denselben
Bildinhalt liefern. Erst danach physische Messwerte nennen. Keine
Übernahme von NVDI-Code, Schnittstellen oder ungesicherten
Leistungsversprechen.

### AtlasDOS – Dateisystem und Betriebssystem

Beginne mit lesenden Funktionen; die bereits geprüfte native DIR-Maskensuche bietet dafür das Verhaltensvorbild (siehe [DIR-Spezifikation](atlas_dir_glob_v1.md)). Der Matcher im Shell-ROM nutzt private Arbeitsdaten; für die App-API muss eine unabhängig zustandsverwaltete Variante geprüft werden. GEMDOS' fsfirst/fsnext (historische Nummern 78/79; gedruckt 12-14, PDF S.538) zeigt den Nutzen des Iterator-Musters: Suchmaske angeben, passende Namen nacheinander abrufen. AtlasDOS braucht dafür keinen globalen DTA-Puffer und keine rohen Zeiger. Vorgeschlagene semantische Schnittstelle:

```text
DOS_FIND_OPEN(mask) -> status, search_handle
DOS_FIND_NEXT(search_handle) -> status, name, size_lo, size_hi
DOS_FIND_CLOSE(search_handle) -> status
DOS_FILE_OPEN(name, READ) -> status, file_handle
DOS_FILE_READ(file_handle, bounded_buffer, requested) -> status, transferred
DOS_FILE_CLOSE(file_handle) -> status
```

Maskensyntax ist für Runtime 0.39 bereits zentral spezifiziert: 1–20 ASCII-Zeichen, A–Z, a–z, 0–9, Punkt, Unterstrich, Bindestrich, Stern und Fragezeichen; * für null oder mehr Zeichen, ? für eines. ASCII-Buchstaben werden unabhängig von der Großschreibung verglichen. Ein abschließendes .* kann auch eine Datei ohne Endung treffen. DIR ohne Maske behält sein bisheriges Ergebnis; DIR *.BAS, DIR W*.*, kein Treffer, leere Datei, maximaler Name und ungültige Maske werden getrennt getestet. Keine FAT- oder Pfadsemantik für das flache AtlasFS v1 erfinden. Separate Statuswerte für Dateiende, keine weiteren Suchtreffer, ungültiges Handle, fehlende Datei, fehlenden Mount, ungültigen Puffer und Schreibschutz. Statuswerte reservieren erst im ABI-Entwurf.

Ein 16-Bit-Hack+-Wort reicht nicht für alle Dateigrößen. Verwende explizite Word-Paare (little endian) bzw. nach oben begrenzte Leseaufträge. Puffer werden relativ zum überprüften App-Speicher adressiert, Länge und Kapazität separat geprüft. Handles tragen Besitzer- und Generationsprüfung; beim Mountwechsel oder App-Ende werden sie ungültig. Ein späteres Schreib-API erfordert transaktionalen AtlasFS-Commit (oder explizit exportiertes neues Abbild), keine versteckten Schreibzugriffe auf SD, HPS oder den PC. Nicht als vorhandenen BASIC-Schlüsselwortsatz dokumentieren.

### AtlasBIOS / HAL – Systemnahe Dienste

Lesende Abfragen von Systemzeit, Bildschirmmodus, Grafik-/Sound-Fähigkeiten und Gerätestatus zuerst; Sound, Netzwerk, Druck und Grafikregister nur als geprüfte Dienste mit privaten ROM-Treibern. MODE bleibt OS-autorisiert; ein Fenster muss nicht den globalen Hardwaremodus ändern. Keine beliebige PEEK/POKE/MMIO-Schnittstelle normaler Apps. Für das Lehrbuch kann der technische Speicherplan aufgeschlüsselt werden, ohne ihn zum freigegebenen App-ABI zu machen.

## 3. Gemeinsame Schnittstelle in der Praxis

Verbindlicher Ist-Pfad: BASIC-Quelltext -> APP-Crosscompiler -> ATX3 -> geprüfter SYS-Aufruf -> native ROM-Routine -> validierter Frame -> renderer. Künftige Erweiterungen sollen an diesem Pfad ansetzen, nicht jede Sprache an die Grafikregister anschließen. C/Python/Jack können kompatible Compiler-Bindings bekommen, sobald die Dienste stabilisiert sind. Eine spätere direkte Atlas-BASIC-Übersetzung im Gast und der native Quellinterpreter müssen getrennt benannt und tatsächlich getestet werden.

### Verbindliche Prüfpunkte für jede neue Funktion

1. Versionierte Spezifikation und Profil-/Capability-Matrix, reservierte Service-ID in zentraler Tabelle; alte Binärformate bytegleich und alte Apps weiter lauffähig.
2. Referenzmodell und Python-/Browser-Compiler mit identischer Semantik; positive Syntax- und negative Grenzfälle.
3. ROM-/Register-Schutz, falsche Handles und Adressen, Pufferauslauf, ungültige IDs, keine Teilveröffentlichung bei Fehler.
4. Native Hack- und CPU-RTL-Prüfung, Kostenmessung (ROM-Wörter, RAM-Budget, VM-Schritte); im vollständigen SDK integrieren und dokumentieren.
5. Reale Offline-Runtime prüfen. FPGA-Fit, Timing, Blitter- und Video-Ausgabe separat abnehmen. Keine neuen Systembibliotheken ohne diese Unterscheidung als 1.0 freigeben.

## 4. Reihenfolge

1. Erledigt im Emulator: DIR-Masken sind spezifiziert und nativ getestet. Eigener isolierter nativer AtlasDOS-Suchkern (DOS1a) mit getrennten Besitzer-Handles ist [geprüft](atlas_dos_find_native_v1.md); DOS1b prüft jetzt die [Größenmetadaten und die Mount-Lebensdauer](atlas_dos_metadata_native_v1.md) in einem isolierten nativen CPU-RTL-Verbund. DOS1c prüft den [geschützten Metadaten-Snapshot im echten Bankadapter](atlas_dos_snapshot_native_v1.md) mit 89,76 % weniger Instruktionen für eine identische 24-Dateien-Suche. DOS1d1 bindet den [Aufbau an den gemeinsamen Verzeichnisparser mit festem ROM-Rücksprungtor](atlas_dos_snapshot_integration_v1.md); DOS1d2 prüft den [internen besitzergebundenen Leser im gemeinsamen ROM](atlas_dos_snapshot_reader_v1.md). Endgültige Besitz-/Mount-Grenzen, öffentlicher App-Aufruf und File-Handles folgen.
2. AtlasDOS lesende Directory-Iteratoren und Dateihandles als erste neue gemeinsame Systembibliothek (exakt definierte Puffer und Status; keine Schreibpfade).
3. AtlasAES im bestehenden ATX3-System festschreiben: zunächst vorhandene Events/Widgets als benannte Gruppen, dann Fenster-/Menü-/Dialogerweiterung.
4. AtlasVDI zeichnende Dienste mit geprüften Renderaufträgen; Messung von Blitterleistung und Clipping.
5. Ressourcen-Tooling, Dateiauswahl, Schreib-/Zwischenablage- und weitere Systemdienste nach unabhängigen Spezifikationen.
6. [Resource Designer und Steuerelement-Audit](atlas_resource_designer_v1.md): PC-Prototyp mit sprachneutraler .ARS, AtlasEdit-Kopie-Integration und geprüftem BASIC-Export; native Fenster/Menüs/Dialoge/Widgets und weitere Sprachbindings folgen. Lehrbuch und SDK-Beispiele synchron mit jeder nachweisbaren Freigabe erweitern. Ein größeres gemeinsames Beispiel (Inventar/Dateibrowser) zeigt die Zusammenarbeit von AtlasDOS, AtlasAES und AtlasVDI.

## 5. Quellen und Abgrenzung

GFA Systemtechnik GmbH (Hrsg.), Manual-Autoren Gottfried P. Engels, Markus C. Görgens, Frank Ostrowski, *GFA-BASIC 3.0 Interpreter Handbuch*, 1. Aufl., Mai 1988; Nutzer-PDF, 580 PDF-Seiten. Relevant insbesondere Kapitel 9–12. Die wichtigsten Referenzseiten 1-3, 1-11, 11-4, 11-26, 11-63, 11-75 und 12-14 wurden auch visuell im Scan geprüft. Das historische Handbuch wird als Vorbild zitiert; keine langen Zitate, kopierten Programme, unveränderte Objektlayouts, Systemnummern oder Abbildungen werden in den Atlas-Entwurf übernommen.

Aktuelle Atlas-Quellen: Doc/AtlasBASIC-Handbuch.md (Lektionen 11–15, Teile III/IV); Spec/atlas_basic_app_11_reference.md, Spec/atlas_atx3_native_isolated.md, Spec/atlas_os_api_v1.md, Spec/atlas_os_graphics_api_draft.md, Spec/atlasfs_v1.md, Software/sdk/atlas_basic_app.py, Tools/test_atlas_basic_book_examples.py. Alle vorgeschlagenen Namen und Verträge in §2 sind Entwurf, nicht Aussage zur derzeitigen Implementierung.

AES2a checked isolated [Window object table and native chrome](atlas_aes_window_core_v1.md)
and [MenuBar/Shutdown design](atlas_aes_menubar_design_v1.md). These are
steps toward the shared library, not public SYS numbers or integrated app
support. Only one active Window, no minimize or background scheduler;
native close request is separate from application-approved deletion.

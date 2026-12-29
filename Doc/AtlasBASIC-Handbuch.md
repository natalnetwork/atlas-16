# Atlas BASIC – Programmieren von Anfang an
### Ein Lehrbuch, Programmierhandbuch und Systemreferenz für Atlas 16

**Autor:** Sebastian Schwiebert  
**Technische Fortschreibung:** ChatGPT, OpenAI  
**Entwicklungsedition:** SDK 0.32 / Runtime 0.39 · Dezember 2026

Ein Computer, den man nicht nur bedient, sondern selbst programmiert und versteht.

- Ohne Programmierkenntnisse beginnen.
- Von der ersten Textausgabe bis zur eigenen interaktiven Anwendung.
- Betriebssystem, ROM-Dienste und Speichergrenzen Schritt für Schritt verstehen.
- Mit vollständiger Sprachreferenz, Übungen, Lösungen und dokumentiertem Entwicklungsweg.

> **Abnahme:** Die Übungen beziehen sich auf die PC-Runtime und die native Hack+-Ausführung im Modell. Die physische Abnahme des vollständigen FPGA-Systems ist ein getrenntes Projektziel.

# Vorwort

Dieses Lehrbuch beginnt mit einer leeren Datei und endet nicht bei einer Liste von Schlüsselwörtern. Sein Zweck ist, zu verstehen, **warum** ein BASIC-Programm etwas auf dem Bildschirm bewirkt, welche Arbeit dabei das Betriebssystem übernimmt und wo die Grenzen des Computers liegen. Wer noch nie programmiert hat, kann direkt in Lektion 1 beginnen.

Atlas BASIC ist eine eigene, an klassische strukturierte BASIC-Dialekte erinnernde Sprache für Atlas 16. Es ist kein vollständiger Nachbau von GFA BASIC. Es gibt im aktuellen Entwicklungsstand drei unterschiedliche Ausführungspfade: den nativen Konsoleninterpreter, den App-Crosscompiler und den älteren ATX2-Crosscompiler. In diesem Buch werden sie ausdrücklich unterschieden. Fast alle Einstiegsprogramme benutzen den nativen Interpreter. Erst danach folgen die interaktive Anwendung und die direkte Verbindung zum Betriebssystem.

Die zugrunde liegende Computerarchitektur verdankt ihre Grundlagen Noam Nisan und Shimon Schocken und ihrem Lehrprojekt Nand2Tetris. Wer tiefer bis zu den Gattern, der CPU, den Bussen und den Peripherie-Schaltungen einsteigen möchte, findet diese im [Atlas16-Systemhandbuch](Atlas16-Lehrbuch.pdf). Das vorliegende Buch ist dagegen ein eigenständiger Band; es setzt dieses Wissen nicht voraus.

**So benutzt du dieses Buch:** Arbeite die Lektionen der Reihe nach durch, bevor du die Sprachreferenz benutzt. Tippe mindestens die ersten Programme selbst ein, ändere jeweils eine Zeile und vergleiche die Ausgabe mit der angegebenen Erwartung. Die Lösungen stehen direkt nach den Aufgaben, damit eine falsche Idee keinen Stillstand verursacht. Historische Quelltexte und Entwicklungsberichte befinden sich am Ende und sind nicht mit der heutigen Sprachreferenz zu verwechseln.

## So liest du die Sprach- und Systemreferenz

Eine Anweisung erledigt eine Aufgabe; eine Funktion liefert einen Wert. PRINT zeigt etwas an, LEN(A$) liefert eine Zahl. Wir unterscheiden in diesem Buch die Aufgabe, die genaue Syntax, Argumente mit Typ und Wertebereich, Ergebnis, Fehlerfälle sowie einen kleinen praktischen Versuch. Bei Systemdiensten erklären wir zusätzlich den Weg vom BASIC-Aufruf über die ROM-Routine bis zum Gerät. Jede Beschreibung nennt das gültige Sprachprofil; Entwürfe zukünftiger Bibliotheken sind keine ausführbaren Befehle.

Dieses Vorgehen orientiert sich an der didaktischen Stärke des GFA-BASIC-3.0-Handbuchs: zunächst selbst programmieren, dann verwandte Befehle gemeinsam untersuchen und schließlich den Aufbau des Betriebssystems kennenlernen. Sprache, Beispiele, Schaltbilder und Schnittstellen von Atlas 16 sind eigenständig.

# Inhaltsverzeichnis

- [Teil I · Dein erstes Programm](#teil-i--dein-erstes-programm)
  - [Lektion 1 – Was ist ein Programm?](#lektion-1--was-ist-ein-programm)
  - [Lektion 2 – Zahlen und Variablen](#lektion-2--zahlen-und-variablen)
  - [Lektion 3 – Eine Entscheidung treffen](#lektion-3--eine-entscheidung-treffen)
  - [Lektion 4 – Eine wiederkehrende Aufgabe automatisieren](#lektion-4--eine-wiederkehrende-aufgabe-automatisieren)
  - [Lektion 5 – Wiederhole, solange eine Bedingung wahr ist](#lektion-5--wiederhole-solange-eine-bedingung-wahr-ist)
  - [Lektion 6 – Eine Liste im Speicher](#lektion-6--eine-liste-im-speicher)
  - [Lektion 7 – Text besteht ebenfalls aus Daten](#lektion-7--text-besteht-ebenfalls-aus-daten)
  - [Lektion 8 – Mit dem Benutzer sprechen](#lektion-8--mit-dem-benutzer-sprechen)
  - [Lektion 9 – Fehler, Grenzen und 16 Bit](#lektion-9--fehler-grenzen-und-16-bit)
  - [Lektion 10 – Dateien, Programme und dauerhaftes Speichern](#lektion-10--dateien-programme-und-dauerhaftes-speichern)
- [Teil II · Vom Konsolenprogramm zur Anwendung](#teil-ii--vom-konsolenprogramm-zur-anwendung)
  - [Lektion 11 – Was ist der Unterschied zwischen Interpreter und Compiler?](#lektion-11--was-ist-der-unterschied-zwischen-interpreter-und-compiler)
  - [Lektion 12 – Ereignisse und die zwei Präsentationen](#lektion-12--ereignisse-und-die-zwei-präsentationen)
  - [Lektion 13 – Die systemnahen Abfragen](#lektion-13--die-systemnahen-abfragen)
  - [Lektion 14 – ROM, RAM und die eingebauten Bedienelemente](#lektion-14--rom-ram-und-die-eingebauten-bedienelemente)
  - [Lektion 15 – Warum ein misslungener Auftrag nicht das Fenster zerstört](#lektion-15--warum-ein-misslungener-auftrag-nicht-das-fenster-zerstört)
  - [Lektion 16 – Systemabfragen in älteren ATX2-Programmen](#lektion-16--systemabfragen-in-älteren-atx2-programmen)
  - [Wie geht es weiter?](#wie-geht-es-weiter)
- [Teil III · Sprachreferenz und Beispiele](#teil-iii--sprachreferenz-und-beispiele)
  - [1. Das erste eigene Programm](#1-das-erste-eigene-programm)
  - [2. Grammatik und Daten](#2-grammatik-und-daten)
  - [3. Ausdrücke und Vergleiche](#3-ausdrücke-und-vergleiche)
  - [4. Kontrollfluss](#4-kontrollfluss)
  - [5. Ereignisse und die gemeinsame Oberfläche](#5-ereignisse-und-die-gemeinsame-oberfläche)
  - [6. Oberfläche: vollständige Widget-Syntax](#6-oberfläche-vollständige-widget-syntax)
  - [7. Der native BASIC-Interpreter](#7-der-native-basic-interpreter)
  - [8. Was Compiler und ROM garantieren](#8-was-compiler-und-rom-garantieren)
  - [9. Ein eigenes Programm ohne PC-Compiler speichern](#9-ein-eigenes-programm-ohne-pc-compiler-speichern)
  - [10. Native FOR-Schleifen und Textausgabe](#10-native-for-schleifen-und-textausgabe)
  - [11. Native Arrays: ein Wert an jeder Adresse](#11-native-arrays-ein-wert-an-jeder-adresse)
  - [12. Zeichenketten und LEN](#12-zeichenketten-und-len)
  - [13. Direkt aus dem Editor testen](#13-direkt-aus-dem-editor-testen)
  - [14. Grammatik und Grenzen des nativen Dialekts](#14-grammatik-und-grenzen-des-nativen-dialekts)
  - [15. Zeichenkettenfunktionen: LEFT$, RIGHT$, MID$, ASC](#15-zeichenkettenfunktionen-left-right-mid-asc)
  - [16. Fehlerbehandlung und direktes Testen](#16-fehlerbehandlung-und-direktes-testen)
  - [17. Zeichenketten vergleichen: IF und WHILE](#17-zeichenketten-vergleichen-if-und-while)
  - [18. Interaktive Eingabe: INPUT](#18-interaktive-eingabe-input)
  - [19. Eigene Eingabeaufforderungen](#19-eigene-eingabeaufforderungen)
  - [20. Restberechnung mit MOD](#20-restberechnung-mit-mod)
  - [21. Text eingeben mit INPUT A$](#21-text-eingeben-mit-input-a)
  - [22. Text in Zahlen umwandeln: VAL(A$)](#22-text-in-zahlen-umwandeln-vala)
  - [23. Zahlen als Text: STR$(Ausdruck)](#23-zahlen-als-text-strausdruck)
  - [24. Zeichenketten verketten](#24-zeichenketten-verketten)
  - [25. Ein Zeichen erzeugen: CHR$(Ausdruck)](#25-ein-zeichen-erzeugen-chrausdruck)
  - [26. Eine interaktive App direkt testen](#26-eine-interaktive-app-direkt-testen)
  - [27. Kompilieren und dauerhaft speichern](#27-kompilieren-und-dauerhaft-speichern)
  - [28. Zeichenketten in interaktiven APPs](#28-zeichenketten-in-interaktiven-apps)
  - [29. Eine gemeinsame Texteingabe für TEXT und GUI](#29-eine-gemeinsame-texteingabe-für-text-und-gui)
  - [30. Stringvariable in ROM-Bedienelementen](#30-stringvariable-in-rom-bedienelementen)
  - [31. Fehler in der APP erkennen und beheben](#31-fehler-in-der-app-erkennen-und-beheben)
  - [32. RIGHT$ und MID$: Text in der Mitte bearbeiten](#32-right-und-mid-text-in-der-mitte-bearbeiten)
  - [33. Zahleneingabe in APPS: STR$ und VAL](#33-zahleneingabe-in-apps-str-und-val)
  - [34. Zeichenketten als Bedingung in IF und WHILE](#34-zeichenketten-als-bedingung-in-if-und-while)
  - [35. Zwei Zeichenketten zusammenfügen](#35-zwei-zeichenketten-zusammenfügen)
  - [36. Ganzzahlige Reste und zyklische Zähler](#36-ganzzahlige-reste-und-zyklische-zähler)
  - [37. Groß- und Kleinschreibung](#37-groß--und-kleinschreibung)
- [Teil IV · Vollständige Referenz des App-Profils](#teil-iv--vollständige-referenz-des-app-profils)
  - [Vollständige App-Grammatik und Systemdienste](#vollständige-app-grammatik-und-systemdienste)
  - [Grafik- und Dateidienste: Aufbau der Systembibliotheken](#grafik--und-dateidienste-aufbau-der-systembibliotheken)
  - [Ein Werkstattprogramm in zwei Darstellungen](#ein-werkstattprogramm-in-zwei-darstellungen)
  - [Historische Literatur](#historische-literatur)
- [Teil V · Der Entwicklungsweg und die Implementierung](#teil-v--der-entwicklungsweg-und-die-implementierung)
- [Stichwortregister](#stichwortregister)

# Teil I · Dein erstes Programm

## Lektion 1 – Was ist ein Programm?

Ein Programm ist eine Folge von Anweisungen. Die CPU (der Prozessor) führt die Maschinenbefehle aus, während das Betriebssystem unter anderem Ein- und Ausgabe organisiert. BASIC ist eine Hochsprache: Statt einzelne Maschinenwörter zu schreiben, verwendest du verständlichere Wörter wie PRINT.

Mit dem Atlas16-SDK kannst du diese Arbeit auf deinem PC beobachten. Entpacke SDK 0.32 vollständig, öffne **Atlas16-Desktop-Runtime-0.38.html** in einem Browser und drücke Start. APPS32.IMG und ATLAS.FNT werden automatisch geladen. Du brauchst weder einen FPGA noch eine Installation von Python für den ersten Versuch.

Gib an der AtlasOS-Eingabeaufforderung `NEW WELT.BAS` ein. Nun öffnet sich AtlasEdit, der Editor – also das Werkzeug zum Schreiben von Text. Tippe den Quelltext. Groß- oder Kleinschreibung der Schlüsselwörter spielt keine Rolle. Die Anführungszeichen müssen gerade ASCII-Zeichen sein, nicht typografische Anführungszeichen.

[Quelltext: 01-HELLO.BAS](basic_examples/01-HELLO.BAS)

```basic
PRINT "Hello World"
EXIT 0
```

![Ausschnitt des tatsächlichen AtlasEdit in Runtime 0.38: selbst eingegebene zwei BASIC-Zeilen.](figures/basic-sdk32-hello-editor.png)

Klicke auf **BASIC testen**. Das ist keine Python-Auswertung auf dem PC: Die Runtime lädt deinen Quelltext in einen unabhängigen Gast, in dem die native Hack+-CPU den BASIC-Interpreter ausführt. Das Ergebnis wird unterhalb des Bildschirms angezeigt. Erwartet: Hello World, anschließend BASIC OK 0.

![Ausschnitt des tatsächlichen Test-Ergebnisses aus dem zweiten Gast.](figures/basic-sdk32-hello-result.png)

```mermaid
flowchart TD
 E["Du schreibst Quelltext"] --> F["AtlasEdit im Gast"]
 F --> T["Test: zweiter Gast"]
 T --> B["ROM BASIC-Interpreter"]
 B --> C["Hack+-CPU"]
 C --> O["Konsolenausgabe"]
```

PRINT ist die Anweisung zur Ausgabe. Was in Anführungszeichen steht, ist Text. EXIT 0 beendet das Programm mit dem Rückgabewert Null. Dieser Wert wird an die aufrufende Shell zurückgegeben. Die Shell ist das Programm, mit dem du Befehle wie BASIC oder OPEN ausführst. Der Rückgabewert ersetzt nicht den Text auf dem Bildschirm.

**Versuch:** Ändere Hello World in Hallo Atlas. Ändere danach EXIT 0 in EXIT 7. Die Ausgabe lautet Hallo Atlas, der Rückgabewert ist 7. Das sind zwei voneinander unabhängige Ergebnisse.

Eine vorhandene Datei lässt sich mit `OPEN COUNT.BAS` öffnen. `DIR` zeigt die Dateien des eingebundenen Abbilds. Der Editor arbeitet mit einer Kopie; beim Test bleibt deine Datei erhalten. Die Schritte zum dauerhaften Speichern stehen in Lektion 10.

## Lektion 2 – Zahlen und Variablen

Eine Variable ist ein benannter Speicherplatz. Stell dir A als Schachtel mit der Aufschrift A vor. A=7 legt die Zahl 7 hinein; A=8 ersetzt die alte Zahl. Das Gleichheitszeichen in einer Zuweisung bedeutet also nicht „sind beide Seiten schon gleich?“, sondern „berechne rechts und speichere links“.

[Quelltext: 02-ZAHLEN.BAS](basic_examples/02-ZAHLEN.BAS)

```basic
A=7
B=3
PRINT A+B
PRINT A*B
PRINT A/B
PRINT A MOD B
EXIT 0
```

Erwartet werden 10, 21, 2 und 1. Division ist hier ganzzahlig: 7 durch 3 ergibt 2; MOD liefert den verbleibenden Rest 1. Es gibt keine Fließkommazahlen. Multiplikation, Division und MOD werden vor Addition und Subtraktion berechnet. Klammern ändern die Reihenfolge.

Im nativen Interpreter heißen Zahlenvariablen A bis Z. Sie müssen vor dem ersten Lesen einen Wert erhalten. Das ist absichtlich anders als die späteren App-Deklarationen.

| Zeichen | Rechenoperation | Beispiel |
|---|---|---|
| + | Addition | 7+3 = 10 |
| - | Subtraktion | 7-3 = 4 |
| * | Multiplikation | 7*3 = 21 |
| / | Ganzzahldivision | 7/3 = 2 |
| MOD | Rest | 7 MOD 3 = 1 |

### Werkstattversuch: Preis berechnen

[Quelltext: PREIS.BAS](basic_workshops/PREIS.BAS)

Lege an der AtlasOS-Eingabeaufforderung eine neue Datei mit NEW PREIS.BAS an. Gib den folgenden Text in AtlasEdit ein und wähle **BASIC testen**.

```basic
A=4
B=12
PRINT A*B
EXIT 0
```

Der Atlas gibt 48 aus. A bezeichnet hier die Anzahl, B den Preis einer Einheit. Die dritte Zeile multipliziert beide Zahlen und zeigt das Ergebnis an. In der vierten Zeile geben wir dem aufrufenden Programm den erfolgreichen Abschlusscode 0 zurück. Bildschirmtext und Rückgabewert sind voneinander unabhängig.

Ändere A von 4 auf 5. Erwartetes Ergebnis: 60. Ersetze anschließend in der dritten Zeile das Sternchen durch ein Pluszeichen. Warum erscheint nun 17?

Verwende für Geld ganzzahlige Cent oder andere kleinste Einheiten; nicht Dezimalbrüche.

## Lektion 3 – Eine Entscheidung treffen

Ein Programm kann sich abhängig von einer Bedingung unterschiedlich verhalten. IF beginnt eine Entscheidung, THEN leitet den ersten Zweig ein, ELSE den alternativen Zweig und ENDIF schließt ihn ab. Die Einrückung macht sichtbar, welche Zeilen in dem Block liegen; der Interpreter entscheidet anhand der Schlüsselwörter.

[Quelltext: 03-TEST.BAS](basic_examples/03-TEST.BAS)

```basic
A=12
IF A>=10 THEN
  PRINT "Gross"
ELSE
  PRINT "Klein"
ENDIF
EXIT 0
```

Erwartet: Gross. A ist 12 und damit mindestens 10. Wenn du A=9 schreibst, erscheint Klein.

```mermaid
flowchart TD
 A["A = 12"] --> B{"A mindestens 10?"}
 B -->|Ja| C["PRINT Gross"]
 B -->|Nein| D["PRINT Klein"]
 C --> E["EXIT 0"]
 D --> E
```

Vergleiche verwenden =, <>, <, <=, > und >=. In einer IF-Bedingung prüft = auf Gleichheit; außerhalb einer Bedingung weisen wir damit einer Variablen einen Wert zu. Bei Zahlen bedeutet Null falsch und ein Wert ungleich Null wahr. In der nativen Sprache ist IF 0 THEN ein Block, der nicht ausgeführt wird.

**Übung:** Gib Gerade aus, wenn A MOD 2 = 0. Sonst gib Ungerade aus. **Lösung:** IF A MOD 2 = 0 THEN, PRINT "Gerade", ELSE, PRINT "Ungerade", ENDIF.

## Lektion 4 – Eine wiederkehrende Aufgabe automatisieren

Mit FOR zählst du eine bekannte Anzahl von Wiederholungen. I beginnt bei 1; NEXT I erhöht I und entscheidet, ob der Schleifenrumpf noch einmal ausgeführt wird. S sammelt die Summe.

[Quelltext: 04-SUMME.BAS](basic_examples/04-SUMME.BAS)

```basic
S=0
FOR I=1 TO 5
  S=S+I
NEXT I
PRINT S
EXIT S
```

Erwartet: 15; Rückgabewert 15. So verändert sich der Speicher nach jeder Wiederholung:

| Durchlauf I | S vorher | S nachher |
|---:|---:|---:|
| 1 | 0 | 1 |
| 2 | 1 | 3 |
| 3 | 3 | 6 |
| 4 | 6 | 10 |
| 5 | 10 | 15 |

Standardmäßig ist die Schrittweite 1. FOR I=5 TO 1 STEP -2 zählt 5, 3, 1. Die Grenze und die Schrittweite werden beim Eintritt berechnet. STEP 0 ist verboten; ein Zähler darf nicht durch Überlauf zu einem scheinbar unendlichen Durchlauf werden.

**Übung:** Addiere 2, 4, 6, 8 und 10. **Lösung:** FOR I=2 TO 10 STEP 2, S=S+I, NEXT I, mit S=0 davor. Ergebnis 30.

## Lektion 5 – Wiederhole, solange eine Bedingung wahr ist

WHILE ist die zweite Schleifenform. Sie prüft vor jedem Durchlauf eine Bedingung; WEND springt zurück zur Prüfung. Benutze sie, wenn du die Wiederholungszahl noch nicht kennst.

[Quelltext: 05-ZAEHLER.BAS](basic_examples/05-ZAEHLER.BAS)

```basic
A=3
WHILE A>0
  PRINT A
  A=A-1
WEND
EXIT 0
```

Erwartet: 3, 2, 1. Wenn A=0 erreicht ist, ist A>0 falsch und das Programm endet. Vergisst du A=A-1, wird die Bedingung nie falsch. AtlasOS bricht den Lauf dann mit einem Budgetfehler ab, statt den Computer dauerhaft in der Schleife zu belassen.

**Übung:** Starte A bei 1, gib A aus und verdopple A bei jeder Runde, solange A<20. Lösung: 1, 2, 4, 8, 16 mit A=A*2.

## Lektion 6 – Eine Liste im Speicher

Ein Array ist eine Gruppe gleichartiger Speicherplätze. DIM A(3) reserviert drei Wörter. Die Indexnummer zählt von 0 an, deshalb sind A(0), A(1) und A(2) erlaubt, A(3) ist bereits außerhalb des Bereichs.

[Quelltext: 06-LISTE.BAS](basic_examples/06-LISTE.BAS)

```basic
DIM A(3)
A(0)=5
A(1)=7
A(2)=9
S=0
FOR I=0 TO 2
  S=S+A(I)
NEXT I
PRINT S
EXIT S
```

Erwartet: 21. Der Zähler I wählt eines der drei Elemente aus. Ein Maschinenwort des Atlas umfasst 16 Bits. In der echten Maschine werden Arrayelemente durch berechnete Wortadressen angesprochen; BASIC prüft den Index, bevor die Speicheradresse benutzt wird.

```mermaid
flowchart LR
 I["Index I"] --> C{"0 bis 2?"}
 C -->|Ja| A["A(0) | A(1) | A(2)"]
 C -->|Nein| E["BASIC ERROR 10"]
 A --> S["Wert zur Summe"]
```

Native Arrays werden als feste Anzahl Wörter deklariert (maximal 32 Elemente je Array, 26 Namen). Der App-Dialekt hat andere Grenzen. BASIC lässt dich daher nicht mit einem ungültigen Index in den Speicher eines anderen Programms greifen.

**Übung:** ändere das dritte Element von 9 auf 11. Ergebnis 23. Füge PRINT A(3) hinzu; es entsteht ein Fehler 10, die zuvor gepufferte Ausgabe wird nicht veröffentlicht.

## Lektion 7 – Text besteht ebenfalls aus Daten

Ein String ist eine Zeichenkette, also eine Folge von Zeichen. Native Stringnamen haben ein Dollarzeichen: A$ ist eine Zeichenkette, A ist eine Zahl. Das Pluszeichen kann Zeichenketten zusammenfügen, wenn beide Operanden Text sind.

[Quelltext: 07-TEXT.BAS](basic_examples/07-TEXT.BAS)

```basic
A$="Atlas"
B$="Hallo "+A$
PRINT B$
PRINT LEN(B$)
PRINT ASC(A$)
EXIT 0
```

Erwartet: Hallo Atlas, 11 und 65. LEN liefert die Anzahl sichtbarer Zeichen; ASC liefert den Code des ersten Zeichens. Der Buchstabe A hat im ASCII-Zeichensatz den Dezimalcode 65. CHR$(65) erzeugt umgekehrt den Text "A". STR$ wandelt eine Zahl in Text um, VAL(A$) einen gültigen Dezimaltext in eine Zahl. Diese Umwandlungen sind ausdrücklich – BASIC mischt Zahl und Text nicht automatisch.

Warum gibt es eine Grenze? Der native Interpreter verwaltet einen begrenzten, pro Lauf neu angelegten Textspeicher. Eine Zeichenkette ist intern ein Deskriptor aus Adresse und Länge. Alte Kopien bleiben gültig, wenn ein Name neu zugewiesen wird. Der Speicher ist nicht unbegrenzt; bei Überlauf meldet das System Fehler statt unkontrolliert andere Daten zu überschreiben.

**Übung:** Setze A$="42", PRINT VAL(A$) und PRINT VAL(A$)+1. Die Ausgaben sind 42 und 43. Mit B$=STR$(43) kannst du anschließend wieder einen Text erzeugen.

### Zum Nachschlagen: LEN

**Aufgabe:** Länge eines Textes bestimmen.

**Syntax:** LEN(stringname)

**Parameter:** stringname bezeichnet eine Zeichenkettenvariable (String). Die Länge zählt vorhandene Zeichen; eine leere Zeichenkette hat die Länge null.

**Ergebnis:** Eine Ganzzahl. **Profil:** nativer Konsoleninterpreter, SDK 0.32 und Runtime 0.39. Eine nicht zugewiesene Stringvariable führt zu Fehler 4. Die APP-Syntax für LEN ist separat in Teil IV beschrieben.

[Quelltext: LAENGE.BAS](basic_workshops/LAENGE.BAS)

```basic
A$="Atlas"
PRINT LEN(A$)
EXIT 0
```

Der Interpreter zeigt 5. Das Wort Atlas enthält fünf Zeichen. Ändere die Zuweisung zu A$="": Die Ausgabe soll jetzt 0 sein. Eine beliebige Speicheradresse brauchst du nicht zu berechnen.

## Lektion 8 – Mit dem Benutzer sprechen

INPUT nimmt eine Eingabe entgegen und speichert sie in einer Variablen. Der Text vor dem Semikolon ist eine Eingabeaufforderung, keine zusätzliche PRINT-Anweisung.

[Quelltext: 08-EINGABE.BAS](basic_examples/08-EINGABE.BAS)

```basic
INPUT "Erste Zahl: ";A
INPUT "Zweite Zahl: ";B
PRINT A+B
EXIT A+B
```

Gib 20 und danach 22 ein, jeweils mit Enter. Das Ergebnis lautet 42, Rückgabewert 42. Das Programm hält während der Eingabe an einem wohldefinierten Punkt an. Es verschwendet nicht dauerhaft CPU-Zeit in einer ununterbrechbaren Schleife.

```mermaid
flowchart TD
 B["BASIC: INPUT A"] --> S["Interpreter hält Kontext"]
 S --> K["OS: Tastatur und Eingabepuffer"]
 K --> P{"Gültige Dezimalzahl?"}
 P -->|Nein| K
 P -->|Ja| R["Variablenwert speichern"]
 R --> N["Interpreter setzt nächste Zeile fort"]
```

Das Betriebssystem beziehungsweise die Gast-Runtime vermittelt Tastatureingabe. Die BASIC-Anweisung wird auf der nativen CPU ausgeführt. Numerische INPUT-Werte akzeptieren -32768 bis 32767, mit optionalem Vorzeichen und höchstens sechs Zeichen. Bei ungültigem Inhalt fragt das Programm erneut, ohne den Wert zu übernehmen. ESC bricht ab (Status 11). `INPUT "Name: ";A$` erlaubt im nativen Interpreter Text. Die Ausgabeaufforderung darf höchstens 64 sichtbare Zeichen haben. In Quelltexten verwendet Atlas BASIC bewusst druckbares ASCII: für Gross, Rueckgabe oder ue wird kein Unicode-Glyphencodierer vorausgesetzt.

PRINT-Ausgaben werden erst beim erfolgreichen Abschluss veröffentlicht; die tatsächlichen Eingabeaufforderungen und bereits eingetippten Zeichen werden sofort angezeigt. Das ist eine ergonomische Sicherheitsentscheidung: Ein später fehlerhaftes Rechenprogramm soll keine halbfertigen Ergebnisse als gültig präsentieren.

**Übung:** frage eine Zahl A ab und gib A*2 aus. Probiere 20, -3 und eine ungültige Zahl wie 32768. Das erwartete Verhalten sind 40, -6 und eine erneute Eingabe statt eines heimlichen Überlaufs.

## Lektion 9 – Fehler, Grenzen und 16 Bit

Ein einzelnes Bit kann zwei Zustände darstellen. Mit 16 Bits sind 65536 verschiedene Muster möglich, von 0 bis 65535. Als Zweierkomplementzahlen interpretiert repräsentieren dieselben Muster -32768 bis 32767. Die CPU berechnet mit begrenzten Wörtern; im BASIC-Dialekt sind Addieren und Multiplizieren modulo 65536.

[Quelltext: 09-GRENZE.BAS](basic_examples/09-GRENZE.BAS)

```basic
PRINT 32767+1
PRINT -7/3
PRINT -7 MOD 3
EXIT 0
```

Erwartet: -32768, -2 und -1. Auf dem Computer gilt also nicht immer die übliche Rechnung mit beliebig großen mathematischen Zahlen. Division rundet gegen Null; der Rest hat das Vorzeichen des Dividenden.

Der zweite Versuch demonstriert bewusst einen Fehler:

[Quelltext: 10-FEHLER.BAS](basic_examples/10-FEHLER.BAS)

```basic
PRINT "Noch nicht sichtbar"
PRINT 7/0
EXIT 0
```

Erwartet: BASIC ERROR 8 LINE 2. Die erste Ausgabe wird nicht veröffentlicht, weil das gesamte Programm scheitert. Fehlercodes sind keine willkürlichen Zahlen, sondern ein Vertrag zwischen Interpreter, Shell und Anwender. Die vollständige Liste und Grenzen stehen in der Sprachreferenz (Kapitel 7 und 14).

**Fehlersuche:** Prüfe zuerst die gemeldete Zeile. Entferne Unnötiges, teste mit kleineren Zahlen, prüfe Arraygrenzen sowie definierte Variablen. Der Editor erkennt die Sprache anhand von .BAS, hebt die Schlüsselwörter hervor und unterstützt die Einrückung. Für die erste Übung ist ein eigener Debugger nicht erforderlich.

## Lektion 10 – Dateien, Programme und dauerhaftes Speichern

Eine Datei enthält Daten auf einem Speichermedium. Die Dateiendung .BAS steht für Quelltext; .ATX steht für ein ausführbares Atlas-Programm. Ein Abbild (.IMG) ist ein PC-Datensatz, der die Sektoren eines AtlasFS-Laufwerks enthält. MOUNT bindet das ausgewählte Laufwerk ein; es ist kein BASIC-Befehl, sondern ein AtlasOS-Shellkommando.

| AtlasOS / Runtime | Bedeutung |
|---|---|
| DIR | Anzeigen, welche Dateien vorhanden sind |
| DIR *.BAS | BASIC-Dateien suchen (Runtime 0.39) |
| DIR W*.* | Namen, die mit W beginnen, suchen (Runtime 0.39) |
| MORE | Weitere Ergebnisse der aktuellen Suche (Runtime 0.39) |
| OPEN NAME.BAS | Bestehende Quelle als editierbare Kopie öffnen |
| NEW NAME.BAS | Neues Dokument im Editor beginnen |
| BASIC NAME.BAS | Native Konsolenquelle interpretieren |
| RUN NAME.ATX | Ausführbares Programm starten |
| RUNGUI NAME.ATX | Ausführbare GUI-App starten |
| MOUNT | Zugeordnetes AtlasFS-Medium einbinden |

### Systemnaher Versuch: Dateien nach einer Maske suchen

Öffne die Runtime 0.39 (separates DIR-Update für SDK 0.32). Gib DIR *.BAS ein. Das Sternchen steht für beliebig viele Zeichen, das Fragezeichen für genau eines. DIR W*.* zeigt Namen mit W am Anfang, auch ohne Endung. DIR TEST?.BAS findet beispielsweise TEST1.BAS, nicht TEST12.BAS. Die Suche ignoriert Groß-/Kleinschreibung. Eine gültige Maske ohne Treffer ergibt NO MATCHES; ein unzulässiger Pfad oder eine ungültige Maske INVALID MASK. MORE setzt die gefilterte Liste fort; ein neues DIR oder MOUNT beendet die alte Suche.

**Unter der Haube:** Der Shell-Befehl arbeitet mit einer geprüften Liste der Dateien im Gast-RAM. Er liest die Dateinamen, vergleicht sie mit der Maske und merkt sich passende Einträge für die nächste Seite. Die Datei selbst wird weder geöffnet noch beschrieben. Dieses Verfahren ist ein Vorbild für die künftigen AtlasDOS-Suchdienste; es ist noch kein allgemeiner Dateizugriff aus BASIC.

Im SDK 0.32 kannst du deinen Editorpuffer mit **Quelltext exportieren** als PC-Datei sichern; die ausdrücklich erzeugte Abbild-Kopie ist ein neues AtlasFS-Abbild. Das Original bleibt unverändert. Bei einer neuen Datei: Exportiere unter dem Namen WELT.BAS und wähle anschließend die neue .IMG-Datei im Runtime-Startdialog. Mit MOUNT (bei Bedarf), DIR und BASIC WELT.BAS kannst du das gespeicherte Programm wieder laden und ausführen. Das ist noch kein beschreibbarer nativer Dateisystemtreiber; eine automatische Schreiboperation auf SD-Karte ist nicht freigegeben.

Wenn Python installiert ist, kann das PC-Werkzeug die gleiche Dateisystemstruktur erzeugen:

```bash
python3 sdk/atlasfs.py copy APPS32.IMG MEIN.IMG WELT.BAS=WELT.BAS
```

Dieses Werkzeug arbeitet ausdrücklich auf dem PC; nicht an der AtlasOS-Konsole eintippen. Die Ausgabedatei muss neu sein. Unter Windows steht bei Bedarf py -3 statt python3. Details zum Export und Abbild in Referenzkapitel 9 und 27.

# Teil II · Vom Konsolenprogramm zur Anwendung

## Lektion 11 – Was ist der Unterschied zwischen Interpreter und Compiler?

In den ersten zehn Lektionen hast du Quelltext geschrieben, den der native BASIC-Interpreter auf der Hack+-CPU direkt untersucht. Für interaktive APP-Programme gibt es einen anderen Weg. Ein Compiler – der Übersetzer – liest den Quelltext und erzeugt ausführbaren ATX3-Bytecode. Der native AtlasOS-ROM-Interpreter der App-Engine führt die kompakte Form aus und benutzt seine eigenen Systemdienste. Der Compiler läuft im PC-Browser oder als Python-Werkzeug, nicht auf dem Atlas16.

```mermaid
flowchart TD
 Q["Datei .BAS"] --> K{"APP-Kopf?"}
 K -->|Nein| N["Nativer BASIC-Interpreter"]
 K -->|Ja| C["PC-Crosscompiler"]
 C --> A["ATX3-Datei"]
 A --> V["Native App-VM im ROM"]
 N --> O["AtlasOS und Hack+-CPU"]
 V --> O
```

Hier ist deine erste App. Erstelle eine neue .BAS-Datei, tippe sie im AtlasEdit ein und klicke **APP testen (TEXT)**. Erwartet: Hallo Atlas und 42 an den angegebenen Textpositionen.

[Quelltext: 11-APP.BAS](basic_examples/11-APP.BAS)

```basic
APP TEXT
DRAW TEXT
  LABEL 1,1,"Hallo Atlas"
  LABEL 1,3,42
ENDDRAW
```

APP TEXT bezeichnet ein reines Textprogramm. DRAW TEXT ist der Zeichenblock, der die sichtbare Oberfläche beschreibt. LABEL 1,1 bedeutet: Spalte 1, Zeile 1 (nullbasiert, also die zweite Spalte und zweite Zeile). ENDDRAW beendet den Zeichenblock. In diesem Profil gibt es keinen BUTTON und keinen nativen PRINT-Befehl.

## Lektion 12 – Ereignisse und die zwei Präsentationen

Eine App reagiert auf Ereignisse, statt wie ein Konsolenprogramm einmal von oben bis unten zu laufen. ON START wird einmal beim Start ausgeführt. ON KEY reagiert auf eine Taste; ON ACTION reagiert auf eine GUI-Aktion. Das Programm speichert die Daten in einem gemeinsamen Zustand. DRAW TEXT bzw. DRAW GUI beschreibt dessen jeweilige Darstellung.

[Quelltext: 12-ZAEHLER-APP.BAS](basic_examples/12-ZAEHLER-APP.BAS)

```basic
APP BOTH
DIM N
ON START
  N=0
ENDON
ON KEY
  IF EVENTVALUE()=43 THEN
    N=N+1
  ENDIF
ENDON
ON ACTION
  IF EVENTVALUE()=1 THEN
    N=N+1
  ENDIF
ENDON
DRAW TEXT
  LABEL 1,1,"Plus druecken"
  LABEL 1,3,N
ENDDRAW
DRAW GUI
  BUTTON 12,12,80,30,1,"+"
  LABEL 12,60,N
ENDDRAW
```

Starte sie im TEXT-Modus. N beginnt bei 0; drücke + (ASCII 43). N wird 1. F1 wechselt in den Grafikmodus, in dem der Button sichtbar ist. Klicke +: das native Betriebssystem liefert Aktion 1, N wird 2. F1 zurück in den Textmodus zeigt weiterhin 2.

```mermaid
flowchart TD
 K["Tastatur: + (43)"] --> E["ON KEY"]
 B["GUI-Button: ID 1"] --> A["ON ACTION"]
 E --> S["Gemeinsames N"]
 A --> S
 S --> T["DRAW TEXT"]
 S --> G["DRAW GUI"]
 T --> R["ROM-Zeichnen"]
 G --> R
```

Die beiden Ansichten sind keine zwei getrennten Anwendungen. DIM N deklariert den persistenten Zahlenwert, ON START initialisiert ihn, ON KEY und ON ACTION verändern denselben Speicher. BUTTON erhält Position, Größe, Aktions-ID und Beschriftung. Er ist keine Funktion, die du selbst in Pixeln implementieren musst. Das vorhandene ROM übernimmt Darstellung und Ereignisübergabe.

**Übung:** füge einen zweiten GUI-Button mit ID 2 hinzu und stelle im ON ACTION-Block mit IF ... ELSE fest, welche ID empfangen wurde. Ziehe bei ID 2 eins ab. Die Beispielfassung COUNTER.BAS auf dem SDK-Abbild implementiert genau diese beiden Richtungen. F1 und ESC sind Runtime-/Systemaktionen, keine BASIC-Variablen.

![Ausschnitt der tatsächlichen GUI-Vorschau von COUNTER.BAS aus SDK 0.32, vor der ersten Eingabe: zwei native Buttons und der gemeinsame Zähler.](figures/basic-sdk32-counter-gui.png)

## Lektion 13 – Die systemnahen Abfragen

Eine Systemfunktion macht eine Information des Computers zugänglich, ohne dass du ihre Speicheradresse kennen musst. Im APP-Dialekt sind drei Abfragen implementiert. Sie haben leere Klammern, weil du ihnen keine Argumente übergeben musst.

| Funktion | Wert / Zweck |
|---|---|
| EVENTKIND() | START=0, KEY=1, ACTION=2, MODE=3 |
| EVENTVALUE() | Tastencode, Button-ID oder 0 bei START/MODE |
| DISPLAYMODE() | TEXT=1, GUI=2 |

**Aufgabe:** Den Auslöser einer App-Aktion eindeutig bestimmen. **Syntax:** EVENTKIND(), EVENTVALUE(), DISPLAYMODE(). **Parameter:** keine. **Ergebnis:** jeweils ein 16-Bit-Wort; die Tabellen zeigen die zulässigen Werte. **Profil:** APP 0.11, SDK 0.32 und Runtime 0.39, nicht der native Konsoleninterpreter. **Fehlervermeidung:** EVENTVALUE() immer im Zusammenhang mit der Ereignisart auswerten. Ein Tastencode 65 ist kein Button mit ID 65.

**Unter der Haube:** Sie lesen den vom Betriebssystem bereitgestellten Ereigniskontext. In der App-VM sind dies die SYS-Aufrufe 32, 33 und 34. SYS bedeutet: ein kontrollierter Aufruf an den Systemdienst statt direkter Schreibzugriff auf Geräte. Er liefert ein 16-Bit-Wort zurück.

[Quelltext: 13-SYSTEM.BAS](basic_examples/13-SYSTEM.BAS)

```basic
APP BOTH
DIM K
DIM V
DIM M
ON START
  K=EVENTKIND()
  V=EVENTVALUE()
  M=DISPLAYMODE()
ENDON
ON KEY
  K=EVENTKIND()
  V=EVENTVALUE()
  M=DISPLAYMODE()
ENDON
ON MODE
  K=EVENTKIND()
  V=EVENTVALUE()
  M=DISPLAYMODE()
ENDON
DRAW TEXT
  LABEL 1,1,K
  LABEL 1,2,V
  LABEL 1,3,M
ENDDRAW
DRAW GUI
  LABEL 12,12,K
  LABEL 12,40,V
  LABEL 12,68,M
ENDDRAW
```

Im TEXT-Modus zeigt der Start 0,0,1. Drücke das große A (ASCII 65): 1,65,1. Wechsle mit F1: 3,0,2. Damit kannst du die Kommunikation zwischen System und deinem Programm direkt beobachten. Eine Button-ID ist nicht dasselbe wie ein ASCII-Tastencode: Beide können denselben Zahlenwert haben. Unterscheide deshalb immer das Ereignis, bevor du EVENTVALUE() auswertest.

| Zeichen / Taste | EVENTVALUE() |
|---|---:|
| + | 43 |
| A / a | 65 / 97 |
| Rücktaste / Enter | 8 / 10 |
| Links / Rechts | 256 / 257 |
| Home / End / Delete | 258 / 259 / 260 |
| Auf / Ab | 261 / 262 |

Der APP-Dialekt bietet keinen allgemeinen Peek/Poke-Befehl für Hardware, keinen direkten Dateischreibzugriff und kein frei adressierbares MMIO. Die CPU besitzt hardwareseitige Register; das bedeutet nicht, dass ein unprivilegiertes BASIC-Programm sie beliebig verändern darf. Das Systemhandbuch erklärt Memory Map, Interrupts, Blitter und Bus im Detail. Für eine BASIC-App ist die kontrollierte API maßgeblich.

**Übung:** drücke a, A und die Pfeiltasten. Vergleiche die Zahlen mit der Tabelle. Ändere die GUI-Anzeige so, dass die Werte beschriftet sind. DISPLAYMODE() wird bei jedem Ereignis neu gelesen; nicht aus einem alten Zahlenwert raten.

## Lektion 14 – ROM, RAM und die eingebauten Bedienelemente

RAM ist veränderlicher Arbeitsspeicher: Variablen, temporäre Daten und ein Bildpuffer liegen dort. ROM enthält unter anderem geprüfte Programmroutinen, die weder bei einem Button noch für jede neue App erneut geladen werden müssen. AtlasOS enthält die gemeinsame Zeichenlogik. Ein Widget ist ein solches Bedienelement.

[Quelltext: 14-ROMTEXT.BAS](basic_examples/14-ROMTEXT.BAS)

```basic
APP BOTH
DIM A(3)
DIM N$(12)
ON START
  A(0)=65
  A(1)=66
  A(2)=67
  N$="Atlas"
ENDON
DRAW TEXT
  LABELBUF 1,1,A,3
  LABELU 1,3,65535
  TEXTVIEW 1,5,18,3,N$,2
ENDDRAW
DRAW GUI
  LABELBUF 12,12,A,3
  LABELU 12,36,65535
  TEXTVIEW 12,60,180,70,N$,2
ENDDRAW
```

Das Beispiel legt drei Zahlen im Array ab. 65, 66 und 67 sind die ASCII-Zeichen A, B und C. LABELBUF liest genau drei Elemente und zeigt ABC an. LABELU formatiert das Wort 65535 ohne Vorzeichen, während das normale LABEL die gleiche Bitfolge als -1 interpretieren würde. TEXTVIEW zeichnet den Text Atlas und dessen Einfügemarke (Caret) an Index 2, also nach dem zweiten Zeichen. F1 wechselt die Darstellung ohne Änderung der Werte.

| Dienst | Aufgabe im Programm | Verantwortung des ROM |
|---|---|---|
| LABEL | Position und Text oder Zahl | Zeichen und signed Dezimalformat |
| LABELU | Position und Wort | unsigned Dezimalformat |
| LABELBUF | Array und geprüfte Länge | Zeichendarstellung aus einem Puffer |
| TEXTVIEW | Rechteck, Text, Cursor | Textfeld, Textcursor |
| BUTTON | Rechteck, ID, Beschriftung | Anzeige und GUI-Aktion |

TEXT-Koordinaten beziehen sich auf die 106×34 Textzellen. GUI-Koordinaten heißen logische Pixel; der verwendete Framebuffer hat 854×480 logische Pixel, die auf 1280×720 dargestellt werden. Die Anzeigeauflösung ist nicht mit dem Adressraum einer App gleichzusetzen. Rechtecke müssen vollständig in den jeweiligen Bereich passen; die untere/rechte Grenze ist exklusiv.

Hinter den Kulissen übersetzt der APP-Crosscompiler die Anweisungen in eine kleine Reihe von ROM-Systemdiensten. Du musst sie nicht als Maschinenwörter schreiben:

| ATX3-SYS | Rolle | Vom BASIC-Programm aus |
|---:|---|---|
| 32 | Ereignisart lesen | EVENTKIND() |
| 33 | Ereigniswert lesen | EVENTVALUE() |
| 34 | Darstellungsmodus lesen | DISPLAYMODE() |
| 35 | Arbeitsframe beginnen | automatisch am Beginn des DRAW |
| 36 | Label-Datensatz hinzufügen | LABEL, LABELU, LABELBUF |
| 37 | Textfeld-Datensatz hinzufügen | TEXTVIEW |
| 38 | Button-Datensatz hinzufügen | BUTTON |
| 39 | Arbeitsframe zur Veröffentlichung bereitstellen | automatisch am Ende des DRAW |

Der Compiler ergänzt außerdem die VM-Anweisung YIELD (Opcode 21). Sie beendet das Ereignis und veröffentlicht nach erfolgreicher Prüfung den Zustand und Frame. SYS 35 und 39 sind keine frei aufrufbaren BASIC-Schlüsselwörter. Der native Editor besitzt besondere, getrennt geschützte Dienste; sie stehen normalen BASIC-Apps nicht als beliebige Systemaufrufe zur Verfügung. Siehe [native ATX3-Verträge](../Spec/atlas_atx3_native_isolated.md) und [APP-Compiler](../Software/sdk/atlas_basic_app.py).

Alle UI-Statements gehören in den passenden DRAW-Block. Maximal 32 Widgets pro Frame, höchstens eine TEXTVIEW; LABEL und BUTTON-Text maximal 80 Zeichen, TEXTVIEW höchstens 1024. Die gemeinsame Engine validiert Positionen und Daten, bevor sie zeichnet. Die App schreibt nicht in den Framebuffer und steuert den Blitter nicht unmittelbar an.

## Lektion 15 – Warum ein misslungener Auftrag nicht das Fenster zerstört

Bei jedem Ereignis führt die App-Engine zunächst eine Arbeitskopie des Zustands und der neuen Oberfläche. Erst nach fehlerfreiem Ende veröffentlicht sie beides gemeinsam. Das nennt man atomare Veröffentlichung – entweder vollständig oder gar nicht.

[Quelltext: 15-ATOMAR.BAS](basic_examples/15-ATOMAR.BAS)

```basic
APP TEXT
DIM N
ON START
  N=1
ENDON
ON KEY
  N=99
  N=N/0
ENDON
DRAW TEXT
  LABEL 1,1,N
ENDDRAW
```

Beim Start erscheint 1. Drücke A. Der Fehler 6 (APP_MEMORY, native APP ERROR 68) entsteht bei Division durch Null. N=99 war nur in der noch nicht veröffentlichten Kopie gültig. Das letzte gültige Bild und der letzte gültige Zustand enthalten weiterhin 1. Du kannst die korrigierte Datei erneut testen, ohne den Editorpuffer oder das original eingebundene Medium zu verlieren.

```mermaid
flowchart TD
 S["Letzter gültiger Zustand und Frame"] --> W["Arbeitskopie für Ereignis"]
 W --> E{"Befehl und Grenzen gültig?"}
 E -->|Nein| X["Kopie verwerfen"]
 X --> S
 E -->|Ja| Y["YIELD: Zustand und Frame gemeinsam veröffentlichen"]
 Y --> N["Neuer gültiger Zustand"]
```

Diese kontrollierte Verarbeitung unterscheidet eine Anwendung mit Betriebssystem von einem Programm, das beliebige Adressen beschreibt. Ein Programmfehler soll den restlichen Computer nicht zerstören. Die App-Faultcodes und Speichergrenzen stehen in der Referenz.

## Lektion 16 – Systemabfragen in älteren ATX2-Programmen

Diese Lektion ist ergänzend, nicht nötig für den Konsoleninterpreter oder APP BASIC. Im ersten BASIC-Crosscompiler (ATX2, nicht ATX3) stehen folgende Systemabfragen zur Verfügung:

| ATX2-Funktion | SYS | Bedeutung |
|---|---:|---|
| OSABIVER() / ABIVERSION() | 1 | Versionswort der Aufrufschnittstelle |
| OSVERSION() | 2 | Betriebssystem-Versionswort |
| OSCAPS() / CAPABILITIES() | 3 | Fähigkeitsbits |

[Quelltext: 16-OSINFO.BAS](basic_examples/16-OSINFO.BAS)

```basic
PRINT OSVERSION()
PRINT OSABIVER()
PRINT OSCAPS()
EXIT 0
```

Im verifizierten ATX2-Referenzmodell lautet die Ausgabe 1, 256 und 1. 256 ist hexadezimal 0100 und entspricht der ABI 1.0; Fähigkeit 1 bedeutet dort gepufferte Konsolenausgabe. PUTC ist der vierte ATX2-Systemdienst (SYS 4, ein ASCII-Zeichen bzw. LF). PUTC 65 gibt den Buchstaben A aus, PUTC 10 den Zeilenumbruch, PRINT formatiert Text oder Zahlen mit Zeilenende und PRINTU formatiert eine vorzeichenlose Zahl. Diese Ausgabe wird transaktional gepuffert. Versions- und Fähigkeitswerte sind keine fest zu versprechenden Hardwareeigenschaften – ein Anwenderprogramm soll sie abfragen, nicht aus einer Versionsbezeichnung raten. Das Beispiel ist in diesem älteren Compiler getestet, nicht als Konsolen-BASIC oder APP-Dialekt.

Auf dem PC mit dem SDK-Crosscompiler:

```bash
python3 sdk/atlas_basic.py OSINFO.BAS OSINFO.ATX
```

Der weitere historische ATX2-Grafikentwurf 1.1 kennt GFXWIDTH, GFXHEIGHT, GFXCLEAR, FILLRECT und PRESENT (SYS 5–9 im expliziten Testprofil). GFXWIDTH und GFXHEIGHT melden die logische Bildgröße; GFXCLEAR legt einen Hintergrundauftrag an, FILLRECT beschreibt ein Rechteck und PRESENT versiegelt die Auftragsliste. Das sind keine direkten Hardware-Schreibzugriffe. Diese Funktionen sind ausdrücklich ein Referenzprofil und weder Teil des normalen Konsolen-BASIC noch eine allgemeine freigegebene APP-API. Die getestete moderne Anwendung verwendet stattdessen die ROM-Widgets. Mehr dazu im historischen Entwicklungsteil und im [Grafik-API-Entwurf](../Spec/atlas_os_graphics_api_draft.md).

Beachte den fehlenden --app-Schalter: Für die APP-Sprache wird er ausdrücklich gesetzt. Ein ATX2-Programm benutzt die ältere Stack-VM. Die unterschiedlichen Formate enthalten eigene Prüfungen und begrenzte Dienste. Die Geschichte dieser API und die Umsetzung bis zum konkreten Code findest du in Teil V.

## Wie geht es weiter?

Du hast die wichtigsten Grundideen kennengelernt: Werte, Speicher, Entscheidungen, Schleifen, Eingabe, Dateien, Ereignisse und Systemdienste. Jetzt kannst du selbst kleine Zähler, Quizprogramme, Rechenhelfer und zweimodige Anwendungen entwickeln. Die folgenden Teile sind zum Nachschlagen gedacht; insbesondere die Sprachgrammatik muss nicht auswendig gelernt werden.

Die vollständigen Beispielprogramme dieses Einstiegsteils liegen im Repository unter [Doc/basic_examples](basic_examples). Die zehn nativen Konsolenprogramme wurden mit dem assemblierten Interpreter (163231 ausgeführte Hack-Instruktionen) geprüft. Die fünf APP-Programme wurden mit dem Python- und dem Browsercompiler identisch übersetzt und in 13 nativen App-Ereignissen (581444 ausgeführte CPU-Instruktionen) gegen das Referenzmodell geprüft. Das ältere ATX2-Beispiel wurde separat im Referenzmodell geprüft. [Reproduzierbarer Beispieltest](../Tools/test_atlas_basic_book_examples.py). Zusätzlich wurde das unveränderte, aus dem ausgelieferten SDK 0.32 entpackte HTML im Browser gestartet, das erste Programm tatsächlich im Gasteditor eingegeben und direkt als natives BASIC ausgeführt. Die Screenshots zeigen genau diesen Test sowie die mitgelieferte Zähler-App. Die physische FPGA-Abnahme bleibt davon unabhängig.

# Teil III · Sprachreferenz und Beispiele

## 1. Das erste eigene Programm

Entpacke SDK 0.32 in ein neues Verzeichnis. Öffne Atlas16-Desktop-Runtime-0.38.html im Browser und drücke Start. APPS32.IMG und ATLAS.FNT werden automatisch geladen. **Dieser Stand ist nur für den PC-Emulator. Nicht auf den FPGA flashen.**

**Direkter Einstieg ohne Compiler:** NEW WELT.BAS, im Editor PRINT "Hello World" schreiben, Enter, EXIT 0. Dann auf „BASIC testen“ klicken. Die Ausgabe erscheint unterhalb des Bildschirms, das Dokument bleibt offen. Kapitel 13 erläutert diesen Test.

Für eigene TEXT/GUI/BOTH-Apps verwendest du dagegen den PC-App-Compiler direkt im Browser (APP testen (TEXT) oder APP testen (GUI)), siehe Kapitel 26. Alternativ steht der folgende Terminal-Crosscompiler zur Verfügung. Gib in der AtlasOS-Konsole NEW MEIN.BAS ein. Bei deaktiviertem Automount zuerst MOUNT und FONT ATLAS.FNT. Der native Editor erkennt die Erweiterung, verwendet die konfigurierten BASIC-Farben und rückt nach DRAW, IF und FOR automatisch ein. Klicke in den Bildschirm, um zu schreiben.

```basic
APP TEXT
DRAW TEXT
  LABEL 0,0,"Hallo Atlas16"
ENDDRAW
```

Mit OPEN COUNT.BAS öffnest du eine vorhandene Quelldatei aus dem eingebundenen AtlasFS-Abbild als editierbare Kopie. Die Erweiterung wählt automatisch das Profil. Mit OPEN CALC.BAS erhältst du eine App-Quelle, die du ändern, exportieren und erneut kompilieren kannst. Der Editor ist noch kein natives beschreibbares Dateisystem. Klicke auf „Quelltext exportieren“, um eine PC-Datei atlas-edit.bas herunterzuladen. Der aktuelle Gastpuffer bleibt dabei erhalten. Benenne die heruntergeladene Kopie bei Bedarf in MEIN.BAS um. F1 wechselt die Ansicht, ESC schließt den ungespeicherten Puffer.

Für den optionalen Terminal-Crosscompiler wechsle im Terminal des PCs in das entpackte SDK-Verzeichnis. Die folgende erste Zeile übersetzt den Quelltext in Bytecode; die zweite packt ein neues, lesbares AtlasFS-Abbild. Existierende Ausgabedateien werden nicht überschrieben.

```bash
python3 sdk/atlas_basic.py --app MEIN.BAS MEIN.ATX3
python3 sdk/atlasfs.py pack MEIN.IMG MEIN.ATX=MEIN.ATX3
```

Wähle MEIN.IMG im Browser, drücke Start und gib MOUNT sowie RUN MEIN.ATX ein. Erwartet: „Hallo Atlas16“ an Position 0,0. ESC kehrt zur Konsole zurück. Auf Windows lautet der Python-Befehl gegebenenfalls py -3 statt python3.

**Wichtig:** Das Bild ist nur lesbar. Die neue Datei auf dem PC entsteht ausschließlich durch bewussten Export, Pack-Befehl oder Abbild-Kopie. Zum mitgelieferten Abbild zurück: APPS32.IMG laden.

## 2. Grammatik und Daten

Jedes App-Programm beginnt mit APP TEXT, APP GUI oder APP BOTH. DIM legt persistente Zahlenvariablen, feste Arrays sowie ab App 0.5 begrenzte Stringvariablen an. Darauf folgen optionale, eindeutige ON-Blöcke und die erforderlichen DRAW-Blöcke. TEXT-Apps benötigen DRAW TEXT; GUI-Apps DRAW GUI; BOTH benötigt beide.

```text
program = APP profile, { dim }, { on-section },
          draw-section, [draw-section];
profile = TEXT | GUI | BOTH;
dim = DIM name, ["(", decimal, ")"]
    | DIM stringname, "(", decimal, ")";
on-section = ON (START|KEY|ACTION|MODE), block, ENDON;
draw-section = DRAW (TEXT|GUI), block, ENDDRAW;
block = { assignment | if | while | for | widget };
assignment = [LET], name, ["(", expression, ")"],
             "=", expression
           | [LET], stringname, "=", string-expression;
```

Schlüsselwörter und Namen sind ASCII und unabhängig von Groß- und Kleinschreibung. Namen beginnen mit einem Buchstaben und sind höchstens 32 Zeichen lang; danach Buchstaben, Ziffern oder Unterstrich. Stringnamen enden auf $; die separate Stringsyntax steht in Kapitel 28. Reservierte Wörter sind keine Variablennamen. Ein Statement pro Zeile. Kommentare beginnen am Zeilenanfang mit REM oder Apostroph. Leerzeilen sind zulässig; keine Zeilennummern oder Inline-Kommentare.

```basic
DIM X
DIM A(8)
X=7
A(0)=65
A(1)=66
```

Alle Zahlenvariablen und Arrayelemente sind 16-Bit-Wörter, beim START null. Numerische Literale sind 0 bis 65535; vorzeichenbehaftete Darstellung -32768 bis 32767. Zuweisung und Arithmetik arbeiten modulo 65536. Arrays besitzen feste 1 bis 1024 Wörter, die Indizes beginnen bei 0. Jeder Zugriff und jede Pufferlänge wird geprüft. Ein ungültiger Zugriff bricht das Ereignis ab, auch wenn die Adresse zufällig zu einer anderen Variablen gehört.

Zeichenpuffer sind Arrays aus Wortwerten. LABELBUF oder TEXTVIEW lesen daraus eine begrenzte Länge. Stringliterale sind in Anführungszeichen eingeschlossen; doppelte Anführungszeichen werden verdoppelt. Sie enthalten druckbares ASCII. DIM NAME$(n) reserviert dagegen einen festen Stringpuffer mit variabler logischer Länge (Kapitel 28); kein unbeschränkter String-Heap.

## 3. Ausdrücke und Vergleiche

```text
condition = expression, [("="|"<>"|"<"|"<="|">"|">="),
                         expression];
expression = xor-expression, { OR xor-expression };
xor-expression = and-expression, { XOR and-expression };
and-expression = sum, { AND sum };
sum = product, { ("+" | "-"), product };
product = factor, { ("*" | "/" | MOD), factor };
factor = decimal | scalar | array "(" expression ")" |
         constant | query "()" | "-" factor |
         NOT factor | "(" expression ")" |
         LEN "(" stringname ")" | ASC "(" stringname ")";
```

Rangfolge, von hoch nach niedrig: Klammern, unäres Minus und NOT, *, / und MOD, + und -, AND, XOR, OR. Gleichrangige Binäroperatoren sind linksassoziativ. Vergleiche stehen in Bedingungen auf oberster Ebene, nicht mitten in der Arithmetik. Die Ordnungsrelation ist vorzeichenbehaftet; Gleichheit vergleicht die Wortwerte. Wahrheit ist null oder ungleich null. TRUE = 65535, FALSE = 0. AND, XOR, OR, NOT sind bitweise, nicht kurzschließend.

```text
1+12/3*2  = 9
9/-2      = -4
20/3/2    = 3
65535+1  = 0
-32768/-1 = -32768   (16-Bit-Überlauf)
```

Die App-Ganzzahldivision schneidet gegen null ab. MOD liefert den Rest mit dem Vorzeichen des Dividenden (Kapitel 36). Der PC-Compiler erzeugt eine gemeinsame 16-Runden-Divisionsroutine in ATX3. Bei null als Divisor bricht das laufende App-Ereignis mit APP_MEMORY ab. Das ist der bestehende kontrollierte VM-Fehler, kein Zugriff außerhalb der App. Der numerische native BASIC-Interpreter hat selbstständig eine entsprechende Division in der ROM; er meldet Fehler 8.

TEXT=1, GUI=2, BOTH=3. START=0, KEY=1, ACTION=2, MODE=3. EVENTKIND(), EVENTVALUE() und DISPLAYMODE() sind abfragbare native OS-Dienste. Sie liefern die Art des Ereignisses, seinen Wert beziehungsweise die Anzeigeart.

## 4. Kontrollfluss

```text
if = IF condition THEN, block, [ELSE, block], ENDIF;
while = WHILE condition, block, WEND;
for = FOR scalar "=" expression TO expression,
      [STEP expression], block, NEXT scalar;
```

IF wertet eine Wahrheit oder einen Vergleich aus. WHILE prüft die Bedingung vor jeder Wiederholung. FOR verlangt eine deklarierte skalare Variable; NEXT muss denselben Namen verwenden. Anfang, Endwert und optionaler Schritt werden einmal ausgewertet. Ohne STEP gilt der frühere aufsteigende Schritt 1. Ein expliziter positiver Schritt zählt aufwärts, ein negativer abwärts.

```basic
DIM I
DIM S
FOR I=5 TO 1 STEP -2
  S=S+I
NEXT I
```

S hat anschließend den Wert 9 (5+3+1). I bleibt auf dem letzten tatsächlich erreichten Wert. Eine explizite Schrittweite 0 löst einen kontrollierten APP_MEMORY-Abbruch aus. Ist der Anfang bereits jenseits der Grenze, läuft kein Schleifendurchlauf. Der nächste Wert darf weder die Grenze überspringen noch am vorzeichenbehafteten Rand überlaufen. Änderungen der Schleifenvariable im Körper sind sichtbar, Endwert und Schritt bleiben unverändert.

Seit SDK 0.10 unterstützt auch der native Quelltextinterpreter FOR/TO/STEP und NEXT A. Im nativen Modus sind skalare Variablennamen A bis Z möglich; eine DIM-Deklaration ist für Skalare dort nicht erforderlich. Arrays werden ab SDK 0.13 mit DIM deklariert.

**Übung:** Schreibe eine TEXT-App mit DIM I und DIM S, einem START-Block, der die geraden Zahlen 2 bis 10 addiert, und einem DRAW TEXT mit LABEL 1,1,S. Erwartete Ausgabe: 30. Ändere die Schleife auf FOR I=10 TO 2 STEP -2. Das Ergebnis bleibt 30.

## 5. Ereignisse und die gemeinsame Oberfläche

ON START läuft einmal bei Programmstart. ON KEY reagiert auf die Taste aus EVENTVALUE(). ON ACTION verarbeitet die ID eines zuvor angezeigten GUI-Buttons (nur GUI oder BOTH). ON MODE reagiert auf einen Moduswechsel. Nicht deklarierte Ereignisse verändern den Anwendungszustand nicht. Der passende DRAW-Block läuft nach dem Event. Die native VM übernimmt die Veröffentlichung; kein direktes Schreiben in Framebuffer oder MMIO durch den App-Quelltext.

```basic
APP BOTH
DIM N
ON KEY
  IF EVENTVALUE()=43 THEN
    N=N+1
  ENDIF
ENDON
ON ACTION
  IF EVENTVALUE()=1 THEN
    N=N+1
  ENDIF
ENDON
DRAW TEXT
  LABEL 0,0,N
ENDDRAW
DRAW GUI
  BUTTON 12,12,80,30,1,"+"
  LABEL 12,60,N
ENDDRAW
```

Eine App kann in beiden Modi denselben Zähler benutzen. Die Fenster- und Widget-Funktionen sind gemeinsame ROM-Dienste. Das Programm liefert die Daten, Positionen und Aktionen; der native Renderer zeichnet sie. TEXT-Koordinaten verwenden Zellen (106×34); GUI-Koordinaten Pixel (854×480 logischer Framebuffer, auf 1280×720 abgebildet). Der Texteditor nutzt die native 720p-Ausgabe.

Tastenwerte: druckbares ASCII 32–126, Backspace 8, Enter 10; Links 256, Rechts 257, Home 258, End 259, Delete 260, Auf 261, Ab 262. Die Runtime setzt F1 und ESC in die nativen App-Wechsel- und Schließvorgänge um.

## 6. Oberfläche: vollständige Widget-Syntax

Nur innerhalb von DRAW sind UI-Statements erlaubt. LABEL nimmt eine Zeichenkette oder ein vorzeichenbehaftet formatiertes Wort entgegen. LABELU formatiert ein vorzeichenloses Wort. LABELBUF liest ein angegebenes Array und eine erlaubte Länge.

```basic
LABEL 1,1,"Atlas16"
LABEL 1,2,-32768
LABELU 1,3,65535
LABELBUF 1,4,A,2
TEXTVIEW 1,5,20,5,A,2,0
```

TEXTVIEW zeigt ein Literal (x,y,w,h,"Text",Cursor), einen Arraypuffer (x,y,w,h,Array,Länge,Cursor) oder eine Stringvariable (x,y,w,h,NAME$,Cursor). Die Cursorposition ist ein nullbasierter Index und darf auch am Textende liegen. Die native Komponente kann Zeilenumbrüche anzeigen; nur LF (10) und druckbares ASCII sind zulässig.

```basic
TEXTVIEW 12,60,500,200,"Hallo",3
BUTTON 12,12,80,30,1,"OK"
```

BUTTON verwendet x,y,w,h, eine eindeutige Aktions-ID ungleich null und ein Literal oder eine Stringvariable. Nur in DRAW GUI. Maximal 32 Widget-Datensätze pro Frame, höchstens eine TEXTVIEW. LABEL und BUTTON-Text maximal 80 Zeichen, TEXTVIEW maximal 1024. Rechtecke sind halboffen und müssen vollständig in den jeweiligen Ausgabebereich passen.

Der mitgelieferte CALC.BAS zeigt 9 geteilt durch N. Die Startschleife addiert 5+3+1; N beginnt bei 3. Plus erhöht N bis 16, Minus reduziert es bis 1. Die GUI-Tasten und die Tastatur ändern dieselben persistenten Werte. RUN CALC.ATX und F1 genügen für den ersten Test.

## 7. Der native BASIC-Interpreter

Für einfache Programme ohne APP/DRAW gibt es BASIC DATEI.BAS direkt in der AtlasOS-Konsole. Die Gast-ROM liest und prüft die Datei über AtlasFS, legt einen begrenzten Zeilenindex an und interpretiert die Zeichen und Ausdrücke. Kein PC-Crosscompiler beteiligt.

```basic
A=0
WHILE A<3
  PRINT A*2
  A=A+1
WEND
EXIT 7
```

Dieser Quelltext ergibt 0, 2, 4 und BASIC OK 7. Speichere den Quelltext mit dem Editor-Export (z.B. MINE.BAS), packe ein Abbild und verwende BASIC MINE.BAS:

```bash
python3 sdk/atlasfs.py pack MINE.IMG MINE.BAS=MINE.BAS
```

Native Syntax: [LET] A=Ausdruck, PRINT Ausdruck oder PRINT "Text", INPUT A, EXIT Ausdruck; IF Bedingung THEN / ELSE / ENDIF; WHILE Bedingung / WEND; FOR A=Ausdruck TO Ausdruck [STEP Ausdruck] / NEXT A; REM oder Apostroph. A bis Z, Variablen vor Benutzung zuweisen. Zahlen, unäres Minus, Klammern, +, -, *, /; Vergleich =, <>, <, <=, >, >=. Signed 16 Bit. Ab SDK 0.13 kommen DIM, A(Index), A$ und LEN(A$) hinzu (Kapitel 11–12). Der native Interpreter läuft im TEXT-Modus; APP-Syntax bleibt ein PC-Compiler-Merkmal. DIVDEMO.BAS und DIVZERO.BAS demonstrieren Division und atomare Fehlerbehandlung.

Die korrigierte Auspackroutine bewahrt die Quelldaten auch oberhalb von 770 Bytes. BASIC LONG.BAS demonstriert einen 2011-Byte-Quelltext mit den erwarteten Werten 42 und BASIC OK 42.

Grenzen: 2048 ASCII-Zeichen, höchstens 256 Zeilen, 128 Zeichen pro Zeile, 32 offene Blöcke, 2048 erreichte Zeilen, 64 Ausgabeoperationen (Zahl, Textliteral oder Stringvariable). Ein Fehler schließt das Programm mit einer Zeilennummer ab. Status 2 = Syntax/Länge, 3 = Literalenbereich, 4 = undefinierte Variable, 5 = Ausdrucksstack, 6 = Kapazität, 7 = Laufbudget, 8 = Division durch null, 9 = STEP 0, 10 = Array- oder Stringbereich, 11 = INPUT-Abbruch. Der normale Abschluss meldet BASIC OK und den Rückgabewert.

## 8. Was Compiler und ROM garantieren

Der PC-App-Compiler tokenisiert ASCII-Quelltext, prüft Deklarationen und Syntax, generiert statisch die Sprünge sowie ATX3-Instruktionswörter und schreibt eine neue Datei. Er führt den eingelesenen Quelltext nicht als Python aus. Ein Loader prüft das vollständige App-Format; die CPU emuliert die ATX3-Befehle in der nativen ROM.

```text
Quelltext -> Lexer -> Parser -> ATX3-Code
                                      |
AtlasFS -> geprüfter Loader -> native ROM-VM
                                      |
   Zustand (A/B) + Frame (A/B) -> Renderer
```

Jedes Ereignis arbeitet auf einer noch nicht veröffentlichten Zustands- und Frame-Kopie. Erst ein korrekt beendetes YIELD publiziert beide gemeinsam. Ein Fensterwechsel erhält das Dokument. Fehler (z.B. Arraygrenze, Division durch null oder STEP 0) lassen den letzten gültigen Zustand und Frame erhalten. Eine App kann keine beliebigen Speicheradressen, Arbeitsstation-Dateien oder Geräte-Register adressieren.

App-Grenzen: 16384 ASCII-Quellbytes, 4096 Tokens, 52 skalare Variablen, allgemeine Schachtelung 32, FOR-Schachtelung 4, Ausdrucksschachtelung 48, 2048 Datenwörter einschließlich Literalen und Scratch, 64 Stackwörter, 1018 Bytecode-Instruktionen, Ereignisbudget maximal 32767 ATX3-Instruktionen. Kompilierung stoppt vor der Ausgabe bei Syntax- oder Kapazitätsfehler. Runtime-Fehler brechen das Ereignis ab.

Noch nicht Bestandteil des App-Dialekts: unbegrenzter String-Heap, Stringarrays, allgemeine Funktionen/Subroutinen, beliebige GOTO-Sprünge, Dateischreib-API und native App-Kompilierung. BASIC App 0.11 ist eine dokumentierte eigene Sprache mit festen Grenzen, kein vollständiger Nachbau von GFA BASIC. OPEN akzeptiert maximal 1024 Bytes pro Dokument, druckbares ASCII, LF oder CRLF (normalisiert zu LF). Einzelnes CR, Tabulator und andere Steuerzeichen werden abgewiesen. Die Ursprungsdatei bleibt unverändert. Der technische Stand ist im Repository und in der SDK-Testcheckliste nachvollziehbar.

## 9. Ein eigenes Programm ohne PC-Compiler speichern

AtlasEdit speichert den Text noch nicht direkt im Gast-Dateisystem. Seit SDK 0.9 kann der Browser aber eine vollständige neue AtlasFS-Abbilddatei erstellen, in der dein neuer Quelltext enthalten ist. Alle anderen Dateien bleiben erhalten. Die ursprüngliche IMG-Datei wird niemals verändert.

1. Starte die Runtime und gib MOUNT sowie FONT ATLAS.FNT ein. Öffne mit NEW MEIN.BAS ein leeres BASIC-Dokument. Gib das folgende kleine Programm ein:

```basic
A=0
WHILE A<4
  PRINT A*3
  A=A+1
WEND
EXIT 9
```

2. Wenn der Editor nicht mehr mit einer Eingabe beschäftigt ist, trage MEIN.BAS in das Feld Dateiname in der Kopie ein. Klicke auf Abbild-Kopie herunterladen. Der Browser speichert atlas-edited.img. Bei einem bereits vorhandenen Namen bleibt der Download gesperrt, bis du bewusst Vorhandene Textdatei in der Kopie ersetzen auswählst. Die Auswahl wird nach dem Versuch zurückgesetzt.

3. Benenne die heruntergeladene Datei auf dem PC beispielsweise in MEIN.IMG um. Verlasse den Editor, wähle die neue IMG-Datei in der Runtime und starte sie neu. Gib MOUNT und BASIC MEIN.BAS ein. Erwartet: 0, 3, 6, 9; BASIC OK 9. Kein PC-Compiler ist beteiligt. Mit OPEN MEIN.BAS kannst du die neue Version erneut öffnen.

Alternativ erzeugt die Kommandozeile ein neues Abbild aus einer vorhandenen regulären IMG-Datei; die Ausgabe darf nicht existieren:

```bash
python3 sdk/atlasfs.py copy APPS32.IMG MEIN.IMG MEIN.BAS=MEIN.BAS
```

Eine ausdrücklich verlangte Ersetzung in der neuen Kopie ist mit --replace möglich. Der Kopiervorgang akzeptiert keine Geräte, Symlinks oder doppelte Dateinamen. Es wird keine SD-Karte, kein vorhandenes Abbild und keine laufende Gastdatei beschrieben. PC-Dateisystem und Browser sichern die Kopie als normale Datei, nicht als direkt beschreibbares Gast-Laufwerk.

## 10. Native FOR-Schleifen und Textausgabe

Ab SDK 0.10 kannst du dieses Programm in AtlasEdit schreiben, als MEIN.BAS in einer Abbild-Kopie speichern und ohne PC-Compiler ausführen:

```basic
PRINT "HELLO ATLAS16"
FOR A=1 TO 3
  PRINT A*2
NEXT A
EXIT A
```

BASIC MEIN.BAS zeigt HELLO ATLAS16, dann 2, 4 und 6, zuletzt BASIC OK 3. FOR setzt A auf den Startwert, wertet Endwert und optionalen STEP danach genau einmal aus. Standard ist +1. Negative Schrittweiten zählen abwärts. Ein nicht erreichbarer Bereich wird übersprungen; ein Überlauf beendet die Schleife vor dem fehlerhaften nächsten Wert. STEP 0 führt zu BASIC ERROR 9. NEXT verlangt denselben Buchstaben wie FOR.

```basic
FOR A=5 TO 1 STEP -2
  PRINT A
NEXT A
PRINT "Er sagt: ""Hallo!"""
```

Ausgabe: 5, 3, 1, Er sagt: "Hallo!". Werte sind signed 16-Bit (-32768 bis 32767). Eine gedoppelte Anführung im Literal ergibt ein einzelnes Anführungszeichen. PRINT "" gibt eine leere Zeile aus. ASCII 32 bis 126; kein Tab innerhalb des Literals. Maximal 128 Zeichen je Quellzeile und 64 Ausgabeoperationen, einschließlich Text und leerer Zeilen. Dynamisch erzeugte Zeichenfolgen und TEXT/GUI-APP-Syntax sind im nativen Interpreter noch nicht enthalten; SDK 0.14 unterstützt Stringvariablen und unveränderliche Ausschnitte.

**Was der Prozessor tatsächlich tut:** Vor jeder Ausführung legt der Interpreter strukturierte FOR- und NEXT-Datensätze mit gegenseitigen Sprungzielen an. Der erreichte FOR schreibt Endwert und Schrittweite in den zugehörigen NEXT-Datensatz. Dadurch bleibt z.B. STEP S auch dann unverändert, wenn der Schleifenrumpf S verändert. Beim NEXT gelangen Kandidat und Endwert in einen vorzeichenrichtigen Vergleich; nur ein gültiger Kandidat wird in A gespeichert.

Zahlen und Text werden in einer gemeinsamen 64-Elemente-Ausgabeliste gepuffert. Ein Tag 0 steht für eine Zahl; andere Tags kennzeichnen einen geprüften Bereich im unveränderten Quelltext. Erst ein erfolgreicher Programmabschluss gibt die Liste zur Darstellung an AtlasOS frei. FORZERO.BAS und STRBAD.BAS demonstrieren, dass vor einem Fehler kein gepufferter Text veröffentlicht wird.

SDK 0.11: ROM 32728 Wörter (40 frei), BASIC-Sprachumfang unverändert gegenüber SDK 0.10; AtlasWriter hinzugefügt. Quelltextausführung und gepufferte Ausgabe wurden mit tatsächlichem CPU-RTL geprüft, die Bildschirmdarstellung im funktionalen Gast; die physische Abnahme steht aus. FORDEMO.BAS, LITERAL.BAS und die Fehlerfälle sind im SDK enthalten.


## 11. Native Arrays: ein Wert an jeder Adresse

Mit DIM A(6) reservierst du sechs 16-Bit-Wörter, A(0) bis A(5). Das ist dieselbe Größenkonvention wie im App-Compiler, also NICHT der letzte Index. Die native Variante unterstützt 26 unabhängige Arrays A bis Z mit je 1 bis 32 Elementen. DIM akzeptiert einen numerischen Ausdruck und setzt alle Elemente des betreffenden Arrays auf null. Ein erneutes DIM löscht die alten Elemente vollständig. Ein skalares A ist unabhängig von A(0).

```basic
DIM A(6)
S=0
FOR I=0 TO 5
  A(I)=I*I
  S=S+A(I)
NEXT I
PRINT "Sum:"
PRINT S
EXIT S
```

Erwartet: Sum:, 55, BASIC OK 55. ARRAY.BAS enthält zusätzlich die Ausgabe aller sechs Quadratzahlen. Indizes dürfen Ausdrücke oder andere Arrayzugriffe sein, z.B. A(B(0)+1), solange sie innerhalb des Bereichs liegen. LET A(I)=... ist gleichwertig.

**Fehler:** Ein nicht deklariertes Array meldet 4; negativer Index, Index größer oder gleich der Größe oder DIM außerhalb 1 bis 32 meldet 10. Eine fehlerhafte Zuweisung ändert das Zielelement nicht. ARRERR.BAS demonstriert, dass auch eine vorher gepufferte Ausgabe bei Fehler 10 verworfen wird. Nach jedem Programmstart sind sämtliche Arraydeklarationen ungültig; kein früheres Programm kann Werte weiterbenutzen.

**Übung:** Lege DIM A(4) an, fülle A(0) bis A(3) mit den Zahlen 7, 14, 21 und 28. Berechne die Summe (70) und ändere dann absichtlich den Index auf 4. Prüfe BASIC ERROR 10 mit richtiger Zeilennummer. Nutze anschließend ein zweites Array als Indexliste.

## 12. Zeichenketten und LEN

Eine Zeichenkettenvariable besitzt das Suffix $. A$ und ein numerisches A sind unabhängig. A$ erhält ein Literal, den aktuellen Wert einer anderen Stringvariablen oder einen unveränderlichen Ausschnitt mittels LEFT$, RIGHT$ oder MID$.

```basic
A$="Atlas16"
B$=A$
A$="Hello World"
PRINT A$
PRINT B$
PRINT LEN(A$)
EXIT LEN(B$)
```

Erwartet: Hello World, Atlas16, 11, BASIC OK 7. Das Beispiel STRINGS.BAS kombiniert zusätzlich Arrays und LEN. Zuweisung LET A$="Text" ist ebenfalls möglich. Doppelte Anführungszeichen innerhalb eines Literals werden verdoppelt, z.B. A$="Er sagt: ""Hallo!""". LEN zählt die dargestellten Zeichen; die zwei Quell-Anführungszeichen ergeben ein Zeichen. LEN(A$) ist ein numerisches Faktorelement; es geht also auch LEN(A$)*2 und DIM A(LEN(A$)).

**Wie funktioniert die Speicherung?** Im unveränderten Quelltext liegen alle Stringliterale bereits als ASCII. Die ROM hält je Stringvariable nur drei Wörter: Startadresse, Rohzeichenanzahl plus eins (null bedeutet undefiniert) und dargestellte Länge. B$=A$ kopiert die drei Wörter, nicht Buchstaben oder Speicheradressen fremder Geräte. Eine spätere Zuweisung an A$ verändert B$ und bereits gepufferte PRINT-Ergebnisse nicht.

STRERR.BAS zeigt Fehler 4 für eine noch nicht zugewiesene Stringvariable. Leere Strings sind gültig (LEN=0). Anzahl: 26. Nur druckbares ASCII, maximal 128 Zeichen je Quellzeile. Ab SDK 0.19 gibt es String-INPUT mit begrenztem Speicher. Kein Stringverkettungsoperator, kein Stringarray und kein LEN eines Literals in dieser Version. Der App-Compiler verwendete damals nur statische Literale und Wortpuffer; ab App 0.5 sind getrennte, begrenzte veränderliche Stringvariablen verfügbar (Kapitel 28).

## 13. Direkt aus dem Editor testen

1. Start drücken, NEW WELT.BAS eingeben und in den Bildschirm klicken.
2. Tippe dieses Programm, ohne APP-Header:

```basic
PRINT "Hello World"
EXIT 0
```

3. Klicke unter dem Atlas-Bildschirm auf **BASIC testen**. Die Ausgabe erscheint darunter. Du musst nichts exportieren oder remounten. Ändere 0 in 42 und teste erneut. Die Text-/Grafikansicht (F1), Cursor und Puffer bleiben unverändert.

Der Emulator verwendet dazu eine zweite isolierte Instanz der echten Hack+-Gast-ROM. Aus dem geprüften Editorpuffer entsteht im Arbeitsspeicher ein minimales gültiges AtlasFS-Abbild nur mit RUN.BAS. Die zweite Instanz führt die nativen Befehle MOUNT und BASIC RUN.BAS aus. Die ausgegebenen Zeichen werden am tatsächlichen nativen Konsoleneintritt mitgelesen. Es ist kein Host-BASIC-Interpreter. Der Test knüpft keine Datei an die Original-IMG, verändert weder den Hauptgast noch das Dateisystem und führt keine externen Aktionen aus.

Du kannst einen längeren Test abbrechen. Die Ausgabe gehört immer zum Moment der gestarteten Kopie; sie ändert sich nicht automatisch, während du am Dokument weiterarbeitest. Der Knopf ist nur beim tatsächlichen BASIC-Editor mit geprüftem, abgeschlossenem Dokumentzustand verfügbar, nicht in Python, C, Jack oder Writer.

Zum dauerhaften Speichern brauchst du weiterhin „Quelltext exportieren“ oder „Abbild-Kopie herunterladen“. Mit BASIC DATEI.BAS in der normalen Konsole läuft das Programm im Hauptgast. Der direkte Testknopf ist ausschließlich eine Bequemlichkeit des PC-Emulators, keine neue physische Schreib- oder Debug-Schnittstelle.

## 14. Grammatik und Grenzen des nativen Dialekts

```text
statement = [ LET ] target "=" expression
          | [ LET ] stringvar "=" stringvalue
          | DIM letter "(" expression ")"
          | PRINT (expression | stringvalue)
          | INPUT [ literal ";" ] (letter | stringvar)
          | EXIT expression | REM ... | ' ...
target = letter [ "(" expression ")" ]
stringvar = letter "$"
stringvalue = literal | stringvar | slice | STR$ "(" expression ")"
            | CHR$ "(" expression ")"
            | stringoperand { "+" stringoperand }
slice = LEFT$ "(" stringvar "," expression ")"
      | RIGHT$ "(" stringvar "," expression ")"
      | MID$ "(" stringvar "," expression "," expression ")"
factor = number | target | LEN "(" stringvar ")"
       | ASC "(" stringvar ")" | VAL "(" stringvar ")"
       | "-" factor | "(" expression ")"
term = factor { ("*" | "/" | " MOD ") factor }
expression = term { ("+" | "-") term }
condition = expression [ comparison expression ]
          | stringoperand comparison stringoperand
stringoperand = stringvar | literal
comparison = "=" | "<>" | "<" | "<=" | ">" | ">="
```

Zusätzlich IF Bedingung THEN / ELSE / ENDIF; WHILE Bedingung / WEND; FOR letter=expression TO expression [STEP expression] / NEXT letter. Die vollständige Blockstruktur wird vor Ausführung geprüft. Es gibt keine Zeilennummern, keine frei adressierbaren Speicherbefehle und keine Inline-Kommentare. Literale 0..65535, unäres Minus; die native Arithmetik verwendet 16-Bit-Wörter; +, - und * laufen modulo 65536, Division rundet gegen null. Vergleiche interpretieren Worte als signed.

2048 Quellzeichen, 256 Zeilen, 128 Zeichen pro Zeile, 32 Blockebenen, 2048 erreichte Zeilen im OS, 64 Ausgaben. Der Editor selbst begrenzt Dokumente auf 1024 ASCII-Zeichen. Die nativen BASIC-Fehlercodes 2 bis 11 sind in Kapitel 7 aufgeführt. Weitere Sprachfunktionen (unbegrenzte dynamische Verkettung, eigene Funktionen, native APP-Kompilierung, direktes Datei-I/O und Widget-API im Konsolendialekt) sind bewusst noch nicht als implementiert ausgewiesen.

Die 3-Bank-Variante ist ein neuer Entwicklungsstand. Die ursprüngliche flache Hack+-Hardwarebasis SDK 0.11 bleibt unverändert. Die Sprachtests laufen auf der tatsächlichen synchronen Hack-CPU mit RTL-Overlay, die Benutzeroberfläche im funktionalen Browser-Gast. FPGA-Fit und physische Abnahme sind offen.


## 15. Zeichenkettenfunktionen: LEFT$, RIGHT$, MID$, ASC

Das Beispiel SLICE.BAS ist im SDK enthalten. Öffne es mit OPEN SLICE.BAS
im Texteditor und klicke auf BASIC testen. Alternativ: BASIC SLICE.BAS.

```basic
A$="Atlas16"
B$=LEFT$(A$,5)
PRINT B$
PRINT RIGHT$(A$,2)
PRINT MID$(A$,2,3)
PRINT ASC(B$)
PRINT LEN(B$)
A$="a""b""c"
PRINT MID$(A$,2,3)
EXIT 65
```

Erwartet: Atlas, 16, tla, 65, 5, "b" und BASIC OK 65. ASC(A$) liefert
den ASCII-Wert des ersten dargestellten Zeichens. Auf ein leeres
A$ ist ASC nicht definiert (Fehler 10).

LEFT$(A$,n) liefert die ersten n, RIGHT$(A$,n) die letzten n Zeichen.
MID$(A$,start,n) liefert genau n Zeichen ab Position start.
**Stringpositionen zählen ab 1, Arrayindizes ab 0.**
Mit n=0 erhält man eine leere Zeichenkette; bei MID$ darf start dafür
auch LEN(A$)+1 sein. Die Lage und Länge werden strikt geprüft: negativer
Wert, start=0 oder Bereich über das Ende hinaus ergibt Fehler 10.
Es erfolgt kein stilles Abschneiden.

Die Anzahl und Position dürfen gewöhnliche numerische Ausdrücke sein:
MID$(A$, N+1, LEN(A$)-N). Stringargument ist eine bereits zugewiesene
Variable (kein geschachteltes Stringfunktionsargument, kein Literal).
Zum Beispiel: B$=MID$(A$,2,1) und danach PRINT ASC(B$).

Im Quelltext wird ein doppeltes Anführungszeichen als einzelnes Zeichen
dargestellt. Bei A$="a""b""c" ist LEN(A$)=5 und MID$(A$,2,3) ist "b"
mit den beiden Anführungszeichen. Die Schnitte erfolgen auf dargestellten
Zeichengrenzen. Sie ändern weder den zugrunde liegenden Text noch zuvor
zugewiesene Variablen oder gepufferte PRINT-Ergebnisse.

## 16. Fehlerbehandlung und direktes Testen

```basic
A$="short"
PRINT "Withheld"
B$=MID$(A$,0,1)
```

SLERR.BAS demonstriert den Fehlerfall: BASIC ERROR 10 LINE 3. Der
vorher gepufferte Text Withheld wird nicht veröffentlicht. Der Interpreter
prüft die vollständige Syntax und alle Array-/Stringgrenzen; eine
fehlerhafte Zuweisung ändert den bisherigen Stringwert nicht.

Fehler 2 bezeichnet Syntax und Länge, Fehler 4 eine undefinierte
Variable, Fehler 8 Division durch null in einem numerischen Ausdruck,
Fehler 10 einen unzulässigen Array- oder Stringbereich. Fehler werden
wie bisher mit der Quellzeile angegeben.

Beim direkten Test aus AtlasEdit läuft eine zweite Gast-CPU auf einer
unveränderlichen Kopie des aktuellen Dokuments. Der native Editor
hebt ASC, LEFT, RIGHT und MID anhand der BASIC-Setup-Tabelle hervor.
Das Dollarzeichen ist ein eigener Syntaxbestandteil. Der
Programmiereditor arbeitet weiterhin im TEXT- und GUI-Modus,
doch der native BASIC-Quelltextinterpreter besitzt noch keine
eigene Widget-Syntax; numerisches INPUT ist ab SDK 0.16, Text-INPUT ab SDK 0.19 implementiert. Die PC-App-Kompilierung für ATX3 ist
ein davon getrennter Sprachweg.

SDK 0.15: 647 tatsächliche synchron ausgeführte RTL-Testprogramme
und 11.124.961 native Instruktionsabschlüsse einschließlich der
bisherigen Tests. Im tatsächlichen Chromium wurden die
Quelltextbefehle in normaler Konsole und aus dem Editor in TEXT
und GUI, die Syntaxhervorhebung, der atomare Fehler und die
unveränderten Originaldaten geprüft. Die physische Abnahme
des neuen bankgeschalteten ROM auf dem FPGA steht noch aus.


## 17. Zeichenketten vergleichen: IF und WHILE

Mit SDK 0.15 können IF- und WHILE-Bedingungen auch zwei Zeichenketten
vergleichen. Erlaubt sind eine bereits gesetzte Stringvariable oder
ein Literal als Operand. Die Vergleichszeichen sind =, <>, <, <=, >, >=.

```basic
A$="Atlas"
B$=LEFT$(A$,5)
IF A$=B$ THEN
PRINT "Same"
ENDIF
IF A$<"atlas" THEN
PRINT "Case"
ENDIF
```

Der Vergleich ist case-sensitiv und lexikografisch nach den dargestellten
ASCII-Zeichen, nicht nach der Adresse des Quelltexts. Bei gleicher
Vorsilbe ist die kürzere Kette kleiner. So ist "" < "A", "A" < "AA",
"A" < "a" und "a""b" = A$, wenn A$ denselben dargestellten Wert enthält.
Doppelte Anführungszeichen zählen als ein Zeichen. Die leere Zeichenkette ist ein gültiger Wert.

Auch ein Vergleichszeichen in einem Literal ist normales Textzeichen:
IF "a>b"<"a?b" THEN vergleicht tatsächlich die beiden Strings.
WHILE A$<"z" wiederholt den eigenen Block, bis die Bedingung nicht mehr
gilt. CMP.BAS im SDK kombiniert diese Fälle und liefert Same, Case,
Quote, Order, Loop und BASIC OK 15.

Ein nacktes IF A$ THEN oder gemischte Typen (A$=1) sind nicht erlaubt
und ergeben Fehler 2. CMPERR.BAS demonstriert den Fehler in Zeile 3:
der zuvor gepufferte Text Withheld wird nicht ausgegeben. Ein
Stringvergleich mit einer undefinierten Stringvariable ergibt Fehler 4.
Schnittfunktionen zuerst einer Stringvariablen zuweisen;
verschachtelte Stringausdrücke im Vergleich sind nicht unterstützt.

Die bisherigen numerischen Vergleiche bleiben signed und vollständig
getrennt. Der Interpreter vergleicht bei Strings Zeichen um Zeichen,
ohne ihren Speicher zu verändern und ohne einen neuen String-Heap.
Die tatsächliche CPU-RTL prüfte 647 Programme. Die neue PC-Version
enthält den Editor-Direkttest in TEXT und GUI; das physische FPGA-ROM
ist weiterhin nicht freigegeben.


## 18. Interaktive Eingabe: INPUT

Mit SDK 0.16 kannst du ein kleines, wirklich interaktives Programm
direkt auf der nativen Hack+-CPU schreiben. Das mitgelieferte
INPUT.BAS ist ein einfacher Addierer.

```basic
PRINT "Before"
INPUT A
INPUT B
PRINT A
PRINT B
EXIT A+B
```

Öffne in der Konsole BASIC INPUT.BAS. Sobald ? A: auf dem
Bildschirm steht, klicke in den Bildschirm und gib 20 ein,
Enter. Bei ? B: gib 22 ein. Erwartet: Before, 20, 22,
BASIC OK 42. Eine ungültige Zahl wie 32768 führt zu einer neuen
Eingabeaufforderung, ohne den Wert zu übernehmen. Lösche mit
Rücktaste, bestätige mit Enter. Esc bricht das Programm ab
(BASIC ERROR 11 LINE 2, wenn beim ersten INPUT abgebrochen).

Alternativ OPEN INPUT.BAS im AtlasEdit, dann BASIC testen.
Im sichtbaren Eingabefeld unter der Ausgabe werden die Werte
eingegeben (Enter oder Übernehmen). F1 im Editor wechselt
TEXT/GUI; dieselbe native BASIC-Anweisung funktioniert in beiden
Editoransichten. Die Eingabe erfolgt im zweiten Testgast; dein
Dokument und die Cursorposition bleiben unverändert.

Numerisches INPUT akzeptiert jeweils genau eine Variable A bis Z,
eine Dezimalzahl von -32768 bis +32767, optional mit Vorzeichen
und höchstens sechs Zeichen. Kein Ausdruck, keine Leerzeichen,
keine Arrays. Stringvariablen sind für Text-INPUT separat zulässig (Kapitel 21). Ungültige Eingaben und eine
zu lange Eingabe werden nicht still abgeschnitten; nach Enter fragt
das Programm erneut. Die BASIC-Setup-Datei markiert INPUT als
Schlüsselwort.

Die PRINT-Ausgaben des nativen Interpreters bleiben bis zum
erfolgreichen Programmende gepuffert. Deshalb erscheint Before
erst nach beiden Eingaben. Nur die interaktiven Eingabehinweise
und die eingegebenen Zeichen sind sofort sichtbar. Nach einem
Fehler, etwa Division durch null in INERR.BAS, erscheinen die
gepufferten PRINT-Ausgaben nicht. Die schon angezeigte Eingabe kann
naturgemäß nicht rückgängig gemacht werden.

Der PC-App-Compiler für APP TEXT/GUI/BOTH und ATX3 verwendet
weiterhin seine getrennte Ereignis- und Widget-Syntax. Der neue
INPUT-Befehl ist Bestandteil des nativen Quelltextinterpreters.

Abnahme SDK 0.16: 277 native Dezimaltests, 647 RTL-
Regressionsprogramme und 82.435.934 Prüfungen am vollständigen
logischen TEXT-Top. Schnelle Tasteneingabe wurde im echten
Chromium geprüft. Kein neuer FPGA-Programmierstand.


## 19. Eigene Eingabeaufforderungen

Seit SDK 0.17 kannst du vor der Zahleneingabe einen kurzen eigenen
Text angeben, ohne den PRINT-Puffer vorzeitig veröffentlichen zu
müssen. Das ist besonders nützlich für kleine Rechenprogramme.
Das Semikolon trennt den Text von der numerischen Zielvariable.

```basic
INPUT "First value";A
INPUT "Second value";B
PRINT A+B
EXIT A+B
```

Im Beispiel erscheint First value ? A: und nach der ersten
gültigen Zahl Second value ? B:. Nach 20 und 22 zeigt das Programm
42 mit BASIC OK 42. Eine ungültige Zahl führt erneut zur
vollständigen Eingabeaufforderung. In der mitgelieferten
PROMPT.BAS enthält der zweite Text zusätzlich ein doppeltes
Anführungszeichenpaar. Öffne OPEN PROMPT.BAS und teste direkt
im Editor (TEXT und GUI), oder führe BASIC PROMPT.BAS in der
Konsole aus.

Der Eingabetext ist ein Literal aus maximal 64 dargestellten
ASCII-Zeichen, einschließlich Leerzeichen und gedoppelter
Anführungszeichen. Nach dem Literal folgt genau ein Semikolon
und ein einzelner Buchstabe als numerische Variable, ab SDK 0.19 auch als Stringvariable mit $. INPUT A
und INPUT "";A sind beide erlaubt und benutzen den normalen
Prompt. Eine fehlende Trennung wie in PRMERR.BAS führt zu
BASIC ERROR 2 LINE 2, nicht zu einer unsicheren Teilzuweisung.

**Übung: Temperaturumrechnung.** Schreibe einen kleinen
Umrechner. Der ganzzahlige Ausdruck rundet bei der Division
gegen null; verwende zunächst kleine Werte, damit kein
16-Bit-Überlauf bei der Multiplikation auftritt.

```basic
INPUT "Celsius";C
F=C*9/5+32
PRINT F
EXIT 0
```

Bei Celsius 20 ist das Ergebnis 68 Fahrenheit. Der Prompt
ist sofort sichtbar, PRINT bleibt bis zum erfolgreichen Ende
gepuffert. Verwende weiterhin den PC-App-Compiler, wenn du
fensterbasierte Anwendungen mit APP TEXT/GUI/BOTH und Widgets
programmieren möchtest.

Abnahme SDK 0.17: 647 tatsächliche RTL-Regressionsprogramme,
52.732.741 fokussierte Prüfungen am vollständigen logischen TEXT-Top
für eigene Prompts und bisherigen INPUT-Befehl. Browser in TEXT/GUI
geprüft. Kein physischer FPGA-Programmierstand.


## 20. Restberechnung mit MOD

SDK 0.18 ergänzt im nativen BASIC den vorzeichenbehafteten
Rest einer ganzzahligen Division. MOD ist ein Wortoperator,
bei dem links und rechts ein Leerzeichen oder Tabulator stehen
muss. Er verwendet die gleiche Priorität wie Multiplikation
und Division; diese Operatoren werden von links nach rechts
ausgewertet. Klammern können die Reihenfolge ändern.

```basic
PRINT 7 MOD 3
PRINT -7 MOD 3
PRINT 7 MOD -3
PRINT 2+10 MOD 4
PRINT 10 MOD 4*3
EXIT 42
```

Das mitgelieferte MOD.BAS gibt 1, -1, 1, 4 und 6 aus, dann
BASIC OK 42. Öffne OPEN MOD.BAS und klicke BASIC testen,
oder verwende BASIC MOD.BAS direkt in der Konsole. Der Rest
hat das Vorzeichen des Dividenden, nicht des Divisors.
Ein Nullrest ist immer null; -32768 MOD -1 ist ebenfalls null.
MODERR.BAS zeigt BASIC ERROR 8 LINE 2, da eine Division
oder Restberechnung mit einem Null-Divisor nicht definiert
ist. Vorherige PRINT-Ausgaben werden nicht veröffentlicht.

**Übung: Zeitumrechnung.** Für eine nichtnegative Minutenanzahl
berechnet dieses Programm Stunden und verbleibende Minuten.
Der native Editor kann es direkt in TEXT und GUI testen.

```basic
INPUT "Minutes";M
H=M/60
R=M MOD 60
PRINT H
PRINT R
EXIT 0
```

Für 125 Minuten erhältst du 2 Stunden und 5 Minuten. Die native
CPU benutzt denselben 16-Schritt-Divisionsalgorithmus wie
für /, gibt aber den Rest zurück. Ein eigener Prozessorbefehl
oder eine Host-Auswertung ist dafür nicht nötig. MOD gehört
hier zum nativen Quelltextinterpreter; die PC-App-Syntax ist
weiterhin ein separater Compiler-Dialekt.

Abnahme SDK 0.18: 799 tatsächliche CPU-/Overlay-RTL-Programme,
57.899.175 fokussierte Prüfungen am vollständigen logischen TEXT-Top,
Browser in TEXT und GUI. Kein physischer FPGA-Programmierstand.


## 21. Text eingeben mit INPUT A$

Mit SDK 0.19 kann ein natives Programm nicht nur
Zahlen, sondern auch Texte vom Anwender übernehmen.
Ein Dollarzeichen hinter dem Variablennamen wählt
Text-Eingabe. Es gibt wie bisher 26 skalare
Stringvariablen; A und A$ bleiben getrennt.

```basic
INPUT "Name";A$
B$=A$
INPUT "Second";A$
PRINT B$
PRINT A$
PRINT LEN(A$)
EXIT 0
```

Der zuerst eingegebene Text bleibt in B$ erhalten,
obwohl A$ neu belegt wird. Das Programm akzeptiert
maximal 32 druckbare ASCII-Zeichen je Eingabe,
einschließlich Leerzeichen und Anführungszeichen.
Gib die Anführungszeichen einfach als Text ein:
der Gast sorgt selbst für die interne Kodierung.
Enter ohne Text ergibt eine gültige leere Zeichenkette.
Zu viele Zeichen führen zu einer neuen Aufforderung,
Rücktaste erlaubt Korrekturen und Esc bricht mit
Fehler 11 ab.

Öffne OPEN STRIN.BAS und klicke BASIC testen.
Gib zuerst Atlas "16" ein, dann World. Erwartet:
Atlas "16" zweimal, World, 5, 65, "16", OK
und BASIC OK 5. LEN, ASC, MID$ und IF mit Strings
arbeiten auch auf eingelesenen Werten. Bereits
gepufferte Ausgaben und String-Aliase bleiben nach
erneuter Eingabe unverändert. F1 im Editor wechselt
TEXT/GUI; auch BASIC STRIN.BAS in der Konsole
verwendet denselben nativen Interpreter.

**Speichergrenze:** Pro Programmlauf stehen 212
kodierte Zeichenwörter bereit. Jedes Anführungszeichen
belegt zwei Wörter; andere Zeichen eines. Neue
Werte werden an die bisherigen angehängt, damit
Aliase und spätere PRINT-Ausgabe ihre alten Texte
behalten. Der Speicher wird erst mit dem nächsten
BASIC-Programm zurückgesetzt. Bei ausgeschöpftem
Speicher beendet BASIC das Programm mit Fehler 6
und der Zeilennummer. SICAP.BAS zeigt den Fall mit
vier Eingaben von je 32 Anführungszeichen: Fehler 6
in Zeile 5, kein Withheld aus dem PRINT-Puffer.
SIEMPTY.BAS zeigt einen leeren String.

Dynamische Verkettung mit +, String-Arrays und
Speicherbereinigung sind noch nicht implementiert.
Die PC-APP-Syntax für grafische Widgets bleibt
eine getrennte Compiler-Sprache.

Der exakte SDK19-ROM-Stand bestand in der
nativen logischen TEXT-Plattform 64.356.285
Prüfungen mit 20.344.308 Instruktionsabschlüssen.
Eine physische FPGA-Freigabe steht noch aus.

## 22. Text in Zahlen umwandeln: VAL(A$)

VAL(A$) liest die komplette Zeichenkette und
liefert eine vorzeichenbehaftete Ganzzahl.
Damit kannst du dieselbe Texteingabe für
Zeichenketten und für spätere Berechnungen nutzen.

```basic
INPUT "Number";A$
B$="  -12 "
C$=MID$(B$,3,3)
PRINT VAL(A$)+VAL(C$)
PRINT VAL(B$)
EXIT VAL(A$)
```

Öffne OPEN VAL.BAS und klicke BASIC testen.
Gib 54 ein. Erwartet: 42, -12, BASIC OK 54.
F1 wechselt TEXT/GUI. Der Befehl BASIC VAL.BAS
funktioniert auch unmittelbar in der Konsole.

Rand-Leerzeichen und ein optionales Plus- oder
Minuszeichen sind zulässig; der Wert darf zwischen
-32768 und 32767 liegen. Führende Nullen sind
erlaubt. Keine Nachkommastellen, Exponenten oder
eingebetteten Leerzeichen. Eine undefinierte
Stringvariable erzeugt Fehler 4, ein ungültiges
Zahlenformat Fehler 2, ein Wert außerhalb des
zulässigen Bereichs Fehler 3. OPEN VALERR.BAS
zeigt Fehler 3 in Zeile 3 ohne gepufferte
Teilausgabe.

VAL akzeptiert genau eine Stringvariable und
unveränderliche String-Ausschnitte über eine
zuvor zugewiesene Stringvariable. VAL("42") ist
noch keine gültige Syntax. VAL ändert den
String nicht. Der Editor hebt VAL über die
BASIC-Sprach-Setupdatei als eingebauten Befehl
hervor.

Der exakte SDK20-ROM-Stand bestand 30.776.062
Prüfungen auf der nativen logischen
TEXT-Plattform, mit 9.510.808
Instruktionsabschlüssen. Physischer FPGA-Test
steht weiterhin aus.

## 23. Zahlen als Text: STR$(Ausdruck)

STR$ wandelt den Wert eines numerischen Ausdrucks
in eine Dezimal-Zeichenkette um.

```basic
A=42
A$=STR$(A)
B$=A$
A$=STR$(-32768)
PRINT B$
PRINT A$
PRINT STR$(VAL(B$)+7)
PRINT LEN(A$)
EXIT VAL(B$)
```

OPEN STR.BAS, dann BASIC testen: 42, -32768,
49, 6 und BASIC OK 42. Der gespeicherte Wert B$
bleibt auch nach dem Überschreiben des Werts A$
erhalten. F1 wechselt TEXT/GUI. Der Konsolenbefehl
BASIC STR.BAS führt dasselbe native Programm aus.

STR$ akzeptiert einen numerischen Ausdruck in
Klammern, auch Berechnungen, Arraywerte und
VAL(A$). Die Ausgabe enthält keine Leerzeichen,
keine führenden Nullen, bei negativen Zahlen ein
Minuszeichen. 0 wird zu "0". Der Wert -32768
wird zu "-32768". Ein unsigned Wort 65535 wird
als "-1" dargestellt, entsprechend der
vorzeichenbehafteten Interpretation des 16-Bit-Worts.

Jede Ausführung reserviert 1–6 Zeichenwörter
im bereits dokumentierten 212-Wort-String-Speicher.
Aliase, Ausschnitte und gepufferte Ausgaben bleiben
unveränderlich. Bei ausgeschöpftem Speicher stoppt
BASIC mit Fehler 6 und der Zeilennummer. Bei
OPEN STRCAP.BAS ergibt sich Fehler 6 in Zeile 5;
die Ausgabe Withheld darf nicht erscheinen.
String-Verkettung und String-Arrays sind noch offen.

Der exakte SDK21-ROM-Stand bestand 26.903.996
Prüfungen auf der nativen logischen
TEXT-Plattform, mit 8.260.964
Instruktionsabschlüssen. Physischer FPGA-Test
steht weiterhin aus.

## 24. Zeichenketten verketten

Mit + verbindest du String-Literale und bereits
zugewiesene Stringvariablen. So lassen sich
eingelesene Namen zusammen mit formatierten
Zahlen ausgeben:

```basic
INPUT "Name";A$
N$=STR$(42)
B$="Hello "+A$+"!"
PRINT B$
PRINT "Answer: "+N$
C$=B$
B$="Changed"
PRINT C$
EXIT LEN(C$)
```

OPEN CONCAT.BAS, dann BASIC testen. Eingabe
Atlas. Erwartet: Hello Atlas!, Answer: 42,
Hello Atlas!, BASIC OK 12. F1 wechselt TEXT/GUI.
BASIC CONCAT.BAS funktioniert in der Konsole.

Eine Verkettung darf bis zu 16 Operanden enthalten.
Text und numerische Werte werden nicht automatisch
gemischt. Verwende STR$ in einer vorhergehenden
Zuweisung und dann die Stringvariable.
Direkte Funktionsaufrufe innerhalb einer
Verkettung und Verkettung in IF sind noch nicht
unterstützt. Vergleiche stattdessen eine Variable,
der du vorher den verknüpften Text zugewiesen hast.

Alle Zeichenketten bleiben unveränderlich.
Neu verkettete Zeichen verbrauchen Platz in der
gemeinsamen 212-Wort-Arena; bei Ablauf des Platzes
oder mehr als 16 Operanden Fehler 6. CONCAP.BAS
demonstriert Fehler 6 in Zeile 4 ohne Ausgabe Withheld.
Einzelne leere Zeichenketten oder Verkettungen von
leeren Strings benötigen keine neuen Zeichenwörter.

Der exakte SDK22-ROM-Stand bestand 34.651.525
Prüfungen auf der nativen logischen
TEXT-Plattform, mit 10.760.967
Instruktionsabschlüssen. Physischer FPGA-Test
steht weiterhin aus.

## 25. Ein Zeichen erzeugen: CHR$(Ausdruck)

CHR$ ist die Gegenrichtung von ASC. Aus einem
druckbaren ASCII-Code entsteht eine Zeichenkette
mit genau einem Zeichen.

```basic
A$=CHR$(34)
B$=CHR$(65)
C$=A$+B$+A$
PRINT C$
PRINT LEN(C$)
PRINT CHR$(65+1)
EXIT ASC(B$)
```

OPEN CHR.BAS und dann BASIC testen: "A", 3, B,
BASIC OK 65. F1 wechselt TEXT/GUI.
BASIC CHR.BAS läuft auch direkt in der Konsole.

CHR$ akzeptiert einen numerischen Ausdruck.
Erlaubt sind Werte 32 bis 126 einschließlich.
Andere Werte erzeugen Fehler 10, weil dieser
Dialekt in Zeichenketten noch keine Steuerzeichen
und keine erweiterten Zeichensätze unterstützt.
CHRERR.BAS verwendet Code 13 und führt zu Fehler 10
in Zeile 2; Withheld darf nicht ausgegeben werden.

CHR$(34) belegt zwei rohe Zeichenwörter, bleibt
aber ein einziges sichtbares Zeichen. Jeder andere
druckbare Code benötigt eines. Die gemeinsame
212-Wort-Arena dient weiterhin sämtlichen
erzeugten Zeichenketten. Verwende eine zuvor
zugewiesene Stringvariable für Verkettungen.

Exakter SDK23-ROM-Stand: 39.806.939
Prüfungen auf der nativen logischen
TEXT-Plattform, mit 12.423.559
Instruktionsabschlüssen. Physischer FPGA-Test
steht weiterhin aus.

## 26. Eine interaktive App direkt testen

Ab SDK 0.24 ist auch für APP-Programme beim Entwickeln im Emulator kein Wechsel zu einem PC-Terminal nötig. OPEN COUNTER.BAS, dann unter dem Bildschirm „APP testen (TEXT)“ wählen. Der Browser übersetzt die aktuelle, auch ungespeicherte Quelle in ATX3. In einer zweiten Gast-Instanz läuft die echte App samt ROM-Bedienelementen. F1 wechselt bei APP BOTH den Darstellungsmodus; die Eingabe erfolgt im Vorschaufenster. Schließen kehrt zum unveränderten Editor zurück.

Eine Variable COUNT gilt für TEXT und GUI gemeinsam. ON START initialisiert sie beim Programmstart. ON KEY reagiert auf die ASCII-Codes 43 und 45 (+ und -), ON ACTION auf die IDs der Buttons. DRAW TEXT zeichnet an Textkoordinaten, DRAW GUI an Pixelkoordinaten. Beide Darstellungen lesen dieselbe Variable.

```basic
REM Atlas BASIC interactive app: one persistent count, two presentations.
APP BOTH
DIM COUNT
ON START
  COUNT = 0
ENDON
ON KEY
  IF EVENTVALUE() = 43 THEN
    COUNT = COUNT + 1
  ELSE
    IF EVENTVALUE() = 45 THEN
      COUNT = COUNT - 1
    ENDIF
  ENDIF
ENDON
ON ACTION
  IF EVENTVALUE() = 1 THEN
    COUNT = COUNT + 1
  ELSE
    IF EVENTVALUE() = 2 THEN
      COUNT = COUNT - 1
    ENDIF
  ENDIF
ENDON
DRAW TEXT
  LABEL 1, 1, "Atlas BASIC Counter (+/-)"
  LABEL 1, 3, COUNT
ENDDRAW
DRAW GUI
  LABEL 12, 8, "Atlas BASIC Counter"
  BUTTON 12, 30, 80, 30, 1, "+"
  BUTTON 100, 30, 80, 30, 2, "-"
  LABEL 12, 80, COUNT
ENDDRAW
```

## 27. Kompilieren und dauerhaft speichern

APP testen (TEXT) und APP testen (GUI) sind nur bei geeigneten APP-Profilen verfügbar. Teste ARITH.BAS (TEXT), GUIHELLO.BAS (GUI) und APPBAD.BAS (absichtlich unvollständig). Ein gewöhnliches Konsolenprogramm ohne APP-Deklaration nutzt weiter BASIC testen und den Interpreter im Gast-ROM.

Die APP-Vorschau verwendet einen Compiler auf dem PC (im Browser), nicht einen neuen nativen Atlas16-Compiler. Die ausführbare Datei ist jedoch ein normales ATX3-Programm für die native App-Engine. „ATX herunterladen“ liefert genau diese Bytes. Über die gesonderte Abbild-Kopie kann das Programm in einem neuen AtlasFS-Abbild gespeichert werden. Ein bereits vorhandener Name wird nicht überschrieben; Originalabbild und aktueller Editorpuffer bleiben unverändert.

Öffne anschließend eine Kopie des neuen Abbilds, starte RUN USERAPP.ATX bzw. RUNGUI USERAPP.ATX. Standardname ist USERAPP.ATX, frei wählbare Namen sind möglich. Die Dateiendung .ATX in AtlasFS enthält bei APP-Programmen das ATX3-Format. Aktuelle Quelltexte gesondert exportieren.

Der Browser-Crosscompiler ist gegen den unabhängigen Python-App-Compiler getestet: 148 byteidentische gültige Programme und 18 abgelehnte fehlerhafte Programme. Das native APP-Format und die ROM-Widgets haben sich nicht geändert. Die physische FPGA-Abnahme ist davon getrennt.

## 28. Zeichenketten in interaktiven APPs

Ab SDK 0.25 können APP-Programme nicht nur Zahlen und Arrays, sondern auch eigene begrenzte Textvariablen verwenden. Der PC-Browser-Compiler und der Python-Compiler erzeugen dasselbe ATX3-Programm; es läuft in der bereits vorhandenen nativen APP-Engine. Im Unterschied zum nativen BASIC-Konsoleninterpreter wird die maximale Länge bei DIM ausdrücklich angegeben.

```basic
APP TEXT
DIM NAME$(24)
DIM COPY$(24)
ON START
  NAME$ = "Atlas"
  COPY$ = NAME$
  NAME$ = NAME$ + CHR$(33)
ENDON
DRAW TEXT
  LABEL 1, 1, NAME$
  LABEL 1, 3, COPY$
  LABEL 1, 5, LEN(NAME$)
ENDDRAW
```

Die Ausgabe ist Atlas!, Atlas und 6. COPY$ ist eine Kopie, keine Referenz auf NAME$. Die Länge zählt sichtbare ASCII-Zeichen, nicht den verfügbaren Speicherplatz. Die Kapazität kann 1 bis 1024 betragen, insgesamt stehen der APP höchstens 2048 Speicherwörter zur Verfügung. Jede Stringvariable benötigt ein zusätzliches Längenwort. Ein gewöhnliches Zahlenarray oder eine Zahlenvariable gleichen Namensstamms bleibt ein eigener Datentyp.

- NAME$ = "Text" oder NAME$ = ANDERE$ weist Text zu.
- NAME$ = NAME$ + "!" oder NAME$ = NAME$ + ANDERE$ hängt an.
- NAME$ = NAME$ + CHR$(65) hängt A an; CHR$ akzeptiert ASCII 32 bis 126.
- NAME$ = LEFT$(NAME$, LEN(NAME$)-1) entfernt das letzte Zeichen, sofern der Text nicht leer ist. LEFT$ begrenzt eine nichtnegative Länge auf die Quelllänge.
- LEN(NAME$) liefert die aktuelle Länge. ASC(NAME$) liefert den ersten Zeichencode; bei leerem Text ist dies ein Fehler.

Bei Überschreitung der Kapazität oder fehlerhaftem Zeichen wird der ganze betroffene APP-Ereignisschritt zurückgenommen. Kein halb aktualisierter Wert erscheint. Ein zu langes Literal wird bereits beim Kompilieren abgelehnt. Beliebige verschachtelte Stringausdrücke oder Stringarrays sind noch nicht Bestandteil dieses Dialekts. Verwende einzelne Zuweisungen.

## 29. Eine gemeinsame Texteingabe für TEXT und GUI

Öffne TEXTIN.BAS und klicke APP testen (TEXT). Der Text Atlas erscheint. Tippe ein Ausrufezeichen, lösche es mit Backspace, tippe eine Ziffer und wechsle mit F1 zur GUI. Dort bleibt der gleiche Text erhalten. Mit dem Button Clear wird die Variable geleert. Nach F1 zurück zum TEXT-Modus siehst du die leere Zeichenkette und Länge 0.

```basic
APP BOTH
DIM NAME$(24)
ON START
  NAME$ = "Atlas"
ENDON
ON KEY
  IF EVENTVALUE() = 8 THEN
    IF LEN(NAME$) > 0 THEN
      NAME$ = LEFT$(NAME$, LEN(NAME$)-1)
    ENDIF
  ELSE
    IF EVENTVALUE() >= 32 THEN
      IF EVENTVALUE() <= 126 THEN
        IF LEN(NAME$) < 24 THEN
          NAME$ = NAME$ + CHR$(EVENTVALUE())
        ENDIF
      ENDIF
    ENDIF
  ENDIF
ENDON
ON ACTION
  IF EVENTVALUE() = 1 THEN
    NAME$ = ""
  ENDIF
ENDON
DRAW TEXT
  LABEL 1, 1, "Type / Backspace / F1"
  LABEL 1, 3, NAME$
  LABEL 1, 5, LEN(NAME$)
ENDDRAW
DRAW GUI
  LABEL 12, 8, "Type / Backspace / F1"
  TEXTVIEW 12, 35, 360, 85, NAME$, LEN(NAME$)
  BUTTON 12, 140, 90, 30, 1, "Clear"
ENDDRAW
```

## 30. Stringvariable in ROM-Bedienelementen

LABEL x,y,NAME$ und BUTTON x,y,b,h,id,NAME$ akzeptieren maximal 80 Zeichen. TEXTVIEW x,y,b,h,NAME$,Cursor übernimmt die Textlänge automatisch und kann bis zu 1024 Zeichen darstellen. Die bisherige ARRAY-Variante mit expliziter Länge bleibt erhalten. Der letzte Parameter ist die nullbasierte Cursorposition zwischen 0 und LEN(NAME$), die native Textansicht zeichnet den Cursor und folgt ihm. Die Eingabelogik und Bewegung definiert der App-Programmierer; ein eigenständiges Eingabefeld-Widget mit eigener Ereignislogik ist eine spätere Erweiterung.

Die APP wird nicht durch JavaScript in HTML-Elementen nachgebildet. Der Browser übersetzt die Quelle und startet einen zweiten Hack+-Gast. Der entsprechende ROM-Code verarbeitet die Ereignisse, verwaltet die APP-Zustandsbank und rendert die native TEXT- bzw. RGB332-Oberfläche. F1 verändert lediglich den Darstellungsmodus. Die Testvorschau verändert weder den Quelltext im Haupteditor noch dessen AtlasFS-Abbild.

Alternativ liegt TEXTIN.ATX bereits kompiliert auf APPS32.IMG. Nach Verlassen des Editors startet RUN TEXTIN.ATX im TEXT-Modus oder RUNGUI TEXTIN.ATX im Grafikmodus. Im Editor kannst du TEXTIN.BAS ändern, erneut testen, per ATX herunterladen exportieren oder eine neue Abbild-Kopie erstellen. Das Quellprogramm kannst du auch auf dem PC übersetzen:

```sh
python3 sdk/atlas_basic.py --app examples/TEXTIN.BAS TEXTIN.ATX3
```

148 frühere Programme erzeugen weiterhin exakt denselben Code. 41 neue gültige Quellprogramme, 14 ungültige Fälle, 68 Ereignisse im nativen Hack-Interpreter und im isolierten CPU-RTL wurden unabhängig geprüft. Der Gast-ROM bleibt unverändert. Der vollständige native System-RTL-Test mit 63.677.573 Prüfungen hat auch den Moduswechsel und die Cursorposition verifiziert. Kein neuer nativer Quelltextcompiler, keine physische FPGA-Abnahme.

## 31. Fehler in der APP erkennen und beheben

Im Editor werden Fehler beim Übersetzen als APP-Compiler-Meldungen mit der Quellzeile angezeigt. Tritt ein Fehler erst bei der Ausführung eines Ereignisses auf, führt ihn der zweite native Hack+-Gast als VM-Status zurück. Seit Runtime 0.32 unterscheidet der Emulator APP CLOSED (Shell-Code 69, normale Rückkehr) von APP ERROR (68). Das Testfenster schließt bei einem nativen Fehler, Editor und ursprüngliches Datenträgerabbild bleiben erhalten.

**Native Fehlercodes:** 3 APP_STACK (Stackzustand), 4 APP_PC (Programmsprung), 5 APP_BUDGET (Instruktionslimit), 6 APP_MEMORY (Speicher- oder Wertegrenze), 7 APP_UI (Bedienelement), 8 APP_MODE (Bildschirmmodus), 9 APP_EVENT (Ereignis). Diese Statuscodes sind keine Quellzeilennummern. Ist nur der Shell-Status bekannt, wird dieser angezeigt, statt eine Ursache zu erfinden.

Beispiel für einen tatsächlich zur Laufzeit auftretenden Fehler. Speichere die Quelle als FAIL.BAS oder gib sie in AtlasEdit ein:

```basic
APP TEXT
DIM S$(1)
ON START
  S$ = "A"
ENDON
ON KEY
  S$ = S$ + "B"
ENDON
DRAW TEXT
  LABEL 0,0,S$
ENDDRAW
```

APP testen (TEXT) zeigt A. Ein Tastendruck versucht, B an den bereits vollen String anzuhängen. Die native VM verwirft die fehlerhafte Ereignistransaktion und meldet APP_MEMORY (6). Das Editorfenster bleibt unverändert. Erhöhe DIM S$(1) auf DIM S$(8) oder prüfe zuvor LEN(S$) < 1. Nach dem Neustart kann die APP wieder normal mit Esc geschlossen werden.

Die Testvorschau wurde mit genau diesem Fehler, einem Fehler beim Start, normaler Schließung und weiterhin funktionierenden TEXT/GUI-Beispielen im tatsächlichen Offline-Browser geprüft. Bei SDK 0.26 blieben die native VM, APPS25.IMG und der ROM-Inhalt gegenüber SDK 0.25 unverändert. SDK 0.27 ergänzt nur neue Dateien im Abbild und Crosscompiler-Funktionen.

## 32. RIGHT$ und MID$: Text in der Mitte bearbeiten

Die APP kann jetzt rechte und mittlere Ausschnitte einer Stringvariablen übernehmen. RIGHT$(S$,n) kopiert genau n Zeichen vom rechten Ende. MID$(S$,start,n) kopiert n Zeichen ab Position start; die erste Position ist 1. Dagegen beginnt der Cursorindex von TEXTVIEW bei 0. Ein Ausschnitt der Länge 0 ist zulässig, bei MID$ auch direkt hinter dem letzten Zeichen. Ungültige Positionen, negative Längen und Überschreitungen lösen APP_MEMORY (6) aus. LEFT$ bleibt aus Kompatibilitätsgründen wie in SDK 0.25: eine zu große nichtnegative Länge wird auf die Quelllänge begrenzt.

```basic
DIM S$(24)
DIM T$(24)
S$ = "Atlas16"
T$ = RIGHT$(S$,2)
T$ = MID$(S$,2,3)
```

T$ enthält nach RIGHT$ den Text 16 und nach MID$ den Text tla. Das Stringargument ist eine deklarierte Variable, nicht ein verschachtelter Ausdruck. Die Zuweisung S$=MID$(S$,2,3) ist ebenfalls erlaubt. Der gemeinsame Kopierer liest von der alten Position nach vorne und schreibt in den Anfang des Puffers. Die Transaktionsbank schützt den ursprünglichen Zustand. Der App-Compiler führt die Bounds-Prüfung als ATX3-Instruktionen im Gast aus.

**Beispiel LINEEDIT.BAS** testet einen beweglichen Cursor in TEXT und GUI. Es speichert den Cursor P mit nullbasierter Position. Pfeil links (256) und rechts (257) verändern P nur innerhalb der Textlänge, Backspace (8) löscht links vom Cursor. Ein druckbares Zeichen 32 bis 126 wird, sofern Platz vorhanden, an der Cursorposition eingefügt:

```basic
T$=MID$(S$,P+1,LEN(S$)-P)
S$=LEFT$(S$,P)
S$=S$+CHR$(K)
S$=S$+T$
P=P+1
```

Die erste Zeile rettet den unveränderten Suffix. Die nächste behält den Präfix, dann folgen Zeichen und Suffix. Der gleiche Zustand S$ und P wird in DRAW TEXT und DRAW GUI an TEXTVIEW übergeben. So entsteht die Eingabelogik als BASIC-Programm, während Zeichen und Cursor durch die ROM-Bedienelemente gerendert werden.

OPEN LINEEDIT.BAS, APP testen (TEXT): Atlas16, zweimal links, X, ergibt AtlasX16. Backspace stellt Atlas16 wieder her. F1 in GUI, einmal rechts, !: Atlas1!6. F1 schaltet zurück und bewahrt Text und Cursor. Alternativ RUN LINEEDIT.ATX. Kein eigener nativer BASIC-Quelltextcompiler.

## 33. Zahleneingabe in APPS: STR$ und VAL

Bisher konnte eine APP einen Text eingeben und als Text anzeigen. Die neuen Funktionen verbinden den String mit der numerischen Berechnung. STR$(Ausdruck) wandelt ein vorzeichenbehaftetes 16-Bit-Wort in kanonischen Dezimaltext um. VAL(A$) prüft den vollständigen Inhalt einer deklarierten Stringvariablen und liefert eine signed Ganzzahl. Beispiele:

```basic
A$ = " -12 "
N = VAL(A$)
B$ = STR$(N+54)
B$ = B$ + STR$(0)
```

N enthält -12, B$ enthält nach der ersten Zuweisung 42, nach dem Anhängen 420. STR$(-32768) liefert -32768, STR$(65535) liefert -1, entsprechend dem Zweierkomplement. STR$ schreibt 1 bis 6 Zeichen aus dem temporären Formatter-Puffer in die Zielvariable. Diese muss genügend Kapazität haben. Die alte Zeichenkette bleibt bei einem Fehler erhalten.

VAL erlaubt äußere ASCII-Leerzeichen, ein einzelnes Plus- oder Minuszeichen und führende Nullen. Der gesamte Text muss eine Zahl zwischen -32768 und 32767 enthalten. Leere Eingabe, Vorzeichen ohne Ziffer, eingebettete Leerzeichen, Nachkommastellen, Exponenten oder Überlauf sind APP_MEMORY (6). Anders als der native Batch-BASIC-Interpreter unterscheidet der APP-VM-Fehler nicht Syntax- und Bereichsfehler. Ein Laufzeitfehler beendet die isolierte Vorschau, die ursprüngliche Quelle bleibt im Editor. Kein implizites Nullsetzen.

**NUMFIELD.BAS** ist ein kleines Formular für TEXT und GUI. Es nutzt S$(6) für die eingegebene Zahl, R$(6) für das Ergebnis. In TEXT verarbeitet Enter den Wert. In GUI ruft der Double-Button die gleiche Berechnung auf:

```basic
N=VAL(S$)
R$=STR$(N+N)
```

OPEN NUMFIELD.BAS, APP testen (TEXT), Enter: 21 wird zu 42. F1, Backspace, 5: die Eingabe wird 25. Double klicken: 50. F1, zweimal Backspace, dann -1 eingeben und Enter: -2. In beiden Modi bleibt derselbe APP-Zustand erhalten. Die normale 16-Bit-Rechnung N+N kann überlaufen (Modulo 65536), die Konvertierung selbst prüft den Eingabebereich. Die Funktion ist in beiden PC-Crosscompilern implementiert, der native Gast führt die ATX3-Instruktionen aus. Kein neuer nativer Quelltextcompiler.

Die vollständige aktuelle APP-Grammatik, Ereigniscodes, Ressourcengrenzen und ROM-Widget-Signaturen stehen zusätzlich in Handbuch/atlas_basic_app_10_reference.md.

## 34. Zeichenketten als Bedingung in IF und WHILE

Der APP-Dialekt vergleicht Zeichenketten jetzt direkt: =, <>, <, <=, > und >= sind in IF und WHILE zulässig. Die beiden Operanden sind deklarierte Strings oder Literale, keine vermischten Zahlen und kein verschachtelter Stringausdruck. Verglichen wird case-sensitiv und lexikografisch nach ASCII. Zuerst werden die Zeichen des gemeinsamen Präfixes geprüft, dann die Längen. Eine leere Zeichenkette ist kleiner als jede nichtleere. "9" ist größer als "10", denn hier werden Zeichen und keine Zahlen verglichen.

```basic
IF S$ = "YES" THEN
 R$ = "Accepted"
ELSE
 R$ = "Type YES"
ENDIF
```

Wenn die Eingabe YES ist, wird Accepted angezeigt. YEs oder yes sind andere Strings. Für einen numerischen Vergleich verwende VAL; Teilstrings oder STR$-Ergebnisse zuerst einer Variablen zuweisen. Auch WHILE S$ < "xxxx" ist als Zeichenkettenbedingung möglich. Der Compiler nutzt eine gemeinsame ATX3-Vergleichsroutine, die -1, 0 oder 1 zurückliefert und anschließend die geforderte Relation prüft. Sie liest die Zeichen aus den geprüften APP-Speicherbereichen; die alten numerischen Vergleichsbefehle bleiben unverändert.

**MATCH.BAS** ist ein einfaches Lehrprogramm und keine Anmeldung: OPEN MATCH.BAS, APP testen (TEXT), Enter. YES ergibt Accepted. F1, Backspace und kleines s, dann Check klicken: YEs ergibt Type YES. F1 zurück, Backspace und großes S, Enter: wieder Accepted. Beide Präsentationen greifen auf denselben Zustand zu. Der Button und TEXTVIEW werden weiterhin durch das ROM dargestellt.

Die zugehörige technische Referenz enthält die genaue Grammatik und Grenzen. Die neue Funktion benötigt kein zusätzliches ROM, keine neue native Schnittstelle und keinen nativen APP-Quelltextcompiler.

## 35. Zwei Zeichenketten zusammenfügen

Die APP akzeptiert nun zwei Literale oder vollständige Stringvariablen als Operanden einer Verkettung. Die Zielvariable darf mit einer Quelle identisch sein. Beispiel:

```basic
NAME$="Atlas"
RESULT$="Hello, "+NAME$
RESULT$=RESULT$+"!"
```

RESULT$ ergibt Hello, Atlas! Die bestehende Selbstverkettung mit CHR$ oder STR$ bleibt nutzbar. Neue allgemeine Verkettung akzeptiert genau zwei Literale oder Stringvariablen, keine verschachtelten Funktionen oder beliebig lange Ketten. Nutze Zwischenzuweisungen für weitere Ausdrücke.

Die Gesamtlänge wird vor jedem Kopieren gegen die Zielkapazität geprüft. Die Zuweisung A$=B$+A$ muss die richtigen alten Zeichen von A$ erhalten. Deshalb kopiert die Routine zuerst den Suffix A$ von rechts nach links an die neuen Positionen, dann den Präfix B$ von links nach rechts. Das Längenwort wird zuletzt geschrieben; bei Fehlern behält die native Transaktion den alten Zustand. Beispiel A$="23", B$="1": A$=B$+A$ ergibt 123.

**GREET.BAS** ist eine gemeinsame TEXT/GUI-APP. OPEN GREET.BAS, APP testen (TEXT): Atlas und Hello, Atlas! Ein X anhängen, mit Backspace wieder entfernen. F1, ! eintippen: Hello, Atlas!!, Clear anklicken: Hello, !. F1 zurück, Ergebnis und leerer Name bleiben erhalten. Die Programmlogik verwendet eine einzige Zeichenkette als Namen und eine abgeleitete zweite Zeichenkette als Ergebnis. Der native ROM-Renderer zeigt beide; der Browser übersetzt die Quelle und führt sie im echten Gast aus.


## 36. Ganzzahlige Reste und zyklische Zähler

Der Operator MOD liefert den ganzzahligen Rest einer Division, deren Quotient gegen null abgeschnitten wird. Er hat dieselbe Rangfolge wie * und /, die Auswertung erfolgt von links nach rechts. Anders als bei einem stets positiven mathematischen Modulus trägt der Rest das Vorzeichen des Dividenden.

```basic
7 MOD 3    = 1
-7 MOD 3   = -1
7 MOD -3   = 1
-7 MOD -3  = -1
10 MOD 4*3 = 6
```

Für einen nichtnegativen zyklischen Zähler ist das besonders praktisch. Wenn N von 0 bis 59 läuft, springt N beim nächsten Schritt von 59 auf 0, ohne eine besondere IF-Abfrage:

```basic
N=(N+1) MOD 60
```

**CYCLE.BAS** demonstriert genau diesen Ablauf. OPEN CYCLE.BAS, APP testen (TEXT): 58. Mit + wird daraus 59. F1 wechselt in die GUI, Next klicken: 0. F1 in den Textmodus, +: 1. Das Beispiel zählt manuell und ist keine Echtzeituhr. Die Zustandvariable N wird in beiden Darstellungsmodi gemeinsam verwendet.

Der Compiler nutzt dieselbe vorhandene 16-Runden-Divisionsroutine: Nach dem letzten Schritt stehen Betrag von Quotient und Rest bereit. Bei einer MOD-Anforderung wird das ursprüngliche Vorzeichen des Dividenden auf den Rest angewandt. Division-only Programme behalten ihren alten Bytecode. Null als Divisor erzeugt APP_MEMORY und verwirft den betroffenen Ereigniszustand; das native Batch-BASIC meldet Fehler 8. -32768 MOD -1 ist 0. Die genaue APP-Grammatik und Grenzen stehen in atlas_basic_app_10_reference.md.

## 37. Groß- und Kleinschreibung

In einer APP kann eine Stringzuweisung ASCII-Buchstaben konvertieren. UCASE$ macht aus a bis z die passenden Großbuchstaben; LCASE$ arbeitet umgekehrt. Zahlen, Leerstellen und Satzzeichen bleiben unverändert. Der ursprüngliche Text kann in einer eigenen Variablen gespeichert bleiben:

```basic
DIM EINGABE$(8)
DIM NORMAL$(8)
DIM R$(8)
EINGABE$="yeS"
NORMAL$=UCASE$(EINGABE$)
IF NORMAL$="YES" THEN
  R$="Accepted"
ENDIF
```

Der Quelloperand ist ein Literal oder eine vollständige deklarierte Stringvariable. Auch EINGABE$=LCASE$(EINGABE$) ist zulässig. Keine geschachtelten Aufrufe oder Verkettung in derselben Zuweisung: Zwischenvariablen nutzen. Die Funktionen sind ASCII-spezifisch (kein Unicode) und zunächst nur im APP-Crosscompiler verfügbar.

**CASECHK.BAS:** OPEN CASECHK.BAS, APP testen (TEXT), Enter. yes ergibt Accepted. F1, Backspace und großes S eingeben: yeS; Check anklicken, weiterhin Accepted. Ein X anhängen, Check: Type YES. F1 zurück erhält den Zustand.

Die native Routine prüft die Zielkapazität vor dem Kopieren. Das Längenwort wird zuletzt gespeichert; bei Überlauf wird das gesamte Ereignis verworfen. Ein vollständiger 1024-Zeichen-String wurde mit beiden Richtungen geprüft. Die Ausgabe bleibt native Gastsoftware.

# Teil IV · Vollständige Referenz des App-Profils

## Vollständige App-Grammatik und Systemdienste

Die folgende vollständige Sprachreferenz entspricht dem [App-Profil 0.11](../Spec/atlas_basic_app_11_reference.md) des SDK 0.32. Sie ergänzt die didaktisch aufgebauten Referenzkapitel. Konsolen-BASIC bleibt ein eigenständiger Interpreter.

### Grammatik

Die Notation { ... } bedeutet beliebige Wiederholung, [ ... ] optional.
Strukturblöcke stehen je auf eigenen Zeilen. Die Form beider DRAW-Blöcke
richtet sich nach dem APP-Profil.

```text
program = APP profile, {dim}, {on}, draw, [draw];
profile = TEXT | GUI | BOTH;
dim = DIM name ["(" positive-literal ")"]
    | DIM stringname "(" positive-literal ")";
on = ON (START|KEY|ACTION|MODE), block, ENDON;
draw = DRAW (TEXT|GUI), block, ENDDRAW;
block = {assignment | if | while | for | widget};
assignment = [LET] scalar "=" expression
           | [LET] array "(" expression ")" "=" expression
           | [LET] stringname "=" string-atom
           | [LET] stringname "=" same-stringname "+" append-atom
           | [LET] stringname "=" concat-atom "+" concat-atom
           | [LET] stringname "=" (UCASE$|LCASE$) "(" concat-atom ")";
concat-atom = literal | stringname;
string-atom = literal | stringname | CHR$ "(" expression ")"
            | LEFT$ "(" stringname "," expression ")"
            | RIGHT$ "(" stringname "," expression ")"
            | MID$ "(" stringname "," expression "," expression ")"
            | STR$ "(" expression ")";
append-atom = literal | stringname | CHR$ "(" expression ")"
            | STR$ "(" expression ")";
if = IF condition THEN, block, [ELSE, block], ENDIF;
while = WHILE condition, block, WEND;
for = FOR scalar "=" expression TO expression [STEP expression],
      block, NEXT scalar;
condition = expression [relation expression]
          | string-condition-operand relation string-condition-operand;
string-condition-operand = literal | stringname;
relation = "=" | "<>" | "<" | "<=" | ">" | ">=";
expression = xor-expression {OR xor-expression};
xor-expression = and-expression {XOR and-expression};
and-expression = sum {AND sum};
sum = product {("+"|"-") product};
product = factor {("*"|"/"|MOD) factor};
factor = decimal | scalar | array "(" expression ")" | constant
       | query "(" ")" | "-" factor | NOT factor | "(" expression ")"
       | LEN "(" stringname ")" | ASC "(" stringname ")"
       | VAL "(" stringname ")";
widget = LABEL x "," y "," (literal|stringname|expression)
       | LABELU x "," y "," expression
       | LABELBUF x "," y "," array "," length
       | TEXTVIEW x "," y "," w "," h "," (literal|stringname) "," caret
       | TEXTVIEW x "," y "," w "," h "," array "," length "," caret
       | BUTTON x "," y "," w "," h "," action "," (literal|stringname);
```

x, y, w, h, action, length und caret sind numerische Ausdrücke.
String- und Zahlenwerte werden nicht implizit konvertiert. Beliebig lange Verkettungsketten, verschachtelte
Stringfunktionen, Stringarrays, Fließkomma, SUB/FUNCTION, GOTO,
direktes Datei-I/O und MMIO sowie inline Kommentare sind nicht Teil
dieses Dialekts. Verwende separate Stringvariablen für Zwischenwerte.

### Zahlen, Speicher und Strings

Numerische Operationen arbeiten modulo 65536; signed Vergleiche und
Division sind vorzeichenbehaftet, Division rundet gegen Null und
Division durch Null faultet. MOD liefert den signed Rest mit dem
Vorzeichen des Dividenden, gleichrangig mit * und / und
linksassoziativ; MOD durch Null faultet ebenfalls. Der Name MOD
bleibt in Operandenposition als deklarierte Variable zulässig. Der FOR-Endwert und STEP werden einmal
nach Initialisierung eingefroren; STEP standardmäßig +1, negative
Schritte sind zulässig, Null ist ein Fehler. Der Schleifenzähler
wird beim Überlauf nicht zurückgewickelt. Bedingungen verwenden
Null=false, Nichtnull=true. Bitoperationen sind nicht kurzschließend.

Arrays besitzen 1..1024 Wörter, Nullindex; Strings 1..1024
Zeichenkapazität, ein zusätzliches Längenwort. Initiale Werte sind
Null beziehungsweise leer und bleiben nach erfolgreichen Ereignissen
erhalten. Stringbedingungen in IF und WHILE sind lexikografisch nach ASCII,
case-sensitiv, alle sechs Relationen. Kürzere gleiche Präfixe
sortieren zuerst. Gemischte String-/Zahlenbedingungen und implizite
Umwandlung sind nicht unterstützt. Stringzuweisung kopiert Werte,
keine Aliase; zwei Literal-/Variablenoperanden dürfen zugewiesen
werden, auch wenn der Suffix die Zielvariable ist. Mehrere
verkettete Ausdrücke erfordern Zwischenzuweisungen. Kapazitätsgrenzen
sind strikt. CHR$ akzeptiert druckbares ASCII 32..126. ASC liefert
erstes Zeichen; leer ist ein Fehler. LEFT$ schneidet eine zu große
nichtnegative Länge auf die Quelllänge ab (SDK25-Kompatibilität);
RIGHT$ und MID$ prüfen exakt. MID-Position 1..LEN+1, an LEN+1 nur
Länge 0. VAL erlaubt ASCII-Randleerzeichen, optionales Vorzeichen
und ganze Dezimalzahl im Bereich -32768..32767. STR$ liefert
kanonische signed Dezimaldarstellung. Das native APP_MEMORY-Fault
verwirft das gesamte betroffene Ereignis.

Compilergrenzen: 16.384 ASCII-Zeichen, 4096 Tokens, maximal 52 skalare
Variablen, insgesamt 2048 App-Wörter inklusive Arrays, Strings,
Literalen, sechs Formatter- und gegebenenfalls vier FOR-Scratch-Wörtern;
maximal vier verschachtelte FOR, 32 Kontroll- und 48 Ausdrucksebenen.
ATX3 maximal 1018 Instruktionen / 4096 Bytes; Operandenstack 64 Wörter,
Standardbudget 32767 native VM-Instruktionen pro Ereignis. Ein
kompliziertes Programm kann bereits vor den Speichergrenzen am
Code- oder Ausführungsbudget scheitern. Die native Editor-Vorschau
arbeitet mit einem Quellpuffer von maximal 1024 ASCII-Zeichen.

### Ereignisse, Darstellung und ROM-Dienste

TEXT=1, GUI=2, BOTH=3; START=0, KEY=1, ACTION=2, MODE=3;
TRUE=65535 und FALSE=0. EVENTKIND(), EVENTVALUE(), DISPLAYMODE()
lesen den nativen Ereigniskontext. Die optionalen ON-Blöcke sind
einmalig, ACTION erfordert GUI, die ausgewählten DRAW-Blöcke sind
obligatorisch. START/MODE haben den Ereigniswert 0. KEY liefert
druckbares ASCII 32..126, Backspace 8, Enter 10, Pfeil links/rechts
256/257, Home/End 258/259, Delete 260, Pfeil hoch/runter 261/262.
ACTION ist die nichtnull Button-ID aus dem vorherigen gültigen
GUI-Frame. F1 wechselt den Modus einer BOTH-App; Esc beendet die App.

Der Ereignishandler läuft vor DRAW. DRAW darf Daten bearbeiten, aber
idiomatisch bleibt die Zustandsänderung in ON; Widgets nur in DRAW,
Button nur GUI. Alle nativen Widgets stammen aus dem ROM. TEXT hat
106×34 Zellen, GUI 854×480 logische Pixel, native Ausgabe kann auf
720p skaliert werden. Labels bis 80 Zeichen, TEXTVIEW bis 1024
Zeichen, nullbasierter Caret 0..Länge, höchstens ein TEXTVIEW pro
Frame; insgesamt maximal 32 Widgets, Button-IDs eindeutig und
nichtnull. LABEL formatiert signed, LABELU unsigned 0..65535,
LABELBUF nutzt ein Array und geprüfte Länge. Nur druckbares ASCII,
LF ist im expliziten TEXTVIEW-Puffer erlaubt. Rechtecke sind
halbopen; Bereichs- und Zustandsfehler führen zu atomarer Verwerfung.


## Grafik- und Dateidienste: Aufbau der Systembibliotheken

### Vom Atari zum Atlas

GFA BASIC auf dem Atari ST verdeutlicht, wie eine Sprache mit dem Betriebssystem zusammenarbeiten kann. GEMDOS vermittelt den Datei- und Konsolenzugriff, VDI zeichnet geräteunabhängig, AES verwaltet Ereignisse, Fenster, Menüs und Dialoge. BIOS und XBIOS sind hardwarenahe Dienste. Diese Trennung macht den Quelltext einer Anwendung unabhängig von zahlreichen Details des angeschlossenen Geräts.

Atlas 16 soll dieselben Aufgaben in einer eigenen, 16-Bit-gerechten Architektur lösen. Die Arbeitsnamen AtlasAES und AtlasVDI bezeichnen die Anwendungs- und Grafikdienste; AtlasDOS ist die Ebene der Datei- und Konsolendienste. GEM bleibt ausdrücklich das historische Vorbild, nicht unser Produktname. Die Ähnlichkeit der Aufgabenverteilung ist gewollt, die Umsetzung und Schnittstellen sind unsere eigenen. AtlasBIOS/HAL vermittelt kontrolliert zwischen ROM und Hardware. Dies ist ein **Entwurf**, keine bereits implementierte Atari-kompatible API. Es werden weder fremde Systemaufrufnummern noch rohe Zeiger übernommen. Die Schnittstellen sind für BASIC, C, Python und Jack vorgesehen, sobald die jeweiligen Bindings überprüft sind.

```mermaid
flowchart TD
 B["BASIC / C / Python / Jack"] --> I["Versioniertes AtlasOS-ABI"]
 I --> A["AtlasAES: Ereignisse und Bedienelemente"]
 I --> V["AtlasVDI: Zeichenaufträge"]
 I --> D["AtlasDOS: Dateien und Konsole"]
 A --> V
 A --> D
 V --> H["AtlasBIOS / HAL"]
 D --> H
 H --> R["ROM-Treiber: Grafik, Datenträger, Geräte"]
```

| Bibliotheksgruppe | Heute vorhanden | Weiterer Entwurf |
|---|---|---|
| AtlasAES | APP-Ereignisse und ROM-Widgets | Fenster, Menü, Dialoge, Ressourcen |
| AtlasVDI | ROM-Darstellung von APP-Widgets | Linien, Flächen, Text, Clipping, Blitter |
| AtlasDOS | MOUNT, DIR mit Masken, OPEN in der Shell | Eigene Datei- und Suchhandles für Apps |
| AtlasBIOS / HAL | Kontrollierte Systemabfragen | Versionierte Geräte- und Statusdienste |

Die existierenden ATX3-Systemdienste (SYS 32 bis 39) bleiben unverändert. Das ältere ATX2-Profil mit SYS 1 bis 4 ist separat. Eine neue Bibliothek benötigt eine definierte Nummerntabelle, geprüfte Argumente und klar getrennte Fehlerfälle. Es ist nicht erforderlich, dass BASIC-Programme direkt in Framebuffer, Gerätespeicher oder Register schreiben.

### Warum sich ein schnellerer Bildschirm wie ein schnellerer Rechner anfühlt

Auf dem Atari ST erledigten GEM-Dienste die Darstellung. Sven und Wilfried
Behne veröffentlichten 1990 erstmals NVDI, einen Ersatz für die originalen
Grafikfunktionen. Der wesentliche Gedanke ist für uns heute ebenso wertvoll:
Wenn eine Textzeile schneller gezeichnet wird, werden auch die
Textverarbeitung, der Dateimanager und der Programmiereditor schneller
bedienbar, ohne dass wir jedes Programm neu schreiben müssen.

Die [damalige Produktseite von Application Systems Heidelberg](https://www.application-systems.de/nvdi/index.html)
beschreibt Grafik-, Treiber-, Font- und Druckfunktionen. Das
[Interview mit Sven Behne von 1995](https://www.atarimania.com/mags/pdf/atari-world-issue-04.pdf#page=38)
erklärt den Ausgangspunkt des Projekts. Das
[NVDI-3-Handbuch](https://www.atarimania.com/st/files/NVDI-3-_2b_manual.pdf)
erläutert unter anderem die Zwischenspeicherung vorbereiteter Schriftzeichen.

Stell dir ein Fenster mit zwanzig Zeilen vor. Ein Tastendruck ändert
einen Buchstaben. Statt zwanzig Zeilen neu zu zeichnen, wollen wir
nur den betroffenen Bereich aktualisieren. Beim Scrollen kann der
Blitter den bestehenden Inhalt verschieben; anschließend wird nur
die neu sichtbare Zeile gezeichnet. Häufig benutzte Buchstaben können
aus vorbereiteten Glyphen gezeichnet werden, statt ihre Form jedes Mal
neu zu berechnen. Diese Verfahren sind **Atlas-Entwurfsziele**, noch
keine vollständige Leistungsabnahme. Die gemeinsamen ROM-Dienste
sollen dieselben Zeichenaufträge für alle Anwendungen entgegennehmen.

```mermaid
flowchart TD
 E["Ein Tastendruck"] --> A["Anwendung meldet geänderten Bereich"]
 A --> B["ROM: sichtbare Teilfläche bestimmen"]
 B --> C["Glyphcache / Blitter"]
 C --> D["Nur betroffene Pixel aktualisieren"]
 D --> F["Vollständiges Bild bleibt sichtbar"]
```

Wir prüfen bei jeder Optimierung nicht nur das Tempo, sondern ebenso
das Ergebnis. Zwei Versionen müssen dieselben Zeichen, Farben und
Positionen anzeigen. Die Zahl der ausgeführten CPU-Instruktionen,
die Speicherübertragungen und die tatsächliche Latenz am Bildschirm
sind unterschiedliche Messgrößen. Deshalb behaupten wir noch keine
allgemeine Verdoppelung der Geschwindigkeit.

### Beispiel eines künftigen AtlasDOS-Dienstes (noch nicht ausführbar)

**Aufgabe:** Dateien anhand einer Maske finden. **Konzeptsyntax:** DOS_FIND_OPEN(mask) liefert Status und Suchhandle; DOS_FIND_NEXT(handle) liefert Status, Name und Dateigröße; DOS_FIND_CLOSE(handle) gibt den Suchzustand frei. Das Handle ist eine vom System vergebene Kennung, keine Speicheradresse. Die Dateigröße wird als zwei 16-Bit-Wörter übertragen, damit auch Werte über 65535 darstellbar sind. Ein fremdes, ungültiges oder abgelaufenes Handle wird abgewiesen.

**Parameter:** Die Maske verwendet dieselben Regeln wie DIR in Runtime 0.39. Der Name und die Größe stammen ausschließlich aus der geprüften AtlasFS-Liste. AtlasFS v1 ist flach und schreibgeschützt. Unbekannte Datei, ungültige Maske, Ende der Suche und ungültiges Handle sind getrennte Fehler- bzw. Endzustände.

**Versuch ohne neue API:** Suche in der Shell mit DIR *.BAS und blättere bei Bedarf mit MORE. Dieses Verhalten lässt sich bereits beobachten. Die oben beschriebenen Funktionen sind dagegen noch nicht als BASIC-Befehle verfügbar. Ein [isolierter nativer Suchkern](../Spec/atlas_dos_find_native_v1.md) ist bereits auf der echten CPU-RTL geprüft: vier unabhängige Suchhandles, Gültigkeitsprüfung bei einem Besitzer- oder Mountwechsel und dieselben Suchregeln. In einem identischen Test mit 1.845 Aufrufen sank die Zahl der Instruktionen von 6.529.286 auf 1.752.222, weil die obere ASCII-Bytehälfte ohne wiederholte Subtraktion gelesen wird. Das ist eine Messung des Suchkerns, nicht des gesamten Rechners; Größenmetadaten und die App-Schnittstelle folgen noch.

Die vollständigen geplanten Verträge und unabhängigen Tests stehen im [Bibliotheksentwurf](../Spec/atlas_os_gem_libraries_design_v1.md).

## Ein Werkstattprogramm in zwei Darstellungen

Stell dir eine Werkstatt mit einem Zählwerk vor, das bereits bearbeitete Teile zählt. Im Textmodus möchtest du die Plus-Taste drücken. In einem Fenster möchtest du auf eine Schaltfläche klicken. In beiden Fällen muss dieselbe Zahl erhöht werden. Es wäre unpraktisch, dafür zwei völlig verschiedene Programme zu pflegen.

[Quelltext: TEILE.BAS](basic_workshops/TEILE.BAS)

```basic
APP BOTH
DIM PARTS
ON START
  PARTS=0
ENDON
ON KEY
  IF EVENTVALUE()=43 THEN
    PARTS=PARTS+1
  ENDIF
ENDON
ON ACTION
  IF EVENTVALUE()=7 THEN
    PARTS=PARTS+1
  ENDIF
ENDON
DRAW TEXT
  LABEL 1,1,"Fertige Teile (+)"
  LABEL 1,3,PARTS
ENDDRAW
DRAW GUI
  LABEL 16,12,"Fertige Teile"
  BUTTON 16,40,120,32,7,"Teil fertig"
  LABEL 16,92,PARTS
ENDDRAW
```

Öffne TEILE.BAS im AtlasEdit (oder tippe den Quelltext mit NEW TEILE.BAS ein) und wähle **APP testen (TEXT)**. Die Zahl ist 0. Drücke Plus. Sie steigt auf 1. Wechsle mit F1 in die grafische Präsentation und klicke auf „Teil fertig“: Nun sollte 2 angezeigt werden. Kehre mit F1 zurück. Der Zähler bleibt auf 2.

Bei der Konsole löst ein Tastencode das Ereignis aus. Bei der Schaltfläche ist es deren Nummer: Wir haben ihr willkürlich die ID 7 gegeben. Diese beiden Zahlen haben unterschiedliche Bedeutungen. Der Computer muss wissen, aus welcher Quelle eine Zahl stammt.

```mermaid
flowchart TD
  T["Plus-Taste: Code 43"] --> K["ON KEY"]
  M["Schaltfläche: ID 7"] --> A["ON ACTION"]
  K --> D["Gemeinsame Variable PARTS"]
  A --> D
  D --> X["DRAW TEXT: Textzellen"]
  D --> G["DRAW GUI: Pixelkoordinaten"]
  X --> R["ROM: geprüfte Darstellung"]
  G --> R
```

Die Schaltfläche wird nicht vom BASIC-Programm Pixel für Pixel gezeichnet. Der Quelltext liefert nur die Beschreibung und die gewünschte Aktion. AtlasOS übernimmt das Bedienelement. Wenn die Anzeigegröße oder das Aussehen der Schaltflächen später geändert werden, muss die Anwendung nicht sämtliche Bedienelemente selbst neu programmieren.

### Derselbe Dienst unter der Haube

EVENTVALUE() liefert den Wert des aktuellen Ereignisses. Der APP-Crosscompiler übersetzt die Abfrage in den ATX3-Systemdienst SYS 33. BUTTON wird über SYS 38 umgesetzt. Der ROM-Interpreter prüft Eingaben, insbesondere Rechteckgrenzen und die Zulässigkeit der Aktions-ID. Erst beim erfolgreichen Abschluss des Ereignisses werden sowohl App-Zustand als auch die neue Oberfläche gemeinsam übernommen. Das verhindert, dass eine fehlgeschlagene Berechnung ein halbfertiges Fenster hinterlässt.

```mermaid
flowchart LR
  A["BASIC-Quelltext"] --> B["PC/Browser-Crosscompiler"]
  B --> C["ATX3-Systemdienst"]
  C --> D["ROM: Argumentprüfung"]
  D --> E["ROM: Widget / Event"]
  E --> F["Text- oder Pixelanzeige"]
```

Nicht die Programmiersprache entscheidet über den elektrischen Aufbau des HDMI-Signals. Das ist Aufgabe der Hardware. BASIC beschreibt die gewünschte Wirkung, das Betriebssystem vermittelt und die Hardware erzeugt das Bild. Ausführliche Einzelheiten zu Speicher, Ereignissen, Pixeltakt und Grafikchip findest du im Systemhandbuch.

## Historische Literatur

Engels, Gottfried P.; Görgens, Markus C.; Ostrowski, Frank: *GFA-BASIC 3.0 Interpreter Handbuch*. GFA Systemtechnik GmbH, 1. Auflage, Mai 1988. Insbesondere Einführung (S. 1-3 bis 1-11), grafische Anwendungsprogrammierung (Kap. 9), VDI (Kap. 10), AES (Kap. 11), GEMDOS (Kap. 12). Das historische Werk dient als technisches und didaktisches Vorbild, nicht als Vorlage für wörtliche Übernahmen.

# Teil V · Der Entwicklungsweg und die Implementierung

Die folgenden Abschnitte wurden aus dem Systemhandbuch in diesen Sprachband übernommen. Sie dokumentieren die konkrete Entstehung des Interpreters, der Compiler und ihrer Testprogramme. Versionsbezogene Aussagen (z.B. über noch fehlende Funktionen, alte SDK-Pfade oder damalige Grenzen) sind historisch zu lesen, nicht als Anleitung für SDK 0.32. Maßgeblich für die Benutzung sind Teil I–IV. Gemeinsame Hardware, ROM-Bankarchitektur, API und Dateisystem bleiben im [Systemhandbuch](Atlas16-Lehrbuch.pdf).

## 17.8.2 Atlas BASIC 0.1: der zweite tatsächliche Sprach-Client

Wir beginnen mit einer sehr kleinen, strukturierten, GFA-inspirierten
BASIC-Syntax ohne Zeilennummern. Das ist noch kein vollständiges GFA
BASIC und kein direkt auf dem Atlas16 laufender Editor oder Compiler.
Der [Compiler](../Software/sdk/atlas_basic.py) läuft auf einem modernen
PC und erzeugt dieselben ATX2-Instruktionen wie AtlasPython.
Hier ist das tatsächliche Programm [HELLO.BAS](../Software/sdk/HELLO.BAS):

```basic
PRINT "HELLO ATLAS16"
LET RESULT = 41 + OSVERSION()
EXIT RESULT
```

```mermaid
flowchart TD
  A["Quellzeile: LET RESULT = 41 + OSVERSION()"] --> B["Lexer: LET | RESULT | = | 41 | + | OSVERSION | ( | )"]
  B --> C["Parser: Zuweisung und Ausdruck"]
  C --> D["Symboltabelle: RESULT -> Slot 0"]
  C --> E["Stackcode: PUSH 41, SYS 2, ADD"]
  D --> F["STORE 0"]
  E --> F
  F --> G["ATX2-Datei; EXIT RESULT -> LOAD 0, HALT"]
  G --> H["Native AtlasOS-CPU interpretiert die Worte"]
```

Der Lexer zerlegt den Text in Namen, Dezimalzahlen, Zeichenketten
und Satzzeichen. Ein Parser mit rekursivem Abstieg verarbeitet
die folgenden Regeln. Die Groß-/Kleinschreibung von Kommandos
und Namen ist unerheblich. Ein Name muss vor dem ersten Lesen
zugewiesen werden; ein lokaler Slot umfasst ein 16-Bit-Wort.

| Grammatikregel | Bedeutung |
|---|---|
| `[LET] name = ausdruck` | Zuweisung, LET optional |
| `PRINT "Text"` | ASCII-Zeichen und LF in Konsolenpuffer |
| `EXIT ausdruck` | gibt genau ein Wort zurück |
| `ausdruck = faktor { (+ oder -) faktor }` | linksassoziative Summe oder Differenz |
| `faktor = Zahl, Name, (ausdruck), -faktor oder Abfrage` | enge Bindung von Klammern und Minus |
| `OSVERSION(), OSABIVER(), OSCAPS()` | existierende SYS-Abfragen 2, 1, 3 |
| `REM Text` oder führendes Apostroph | Kommentar, kein Code |

Die Alternativnamen ABIVERSION() und CAPABILITIES() stehen ebenfalls
zur Verfügung. Ein Anführungszeichen innerhalb eines String-Literals
wird mit zwei Anführungszeichen dargestellt. Die exakte
[Grammatik und Grenzen](../Spec/atlas_basic_01.md)
definieren auch die Fehlerfälle. Eingaben sind auf 16.384 ASCII-Zeichen
und 4.096 Tokens beschränkt; 64 lokale Variablen, 48 Verschachtelungsebenen,
1.020 Bytecode-Instruktionen und 256 Ausgabebytes bleiben feste Grenzen.
Arithmetik erfolgt modulo 65.536. Unbekannte Syntax und uninitialisierte
Variablen werden schon beim Übersetzen abgewiesen.

Der Compiler führt die Quelle nicht auf dem PC aus. Er benutzt denselben
[AtlasProgram-Emitter](../Software/sdk/atlas_os_api.py), der aus
Sprachelementen Opcode/Operand-Paare erzeugt. Die 14 Zeichen einschließlich
Zeilenumbruch brauchen 28 Instruktionen. Damit ergibt das Beispiel
insgesamt 34 Instruktionen und einen 16-Byte-Header, also 152 Byte.
Seine letzten sechs Instruktionen sehen folgendermaßen aus
(der erste Wert ist jeweils der Opcode, der zweite der Operand):

| Bytecode-Wörter (hex) | Bedeutung | Stack/Slot danach |
|---|---|---|
| 0001 0029 | PUSH 41 | 41 |
| 0012 0002 | SYS 2, OS-Version | 41, 1 |
| 0005 0000 | ADD | 42 |
| 0010 0000 | STORE Slot 0 | leer; Slot 0 = 42 |
| 000F 0000 | LOAD Slot 0 | 42 |
| 0000 0000 | HALT | Ergebnis 42 |

Die Wörter werden little-endian abgelegt; PUSH 41 sind die vier Bytes
`01 00 29 00`. Das ist noch kein Hack-Maschinenwort: Erst der native
Assembler-Interpreter der AtlasOS-ROM-Fassung liest diese Bytes,
prüft sie und führt sie mithilfe der Hack-CPU aus. Das äquivalente
AtlasPython-Programm erzeugt exakt dieselben 152 Byte. Die CPU kann
also nie aus dem Bytecode heraus erkennen, in welcher der beiden
Sprachen das Programm geschrieben wurde.

**Experiment:** Entpacke die BASIC-Vorschau, öffne Runtime 0.5.1 und
lade DEMO.ATLASFS. Nach Start zeigt MOUNT das Laufwerk an,
DIR die zwei Dateien, TYPE HELLO.BAS den Originalquelltext.
RUN HELLO.ATX liefert HELLO ATLAS16 und RUN OK 0x002A. Für eigene
Programme (Python 3.10+ auf PC):

```text
python3 atlas_basic.py HELLO.BAS HELLO.ATX
python3 atlasfs.py pack MYDISK.ATLASFS HELLO.ATX=HELLO.ATX
```

Auf Windows ist `py -3` eine Alternative zu `python3`. Beide
Werkzeuge schreiben nur neue Ausgabedateien. Im echten Browser wurde
der vollständige Dateiauswahl-/MOUNT-/DIR-/TYPE-/RUN-Ablauf inklusive
Vollbild getestet. Auf dem tatsächlichen CPU-RTL wurden die
BASIC-Beispiele gemeinsam mit den bisherigen ATX1/ATX2-Fällen
gegen das unabhängige Ergebnis verglichen: 225 Programmläufe,
1.359.999 ausgeführte Hack-Instruktionen bestanden. Anschließend
führte das native AtlasOS mit 11.579 ROM-Wörtern das BASIC-Programm
über den tatsächlichen C-HPS-Loader, Avalon-Sektortransport und
CPU-RTL aus: 621.702 Prüfungen, sechs Sektoren, exakte Ausgabe,
Ergebnis 42 und sicheres REVOKE. Das ist noch keine physische
FPGA-/SD-Freigabe.


## 17.8.3 Ein gemeinsamer Grafikauftrag für BASIC und Python

Das erweiterte [Grafik-API-Profil 1.1](../Spec/atlas_os_graphics_api_draft.md)
ist derzeit ausdrücklich ein Test-/Referenzprofil, noch keine
freigegebene AtlasOS-ROM-Option. Der alte ROM erkennt nur die
bisherigen SYS-Operanden 1–4 und lehnt Programme mit neuen
Operanden korrekt ab. Beide neuen Compiler erzeugen bei
expliziter Profilwahl exakt dieselben ATX2-Worte:

| SYS | Dienst | Stapelargumente |
|---:|---|---|
| 5 | GFX_WIDTH | → 854 |
| 6 | GFX_HEIGHT | → 480 |
| 7 | GFX_CLEAR | RGB332 → |
| 8 | GFX_FILL_RECT | x, y, w, h, RGB332 → |
| 9 | GFX_PRESENT | → |

Das erste Programm muss den vollständigen Hintergrund
definieren. Andernfalls könnten alte, nicht initialisierte
Pixel in den sichtbaren Frame geraten. Die Warteschlange
enthält maximal 32 Aufträge mit je fünf Worten. Erst
GFX_PRESENT versiegelt sie, erst ein fehlerfreies HALT
autorisiert die Übergabe an den Kernel. Ein Programm,
das nach PRESENT einen ungültigen Befehl ausführt,
publiziert deshalb keine unvollständige Rückfläche.

```mermaid
flowchart LR
  A["Atlas BASIC / AtlasPython"] --> B["ATX2 SYS 5–9"]
  B --> Q["32×5 Wörter: validierte Queue"]
  Q --> H{"PRESENT + HALT erfolgreich?"}
  H -->|nein| X["alles verwerfen"]
  H -->|ja| K["Kernel: Clip / CPU-Edge / Blitter"]
  K --> C{"alle Aufträge vollständig?"}
  C -->|nein| X
  C -->|ja| V["VGA_COMMIT / VBlank / MODE"]
```

**Tatsächlicher Atlas BASIC-Quelltext** (PC-Crosscompiler
mit `--graphics-reference`):

```basic
GFXCLEAR 3
FILLRECT 101,100,7,4,224
PRESENT
PRINT "GRAPHICS OK"
EXIT 42
```

**Derselbe Auftrag in AtlasPython**:

```python
import atlasos
atlasos.gfx_clear(3)
atlasos.fill_rect(101,100,7,4,224)
atlasos.present()
print("GRAPHICS OK")
exit(42)
```

3 ist RGB332-Blau und 224 Rot. Beide Dateien ergeben
byte-identischen ATX2-Code. Die [Referenztests](../Tools/test_atlas_graphics_api.py)
prüften Stackgrenzen, Queuegrenzen, Fehler und Sprachgleichheit.
Der [tatsächliche Gastinterpreter](../Software/os/atx_graphics_stage.asm)
wurde separat auf der realen CPU-RTL ausgeführt: 231 Fälle,
1.348.972 retired instructions und 436.649 Prüfungen;
alle Speicherzugriffe auf die eingegrenzten RAM-Bereiche
blieben korrekt. Er führt **keine** MMIO-Zugriffe aus.
Die [vertrauenswürdige Ausführung](../Software/os/graphics_native_execute.asm)
verwendet dagegen die FILL- und PRESENT-Routinen und
wurde im Instruktionsmodell inklusive Fehlerverwerfung geprüft.

Im vollständigen nativen Kern wurden anschließend 12.103.504
Prüfungen ausgeführt: 204.960 Wörter Hintergrund, 16 Patch-Wörter,
95.660 DDR-Leseanforderungen und 1.478.559 Video-Wortantworten.
Eine fehlerhafte Warteschlange wurde ohne Bildaufbau verworfen;
beim gültigen Auftrag erschienen die erwarteten blauen und
roten Pixel im RTL-Modell. Das ist noch kein physischer HDMI-Test.

[Atlas C 0.1](../Software/sdk/atlas_c.py) akzeptiert nun dieselben
[Grafik-Intrinsics](../Software/sdk/atlasos_graphics_draft.h)
im ausdrücklichen Referenzprofil. Die C-Beispieldatei
[GFXDEMO.c](../Software/sdk/GFXDEMO.c) erzeugt exakt dieselben
35 ATX2-Instruktionen und dieselbe Datei wie BASIC und Python.
In Jack sollen `AtlasOS.gfxClear`, `AtlasOS.fillRect` und
`AtlasOS.present` dieselben Aufrufe erzeugen; diese
Compilerbindung ist noch nicht implementiert. Die
vollständige Board- und Boot-ROM-Abnahme bleibt getrennt.


## 17.8.5a SDK 0.2: Kontrollfluss und Zahlenausgabe

Die vier Sprach-Frontends verwenden weiterhin denselben
ATX2-Interpreter und dieselben Systemaufrufe. Für Schleifen
und bedingte Anweisungen sind keine zusätzlichen Gatter,
CPU-Opcodes oder Betriebssystemdienste erforderlich. Der
Compiler erzeugt Sprungziele als absolute ATX-Instruktions-
indizes und setzt zunächst unbekannte Ziele nach Übersetzung
der Blöcke ein. Ein JMP springt unbedingt, ein JZ entnimmt
die Bedingung vom Stapel und springt bei Null.

```basic
LET I=1
LET TOTAL=0
LET RESULT=0
WHILE I <= 5
  TOTAL=TOTAL+I
  PUTC 48+I
  I=I+1
WEND
IF TOTAL = 15 THEN
  RESULT=42
ELSE
  RESULT=0
ENDIF
PUTC 10
EXIT RESULT
```

Die [BASIC-](../Software/sdk/LOOPDEMO.BAS),
[Python-](../Software/sdk/LOOPDEMO.py) und
[C-Beispiele](../Software/sdk/LOOPDEMO.c) erzeugen
byte-identische 38 ATX2-Instruktionen (168 Byte einschließlich
Header). Nach 118 interpretierten Instruktionen erscheint
12345 mit Zeilenumbruch, und der Rückgabewert ist 42.

```mermaid
flowchart TD
 A["0–5: I, TOTAL, RESULT initialisieren"] --> B["6–10: I <= 5 prüfen"]
 B --> C{"11: JZ 25"}
 C -->|ungleich Null| D["12–23: Summe, Ausgabe, I erhöhen"]
 D --> E["24: JMP 6"]
 E --> B
 C -->|Null| F["25–28: TOTAL = 15, JZ 32"]
 F --> G["29–33: RESULT wählen"]
 G --> H["34–37: LF, LOAD RESULT, HALT"]
```

Die vorhandene EQ- und LT-Operation liefert intern FFFF
für wahr und 0000 für falsch. Für I <= 5 wird zuerst das
Gegenteil (5 < I) mit LT geprüft und das Ergebnis negiert.
Bei explizit vorzeichenlosen C-Vergleichen kippt der Compiler
das Vorzeichenbit beider Wörter vor dem vorzeichenbehafteten
LT. Dadurch wird aus der vorzeichenlosen Reihenfolge eine
vorzeichenbehaftete, ohne neuen ALU-Befehl. BASIC und
AtlasPython vergleichen dagegen die 16-Bit-Wörter bei
Größenvergleichen als Zweierkomplementzahlen.

| Sprache | Schleife | Dezimalzahl (signed) | Einzelzeichen |
|---|---|---|---|
| BASIC | WHILE … WEND | PRINT X | PUTC X |
| AtlasPython | while x: | print(x) | atlasos.putc(x) |
| Atlas C | while(x){…} | atlasos_print_int(x) | atlasos_putc(x) |
| Atlas Jack | while(x){…} | do AtlasOS.printInt(x); | do AtlasOS.putChar(x); |

Die Dezimalformatierung erzeugt der gemeinsame Compiler als
kleine ATX-Routine. Die lokalen Plätze 61–63 werden für Rest,
Ziffer und Kennzeichen der ersten ausgegebenen Ziffer
reserviert. Beginnend mit 10000 zieht eine Schleife die
jeweilige Zehnerpotenz ab, zählt die Ziffer und gibt
48 + Ziffer über den vorhandenen SYS 4 aus. Führende Nullen
werden unterdrückt. Die letzte Ziffer wird immer ausgegeben.
Bei negativen Zahlen wird vorweg das Minuszeichen ausgegeben
und anschließend der Betrag berechnet. So benötigt das
NUMDEMO weder einen Divide-Opcode noch einen neuen
Betriebssystemdienst. Die drei gleichwertigen
[NUMDEMO-Quellen](../Software/sdk/NUMDEMO.BAS) erzeugen
298 ATX2-Instruktionen und geben -32768 und 32768 aus.

Runtime-Limits bleiben unverändert: 4096 ATX-Instruktionen,
64 private lokale Wörter (61 bei Zahlenformatierung) und
256 Byte transaktionale Ausgabe. Eine Endlosschleife erzeugt
einen Budgetfehler und veröffentlicht keine teilweise Ausgabe.


## 17.10 Atlas BASIC App 0.3 — eigene Programme mit Text- und Grafikmodus

Zum ersten Mal kann der Anwender eine interaktive Anwendung in einer
Hochsprache notieren, auf dem PC übersetzen und denselben ATX3-Code
im Text- wie im Grafikmodus ausführen. Atlas BASIC ist ein bewusst kleiner,
GFA-inspirierter Dialekt. Er ist weder vollständig GFA-kompatibel noch
ein nativer BASIC-Interpreter. Der aktuelle Crosscompiler benötigt
Python 3.10+ auf dem PC. Sein Ergebnis ist ein tatsächlich auf dem
Hack+-Befehlssatz ausgeführtes Programm für das isolierte ATX3-ROM;
die Einbindung in das vollständige AtlasOS und das reale FPGA-Bild
sind noch nicht abgenommen.

### 17.10.1 Vom Quelltext zum Betriebssystem

```mermaid
flowchart TB
    A["BASIC-Quelltext .BAS"] --> B["Scanner und Parser auf dem PC"]
    B --> C["ATX3: Header und 16-Bit-Opcodes"]
    C --> D["Nativer Hack+-Loader"]
    D --> E["Ereignis: START / KEY / ACTION / MODE"]
    E --> F["Private Arbeitsbank: Variablen und Speicher"]
    F --> G["ROM-Dienste: UI_BEGIN / LABEL / TEXT_VIEW / BUTTON"]
    G --> H["UI_PRESENT und YIELD"]
    H --> I["Atomar publizierte UI-Daten"]
    I --> J["Heute: Canvas-Vorschau; künftig: nativer Pixelrenderer"]
```

Der Scanner trennt Bezeichner, Zahlen, Operatoren und Zeichenketten.
Der Parser verarbeitet die Grammatik ohne Host-Evaluation. Die
Codegenerierung ordnet Variablen lokalen 16-Bit-Slots zu, reserviert
geprüfte Arrays und literalen Text im privaten Anwendungsspeicher
und trägt die Sprungziele der strukturierten Kontrollblöcke ein.
Der ROM-Loader akzeptiert nur ein vollständig geprüftes ATX3-Abbild;
kein Quelltext kann ungeprüfte CPU-Adressen oder Geräteports ansprechen.

```basic
APP BOTH
DIM COUNT
ON KEY
  IF EVENTVALUE() = 43 THEN
    COUNT = COUNT + 1
  ENDIF
ENDON
ON ACTION
  IF EVENTVALUE() = 1 THEN
    COUNT = COUNT + 1
  ENDIF
ENDON
DRAW TEXT
  LABEL 1, 1, "Zaehler (+)"
  LABEL 1, 3, COUNT
ENDDRAW
DRAW GUI
  LABEL 12, 8, "Zaehler"
  BUTTON 12, 30, 80, 30, 1, "+"
  LABEL 12, 80, COUNT
ENDDRAW
```

Dieses Beispiel zeigt die wesentliche Architektur: Beide DRAW-Blöcke
lesen denselben Zähler. Ein Tastendruck '+' (ASCII 43) und ein GUI-Button
mit Aktionsnummer 1 erhöhen denselben persistenten Wert. Der Programmierer
zeichnet die Standardschaltfläche nicht selbst. Er übergibt Position,
Ausdehnung, ID und Text an den gemeinsamen ATX3-UI-Dienst. Ein MODE-Ereignis
wechselt die Darstellung, nicht den Anwendungsspeicher.

### 17.10.2 Sprachreferenz und Datentypen

Der Compiler ignoriert Groß-/Kleinschreibung für Schlüsselwörter und
Bezeichner. Pro Zeile steht genau eine Anweisung. Leerzeilen, Einrückung
mit Leerzeichen/Tabs und ganze Kommentarzeilen mit REM oder Apostroph
sind erlaubt; keine Zeilennummern, Doppelpunkt-Trennung oder
Kommentare am Anweisungsende. Bezeichner beginnen mit einem Buchstaben,
enthalten Buchstaben, Ziffern und Unterstrich und sind höchstens
32 Zeichen lang; reservierte Wörter sind ausgeschlossen.

```text
APP TEXT | GUI | BOTH
DIM NAME
DIM ARRAY(anzahl)
ON START | KEY | ACTION | MODE
  Anweisungen
ENDON
DRAW TEXT | GUI
  Anweisungen
ENDDRAW
```

APP steht am Anfang; DIM vor ON und DRAW. Jeder Ereignisblock darf
höchstens einmal vorkommen und ist optional. DRAW ist für jede im APP
genannte Oberfläche verpflichtend; für BOTH genau einmal TEXT und
einmal GUI. ON-Blöcke stehen vor DRAW. ON ACTION ist in TEXT-only nicht
erlaubt. Auf jedem Ereignis wird erst der passende ON-Block, dann der
DRAW-Block ausgeführt. Variablen beginnen bei START mit Null und
bleiben nach erfolgreichen Ereignissen erhalten. DRAW darf ebenfalls
rechnen; üblich ist jedoch, Änderungen in ON und Ausgabe in DRAW zu
trennen.

| Konstrukt | Beispiel | Wirkung |
|---|---|---|
| Wortvariable | DIM X | dauerhaftes 16-Bit-Wort |
| Festes Array | DIM BUF(8) | 8 Wortzellen, Index 0–7 |
| Zuweisung | LET X = 5 | Wortwert, LET optional |
| Arrayzugriff | BUF(2) = 65 | geprüftes Element schreiben |
| Arrayausdruck | X = BUF(I) | geprüftes Element lesen |
| Zahlenliteral | 0 bis 65535 | Wort, Hex-Literale noch nicht erlaubt |
| Textliteral | "Hallo" | ASCII, doppelte Anführungszeichen innerhalb verdoppeln |
| Konstante | TRUE, FALSE | 65535 bzw. 0 |
| Konstante | TEXT, GUI, BOTH | 1, 2, 3 |
| Konstante | START, KEY, ACTION, MODE | 0, 1, 2, 3 |
| Abfrage | EVENTKIND() | Art des aktuellen Ereignisses |
| Abfrage | EVENTVALUE() | Tastencode oder Action-ID, sonst 0 |
| Abfrage | DISPLAYMODE() | TEXT=1, GUI=2 |

Alle arithmetischen Werte sind 16-Bit-Wörter modulo 65.536.
Addition, Subtraktion und Multiplikation wickeln bei Überlauf um:
65535 + 2 = 1. Die Zweierkomplementinterpretation reicht von
-32768 bis 32767; Vergleiche mit <, <=, >, >= verwenden diese
vorzeichenbehaftete Ordnung, = und <> vergleichen die Bitmuster.
Eine nicht-null Zahl gilt in einer Bedingung als wahr.

| Reihenfolge (hoch nach niedrig) | Operatoren | Ergebnis |
|---|---|---|
| 1 | Klammern, unäres - und NOT | Gruppierung, Negation, bitweises Komplement |
| 2 | * | Produkt modulo 65536 |
| 3 | + und - | Summe/Differenz modulo 65536 |
| 4 | AND | bitweises UND |
| 5 | XOR | bitweises exklusives ODER |
| 6 | OR | bitweises ODER |
| Bedingung | =, <>, <, <=, >, >= | ein Vergleich zweier Ausdrücke |

Die binären Operatoren einer Stufe sind linksassoziativ. AND, XOR und
OR sind Wortoperatoren, nicht kurzschließende logische Operatoren.
Vergleiche gehören in IF/WHILE-Bedingungen, nicht in allgemeine
Wertausdrücke. Division, Modulo, freie Stringobjekte, Unterprogramme,
GOTO, absteigendes FOR oder STEP und rohe Speicher-/Geräteadressen sind
in diesem Dialekt noch nicht definiert. Der bisherige ATX2-BASIC-
Batchdialekt mit PRINT/EXIT bleibt separat erhalten.

### 17.10.3 Bedingungen und Schleifen

```basic
IF X < 10 THEN
  X = X + 1
ELSE
  X = 0
ENDIF

WHILE X < 5
  X = X + 1
WEND

FOR I = 0 TO 7
  BUF(I) = 65 + I
NEXT I
```

Alle Variablen müssen zuvor DIM-deklariert sein. FOR initialisiert die
Schleifenvariable, berechnet danach den Endwert einmal und speichert
diesen intern. Die Schleife ist aufsteigend, einschließlich Endwert.
Ein Startwert größer als der Endwert führt zu null Durchläufen.
Nach dem Rumpf beendet der Compiler die Schleife bei erreichtem oder
überschrittenem Endwert, statt bei +32767 überzulaufen. Eine Zuweisung
an die Schleifenvariable während der Schleife wird von der
Schleifensteuerung gesehen. WHILE kann beliebig oft laufen, innerhalb
des Ereignisbudgets.

Das Produkt wird nicht vom Host berechnet. Der Compiler emittiert
eine Schleife mit Bitmaske 1, 2, 4, …, 0x8000: Ist das Bit des zweiten
Faktors gesetzt, addiert die Routine den aktuellen ersten Faktor zum
Ergebnis. Danach verdoppelt sie Faktor und Maske. Nach 16
Iterationen ist die Maske Null. Das Modulo-Verhalten entsteht direkt
aus der 16-Bit-ALU.

### 17.10.4 UI-Dienste, Zeichenpuffer und Tastencodes

| BASIC-Anweisung (nur DRAW) | Funktion |
|---|---|
| LABEL x,y,"Text" | kopierter ASCII-Text, max. 80 Zeichen |
| LABEL x,y,ausdruck | vorzeichenbehaftete Dezimalzahl |
| LABELU x,y,ausdruck | vorzeichenlose Dezimalzahl |
| LABELBUF x,y,BUF,laenge | kopierter Arraytext, max. 80 |
| TEXTVIEW x,y,w,h,"Text",cursor | kopierter Text mit Cursor |
| TEXTVIEW x,y,w,h,BUF,laenge,cursor | max. 1024 Zeichen, Arraygrenze geprüft |
| BUTTON x,y,w,h,id,"Text" | GUI-Schaltfläche mit eindeutiger ID ungleich Null |

Eine Ansicht enthält höchstens 32 Elemente, davon höchstens eine
TEXTVIEW. TEXT-Koordinaten sind Zellen (106×34); GUI-Koordinaten
logische Pixel (854×480). Rechtecke müssen vollständig innerhalb
der Grenzen liegen. Die Cursorposition ist ein Zeichenindex von Null
bis einschließlich Textlänge. Label- und Buttontexte erlauben
druckbare ASCII-Zeichen 32–126; TEXTVIEW zusätzlich LF=10. Ein
Zeichenpuffer ist ein Array mit einem Zeichen pro 16-Bit-Wort.
Arrayindex und -länge werden bereits durch die generierte Anwendung
geprüft, dann durch die nativen Dienste zusätzlich im Anwendungsspeicher
begrenzt; kein Zugriff auf Nachbararrays durch Indexüberlauf.

| Ereignis | EVENTVALUE() |
|---|---|
| START / MODE | 0, aktueller Modus per DISPLAYMODE() |
| KEY | ASCII 32–126, Backspace 8, Enter 10 |
| KEY (Pfeil) | links 256, rechts 257, oben 261, unten 262 |
| KEY (weitere) | Home 258, End 259, Delete 260 |
| ACTION | ID einer im vorherigen GUI-Frame publizierten Schaltfläche |

Der Compiler generiert UI_BEGIN, UI_PRESENT und YIELD automatisch.
Jedes Ereignis startet mit einer leeren temporären Operandenliste; es
arbeitet auf einer privaten Arbeitsbank. Bei einem Fehler in
Speichergrenzen, Stack, Geometrie, Budget oder Aktion bleibt der
vorherige publizierte Zustand vollständig erhalten. Die ROM-Dienste
kopieren Zeichen beim LABEL/TEXTVIEW/BUTTON-Aufruf; spätere Änderungen
am Zeichenpuffer verfälschen das frühere Widget nicht. Für
Numerik verwendet der Compiler eine gemeinsame Dezimalroutine pro
Anwendung: Vorzeichen, wiederholte Subtraktion von Zehnerpotenzen,
Umwandlung der Ziffer in ASCII (48 + Ziffer), danach Kopie über LABEL.
Mehrere Labels teilen denselben sechs Wort großen Formatpuffer,
ohne sich gegenseitig zu überschreiben.

```mermaid
flowchart TB
  S["Publizierte Bank A: Zustand und UI"] --> E["Ereignis kopiert Zustand in Bank B"]
  E --> H["Handler und DRAW erzeugen Daten"]
  H --> Y{"YIELD erfolgreich?"}
  Y -->|"nein"| S
  Y -->|"ja"| B["Bank B gemeinsam publizieren"]
  B --> J["Nächstes Ereignis arbeitet auf Bank A"]
```

### 17.10.5 Grenzen, Übersetzung und eigene Versuche

Die absichtlich beschränkten Ressourcen machen Fehler reproduzierbar.

| Ressource | Grenze |
|---|---|
| Quelltext | 16.384 ASCII-Zeichen, 4.096 Tokens |
| Skalare | 52 lokale Wörter |
| FOR-Blöcke | 4 verschachtelte Schleifengrenzen |
| IF/WHILE/FOR | 32 verschachtelte Kontrollblöcke |
| Ausdruck | 48 Verschachtelungsebenen; Operandenstack zur Laufzeit 64 |
| Array | 1–1.024 Wörter je Array |
| gesamter privater Speicher | 2.048 Wörter, gemeinsam für Arrays, Literaltexte und 6 Formatwörter |
| ATX3-Code | 1.018 Instruktionen, Datei höchstens 4.096 Bytes |
| Ereignis | Standard 32.767 ATX3-Instruktionen, konfigurierbar 1–32.767 |

Ein überzähliger Index, zum Beispiel BUF(8) bei DIM BUF(8), führt zur
Laufzeit zum kontrollierten APP_MEMORY-Fehler, nicht zum nächsten
Objekt. Unbekannte oder nicht deklarierte Namen, ungültige Operatoren,
fehlendes ENDIF, unpassendes NEXT, doppelte Ereignisblöcke und
Kapazitätsüberschreitungen werden bereits beim Übersetzen abgewiesen.

```sh
python3 Software/sdk/atlas_basic.py --app Software/sdk/COUNTER.BAS COUNTER.ATX3
python3 Software/sdk/atlas_basic.py --app Software/sdk/BUFFER.BAS BUFFER.ATX3
python3 Software/sdk/atlas_basic.py --app Software/sdk/ARITH.BAS ARITH.ATX3
python3 Tools/build_atlas_app_runner.py AtlasApp-Runtime.html
```

Unter Windows kann `py -3` anstelle von `python3` verwendet werden.
Die Zieldatei darf noch nicht existieren: Der Compiler überschreibt
sie nicht. Öffnen Sie AtlasApp-Runtime.html lokal im Browser und
wählen Sie das Beispiel oder Ihre neue ATX3-Datei. Der Browser
führt echte Hack-Maschinenwörter des isolierten nativen Loaders
und Interpreters aus. Die Canvas-Darstellung ist noch kein
echtes AtlasOS-Video. Der PC-Crosscompiler ist auch noch keine
BASIC-Kommandozeile, die auf dem FPGA selbst übersetzt.

| Testprogramm | Soll |
|---|---|
| COUNTER.BAS | +/− und GUI-Buttons ändern denselben Zähler; Moduswechsel erhält Wert |
| BUFFER.BAS | ABCD, ein Buchstabe verändert das zweite Zeichen; TEXT/GUI teilen Puffer |
| ARITH.BAS | -32768, 65535, 5, -5, 1, 10 untereinander |

**Übung:** Ergänzen Sie den Zähler um eine Reset-Taste (neue Action-ID
3) im GUI und die Tastaturtaste R (ASCII 82) im ON KEY. Fügen Sie im
ON ACTION eine IF-Abfrage ein, die COUNT auf Null setzt, und prüfen
Sie nach MODE-Wechsel denselben Wert. Erstellen Sie anschließend ein
Array der Größe 4 und schreiben Sie absichtlich Index 4: Die
Anwendung muss mit APP_MEMORY abbrechen, ohne den vorherigen Frame zu
verändern.

Die tatsächlichen Quellen sind der [BASIC-App-Compiler](../Software/sdk/atlas_basic_app.py),
die [BASIC-CLI](../Software/sdk/atlas_basic.py), das [Zählerbeispiel](../Software/sdk/COUNTER.BAS),
der [Textpuffer](../Software/sdk/BUFFER.BAS), das [Arithmetikbeispiel](../Software/sdk/ARITH.BAS),
der [native ATX3-Vertrag](../Spec/atlas_atx3_native_isolated.md)
und die [Sprachspezifikation](../Spec/atlas_basic_app_03.md).
Die [Compilerprüfung](../Tools/test_atlas_basic_app.py) testet unter
anderem negative Syntax, Bereichsfehler, vorzeichenbehaftete
Grenzwerte und Modewechsel. 41 Ereignisse aus 26 tatsächlich
übersetzten BASIC-Images wurden auf der echten CPU-RTL mit
6.444.390 retirierenden Instruktionen (einschließlich Loader und
Trampolinen) geprüft, mit exaktem veröffentlichten Zustand und
UI-Frame. Das ist ein belegter Logiktest, keine physische
FPGA- oder kombinierte ROM-Abnahme.

### 17.10.6 AtlasEdit als Programmiereditor (Vorschau)

Der [Editor-Sprachassistent](../Software/apps/atlas_edit_languages.js)
verwendet die Dateiendung des aktuellen Dokuments: .BAS für Atlas BASIC,
.PY für AtlasPython, .C/.H für Atlas C, .JACK für Jack und .ASM für
Hack-Assembler. Die Syntaxregeln, Farbschemata, Kommentar- und
Stringregeln sowie Einrückungsbreiten stehen in einer
[editierbaren Setup-Datei](../Software/apps/atlas_edit_languages.json).
Der Scanner unterscheidet Schlüsselwörter, Intrinsics, Konstanten,
Zahlen, Strings, Kommentare und Operatoren; ein Wort innerhalb eines
Kommentars oder Strings ist kein Steuerbefehl. Die Voreinstellung
verwendet zwei Leerzeichen für BASIC-Blöcke und vier für Python,
C und Jack. Bei BASIC steuert zum Beispiel IF ... THEN den Aufbau
eines Blocks, ELSE rückt die aktuelle Zeile zurück und die folgende
wieder ein, ENDIF reduziert die Blocktiefe. C und Jack benutzen
geschweifte Klammern; bei Python löst der Doppelpunkt die Einrückung
aus und ELSE/ELIF erhalten eine lexikalische Ausrückhilfe.

In der aktuellen **Programmier-Vorschau** wird der tatsächlich native
Hack+-Editorbytecode ausgeführt. Die Auswahl der PC-Datei, die
Konfigurationsprüfung und die farbige Canvas-Darstellung laufen noch
auf dem Host. Automatische Einrückung verändert das Dokument nur
durch tatsächliche Gast-Tastenereignisse. Beim Import werden
CRLF-Zeilenenden normalisiert und Tabulatoren in Leerzeichen
umgewandelt; der Gasteditor hält maximal 1024 ASCII-Zeichen.
Dateiauswahl und Export betreffen ausdrücklich den PC, nicht AtlasFS.
Die Setup-Datei akzeptiert ausschließlich geprüfte deklarative Regeln,
keine Skripte oder frei geladene Module. Die vollständige
[native Integration und Setup-Spezifikation](../Spec/atlas_edit_programming_preview.md)
trennt die heute geprüfte Vorschau von zukünftigen ROM- und
Dateidiensten. Hervorgehobene Wörter sind keine Zusage vollständiger
Kompatibilität mit den jeweiligen Originalsprachen.

**Arbeitsablauf:** AtlasEdit-Programmier-Vorschau öffnen, einen
BASIC-Quelltext eingeben oder COUNTER.BAS laden. Den Quelltext auf
dem PC exportieren, mit dem BASIC-Crosscompiler als ATX3 übersetzen
und die neue Programmdatei im AtlasApp-Runtime laden. Ein
Programmierer kann zwischen TEXT, GUI und BOTH wählen und einen
gemeinsamen Anwendungszustand verwenden. Die spätere native
IDE soll diese Arbeitsschritte im System zusammenführen.


## 17.12 Atlas BASIC direkt auf dem eigenen Prozessor

Die in Kapitel 17.10 beschriebene Übersetzung eines BASIC-Programms
erzeugt seine ATX-Datei bislang am PC. Bei einem Heimcomputer der
1980er Jahre erwartete man dagegen, direkt am Rechner ein Programm
eingeben und ausführen zu können. Atlas BASIC erhält daher zusätzlich
einen eigenen Quelltextinterpreter. Die folgende **isolierte
Entwicklungsstufe** ist bereits in echtem Hack-CPU-RTL geprüft,
aber noch nicht in die gemeinsame Betriebssystem-ROM eingebunden.

### 17.12.1 Vom ASCII-Zeichen zum Zahlenwert

Ein Interpreter führt nicht den BASIC-Text als Maschinenbefehl aus.
Zunächst muss er dessen Bedeutung ermitteln. Die Ziffernfolge
`32768` besteht im Speicher aus den ASCII-Codes 51, 50, 55, 54
und 56. Die Routine zieht pro Zeichen 48 ab und bildet
den Zwischenwert n durch n_neu = 10n + z. Eine Hack-CPU
hat keinen direkten Befehl für die Multiplikation mit zehn.
Sie verdoppelt zunächst n, speichert 2n und addiert
diesen Wert vier weitere Male. Vorher ist zu prüfen: beträgt
n mehr als 6553 oder bei genau 6553 die Ziffer mehr als fünf,
ist die Dezimalkonstante zu groß. Die Prüfung erfolgt vor der
modularen 16-Bit-Operation. Führende Nullen sind im Rahmen der
Zeilenlänge erlaubt.

Die Verrechnung eines Ausdrucks braucht zwei Stapelspeicher, je
64 Wörter: einen für Zahlenwerte, einen für Operatoren. Die
Operatoren bestimmen, wann Zahlen vom Stapel entnommen werden.
Bei `1+2*3` wartet das Plus, bis die Multiplikation abgeschlossen
ist. Die beiden Werte 2 und 3 liefern 6, danach entsteht 7.

```mermaid
flowchart TD
    S["Quelltext 1+2*3"] --> T["Zeichen lesen"]
    T --> V["Wert erwartet: Zahl, Variable, Minus, Klammer"]
    V --> VS["Wertstapel"]
    V --> O["Operator erwartet: + - * oder )"]
    O --> OS["Operatorstapel mit Vorrang"]
    VS --> R["Passenden Operator ausführen"]
    OS --> R
    R --> VS
    R --> E["Korrektes Ende: genau ein Wert"]
    E --> X["Ergebnis veröffentlichen"]
    V --> F["Fehler: Ergebnis unverändert"]
    O --> F
```

Eine Dezimalzahl von 65535 entspricht allen gesetzten Bits
eines Wortes. `65535+1` ergibt daher 0. Dagegen ist die
Dezimalkonstante `65536` ungültig. Unterscheide diese beiden
Fälle: einmal arbeitet die 16-Bit-ALU ganz bewusst modular,
einmal wäre bereits die Eingabe nicht im gültigen Zahlenbereich.

### 17.12.2 Der erste native Sprachumfang

```basic
REM Das erste native BASIC-Programm
LET A = 7
LET B = A * 6
PRINT B
EXIT B
```

Dieses Quellprogramm erzeugt bei der isolierten Interpreterprüfung
einen numerischen Ausgabewert 42 und einen Rückgabewert 42.
Das ist kein PC-seitig erzeugter ATX-Bytecode. Die eigentliche
Syntaxanalyse und Verarbeitung erfolgen im Hack-Maschinenprogramm.
Noch gibt es keinen integrierten `BASIC`-Shellbefehl oder
Ausgabetreiber dieses Interpreters. Das PRINT-Ergebnis ist
zunächst ein 16-Bit-Wort in einem privaten Ausgabepuffer.

| Element | Derzeitiger nativer Sprachumfang |
|---|---|
| Variablen | A bis Z, Groß- und Kleinbuchstaben gleichwertig; vor Lesen zuweisen |
| Arithmetik | Addition, Subtraktion, Multiplikation, unäres Minus, Klammern |
| Zeilen | LET optional, numerisches PRINT, numerisches EXIT, REM und Apostroph-Kommentar |
| Grenzen | 2048 ASCII-Zeichen, höchstens 256 Zeilen, je 128 Zeichen, 64 numerische Ausgaben |
| Irrtümer | Syntax, übergroße Konstante, undefinierte Variable, Kapazitätsgrenze |

Die Programmroutine kopiert jeweils eine Zeile in ihren
Arbeitsbereich. Die Ausdrucksroutine benutzt ihre beiden Stapel
und liefert entweder einen Wert oder einen Fehler. Nur beim
erfolgreichen LET darf die Variablentabelle verändert werden.
Beim erfolgreichen Programmende wird die Zahl der fertigen
PRINT-Wörter veröffentlicht. Bei einem Fehler bleiben Anzahl
und Rückgabewert null, selbst wenn vorher schon PRINT ausgeführt
wurde. Der Puffer ist kein Konsolenausgabegerät.

```mermaid
flowchart LR
    A["ASCII-Programm"] --> B["Zeile kopieren"]
    B --> C["Anweisung erkennen"]
    C --> D["Ausdruck auswerten"]
    D --> E["LET: Variable"]
    D --> F["PRINT: privater Puffer"]
    D --> G["EXIT oder Ende"]
    E --> B
    F --> B
    G --> H["Ergebnis und Anzahl freigeben"]
    C --> I["Fehlerstatus und Zeilennummer"]
    D --> I
```

Die drei Routinen benötigen zusammen im isolierten Test-ROM
1179 Wörter einschließlich vier Test-Trampolinwörtern.
Die [Spezifikation](../Spec/atlas_basic_native_01.md) dokumentiert
die Adressen des Test-Arbeitsbereichs und alle Statuscodes.
Die reguläre ROM-Platzierung und der Schutz der Datenbereiche
müssen vor der Integration erneut geprüft werden.

### 17.12.3 Labor: Fehler erkennen und Transaktionen verstehen

Vergleiche `LET A = 65535+1` mit `LET A = 65536`. Das erste
Programm darf A auf 0 setzen; das zweite darf A nicht ändern.
Führe in der Testumgebung anschließend `PRINT A` aus und
erkläre, weshalb ein Fehler mitten im Ausdruck die Variable
nicht überschreiben darf. Ergänze einen Fall mit `PRINT Z`,
bevor Z zugewiesen wurde, und einen Fall mit Klammern.

```bash
python3 Tools/test_atlas_native_basic_expr.py --rtl
python3 Tools/test_atlas_native_basic_line.py --rtl
python3 Tools/test_atlas_native_basic_program.py --rtl
```

Die drei Prüfungen decken 353 Ausdrücke, 516 aufeinanderfolgende
Anweisungszeilen und 23 vollständige numerische Programme ab.
Die tatsächliche CPU retirierte dabei 830.894, 501.636 bzw.
271.459 Instruktionen. Zugriffe auf den Quelltext und die
Arbeitsbereiche sind im RTL-Test begrenzt; das Originalprogramm
darf nicht überschrieben werden. Dies ist ein reproduzierbarer
erster Interpreterkern. Vergleiche, Schleifen, längere
Variablennamen, Zeichenketten, das Laden aus AtlasFS, die native
Konsolenausgabe und eine integrierte Programmierumgebung kommen
in weiteren Schritten hinzu. Der bisherige Atlas BASIC
App-Crosscompiler behält seinen größeren, dokumentierten
Sprachumfang und bleibt für TEXT/GUI/BOTH-Anwendungen nutzbar.



### 17.12.4 Strukturierte Programme: Schleifen und Bedingungen

Die erste isolierte Interpreterstufe ist inzwischen um
strukturierte Anweisungen erweitert worden. Der Atlas benötigt
nichts anderes als den Quelltext. Wir beginnen mit einem
Zähler, der für den Sonderfall 3 das Zehnfache ausgibt:

```basic
REM COUNT.BAS
LET A = 0
WHILE A < 5
  IF A = 3 THEN
    PRINT A * 10
  ELSE
    PRINT A
  ENDIF
  A = A + 1
WEND
EXIT 42
```

Der Ablauf erzeugt die Zahlen 0, 1, 2, 30, 4 und liefert 42
als Rückgabewert. Das Schlüsselwort LET ist bei einer
Zuweisung optional. Der Interpreter unterstützt die Vergleiche
=, <>, <, <=, > und >= sowie einen alleinstehenden
arithmetischen Ausdruck als Bedingung (0 bedeutet falsch,
jeder andere Wert wahr). Vergleiche sind vorzeichenbehaftet,
Gleichheit vergleicht die Wortwerte direkt. Gerade der
Vergleich -32768 < 32767 darf nicht durch eine überlaufende
Subtraktion falsch werden. Sind die Vorzeichen verschieden,
ist die negative Zahl kleiner. Nur bei gleichem Vorzeichen
darf die ALU die Differenz zur Ordnung benutzen.

**Wie weiß die CPU, wohin sie springen soll?** Vor der
Ausführung baut sie eine Zeilentabelle auf. Jeder Eintrag
enthält sieben Wörter: Anfangsposition im Quelltext, Länge,
Anweisungstyp, Anfang und Ende des Bedingungsausdrucks,
Sprungziel und die originale Zeilennummer. Ein zweiter,
kleiner Stapel merkt sich die geöffneten Blöcke. ELSE
verbindet den offenen IF-Eintrag mit dem alternativen Zweig,
ENDIF schließt den Block, WEND verweist auf die zugehörige
WHILE-Bedingung. Es werden keine vorgeblichen RAM-Adressen
oder Sprungbefehle aus dem BASIC-Quelltext ausgeführt.

```mermaid
flowchart TD
    A["WHILE A < 5"] -->|wahr| B["IF A = 3 THEN"]
    A -->|falsch| G["EXIT 42"]
    B -->|wahr| C["PRINT A*10"]
    B -->|falsch| D["PRINT A"]
    C --> E["A = A+1"]
    D --> E
    E --> F["WEND"]
    F --> A
```

Das Stapelverfahren prüft zunächst die Verschachtelung
vollständig. Maximal 32 offene Blöcke sind erlaubt. Ein
falsch platziertes WEND, ein doppeltes ELSE oder ein fehlendes
ENDIF sind Syntaxfehler, auch wenn der betreffende Zweig
nicht ausgeführt würde. Der Inhalt einer nicht erreichten
normalen Anweisung wird dagegen nicht ausgewertet. Das ist
ein bewusst einfacher Quelltextinterpreter, kein vollständiger
Compiler mit statischer Analyse.

Die Routine erlaubt pro Aufruf ein festes Ausführungsbudget.
Das Shellkommando BASIC erlaubt 2048 erreichte Zeilen,
einschließlich Kontrollzeilen und Leerzeilen. So endet auch
eine Endlosschleife mit Fehler 7 statt unendlich weiterzulaufen.
Die maximale Quelltextgröße beträgt 2048 ASCII-Zeichen, höchstens
256 Zeilen zu je 128 Zeichen und höchstens 64 numerische
Ausgaben. Bei einem Fehler darf kein unfertiger PRINT-Puffer
sichtbar werden. Die Zeilennummer führt zur Fehlerstelle.

### 17.12.5 Das Programm auf AtlasOS ausführen

Im gemeinsamen opt-in ROM stehen nun BASIC und die
ATX3-Programme in derselben Firmware nebeneinander.
Die bereitgestellte Runtime 0.11 enthält beide Pfade und
das eingebaute Testabbild APPS05.IMG.

```text
MOUNT
BASIC COUNT.BAS
BASIC BAD.BAS
FONT ATLAS.FNT
RUNGUI COUNTER.ATX
```

COUNT.BAS wird als ASCII-Quelltext aus AtlasFS über die
verifizierte Leseoperation geladen und auf dem Hack-Prozessor
interpretiert. BAD.BAS enthält eine Zuweisung mit noch
undefinierter Variable in Zeile 2: Der Interpreter meldet
BASIC ERROR 4 LINE 2, ohne den davor berechneten Wert auszugeben.
Im Anschluss startet RUNGUI das bisherige, vom App-Crosscompiler
erzeugte ATX3-Programm. F1 und ESC sind unverändert verfügbar.
Damit muss man nicht zwischen einer Firmware für BASIC und
einer Firmware für den Desktop wählen. Für eigene kleine
TEXT/GUI/BOTH-Anwendungen bleibt der PC-Crosscompiler
vorerst der Weg; der native numerische Interpreter versteht
noch keine APP/ON/DRAW-Anweisungen.

Zum Versuch ohne Crosscompiler speichere eine ASCII-Datei
MEIN.BAS auf dem PC (oder exportiere sie aus der
Programmiereditor-Vorschau) und erstelle eine neue, read-only
AtlasFS-Datei:

```bash
python3 sdk/atlasfs.py pack MEIN.IMG MEIN.BAS=MEIN.BAS
```

Lade MEIN.IMG in Runtime 0.11, drücke Start, gib MOUNT ein
und dann BASIC MEIN.BAS. Es wird keine ATX-Datei übersetzt
und kein PC-Interpreter ausgeführt. Nur das Laden des
Abbilds erfolgt im PC-Gerätemodell. Die echte Hardwareabnahme
dieser Firmware ist weiterhin offen.

![Native Quelltextausführung in der gemeinsamen Runtime 0.11 (unveränderter Bildschirmausschnitt der tatsächlichen Gast-ROM im funktionalen PC-Gerätemodell).](figures/native-basic-source-runtime.png)

### 17.12.6 Platz für BASIC und GUI im 32K-ROM

Die ursprüngliche volle GUI-ROM umfasst 31.468 Wörter. Erst
drei zusätzliche Kompaktierungen machen den gemeinsamen
Stand mit dem strukturierten Quelltextinterpreter möglich:

| Arbeit | Gewinn an ROM-Wörtern |
|---|---:|
| Boot-Banner als geprüfte Tabelle im temporären Start-Arbeitsbereich | 797 |
| Statische Desktop-Szene als kompakte, von ROM initialisierte Tabelle | 1248 |
| Befehlsvergleich mit einmaliger Großschreibung einer privaten Kopie | 724 |

Die Desktop-Tabelle enthält nur konstante, vertrauenswürdige
Geometrie und Glyphenmasken. Sie wird bei jeder DESKTOP-Ausführung
neu erzeugt und nutzt exklusiv den zuvor freien Datei-Arbeitsbereich;
die Treiber zeichnen weiterhin genau dieselbe Rastergrafik.
Der Boot-Banner benutzt ausschließlich den ohnehin gelöschten
Start-Arbeitsbereich und räumt ihn wieder auf. Die ursprüngliche
Shell-Eingabe bleibt beim Großschreiben unverändert erhalten,
damit Dateinamen und Monitorargumente nach wie vor korrekt
interpretiert werden. Der neue gemeinsame Stand benötigt
32.079 Wörter, 689 sind frei. Weitere Sprachfunktionen
brauchen erneut ein sorgfältiges ROM-Budget.

Die vollständige vorherige native GUI-ROM hat inzwischen
den echten RTL-Gesamttest mit 55.680.602 Prüfungen
bestanden: zwei vollständige GUI-Framebuffer, 409.920
Wortvergleiche, reale Mausaktion, FONT-Laden und Rückkehr
zur Konsole, 416 Timer-IRQs. Der neue kombinierte
BASIC/GUI-Stand ist logisch im Offline-Browser mit der
echten verknüpften ROM geprüft. Die 105 isolierten strukturierten
BASIC-Programme führten 2.222.980 echte CPU-RTL-Instruktionen
aus; der unabhängige Test verglich außerdem 7.049 Zeilenindexwörter.
Die kompakte Boot-Version bestand den tatsächlichen
RTL-Kaltstart in beiden Modi inklusive Fehlerfall (75.254
Prüfungen). Diese Ergebnisse sind noch keine physische
Cyclone-V- und HDMI-Timingabnahme.


### 17.12.7 RAM-Besitz und ROM-Kompaktierung (SDK 0.5.1)

Ein zunächst übersehener Fehler des ersten gemeinsamen ROM-Stands
zeigt, warum ein Adressplan genauso wichtig wie ein korrektes
Rechenwerk ist. Der Zeilenindex von BASIC begann bei RAM 8192;
der beim MOUNT geprüfte Verzeichnis-Cache benutzt 6912 bis 9215.
Beide Bereiche überlappten sich. Ein einfaches BASIC-Programm
konnte dadurch den nächsten DIR- oder MORE-Aufruf beschädigen,
obwohl dessen Zähler weiterhin gültig aussah.

| Adresse (dezimal, Wort) | Bedeutung jetzt |
|---|---|
| 256–2303 | maximal 2048 unveränderliche ASCII-Quellzeichen |
| 2304–4095 | 256 Zeilenindex-Einträge zu je 7 Wörtern |
| 4096–6143 | geprüfte Dateidaten bzw. temporärer Parser-Arbeitsbereich |
| 6912–9215 | Verzeichnis-Cache, von BASIC nicht mehr beschrieben |
| 9990–9993 | veröffentlichter BASIC-Status, Rückgabewert, Anzahl, Fehlerzeile |
| 9994–9997 | vorübergehend gesicherte vier AFN1-Schriftfelder |

Der Interpreter läuft exklusiv, nachdem der Datei-Leseauftrag
beendet ist. Das ursprüngliche ATX-Programm und der Sektorpuffer
dürfen erst dann als temporäres RAM verwendet werden. Die
persistente Schriftinformation (Bereitschaft, Bank, Aufstieg,
Zeilenhöhe) wird vor BASIC gesichert und bei jeder Rückkehr,
auch nach einem Fehler, wiederhergestellt. Ein späteres RUN
lädt erneut das geprüfte Programm. Ein 128-Einträge-Test mit
DIR, einem 206-Zeilen-BASIC-Programm und MORE sowie anschließender
BOTH-Anwendung prüft genau diese Grenze.

| Kompaktierung | Ersparnis gegenüber vorherigem gemeinsamen Stand |
|---|---:|
| Szenentabelle einmal exakt löschen, Cursor-Farbwerte teilen | 653 |
| Kanonische Monitor-Mnemonik in 5-Bit-Zeichen | 1395 |
| Drei statische Shell-Zeichen pro ROM-Literal | 940 |
| Gemeinsame Desktop-Textläufe mit Glyphenmetriken | 476 |
| Gemeinsame HEX-Ausgabe für RUN und Monitor | 365 |
| AFN1-Schriftfelder sichern und wiederherstellen | −32 |
| **Neuer gemeinsamer Stand** | **28.282 ROM-Wörter, 4.486 frei** |

Die Kompaktierung des Monitors ist kein geänderter Befehlssatz.
Ein exakt geprüftes Alphabet erhält pro Zeichen einen eindeutigen
5-Bit-Wert; maximal drei Zeichen passen in ein 15-Bit-A-Literal.
Beispielsweise wird eine Folge von drei Codes c0, c1, c2 als
c0 × 1024 + c1 × 32 + c2 gespeichert. Null dient nur zur Auffüllung;
ein fremdes Zeichen wird abgelehnt, nicht durch Bitabschneiden
in ein gültiges Zeichen verwandelt. Die Disassemblierung benutzt
die inverse Zuordnung. Sämtliche 65.536 Instruktionswörter, inklusive
ungültiger C-Codierungen, und 6.290 Quelltextproben liefen auf der
tatsächlichen CPU-RTL: 2.276.978 Prüfungen, 20.790.569 Retirements.

Die Textlauf-Tabelle enthält Startkoordinate, Grundlinie, Farbe
und Glyphenfolge. Eine Schriftzeichenform (Breite, Höhe, Bearing,
Vorschub, Maskenzeilen) ist nur einmal gespeichert. Ein Leerzeichen
ändert nur den Vorschub, nicht das Raster. Der bestehende native
Blitter-/Glyphenpfad bleibt zuständig. Beide Backbuffer lieferten
je 204.960 exakt verglichene Wörter und dieselben Ergebnisse bei
vier absichtlich eingefügten DMA-Fehlern.

Die neue BASIC-RAM-Zuordnung bestand erneut 105 tatsächliche
CPU-RTL-Programme und 7.049 Wortvergleiche des Zeilenindex.
Der verpackte Simulator führte mit seinem echten Gast-ROM diese
Korrekturen und die statische Desktop-Szene im funktionalen
Gerätemodell aus. Eine physische FPGA-, HDMI- oder DDR-Timing-
Abnahme folgt daraus nicht. Die Syntax-/Einrückungsdienste sind
weiterhin isoliert geprüft, noch nicht als Gasteditorfunktion
aktiviert.



## Ganzzahlige Division in Atlas BASIC (experimentelle Erweiterung)

Die Hack-ALU enthält keinen Divisionsoperator. Die Software kann
eine Division dennoch als Folge von Additionen, Subtraktionen,
Vergleichen und Sprüngen ausführen. Die neue optionale Routine
zerlegt den Betrag des Dividenden in seine 16 Binärstellen. Pro
Runde verdoppelt sie den bisherigen Rest, fügt die nächste Stelle
hinzu und prüft, ob der Divisor hineinpasst. Wenn ja, zieht sie
ihn ab und setzt das nächste Quotientenbit. Die 16 Wiederholungen
sind unabhängig von der Größe des Ergebnisses. Die Vorzeichen
werden vor und nach der Rechnung behandelt; -32768 ist als
Betrag 32768 im vorzeichenlosen 16-Bit-Wort darstellbar. Der Rest
kann nach dem Verdoppeln höchstens 65535 betragen.

```basic
PRINT 9 / 2
PRINT -9 / 2
PRINT 1 + 12 / 3 * 2
```

Die Ausgabe lautet 4, -4 und 9. Das Ergebnis wird gegen null
abgeschnitten. Division durch null ist der Fehler 8, auch in
einer IF-Bedingung. Bereits gepufferte Ausgaben eines fehlerhaften
Programms erscheinen nicht auf dem Bildschirm. 623 Ausdrucksfälle
wurden auf dem CPU-RTL geprüft, einschließlich vorzeichenbehafteter
Grenzwerte. Diese Funktion ist noch nicht im ausgelieferten SDK 0.6
aktiviert; der neue ROM-Kandidat belegt 32.723 Wörter.

## Atlas BASIC App 0.4 und der sichere Quelltextexport

Der PC-App-Compiler unterstützt nun zusätzlich vorzeichenbehaftete
Ganzzahldivision und gezählte Schleifen mit expliziter Schrittweite.
Eine Schleife mit `FOR I=5 TO 1 STEP -2` verwendet nacheinander
die Werte 5, 3 und 1. Endwert und Schrittweite werden vor der
Schleife einmal berechnet. Ein Überlauf oder Überschreiten der
Grenze wird verhindert; Schrittweite null und Division durch null
brechen das aktuelle Ereignis kontrolliert ab. Die VM erhält die
letzte veröffentlichte Zustands- und Frame-Kopie. Dies sind
Erweiterungen des App-Compilers, von dem der native numerische
BASIC-Quelltextinterpreter zu unterscheiden ist.

Im PC-Runtime-Editor führt ein expliziter Export-Klick zu einer
Textdatei am PC. Der Export vergleicht den geladenen Editorbytecode
mit der bekannten Anwendung und prüft das veröffentlichte
Zustand-/Frame-Paar einschließlich Länge, Cursor und Zeichen.
Der ursprüngliche Gastpuffer wird nicht verändert. Diese Kopie
lässt sich anschließend mit dem PC-Compiler übersetzen oder in
ein neues lesbares AtlasFS-Abbild packen. Das ist noch kein
schreibender Dateisystemtreiber auf dem Atlas16.

Das [Atlas BASIC Programmierhandbuch](AtlasBASIC-Programmierhandbuch.md)
erläutert die implementierte Grammatik, Variablen, Operatoren,
Kontrollfluss, Ereignisse und gemeinsamen ROM-Widgets, mit der
konkreten Schrittfolge vom Quelltext zur ausführbaren App. Das
SDK 0.7 enthält diesen technischen Nachtrag als neunseitige PDF
und die Beispiele CALC.BAS, DIVDEMO.BAS und DIVZERO.BAS. Die
App-Erweiterungen sind mit 37 Programmbildern und 58 Ereignissen
im CPU-RTL geprüft. Zwei eigenständig im Gasteditor eingegebene
Programme wurden in der PC-Runtime exportiert, gepackt bzw.
kompiliert und wieder im Gast ausgeführt. Die Hardwareabnahme
bleibt davon getrennt.


### Historischer Zusatz: native Quelltextkorrektur

Der native BASIC-Interpreter bekam zudem eine Korrektur seines
Auspackpuffers. Bei der vorherigen Variante konnten Arbeitsregister
im RAM die noch gepackten Quelldaten überschreiben. Die korrigierte
Anordnung legt die Arbeitsregister außerhalb des Eingabebereichs.
Das im SDK0.8 enthaltene Beispiel LONG.BAS umfasst 2011 Byte und
liefert 42 und BASIC OK 42. Das aktualisierte
[Programmierhandbuch](AtlasBASIC-Programmierhandbuch-SDK08.md)
beschreibt OPEN und die bisherige PC-Exportstrecke.


## Eigene native Programme mit Zählschleifen und Text (SDK 0.10)

Die native Sprache ist jetzt nicht mehr auf WHILE-Bedingungen und
numerische PRINT-Ausgaben beschränkt. Dieses vollständige Beispiel
läuft als Quelltext auf der Gast-CPU, nicht als PC-Programm:

```basic
PRINT "HELLO ATLAS16"
FOR A=1 TO 3
  PRINT A*2
NEXT A
EXIT A
```

Der Editor erkennt .BAS, rückt nach FOR ein und bei NEXT aus.
Über die mit SDK 0.9 eingeführte Abbild-Kopie entsteht auf dem PC
eine neue AtlasFS-Datei inklusive des Quelltexts. Laden, MOUNT und
BASIC MEIN.BAS ergeben HELLO ATLAS16, 2, 4, 6 und BASIC OK 3.
Das ursprüngliche Abbild bleibt unverändert. GUI-Apps verwenden
weiterhin den separaten PC-App-Compiler und die nativen Widgets.

**ROM-Speicher sparen, ohne Funktionen zu streichen:** Der bisherige
SDK0.9-Union-ROM belegt 32.623 von 32.768 Worten. Eine konservative,
optionale Zusammenführung identischer Vordergrund-Codeenden
(`Tools/atlas_rom_tail_merge.py`) lässt den unveränderten
SDK0.9-Funktionsumfang auf 31.807 Worte schrumpfen. Ein Codeende
beginnt mit einem A-Befehl, enthält keine internen Sprungziele
und endet mit einem statischen unbedingten Sprung. Der neue
Zwischensprung wird durch den ersten A-Befehl am gemeinsamen Ende
überschrieben; die C-Befehle und ihre Reihenfolge bleiben identisch.
Reset/Startbereich ist ausgenommen. Das sind 816 eingesparte
Maschinenworte, keine geänderte Hardware oder zusätzliche RAM-Adresse.

```text
Vorher                  Nachher (A-Wert wird überschrieben)
  ...                     ...
  @158                    @GEMEINSAM
  M=D                     0;JMP
  @193                 (GEMEINSAM)
  D=A                     @158
  ...                     M=D
  @SHELL_PACKED_NEXT      @193
  0;JMP                   D=A
                          ...
                          @SHELL_PACKED_NEXT
                          0;JMP
```

**Native FOR-Verarbeitung.** Der strukturelle Vorlauf speichert
für FOR und NEXT die Zeilendatensätze der vorhandenen Siebenwort-
Tabelle: Typ 6 bzw. 7, Start und Länge der Zeile, Variable,
Ausdrucksposition, Sprungziel und Diagnosezeile. Der FOR-Datensatz
verweist hinter NEXT, NEXT zurück zum FOR. Dann wertet der
erreichte FOR den Start, Endwert und optionalen STEP genau einmal
aus. Endwert und STEP liegen im zugehörigen NEXT-Datensatz.
Bei jedem NEXT entsteht der neue Kandidat aus dem aktuellen
Variablenwert und dem unveränderlichen Schritt. Nur ein
vorzeichenrichtig gültiger, nicht überlaufender Kandidat wird
übernommen. Ohne STEP gilt +1. STEP 0 liefert Status 9 und
keine Teilausgabe. Ein Null-Durchlauf setzt nur den Startwert.

```mermaid
flowchart TD
    F["FOR: Startwert setzen"] --> B["Endwert und STEP einmal auswerten"]
    B --> Z{"STEP = 0?"}
    Z -- Ja --> E["Status 9, Ausgabe verwerfen"]
    Z -- Nein --> R{"Start im Bereich?"}
    R -- Nein --> X["Hinter NEXT weiter"]
    R -- Ja --> K["Rumpf ausführen"]
    K --> N["NEXT: Kandidat = Wert + STEP"]
    N --> O{"Kein Überlauf und im Bereich?"}
    O -- Nein --> X
    O -- Ja --> V["Variable aktualisieren"]
    V --> K
```

**PRINT mit Textliteral.** Die native Syntax akzeptiert druckbares
ASCII, leere Literale sowie doppelte Anführungszeichen innerhalb
eines Literals. Die 64-Wort-Ausgabeliste (RAM 4512..4575) erhält
eine zweite Liste in RAM 4800..4863. Tag null bedeutet Zahl;
sonst ist der Tag die rohe Textlänge plus eins und der Wert
die Startadresse im unveränderlichen Quelltext. So muss derselbe
String bei wiederholtem PRINT nicht kopiert werden. Erst nach
erfolgreichem Programmabschluss liest die Shell die Liste,
formatiert Zahlen und gibt die Textbereiche mit dekodierten
Anführungszeichen aus. Ein Fehler im späteren Programmverlauf
verwirft auch den zuvor gepufferten Text.

```mermaid
flowchart LR
   P["PRINT-Ausdruck oder Literal"] --> L["64 Ausgabeworte"]
   P --> T["64 Tags"]
   S["Unveränderlicher Quelltext"] --> P
   L --> G{"Programm erfolgreich?"}
   T --> G
   G -- Nein --> E["Fehlerstatus und Zeile"]
   G -- Ja --> D{"Tag = 0?"}
   D -- Ja --> N["Signed-Dezimalformat"]
   D -- Nein --> C["ASCII-Bereich mit Quote-Dekodierung"]
   N --> O["AtlasOS-Konsole"]
   C --> O
```

Die kombinierte ROM enthält 32.572 Worte (196 frei). Der isolierte
CPU-RTL-Test umfasste 340 Programme, 6.420.080 ausgeführte
Hack-Instruktionen, geschützte Speicherzugriffe und 7.049
vergleichene Indexworte. Die konkrete SDK0.10-Ausführung
prüft die sichtbaren Ausgaben und Editor-Einrückung, erzeugt
eine Abbild-Kopie und führt den darin enthaltenen Quelltext
in einem neu gestarteten Gast aus. Die Aufteilung und Grenzfälle
sind in [FOR/NEXT-Spezifikation](../Spec/atlas_basic_native_for_v1.md)
und [PRINT-Literal-Spezifikation](../Spec/atlas_basic_native_print_text_v1.md)
festgehalten. Das elfseitige
[Programmierhandbuch SDK 0.10](AtlasBASIC-Programmierhandbuch-SDK10.md)
erläutert diese Sprache mit direkt ausführbaren Beispielen.
Die tatsächliche physische Gesamt-Abnahme bleibt offen.


## DIM, die Indexrechnung und Speicherschutz

Das Beispiel ARRAY.BAS legt sechs 16-Bit-Wörter an und summiert ihre
Quadrate. Im nativen Interpreter sind höchstens 32 Elemente je Array
und 26 Arraynamen möglich; die Größe ist eine Anzahl, kein Endindex.

```basic
DIM A(6)
S=0
FOR I=0 TO 5
    A(I)=I*I
    S=S+A(I)
NEXT I
PRINT S
EXIT S
```

Die Ausgabe und der Rückgabewert betragen 55. Für A(6) reserviert der
Interpreter sechs Elemente A(0)..A(5), initialisiert mit null. Die
adressberechenbare Zelle A(2) befindet sich im exklusiven
Interpreter-Arbeitsbereich bei 4896 + 32 × 0 + 2 = 4898.
Der Zugriff auf C(5) benötigt dagegen 4896 + 32 × 2 + 5 = 4965,
sofern DIM C(n) mit n mindestens 6 ausgeführt worden ist. Die
Multiplikation mit 32 entspricht fünf Verdopplungen in Hack-Assembly.
Vor dieser Rechnung stehen die Prüfungen: Ist das Array dimensioniert,
ist der vorzeichenbehaftete Index nicht negativ und strikt kleiner
als die Elementanzahl? Andernfalls Fehler 4 bzw. 10. Die Zuweisung
erfolgt erst nach erfolgreicher Auswertung der gesamten rechten Seite.

```mermaid
flowchart TD
    INPUT["Name und Indexausdruck"] --> CHECK["Dimension und 0 ≤ Index < Anzahl"]
    CHECK -->|gültig| ADDRESS["4896 + 32 × Buchstabenindex + Index"]
    CHECK -->|ungültig| ERROR["Fehler, kein Zugriff"]
    ADDRESS --> DATA["16-Bit-Arrayzelle"]
```

Der native Ausdrucksparser nutzt für ein Array ein spezielles
Klammerzeichen 256 plus Buchstabenindex auf dem Operatorstack.
Die innere Klammer bildet eine Schranke für die Operatorreduktion.
Erst am zugehörigen Schlusszeichen wird der berechnete Index
entnommen und durch den geprüften Elementwert ersetzt. So funktionieren
auch Ausdrücke wie A(B(0)+1), ohne eine rekursive native
Maschinencodefunktion aufrufen zu müssen.

## Stringwerte ohne dynamische Speicherverwaltung

```basic
A$="Atlas16"
B$=A$
A$="Hello World"
PRINT A$
PRINT B$
PRINT LEN(A$)
EXIT LEN(B$)
```

Erwartet: Hello World, Atlas16, 11, BASIC OK 7. Der Quelltext liegt
bereits vor der Ausführung unverändert im RAM. Daher genügt ein
Deskriptor mit drei Worten: Zeiger auf das erste Literalzeichen,
Rohzeichenanzahl plus eins und die Länge nach Dekodierung
verdoppelter Anführungszeichen. Wird B$ der Wert von A$ zugewiesen,
werden nur diese drei Wörter kopiert. Ein späteres neues Literal
in A$ ändert weder B$ noch ein zuvor gepuffertes PRINT-Ergebnis.
Ein leerer String ist durch Roh-Tag 1 von einem undefinierten
String (Tag 0) unterscheidbar. LEN liest die logisch dargestellte
Länge, nicht die Zahl der Quellzeichen. Die 26 Stringvariablen
sind unabhängig von gleichnamigen numerischen Skalaren und Arrays.

Nicht implementiert sind veränderliche Zeichenpuffer,
Verkettung dynamischer Strings, INPUT, Stringvergleich und Stringarrays.
Der separate App-Crosscompiler unterstützt statische Textliterale
und Puffer, nicht diese native Stringvariablen-Syntax. Die
Abgrenzung beider BASIC-Profile und die Fehlercodes finden sich im
erweiterten 15-seitigen BASIC-Programmierhandbuch.

## Ein Test direkt im Editor, ohne Dateisystemänderung

Die PC-Oberfläche bietet nun BASIC testen. Der tatsächliche native
Editorpuffer wird im abgeschlossenen Zustand anhand der
Programmcodesignatur und des veröffentlichten Dokument-/Frame-Paars
überprüft. Aus der Kopie wird ein gültiges minimales AtlasFS-Abbild
mit RUN.BAS erzeugt. Eine zweite funktionale Instanz desselben
Atlas-CPU-Modells bootet und erhält die nativen Befehle MOUNT
und BASIC RUN.BAS. Der native Konsoleneintritt liefert das
vollständige Ausgabeprotokoll, auch wenn mehr als 34 Zeilen
ausgegeben werden. Der Hauptgast behält seinen Puffer, Cursor,
Grafik-/Textmodus und sein ursprüngliches Abbild.

```mermaid
flowchart TD
    EDIT["AtlasEdit: geprüfter Puffer"] --> COPY["Ein-Datei-Abbild (Kopie)"]
    COPY --> CPU["Zweiter Hack+-Gast: MOUNT und BASIC"]
    CPU --> OUT["Native Ausgabe"]
```

Der Testknopf ist keine Host-Auswertung des BASIC-Quelltexts;
die tatsächliche Gast-ROM verarbeitet ihn. Auch ist er kein neuer
physischer Schreibdienst. Ein Abbruch stoppt lediglich die
zweite funktionale Instanz. Zum dauerhaften Speichern wird
weiterhin eine geprüfte Abbild-Kopie oder der Quelltextexport
verwendet.

Die erweiterte dreibankige ROM belegt 21.755 gemeinsame Worte,
Bank 0: 5.589, Bank 1: 4.600, Bank 2: 2.886. Auf der synchronen
Hack-CPU mit RTL-Overlay bestanden 467 BASIC-Programme mit
8.459.589 Retirements und 1.829.254 geprüften Lesezugriffen.
Im tatsächlichen Chromium wurden die direkte BASIC-Ausführung
in TEXT/GUI, Fehler, Abbruch, unveränderter Editor und unverändertes
Abbild geprüft. Der technische Stand ist noch keine DE10-Nano-Freigabe.


## SDK 0.14: Zeichenketten zerlegen, ohne Speicher zu kopieren

Eine wichtige Eigenschaft der frühen Computer mit kleinem
Arbeitsspeicher war der sparsame Umgang mit Zeichenketten.
Im nativen Atlas BASIC sind die bereits geprüften
Zeichenkettenliterale Bestandteil des unveränderlichen
Quelltexts. SDK 0.14 erweitert das bisherige Modell
um vier Funktionen: LEFT$, RIGHT$, MID$ und ASC.
Das sind native Interpreterfunktionen, keine Auswertung
des BASIC-Programms durch JavaScript auf dem Host.

```basic
A$="Atlas16"
B$=LEFT$(A$,5)
PRINT B$
PRINT RIGHT$(A$,2)
PRINT MID$(A$,2,3)
PRINT ASC(B$)
PRINT LEN(B$)
EXIT 65
```

Der Gast gibt Atlas, 16, tla, 65 und 5 aus.
Die Zahl 65 ist die ASCII-Darstellung von A. Die
Arrayindizes bleiben nullbasiert; die Zeichenposition
im MID$-Aufruf zählt dagegen ab 1.
Die Anzahl darf null sein. Ein Ausschnitt außerhalb
der Zeichenkette oder ASC einer leeren Zeichenkette
meldet Fehler 10. Das native Ausgabeprotokoll
veröffentlicht bei einem Programmfehler weiterhin keine
vorher gepufferten Teilergebnisse.

### Warum der Zeichenindex nicht gleich der Rohadresse ist

In einem BASIC-Literal können zwei aufeinanderfolgende
Anführungszeichen ein tatsächliches Anführungszeichen
darstellen. Das Literal `"a""b""c"` besteht im
Quelltextinhalt aus sieben Rohzeichen, stellt jedoch
fünf Zeichen dar. Die Zeichenpositionen 2 bis 4
entsprechen dem Rohbereich `""b""` und dem
dargestellten Text `"b"`. Ein einfaches Addieren
des gewünschten Index zur Speicheradresse wäre falsch:
es könnte genau zwischen die beiden Rohzeichen eines
Anführungspaars zeigen.

```mermaid
flowchart TD
    RAW["Rohtext: a | doppelte Anführung | b | doppelte Anführung | c"]
    RAW --> DECODE["Dekodierte Zeichenpositionen: 1 2 3 4 5"]
    DECODE --> SELECT["MID$ ab 2, Länge 3"]
    SELECT --> SPAN["Zeiger auf Rohbereich + Roh- und Zeichenlänge"]
    SPAN --> OUTPUT["Ausgabe: Anführung b Anführung"]
```

Der Interpreter hält weiterhin je Stringvariable drei
16-Bit-Wörter: Quelladresse, Rohzeichenanzahl plus eins
und dargestellte Zeichenanzahl. Er speichert jetzt auch
einen Ausschnitt als solchen Deskriptor. Der Zeiger
verweist immer in den bereits validierten und unveränderten
Quelltext (RAM 256 bis 2303). Die Tabelle der
Stringvariablen befindet sich im exklusiven BASIC-Arbeitsbereich
5728 bis 5805; neue Parser-Scratch-Wörter 5812 bis
5829 sind dort ebenfalls reserviert.

Damit ist sowohl `B$=A$` als auch `B$=MID$(A$,2,3)`
eine Zuweisung eines unveränderlichen Wertes. Eine
spätere Zuweisung an A$ verändert weder B$ noch die
bereits gepufferten PRINT-Ergebnisse. Es entsteht kein
zusätzlicher dynamischer String-Heap.

Das Modul `Tools/atlas_basic_slices.py` erweitert den
nativen Zeilen- und Ausdrucksparser. Es markiert zunächst
die oberste Komma- beziehungsweise Klammergrenze eines
numerischen Arguments. Darin können auch gewöhnliche
Ausdrücke, Arrayindizes, LEN und ASC vorkommen.
Der bestehende Ausdrucksparser erhält temporär diesen
geprüften Bereich; nach dem Rücksprung werden Länge
und Rücksprungpfad wiederhergestellt. Erst nach
Prüfung sämtlicher Argumente und des Quelldeskriptors
wandert ein Zeiger über die tatsächlichen
Rohzeichen. Doppelte Anführungszeichen werden als
ein Zeichen weitergezählt. So kann der neue
Deskriptor keine Hälfte eines Anführungspaars enthalten.

Der PC-Editor lädt die sprachspezifische
Worttabelle aus der Setup-Datei. Im SDK14-Profil
kommen die vier eingebauten Wortstämme ASC, LEFT,
RIGHT und MID hinzu; das Dollarzeichen bleibt ein
Syntaxzeichen. Das ist dasselbe native
Syntaxhighlighting, das der TEXT- und GUI-Editor
bereits für die verschiedenen Sprachen nutzt.
Der native Quelltextinterpreter besitzt noch keine
interaktive INPUT-Anweisung oder dynamische
Stringverkettung. Die App-Syntax und Widget-API
des BASIC-PC-Compilers bleiben ein eigener
dokumentierter Sprachweg.

### Prüflabor mit tatsächlichen Maschineninstruktionen

Die neuen Testprogramme wurden zuerst gegen die
unveränderte SDK0.13-Ausführung geprüft. Der erste
LEFT$-Aufruf führte wie erwartet zu Syntaxfehler 2.
Nach der Erweiterung bestanden 273 echte
Hack-Programme mit 4.477.386 Instruktionsschritten.
Der unabhängige Python-Referenztest ermittelt die
Rohzeichenpositionen der erwarteten Ausschnitte,
einschließlich zufälliger Texte mit doppelten
Anführungszeichen und leerer Ausschnitte.

Die exakt bankgeschaltete ROM bestand 543
Testprogramme auf der tatsächlichen synchronen
Hack+-CPU im RTL-Modell. Insgesamt wurden
9.558.382 Instruktionen abgeschlossen.
Die neue BASIC-Seite belegt 5.322 statt
4.600 Wörter (+722); die gemeinsame ROM bleibt
21.755 Wörter groß. Der neue logische
Gesamt-Top mit SHA-geprüftem ATO1-Lader,
nativem 720p-Textmodus, synthetischem DDR und
schreibgeschützter Sektor-Mailbox bestand
35.932.799 Prüfungen, darunter 11.173.529
Instruktionsabschlüsse, 107 Bankwechsel, 399
Timer-IRQs und 39 Sektorübertragungen.

Die frühere SDK0.13-ROM und deren Datenträgerabbild
wurden aus den Quellen noch einmal exakt
reproduziert. SDK0.14 enthält neue eigenständige
PC-Testdateien; in der tatsächlichen
Chromium-Oberfläche wurden die integrierte
Syntaxhervorhebung, die normale BASIC-Konsole,
der Direkt-Test des Editors in TEXT und GUI
und der Fehler ohne Ausgabe geprüft. Auch
die vorherige Hello-World-Übung sowie Desktop,
Writer-Schriftwahl und PDF-Export funktionierten
weiterhin. Das vollständige BASIC-Handbuch
liegt dem SDK als PDF bei.

Die detaillierten Grenzen und Speicherbereiche
sind in
[Spec/atlas_basic_native_slices_v1.md](../Spec/atlas_basic_native_slices_v1.md)
beschrieben. Der neue SDK-Stand ist ausschließlich
eine PC-Emulatorfreigabe. Die physische
HPS-/FPGA-Anbindung und Timingabnahme sind
getrennte Arbeitsschritte.

## SDK 0.15: Zeichenketten in IF- und WHILE-Bedingungen

Bisher konnte eine native BASIC-Bedingung nur numerische
Ausdrücke vergleichen. SDK 0.15 unterstützt auch zwei
Zeichenketten als Operanden. Sie können entweder eine
bereits gesetzte Zeichenkettenvariable oder ein Literal
sein. Alle sechs Vergleichszeichen sind implementiert:
`=`, `<>`, `<`, `<=`, `>`, `>=`.

```basic
A$="Atlas"
B$=LEFT$(A$,5)
IF A$=B$ THEN
PRINT "Same"
ENDIF
IF A$<"atlas" THEN
PRINT "Case"
ENDIF
WHILE A$<"z"
PRINT A$
A$="z"
WEND
```

Eine naheliegende, aber falsche Implementierung würde
die Quelladressen vergleichen. Zwei Zeichenketten mit
demselben Inhalt können jedoch an völlig unterschiedlichen
Adressen gespeichert sein. Außerdem kann ein
Ausschnitt einer Zeichenkette dieselbe dargestellte
Folge enthalten wie ein neues Literal.

Atlas BASIC verwendet daher eine lexikografische
Vergleichsordnung anhand der tatsächlichen
ASCII-Zeichen, einschließlich der Groß-/Kleinschreibung.
Man vergleicht Zeichen für Zeichen. Am ersten
unterschiedlichen Zeichen entscheidet dessen
ASCII-Code. Ist eine Folge eine vollständige
Vorsilbe der anderen, gilt sie als kleiner.
Beispiele: `"" < "A"`, `"A" < "AA"`,
`"A" < "a"`. Doppelte Anführungszeichen werden wie
bei LEFT$ und MID$ als ein dargestelltes Zeichen
verarbeitet.

```mermaid
flowchart TD
    OPERANDS["Zwei validierte Stringbereiche"] --> END{"Eine Folge zu Ende?"}
    END -->|Ja| PREFIX["Kürzer ist kleiner; beide zu Ende: gleich"]
    END -->|Nein| CHAR["Nächstes dargestelltes ASCII-Zeichen lesen"]
    CHAR --> DIFF{"Unterschiedlich?"}
    DIFF -->|Ja| ORDER["ASCII-Ordnung: kleiner oder größer"]
    DIFF -->|Nein| END
```

Das Modul `Tools/atlas_basic_string_compare.py`
erweitert den bestehenden Bedingungsparser.
Zunächst wird der Vergleichsoperator außerhalb
von Klammern und geschlossenen Literalen ermittelt.
Ein Zeichen wie `>` innerhalb von `"a>b"` ist
keine Vergleichsanweisung. Der Parser prüft die
Typen beider Operanden, bevor die ursprüngliche
numerische Ausdrucksauswertung aufgerufen wird.
Gemischte Typen (etwa A$=1) oder eine nackte
Zeichenkette als IF-Bedingung werden als
Syntax-/Typfehler 2 abgewiesen. Eine nicht
zugewiesene Stringvariable im Stringvergleich
ergibt weiterhin Fehler 4.

Ein im Vergleich verwendetes Literal befindet sich
temporär in der kopierten Quellzeile RAM 4096 bis
4223. Es wird sofort ausgewertet und nie als
dauerhafter Deskriptor in eine Stringvariable
geschrieben. Ein Stringvariablenoperand verweist
weiterhin auf den unveränderlichen Quelltext.
Beide Bereiche behalten ihre exklusiven
Rohzeichengrenzen und die dargestellte Länge.
Der Vergleich benötigt nur zwei Zeiger,
Restlängen und temporäre Zeichenwerte.
Der bisherige Integer-Zahlenpfad, seine signed
Vergleiche und die numerische Wahrheitsauswertung
bleiben bestehen. Kein String-Heap und keine
neuen physischen Speicheradressen sind erforderlich.

Im unabhängigen Referenztest wurden 84 zufällige
Stringpaare mit allen sechs Operatoren geprüft.
Der SDK14-Stand scheiterte zuerst erwartungsgemäß an
Stringbedingungen. Die neue Ausführung bestand
377 Programme mit 5.979.670 tatsächlichen
Hack-Instruktionsschritten. Der exakt
bankgeschaltete native RTL-Gast bestand anschließend
647 Programme und 11.124.961 abgeschlossene
Instruktionen. Zusätzlich wurden Leerstrings,
Anführungspaare, Vergleichszeichen in Literalen,
gleiche Werte an verschiedenen Adressen sowie
fehlerhafte gemischte Bedingungen geprüft.
Die BASIC-Instruktionsseite belegt nun 5.843 statt
5.322 Wörter; der gemeinsame ROM-Bereich ist
unverändert.

CMP.BAS und CMPERR.BAS demonstrieren die neue
Funktion direkt auf dem PC-Emulator. Die
Spezifikation steht in
[Spec/atlas_basic_native_string_compare_v1.md](../Spec/atlas_basic_native_string_compare_v1.md).
Die vollständige vorherige SDK14-Abbildung ist
weiterhin exakt reproduzierbar. Die native
BASIC-Sprache besitzt noch keine interaktive INPUT-
Anweisung; diese soll die Host-/Gast-Tastatur,
den sichtbaren Eingabehinweis und die
Fortsetzung des Programms ausdrücklich definieren,
statt eine Eingabe heimlich im Host zu simulieren.

Im vollständigen nativen TEXT-RTL mit geschütztem ATO1-
Dateitransport wurden 42.388.867 Prüfungen, 13.256.954
abgeschlossene Instruktionen, 140 Bankwechsel, 482
Interrupts und 47 gelesene Sektoren erfolgreich
abgeschlossen. CMP.BAS liefert 15, CMPERR.BAS den
Syntaxfehler 2 in Zeile 3. Auch die interaktive
Chromium-Prüfung mit TEXT- und GUI-Editor bestand.
Dies sind Simulationsergebnisse, keine erneute
physische Abnahme auf dem FPGA.

## SDK 0.16: Interaktive Zahleneingabe auf der nativen CPU

Ein herkömmlich ausgeführtes BASIC-Programm muss bei INPUT
auf den Anwender warten können. Der Interpreter darf dabei
weder seine Schleifenposition vergessen noch den Prozessor
in einer ununterbrechbaren Warteschleife fesseln. Atlas BASIC
verwendet deshalb eine kooperative Unterbrechung der
Ausführung: Das Programm speichert seinen Zustand, die
normale Gast-Schleife bedient weiterhin Tastatur und Timer,
und ein späterer Rücksprung setzt die Ausführung an der
richtigen Stelle fort. Das ist keine zusätzliche Hardware-
Instruktion und kein Host-BASIC-Interpreter.

```basic
PRINT "Before"
INPUT A
INPUT B
PRINT A
PRINT B
EXIT A+B
```

Bei der ersten Eingabe steht im nativen Textmodus ? A:.
Das Programm wartet, bis der Anwender einen Wert eingegeben
und Enter gedrückt hat. Nach 20 und 22 erscheint die bisher
gepufferte Ausgabe Before, 20, 22 und BASIC OK 42.
Das mitgelieferte INPUT.BAS kann in der Konsole oder direkt
aus AtlasEdit im TEXT- und GUI-Modus getestet werden.
Für den Editor-Test wird ein zweiter nativer Gast mit einer
unveränderlichen Kopie des aktuellen Quelltextes gestartet.
Die Tastendrücke werden dort nacheinander an den Gast
übermittelt und erst nach dessen Bestätigung fortgesetzt.

```mermaid
flowchart TD
    A["BASIC_CONTROL: INPUT A"] --> B["Status 12, Zielindex, Kontext halten"]
    B --> C["Shell Zustand 19: Prompt via Console"]
    C --> D["Textschatten veröffentlichen"]
    D --> E["KBD-HAL: Zeichen, Rücktaste, Enter"]
    E --> F{"Enter oder Esc?"}
    F -->|weiteres Zeichen| E
    F -->|Enter| G{"Dezimalwert im Bereich?"}
    G -->|Nein| C
    G -->|Ja| H["Variable zuweisen, Index einmal erhöhen"]
    H --> I["BASIC_CONTROL weiter"]
    F -->|Esc| J["Fehler 11, PRINT-Puffer verwerfen"]
```

Die wesentliche Zustandsänderung ist vom eigentlichen
Tastaturlesen getrennt. Der Parser erkennt das Statement
als Typ 7 und gibt die Zielvariable als Index 0 bis 25 aus.
Im Kontrollmodul signalisiert Status 12 einen suspendierten
Programmlauf. Die bisherige Indexadresse, Schleifen,
Variablen, das Instruktionsbudget der BASIC-Zeilen und
die PRINT-Records bleiben unverändert. In RAM 5847 steht
das Suspendierungsflag, 5848 enthält den Index und 5849
nimmt ausschließlich einen erfolgreich konvertierten
16-Bit-Wert auf. Nach Prüfung des Flags berechnet
BASIC_CONTROL_RESUME die Adresse 4224 plus Index,
schreibt den Wert und markiert die zugehörige Variable
bei 4250 plus Index als zugewiesen. Erst danach wird der
nächste Zeilenindex erreicht. Eine ungültige Eingabe
verändert den Variablenwert nicht.

Die ASCII-Zeichen der Eingabe stehen in RAM 5851 bis 5856,
ihre Anzahl in 5857. Jedes Zeichen wird von ASCII 48
subtrahiert und auf die Zifferngrenzen 0 bis 9 geprüft.
Vor der Multiplikation der bisherigen Magnitude mit
zehn prüft die Routine, ob der nächste Wert überhaupt
in den 16-Bit-Bereich passt: 32767 ist positiv die obere
Grenze; mit negativem Vorzeichen ist 32768 zulässig,
weil -32768 als 0x8000 dargestellt wird. Anders als bei
der normalen 16-Bit-Arithmetik wird ein überlaufender
Eingabewert ausdrücklich abgelehnt und nicht modulo
65536 umgebrochen. RAM 5858 enthält das Parserergebnis;
5859 ist der Rücksprung innerhalb der BASIC-ROM-Bank.

Der Shell-Zustand 19 hält den exklusiven Arbeitsbereich
des Interpreters auch über die Wartezeit. Die Tastatur
liefert wie gehabt geänderte Nichtnullwerte und einen
Ereigniszähler in RAM 24/25. Ein gehaltenes Zeichen ist
kein neuer Tastendruck. Normale Textausgaben des Systems
werden gebündelt veröffentlicht. Für INPUT muss der
Textschatten dagegen bei vollständigem Prompt und bei
eingetippten Zeichen sichtbar werden. Deshalb ergänzt
die Konsolenroutine ihre Freigabebedingung um die
INPUT-Phasen 7 (Prompt veröffentlichen) und 6
(Eingabe bereit). Erst nach sichtbarer Aufforderung
wird der letzte Ereigniszähler übernommen; so gelangt
kein vorheriger Tastendruck in die neue Eingabe.

Der PRINT-Puffer behält seine atomare Fehlersemantik:
Bei Fehler oder Abbruch werden keine vorherigen PRINT-
Records veröffentlicht. Eingabeaufforderung und Echo
gehören bewusst nicht zu diesem Puffer. Ein Anwender
könnte die Frage sonst gar nicht beantworten. Die
Eingabe ist auf eine vorzeichenbehaftete Ganzzahl und
eine skalare Variable beschränkt, nicht auf Strings,
Arrays oder beliebige Ausdrücke erweiterbar. Ein
zusätzlicher Fehlercode 11 bezeichnet einen Abbruch.

Die vollständige Spezifikation einschließlich RAM-Bereichen,
Tastaturcodes, tatsächlichen RTL- und Browser-Prüfungen steht
in [Spec/atlas_basic_native_input_v1.md](../Spec/atlas_basic_native_input_v1.md).
Das Ziel-ROM verwendet unverändert drei Instruktionsseiten:
gemeinsam 21.793 Wörter, Seiten 5.589 / 6.399 / 2.886
Wörter. Die freigebliebenen Seitenwörter summieren sich
auf 9.702. Zum vorherigen Stand sind die zusätzlichen
Wörter auf den nativen Parser, die kooperative Eingabe,
die Konsolenveröffentlichung und den neuen Bankaufruf
aufgeteilt. Diese Zahlen sind logische ROM-Größen, keine
nachgewiesenen physischen FPGA-Ressourcen.

Die unabhängigen Dezimaltests umfassten 277 Fälle,
einschließlich der beiden signed-Grenzwerte. Im isolierten
CPU-RTL wurden 60.681 tatsächliche Schritte ausgeführt;
647 bisherige BASIC-Programme bestanden erneut auf dem
exakt bankgeschalteten synchronen Prozessor. Die anschließende
Prüfung des vollständigen logischen TEXT-Tops mit ATO1-Transport
bestand 82.435.934 Prüfungen, darunter 26.177.461 abgeschlossene
Instruktionen, 999 Timer-Interrupts und 72 lesende Sektoren.
Die Testtastatur verwendete die tatsächliche HPS-Register-
Schnittstelle des logischen Modells. Die native Zahleneingabe
veränderte den DDR-Speicher nicht; die zuvor geladenen
Schrift- und Verzeichnisdaten blieben erhalten. Der Schutz des
synthetischen DDR wurde nach der Prüfung wieder deaktiviert.

Im Chromium-Browser wurde außerdem ein kleiner Tastenpuffer
für das INPUT-Wartefenster geprüft. Sehr kurze Browser-
Tastendrücke dürfen nicht verschwinden, während der Gast eine
Bildschirmveröffentlichung abschließt. Der Browser wartet deshalb
auf die tatsächliche Bestätigung des nativen HAL-Ereignisses
und die Freigabe der vorherigen Taste, bevor er den nächsten
Tastencode übergibt. Er prüft keine Dezimalwerte und
verändert das Gastprogramm nicht. Der physische FPGA-Test
bleibt ein separater Schritt.

## SDK 0.17: Beschriftete Eingabeaufforderungen

Eine Eingabeaufforderung soll kommunizieren, welche Zahl
der Anwender eingeben soll. Der vorherige INPUT-Befehl
zeigte lediglich den Namen der Variable an. Da normale
PRINT-Records erst nach erfolgreichem Programmende
ausgegeben werden, erhält INPUT eine optionale statische
Beschriftung. Die Syntax bleibt ein kleiner eigener
BASIC-Dialekt; das Semikolon trennt Literal und numerische
Zielvariable.

```basic
INPUT "Celsius";C
F=C*9/5+32
PRINT F
EXIT 0
```

Die Quelltextzeile enthält bereits die Zeichen für Celsius.
Der Parser muss deshalb keinen neuen dynamischen
Zeichenkettenspeicher implementieren. Er prüft das Literal,
behandelt gedoppelte Anführungszeichen und zählt höchstens
64 angezeigte ASCII-Zeichen. Die ursprüngliche Rohzeichen-
Position und Rohzeichenanzahl bleiben erhalten. Nach
Erkennen des schließenden Anführungszeichens muss ein
Semikolon folgen; anschließend verarbeitet die bisherige
Routine genau eine numerische Variable. Fehlerhafte
Beschriftungen werden als Syntaxfehler der Eingabezeile
zurückgemeldet.

```mermaid
flowchart LR
   A["Quellzeile mit Literal"] --> B["Prüfe ASCII, Quotes, ; und Variable"]
   B --> C["Start + Quellenoffset und Rohlänge"]
   C --> D["Suspendierung: Quelltext bleibt unverändert"]
   D --> E["Phase 10: Zeichen nativ ausgeben"]
   E --> F["Normaler Frage-Prompt und Text-Commit"]
   F --> G["Native Tastatur, validieren"]
   G -->|ungültig| E
```

Die Quelltextbasis liegt im RAM ab 256. Der Zeilenindex
liefert den Zeilenanfang in 4623, der Parser den
relativen Anfang in 5871. Diese beiden Offsets werden
mit 256 addiert und ergeben den absoluten, geprüften
Zeiger in 5869. RAM 5870 speichert die rohe Länge.
Die Phase 10 des Shell-Zustands 19 verwendet für die
Ausgabe einen eigenen Cursor 5873 und die verbleibende
Rohzeichenanzahl 5874. Ein doppeltes Anführungszeichen
reduziert den Zähler um zwei, erzeugt aber nur ein
sichtbares Zeichen. Nach der Ausgabe der Beschriftung
folgen ein Leerzeichen und der bisherige Frage-Prompt.
Ein ungültiger Dezimalwert setzt nur den Ausgabecursor
und die Eingabepufferlänge zurück, nicht die Variable
und nicht die Kontrollstruktur des laufenden Programms.

Die Spezifikation einschließlich aller sieben neuen
privaten RAM-Wörter steht in
[Spec/atlas_basic_native_input_prompt_v1.md](../Spec/atlas_basic_native_input_prompt_v1.md).
Die zusätzliche BASIC-ROM-Logik umfasst 212 Wörter;
gemeinsamer ROM-Bereich und andere Seiten sind unverändert.
Der aktuelle Stand belegt 21.793 gemeinsame Wörter und
5.589 / 6.611 / 2.886 Wörter auf den drei Seiten.
Die vorangegangene SDK16-Abbildung einschließlich
Datenträger und Browser-HTML ist exakt reproduzierbar.

Der isolierte native Parser prüfte in 142.787
Instruktionsschritte die leere Beschriftung, doppelte
Anführungszeichen, Grenzlängen, verschachtelte
Schleifen, Abbruch und Syntaxfehler; die bisherigen
numeric INPUT- und 377 funktionalen BASIC-Fälle
bestanden weiterhin. Die synchrone RTL-CPU führte
erneut 647 bisherige Programme aus. Die aktuelle
Browserprüfung bestätigt die nativ erzeugten
Beschriftungen, Wiederholung bei ungültiger Zahl und
Ausgabe aus dem zweiten Editor-Gast in TEXT sowie GUI.

Ein fokussierter Prüflauf des vollständigen logischen TEXT-Tops
mit dem exakt geladenen SDK17-ROM und ATO1 bestand 52.732.741
Prüfungen, 16.594.300 Instruktionsabschlüsse, 616 Timer-Interrupts
und 32 gelesene Sektoren. Über die native HPS-Testtastatur wurden
die vollständig veröffentlichten Beschriftungen, gedoppelte
Anführungszeichen, die Wiederholung bei ungültiger Zahl,
20 + 22 = 42 und der Fehlerfall einer fehlenden Trennung
geprüft. Auch unbeschriftetes INPUT und der Monitor der
dritten ROM-Seite funktionierten weiterhin. Dieser neue
fokussierte Gesamttest ergänzt die 647 RTL-Regressionsprogramme
und den umfangreicheren SDK16-Gesamttest; eine physische
FPGA-Abnahme wurde damit nicht durchgeführt.

## SDK 0.18: Ganzzahlige Restberechnung

In einem BASIC-Zeitprogramm möchte man zum Beispiel eine
Anzahl Minuten in Stunden und Restminuten zerlegen.
Die Division liefert bereits die vollen Stunden, doch
die verbleibenden Minuten sind ebenso wichtig. Dazu
erhält Atlas BASIC den Wortoperator MOD. Er ist wie
Multiplikation und Division linksassoziativ und hat
dieselbe Priorität.

```basic
INPUT "Minutes";M
H=M/60
R=M MOD 60
PRINT H
PRINT R
EXIT 0
```

Im Beispiel erhältst du für 125 Minuten die Werte
2 und 5. Der Operator ist bewusst ein Wort mit
horizontalem Leerraum davor und danach, nicht das
Prozentzeichen. Der Parser nimmt ihn als internen
Token 37 in den vorhandenen Operatorstapel auf.
Die bereits für * und / verwendete
Reduktionsregel wird für MOD erweitert; neue
Grammatikfehler werden beim Erkennen des exakten
Schlüsselwortes abgefangen.

```mermaid
flowchart TD
    A["Signed A und B"] --> B{"B = 0?"}
    B -->|Ja| C["Fehler 8, kein PRINT-Commit"]
    B -->|Nein| D["Beträge, Vorzeichen merken"]
    D --> E["16 Runden: Bit verschieben, bedingt subtrahieren"]
    E --> F["Rest RAM 4296 und Quotient RAM 4297"]
    F --> G{"Operator"}
    G -->|"/"| H["Quotient mit beiden Vorzeichen"]
    G -->|"MOD"| I["Rest mit Vorzeichen des Dividenden"]
    H --> J["Ausdrucksstapel"]
    I --> J
```

Bei der restaurierenden Binärdivision stehen nach
den 16 Runden bereits der unsigned Rest und der
unsigned Quotient in zwei getrennten Wörtern.
Die frühere Berechnung des Quotienten bleibt
erhalten. Für MOD wird lediglich das ursprüngliche
Vorzeichen des Dividenden zusätzlich in RAM 5876
gemerkt und nach der letzten Runde auf den Rest
in RAM 4296 angewendet. So gilt für mathematische
ganze Zahlen A = trunc(A/B) * B + R, wobei der
Rest das Vorzeichen von A hat. Beispielsweise
ergibt -7 MOD 3 den Wert -1. Das unterscheidet
sich von manchen mathematischen Definitionen
eines stets nichtnegativen Modulo. Bei -32768
MOD -1 bleibt der Rest null, obwohl der
zugehörige mathematische Quotient +32768 nicht
als signed 16-Bit-Zahl darstellbar ist.

Die native Eingabe- und Testprogramme MOD.BAS
und MODERR.BAS zeigen die normalen und die
fehlerhaften Fälle. Null als Divisor setzt wie bei
der Division den Fehlercode 8; vorgemerkte
PRINT-Ausgaben werden nicht freigegeben.
Eine Restberechnung benötigt keine neue
Hardware-Instruktion. Das aktualisierte
Assembler-Modul erweitert lediglich den nativen
Ausdrucksparser und die Auswahl des
Berechnungsergebnisses.

Die Spezifikation
[Spec/atlas_basic_native_mod_v1.md](../Spec/atlas_basic_native_mod_v1.md)
beschreibt die exakten Grenzen und Testfälle.
Der isolierte Funktionslauf bestand 152 neue
MOD-Programme, unter anderem unabhängige
zufällige signed-Operanden, Nullteiler,
Operatorrangfolge, bedingte Ausdrücke und
Arrayindizes. Die 799 Programme des exakt
bankgeschalteten synchronen CPU-/Overlay-RTL
bestanden 12.105.416 Instruktionsabschlüsse.
Der Browser-Test bestätigt den nativen
Konsolenbefehl, den Editor-Direkttest in TEXT
und GUI und die Syntaxfarbe des konfigurierten
MOD-Schlüsselwortes. Die neue BASIC-Seite
belegt 6.737 Wörter (+126). Gemeinsamer ROM
und die anderen beiden Seiten bleiben
unverändert. Kein neuer physischer FPGA-Stand.

Der fokussierte Gesamttest des neuen logischen TEXT-Tops
mit exakt geladenem SDK18-ROM und geschütztem
ATO1-Transport bestand 57.899.175 Prüfungen und
18.260.949 Instruktionsabschlüsse, darunter 682
Timer-Interrupts und 42 ausschließlich lesende
Sektoren. Die nativen gepufferten Resultate des
Beispielprogramms wurden wortgenau geprüft; der
Nullteiler blieb ein atomarer Fehler 8. Frühere
eigene INPUT-Prompts, unbeschriftetes INPUT und
der Monitor der dritten ROM-Seite funktionierten
weiterhin. DDR-Zugriffe waren geschützt und die
Lease wurde nach der Prüfung widerrufen. SDK17
lässt sich einschließlich ROM, Datenträger und
HTML bytegenau reproduzieren. Die tatsächliche
DE10-Nano-Abnahme bleibt separat.

## SDK 0.19: Texteingabe und unveränderlicher String-Speicher

Ein interaktives Programm soll außer Zahlen auch Namen
und andere Texte annehmen können. Bisher referenzierten
die Stringvariablen ausschließlich unveränderliche
Quelltextliterale. Eingaben entstehen dagegen erst
während des Programmlaufs. Für die Text-INPUT-Anweisung
wird deshalb ein kleiner separat verwalteter
String-Speicher eingeführt. Es ist kein allgemeiner
Speicherverwalter und keine zusätzliche externe RAM-
Hardware.

```basic
INPUT "Name";A$
B$=A$
INPUT "Second";A$
PRINT B$
PRINT A$
EXIT 0
```

Ein String wird durch drei Wörter beschrieben:
Startadresse, Zahl der Rohzeichen plus eins (null
bedeutet undefiniert) und Zahl der sichtbaren Zeichen.
Für die neue Texteingabe bleiben diese Deskriptoren
erhalten. Zuerst wird der Text im privaten Eingabepuffer
5900 bis 5931 gesammelt. Danach prüft die CPU die
ASCII-Zeichen und den gesamten kodierten Platzbedarf.
Ein eingegebenes Anführungszeichen ist normales
Textzeichen, muss jedoch beim Speichern verdoppelt
werden, damit die bereits vorhandenen Literal- und
Ausgaberoutinen es richtig dekodieren. Erst nach
vollständiger Prüfung wird der String in den
unveränderlichen Speicherbereich 5932 bis 6143
kopiert und der Deskriptor zugewiesen.

```mermaid
flowchart TD
    A["Native Tastatur: INPUT A$"] --> B["Puffer 5900–5931, bis 32 ASCII-Zeichen"]
    B --> C["Prüfe Zeichen und kodierte Länge"]
    C --> D{"Platz bis 6144?"}
    D -->|Nein| E["Fehler 6, keine Teilzuweisung"]
    D -->|Ja| F["Arena 5932–6143, Quotes verdoppeln"]
    F --> G["Neuer Deskriptor, Cursor erhöhen"]
    G --> H["Alte Werte / PRINT-Records bleiben unverändert"]
```

Warum wird der vorherige Text nicht einfach
überschrieben? In der Anweisung B$=A$ kopiert
der Interpreter nur den Deskriptor, nicht den
Inhalt. B$ muss auch dann den alten Text
bezeichnen, wenn später A$ eine neue Eingabe
erhält. Ebenso behalten die gepufferten
PRINT-Records und Ausschnittfunktionen ihre
ursprünglichen Bezüge. Deshalb wird der
Arena-Cursor nach jeder erfolgreichen
Zuweisung weitergeschoben und alter
Speicher bis zum nächsten BASIC-Programm
nicht wiederverwendet.

Die physische RAM-Adresskarte bleibt
unverändert. Während BASIC exklusiv läuft,
gehört ihm die bereits bestehende Staging-
Region 4096 bis 6143. Das Stringfeld belegt
davon 212 Wörter. Bei 32 einzelnen
Anführungszeichen kostet eine Eingabe wegen
der Kodierung 64 Wörter; nach drei solchen
Eingaben sind 192 belegt. Eine vierte
Eingabe gleichen Umfangs würde die Grenze
überschreiten, deshalb beendet BASIC sie
mit Fehler 6 vor jeder Teilzuweisung.
Eine leere Eingabe kostet null Wörter und
ist selbst am exklusiven Ende zulässig.
Ein neuer Programmlauf setzt den Arena-
Cursor und die Gültigkeit der Variablen
zurück. Es gibt weder Speicherbereinigung
noch dynamische Stringverkettung.

Der native INPUT-Zustand bleibt derselbe:
Die Typmarke 5877 unterscheidet Zahl und
Text; 5878 zeigt auf das nächste freie
kodierte Wort. Die Textkonsole gibt nach
dem Zielbuchstaben bei einer Stringvariable
zusätzlich das Dollarzeichen aus. Die
Aufforderung und das Echo erscheinen
sofort, während gewöhnliche PRINT-Records
weiterhin nur bei erfolgreichem Abschluss
freigegeben werden. Der Browser übergibt
wie bisher die tatsächlichen Tastencodes
an einen zweiten Gast, wenn man direkt im
Editor testet; er bildet keine
Stringdeskriptoren selbst.

Die früheren ASC-, Ausschnitt- und
Stringvergleichsroutinen erlauben nun
geprüfte Bezüge auf zwei getrennte
unveränderliche Bereiche: den ursprünglichen
Quelltext oder die bereits belegte Arena.
Ein Bezug auf den dazwischenliegenden
privaten Speicher ist nicht zulässig. Die
Spezifikation
[Spec/atlas_basic_native_string_input_v1.md](../Spec/atlas_basic_native_string_input_v1.md)
beschreibt die exakten Adressen, Grenzwerte
und die Testfälle. Der neue ROM-Stand
verwendet 21.793 gemeinsame Wörter und
5.589 / 7.053 / 2.886 Wörter auf den drei
ROM-Seiten. Die BASIC-Seite wächst um
316 Wörter. Der vorherige SDK18-Stand
bleibt exakt reproduzierbar.

Der isolierte Funktionslauf mit echten
Hack-Instruktionen prüfte unter anderem
unveränderliche Aliase, Anführungszeichen,
leere Strings am Arena-Ende und
Kapazitätsfehler ohne Teilzuweisung.
Die 799 bisherigen synchronen CPU-/Overlay-
RTL-Programme bestanden erneut. Der
tatsächliche Browser-Test bestätigt
Text-INPUT im Konsolenmodus, den direkten
Editor-Test in TEXT/GUI, die Wiederholung
zu langer Eingaben sowie den Fehlerfall
und Abbruch. Die vollständige FPGA-
Abnahme erfolgt weiterhin separat.

Der fokussierte Test des exakten ROM
auf der nativen logischen TEXT-Plattform
(ATO1) bestand 64.356.285 Prüfungen,
20.344.308 Instruktionsabschlüsse,
40.921 Seitenwechsel und 766 Interrupts.
Er überprüfte die unveränderten Zeiger
der Aliase und der gepufferten Ausgabe,
leere Eingaben, Abbruch, numerisches
INPUT und Monitor. Die synthetische
DDR-Anbindung wurde danach sicher
gesperrt; dies ist keine physische
FPGA-Abnahme.

## SDK 0.20: Von der Zeichenkette zur Zahl mit VAL

Ein eingegebener Text kann auch eine Zahl
darstellen. VAL(A$) prüft den vollständigen
Inhalt und gibt eine vorzeichenbehaftete
16-Bit-Zahl zurück. Der Operand darf aus
einem Literal, einem Ausschnitt oder einem
früheren INPUT stammen. Nicht definierte
Variablen ergeben Fehler 4; ungültige
Zahlenschreibweise Fehler 2 und ein
Wert außerhalb -32768 bis 32767 Fehler 3.
VAL verwendet keine Auswertung durch
JavaScript oder den Host.

```basic
INPUT "Number";A$
B$="  -12 "
C$=MID$(B$,3,3)
PRINT VAL(A$)+VAL(C$)
PRINT VAL(B$)
EXIT VAL(A$)
```

Der Eingabewert 54 ergibt 42, -12 und
BASIC OK 54. Zwei Leerzeichen am Rand
sind zulässig, ein eingebettetes Leerzeichen
oder eine Dezimalstelle nicht. Bei einer
Zahl wird vor jeder Multiplikation geprüft,
ob Zwischenwert und nächste Ziffer noch
in den zulässigen Bereich passen: positiver
Grenzwert 32767, negativer Betrag 32768.

```mermaid
flowchart TD
    A["VAL(A$): geprüfter String-Deskriptor"] --> B["Quelltext / Arena: begrenzter Lesezeiger"]
    B --> C["Rand-Leerzeichen und Vorzeichen"]
    C --> D["Ziffer lesen"]
    D --> E{"Betrag x 10 + Ziffer passt?"}
    E -->|Nein| F["Fehler 3: keine PRINT-Freigabe"]
    E -->|Ja| G["Betrag aktualisieren"]
    G --> H{"Ende?"}
    H -->|Nein| D
    H -->|Ja| I["Vorzeichen anwenden, Ergebnis auf Ausdrucksstapel"]
```

Als Schaltungsarbeit entsprechen der
Multiplikation mit zehn zwei Verdopplungen
und die Addition des doppelten Ausgangswerts
(8x + 2x). Die native ALU muss deshalb
keine zusätzliche Multiplikationshardware
erhalten. Der Parser verwendet denselben
geprüften Variablenzugriff wie LEN und ASC.
Die acht Arbeitswörter 5887–5894 bleiben
innerhalb des exklusiven BASIC-Bereichs.
Der String selbst bleibt unverändert.

128 neue Funktionsprogramme bestanden
(657 insgesamt). Der synchrone CPU-/Overlay-
RTL-Test umfasste 927 Programme und
13.037.227 Instruktionsabschlüsse.
Der Browser prüfte Konsole, TEXT und
GUI samt Syntaxhervorhebung. Der exakte
native TEXT-Top (ATO1) bestand 30.776.062
Prüfungen mit 9.510.808 Instruktions-
abschlüssen: 42, -12, Überlauf Fehler 3,
Monitor und abschließende DDR-Sperre.
SDK19 bleibt exakt reproduzierbar.
Keine physische FPGA-Freigabe.

## SDK 0.21: Von der Zahl zur Zeichenkette mit STR$

Der umgekehrte Weg zu VAL ist STR$.
Er formatiert eine vorzeichenbehaftete
16-Bit-Zahl als Dezimalzeichenkette:
kein Pluszeichen, keine führenden Nullen,
keine Leerzeichen. Der numerische
Ausdruck kann sich aus Variablen,
Arrayelementen, VAL, LEN, ASC und
arithmetischen Operationen zusammensetzen.

```basic
A=42
A$=STR$(A)
B$=A$
A$=STR$(-32768)
PRINT B$
PRINT A$
PRINT STR$(VAL(B$)+7)
PRINT LEN(A$)
EXIT VAL(B$)
```

Die Ausgabe lautet 42, -32768, 49, 6;
der Rückgabewert ist 42. Das erste
Zeichen zeigt bei negativen Zahlen
das Minuszeichen an. Der alte Wert in
B$ bleibt auch nach einer erneuten
Zuweisung an A$ unverändert.

```mermaid
flowchart TD
    A["Numerischen Ausdruck auswerten"] --> B["Vorzeichen und Betrag"]
    B --> C["Divisoren 10000,1000,100,10,1"]
    C --> D["Ziffer durch wiederholte Subtraktion"]
    D --> E["ASCII-Ziffer im temporären Puffer"]
    E --> F{"Gesamtlänge passt in Arena?"}
    F -->|Nein| G["Fehler 6, keine Teilzuweisung"]
    F -->|Ja| H["Zeichen unverändert anhängen"]
    H --> I["Deskriptor zuweisen oder PRINT puffern"]
```

Für Lernende: Man braucht weder eine
dezimal arbeitende ALU noch eine
Fließkommaeinheit. Jeder Stellenwert
wird durch höchstens neun Subtraktionen
ermittelt. Die Signbit-Darstellung
des Betrags 32768 ist beim ersten
Stellenwert gesondert behandelt.
Die Umsetzung steht in
Tools/atlas_basic_str.py. Das
Zwischenergebnis liegt im exklusiven
Puffer 5900–5920. Der Speicher
5932–6143 wird erst verändert, wenn
die gesamte Zeichenkette hineinpasst.
Der Fehler 6 beendet den Lauf, ohne
die alte Zeichenkette umzuschreiben.

131 neue Funktionsprogramme bestanden,
788 mit früheren Fällen. Die exakte
CPU-/Overlay-Prüfung bestand 1.058
Programme mit 14.565.415 Instruktions-
abschlüssen. Der fokussierte native
TEXT-Top (ATO1) bestand 26.903.996
Prüfungen mit 8.260.964 Instruktions-
abschlüssen; Alias, Überlauf der Arena,
Monitor und DDR-Sperre wurden geprüft.
Der Browser bestätigte TEXT/GUI;
SDK20 bleibt bytegenau reproduzierbar.
Keine physische FPGA-Freigabe.

## SDK 0.22: Unveränderliche String-Verkettung

Jetzt können wir eingelesene Namen,
numerisch formatierte Werte und
Textbausteine zusammenführen.
Das folgende Programm verwendet
INPUT, STR$, Zuweisung und PRINT.

```basic
INPUT "Name";A$
N$=STR$(42)
B$="Hello "+A$+"!"
PRINT B$
PRINT "Answer: "+N$
C$=B$
B$="Changed"
PRINT C$
EXIT LEN(C$)
```

Name Atlas ergibt Hello Atlas!,
Answer: 42, Hello Atlas! und BASIC OK 12.
Hier bedeutet "+" bei Zeichenketten
nicht Addition der Zeichencodes,
sondern Aneinanderhängen. Numerische
Ausdrücke bleiben unverändert.
Eine Verkettung enthält höchstens
16 literale oder variable Operanden.

```mermaid
flowchart TD
    A["A$ + Literal + B$"] --> B["Zeiger und rohe Längen prüfen"]
    B --> C["Bis 16 Deskriptoren im Zwischenpuffer"]
    C --> D["Rohe und dekodierte Länge summieren"]
    D --> E{"Arena hat genügend Platz?"}
    E -->|Nein| F["Fehler 6, keine Teilzuweisung"]
    E -->|Ja| G["Unveränderliche Zeichenfolgen kopieren"]
    G --> H["Neuen Deskriptor veröffentlichen"]
    H --> I["Alte Zeiger und PRINT-Snapshots bleiben gültig"]
```

Der native Interpreter nutzt die
32 Eingabepufferwörter 5900–5931 in
diesem Schritt für 16 Zeiger/Längen-
Paare. Erst nach vollständiger Prüfung
werden alle Operanden in das gemeinsame
unveränderliche Feld 5932–6143 kopiert.
Doppelte Anführungszeichen werden in
der internen Rohdarstellung nicht
aufgetrennt. Leere Verkettungen
belegen kein neues Zeichenwort.
Literale und bereits erzeugte
Zeichenketten bleiben unverändert.
Die längste verkettete Zeichenkette
kann 212 rohe Wörter umfassen;
Vergleich und Ausschnitte prüfen diese
erweiterte Grenze ebenfalls.

105 neue Funktionsprogramme bestanden,
893 insgesamt. Der exakte synchrone
CPU-/Overlay-Test bestand 1.163
Programme mit 16.188.821 Instruktions-
abschlüssen. Der logische native
TEXT-Top (ATO1) bestand 34.651.525
Prüfungen mit 10.760.967 Abschlüssen;
Browser, Alias, Kapazitätsgrenze und
DDR-Sperre bestätigt. Der BASIC-ROM-
Bank verbleiben nur 357 Wörter.
SDK21 ist bytegenau reproduzierbar.
Keine physische FPGA-Freigabe.


## SDK 0.23: Ausdrücke im gemeinsamen Instruktions-ROM

Die erweiterte BASIC-Bank belegte
nach der String-Verkettung 7.835 von
8.192 Wörtern. Im gemeinsamen Bereich
standen dagegen noch 2.783 Wörter frei.
Der numerische Ausdrucksparser wird
deshalb als vollständige zusammenhängende
Einheit in den gemeinsamen Instruktions-
bereich verschoben. Nicht einzelne
Sprünge, sondern die gesamte Einheit.

```mermaid
flowchart LR
    A["BASIC-Bank 1: Kontrolle und Zeilenparser"] -->|"Direkter Sprung"| B["Gemeinsames ROM: Ausdrucksparser"]
    B -->|"Gespeicherte Rücksprungadresse"| A
    C["Bankselektor bleibt auf 1"] -.-> A
    C -.-> B
    D["Bank 0 Editor / Bank 2 Monitor"] -. "unverändert" .-> C
```

Gemeinsame Instruktionen sind mit
jeder Bank sichtbar. Solange der
BASIC-Code Bank 1 ausgewählt hat,
ist keine neue Bankumschaltung
nötig, um den Parser im gemeinsamen
Bereich auszuführen. Auch eine
indirekte Rücksprungadresse in
Bank 1 bleibt gültig. Der Linker
prüft Symbolauflösung und direkte
bankübergreifende Sprünge.
Der gemeinsame Bereich wächst um
1.322 Wörter auf 23.115; die
BASIC-Bank schrumpft um dieselbe
Zahl auf 6.513 Wörter. Die 42
gemeinsamen Umschaltgatter bleiben
unverändert. Der exakte synchrone RTL-
Regressionstest mit 1.163 Programmen
liefert dieselben Instruktions-
abschlüsse wie zuvor.

## SDK 0.23: Ein Zeichen aus seinem Code mit CHR$

ASC(A$) gibt den Code des ersten
Zeichens zurück. Die Gegenrichtung
liefert CHR$(65) als Zeichenkette "A".
Das Programm kann so Anführungszeichen
oder druckbare Zeichen gezielt erzeugen:

```basic
A$=CHR$(34)
B$=CHR$(65)
C$=A$+B$+A$
PRINT C$
PRINT LEN(C$)
PRINT CHR$(65+1)
EXIT ASC(B$)
```

Es erscheinen die drei Zeichen "A",
dann 3 und B; BASIC OK 65. Ein
Anführungszeichen wird intern
weiterhin als zwei rohe Wörter
gespeichert, aber LEN zählt ein
Zeichen. Der neue CHR$-Zweig benutzt
dieselbe geprüfte Arena-Veröffentlichung
wie STR$. Akzeptiert werden ausschließlich
druckbare ASCII-Codes 32–126;
ein Steuerzeichen oder anderer
Wert liefert Fehler 10, ohne Teilzuweisung.
Der native Ausdrucksparser akzeptiert
z. B. CHR$(65+1). Keine Host-Auswertung.

112 neue Funktionsprogramme bestanden,
1.005 insgesamt; 1.275 Programme
im synchronen CPU-/Overlay-Test
mit 17.449.995 Instruktionsabschlüssen.
Der reine Verschiebeversuch behielt
34.651.525 Prüfungen und 10.760.967
Abschlüsse im logischen TEXT-Top.
Der endgültige CHR$-Stand bestand
39.806.939 Prüfungen und 12.423.559
Abschlüsse samt INPUT und Verkettung.
Browser bestätigte TEXT/GUI.
BASIC-Bank nun 6.621 Wörter, common
23.115. Keine physische FPGA-Freigabe.

### Übung: Ein sichtbares Zeichen, zwei Rohwörter

Der Unterschied zwischen dem sichtbaren
Zeichen und seinem Speicherbedarf
lässt sich mit den tatsächlichen
Deskriptoren ablesen. Ein String mit
einem Anführungszeichen enthält
intern zweimal den ASCII-Wert 34.
Die rohe Länge ist zwei, die dekodierte
Länge ist eins. Bei CHR$(65) sind
dagegen beide Längen eins.

```mermaid
flowchart LR
    A["CHR$(34)"] --> B["Arena: 34 | 34"]
    B --> C["Deskriptor: Rohlaenge 2, LEN = 1"]
    D["CHR$(65)"] --> E["Arena: 65"]
    E --> F["Deskriptor: Rohlaenge 1, LEN = 1"]
```

Schreibe ein kleines BASIC-Programm,
das CHR$(65), CHR$(66) und CHR$(34)
zunächst drei Stringvariablen zuweist.
Verknüpfe sie, so dass der Text "AB"
mit Anführungszeichen entsteht.
Prüfe mit LEN und ASC den sichtbaren
Inhalt und den ersten Zeichencode.
Wiederhole den Versuch mit CHR$(31)
und erkläre, weshalb die native
Ausgabe keine teilweise erzeugte
Zeichenkette veröffentlichen darf.
Das Arbeitsblatt benutzt keine
eigene Zeichentabelle oder
Browser-Emulation: der ausführende
Ausdrucksparser arbeitet auf der
Hack+-CPU.

### Vom Editor zur interaktiven App: SDK 0.24

Die bisherige native BASIC-Shell interpretiert kleine Konsolenprogramme direkt auf der Hack+-CPU. Ein interaktives Programm mit Widget-Ereignissen hat eine andere Arbeitsteilung: Der BASIC-App-Compiler übersetzt die Quelle in ATX3-Bytecode. Die CPU führt anschließend die App-Engine und ROM-Widgets aus. In Runtime 0.30 übersetzt der PC-Browser den aktuellen Editorpuffer ebenso wie der unabhängige Python-Crosscompiler. Der Gast-ROM bleibt unverändert.

```mermaid
flowchart TD
    A["AtlasEdit: Quelltextsnapshot"] --> B["Browser-Crosscompiler"]
    B --> C["ATX3: Code und Ereigniseintraege"]
    C --> D["Validierte AtlasFS-Kopie"]
    D --> E["Zweiter Hack+-Gast: MOUNT / FONT / RUN"]
    E --> F["Native App-Engine und ROM-Widgets"]
    F --> G["Textzellen oder RGB332-Framebuffer"]
    H["Tastatur / Maus / F1"] --> E
    C --> I["Expliziter ATX-Download"]
    D --> J["Explizite IMG-Kopie"]
```

Im Beispiel COUNTER.BAS ist COUNT ein gemeinsamer Zustand. Die Ereignisblöcke ON KEY und ON ACTION ändern COUNT. DRAW TEXT und DRAW GUI sind verschiedene Präsentationen desselben Programms. Der Wechsel per F1 darf die Zahl nicht zurücksetzen. Der Widget-Code liegt im Gast-ROM; die Vorschau zeichnet nicht noch einmal mit HTML die Oberfläche nach.

```basic
APP BOTH
DIM COUNT
ON START
  COUNT = 0
ENDON
ON KEY
  IF EVENTVALUE() = 43 THEN
    COUNT = COUNT + 1
  ENDIF
ENDON
ON ACTION
  COUNT = COUNT + 1
ENDON
DRAW TEXT
  LABEL 1, 1, COUNT
ENDDRAW
DRAW GUI
  BUTTON 12, 30, 80, 30, 1, "+"
  LABEL 12, 80, COUNT
ENDDRAW
```

Die Darstellung wird erst nach dem tatsächlichen nativen Renderabschluss gezeigt. Würde der Host unmittelbar beim Eingang eines Ereignisses bereits eine Bildschirmkopie abnehmen, könnte er einen halbfertigen Bildaufbau zeigen. Die Rückkehr zur Eingabeschleife ist ein sichtbarer Abgrenzungspunkt des Gast-Lebenszyklus.

148 Quellprogramme wurden bytegenau mit dem Python-Compiler verglichen; 18 ungültige Quellen wurden abgelehnt. Im Browser wurden TEXT- und GUI-Ausgabe des tatsächlichen Gastes unabhängig verglichen. Editor und Originalabbild blieben unverändert. Der Offline-Crosscompiler ist ausdrücklich kein nativer Compiler. Gegenüber SDK 0.23 wurde kein ROM-Wort verändert; physisches Timing, CDC-Integration und Board-Abnahme bleiben noch offen.

Übung: Öffne COUNTER.BAS, ändere die Beschriftung sowie den Startwert und teste zunächst TEXT. Drücke F1, löse im Fenster ein Button-Ereignis aus und kehre zu TEXT zurück. Vergleiche COUNT in beiden Darstellungen. Prüfe, dass der Editor beim Schließen der Vorschau noch die Quelle enthält. Untersuche anschließend die Aufgabe des APP-Profils mit GUIHELLO.BAS, ARITH.BAS und dem fehlerhaften APPBAD.BAS.


## Zeichenketten im APP-Dialekt (SDK 0.25)

Ein Zähler zeigt, dass die beiden Darstellungen einer APP denselben
Zahlenwert benutzen. Ein Textfeld erfordert mehr: Zeichen müssen
angehängt und entfernt werden, die aktuelle Länge bleibt erhalten,
und ein anderes Textfeld darf nicht versehentlich überschrieben
werden. Atlas BASIC App 0.5 ergänzt daher die PC-Crosscompiler um
explizit begrenzte Stringvariablen. Der native APP-Interpreter im
Hack+-ROM und die vorhandenen Bedienelemente ändern sich dabei
nicht. Die getrennte Konsolensprache BASIC im Gast bleibt ebenfalls
unverändert.

```basic
DIM NAME$(24)
NAME$ = "Atlas"
NAME$ = NAME$ + CHR$(33)
NAME$ = LEFT$(NAME$, LEN(NAME$)-1)
```

Der Compiler legt im vorhandenen 2048-Wort-APP-Speicher pro
String ein Längenwort und die angegebene Zeichenkapazität an.
Bei `NAME$` mit Kapazität 24 werden also 25 Wörter reserviert.
Die Adresse wird durch das DIM fest vergeben; weder numerische
Arrays noch Literale überlappen diese Speicherstelle. Ein
String beginnt leer. `NAME$` enthält nach der dritten Zeile
Atlas! (Länge 6), nach der vierten Zeile wieder Atlas.

```mermaid
flowchart TD
    A["DIM NAME$(24)"] --> B["APP-Speicher: ein Laengenwort + 24 Zeichenwoerter"]
    C["NAME$ = NAME$ + CHR$(33)"] --> D["Pruefe ASCII und Kapazitaet"]
    D --> E["Kopiere Zeichen in inaktive Zustandsbank"]
    E --> F["Neue Laenge publizieren"]
    F --> G["DRAW TEXT: LABEL"]
    F --> H["DRAW GUI: TEXTVIEW"]
    D -->|Fehler| I["APP-Transaktion abbrechen"]
    I --> J["Voriger Zustand und Frame erhalten"]
```

Die beiden Crosscompiler befinden sich in
`Software/sdk/atlas_basic_app.py` und
`Software/simulator/atlas_basic_app_compiler.js`. Die
Zeichenoperationen verwenden die bereits existierenden
ATX3-Befehle zum Lesen und Schreiben von APP-Speicher,
Vergleiche, Verzweigungen und ein gemeinsam genutztes
Kopier-Unterprogramm. Der Compiler berechnet keine
Benutzereingaben auf dem PC zur Laufzeit. Der Gast
kopiert beim Ereignis in seiner inaktiven Zustandsbank;
die sichtbare Länge wird zuletzt geschrieben. Bei einem
Fehler verwirft der bestehende VM-Mechanismus die ganze
Ereignistransaktion, einschließlich eventuell zuvor
veränderter Zahlenvariablen und GUI-Ausgabe.

Ein einfaches Lehrprogramm TEXTIN.BAS demonstriert
den Datenpfad. ON KEY reagiert auf ASCII-Codes 32–126
und den portablen Backspace-Code 8. Das Ereignis
ON ACTION reagiert auf die ID 1 des Clear-Buttons.
DRAW TEXT zeichnet mit LABEL und DRAW GUI mit TEXTVIEW.
Der letzte TEXTVIEW-Parameter ist die Cursorposition;
`LEN(NAME$)` setzt ihn im Beispiel ans Ende des Texts.
Beide lesen denselben `NAME$`-Wert. F1 wechselt nur die
Darstellung, nicht die Variable. Der Button und das
Textfenster stammen weiterhin aus dem ROM; die Anwendung
liefert nur Text, Koordinaten und Aktion.

```mermaid
flowchart TD
    K["Tastatur / Backspace"] --> E["ON KEY"]
    M["GUI Clear-Button"] --> A["ON ACTION"]
    E --> S["Gemeinsames NAME$"]
    A --> S
    S --> T["DRAW TEXT / LABEL"]
    S --> G["DRAW GUI / TEXTVIEW"]
```

Die neue Stringsyntax bleibt bewusst begrenzt.
Zuweisungen aus einem Literal, einer anderen Variable,
`CHR$` oder `LEFT$` werden unterstützt; die Verkettung
hängt genau einen weiteren Operanden an die eigene
Variable an. `LEFT$` begrenzt eine nichtnegative Länge
auf den vorhandenen Quelltext. Größere Ergebnisse als
die Zielkapazität sind Fehler, nicht stilles Abschneiden.
LABEL und BUTTON haben weiterhin maximal 80 Zeichen;
TEXTVIEW erhält die Länge automatisch und unterstützt bis
zu 1024 Zeichen. Keine Stringarrays, kein Garbage Collector
und kein neuer nativer Quelltextcompiler sind enthalten.

Übung: Öffne im PC-Emulator TEXTIN.BAS, teste die
APP im TEXT-Modus, gib eine Ziffer ein, lösche ein
Zeichen mit Backspace und schalte mit F1 um.
Klicke im Grafikmodus auf Clear und schalte zurück.
Erweitere das Programm so, dass beim Start ein eigener
Name gesetzt wird. Verwende LEN zur Anzeige der aktuellen
Länge. Versuche anschließend, absichtlich mehr Zeichen
als die festgelegte Kapazität anzuhängen. Erkläre, weshalb
der vorige Zustand erhalten bleiben muss.

Die 148 früher akzeptierten SDK24-Programme erzeugen
weiterhin byteidentischen Code zum eingefrorenen
Browser-Compiler. 41 neue gültige Quellprogramme erzeugen
zwischen Python und JavaScript byteidentischen ATX3-Code;
14 ungültige Quellen werden abgelehnt. 68 Ereignisse im
nativen Hack-Interpreter mit unabhängigem Referenzmodell
und im isolierten CPU-RTL (45 Bilder, 5.597.102 ausgeführte
Instruktionen einschließlich Ladepfad) wurden geprüft.
Die ROM-Version bleibt unverändert. Die physische Abnahme
auf dem DE10-Nano bleibt davon getrennt.

Im Browser wurde dasselbe Programm aus dem nativen Editor
übersetzt und als ATX3 exportiert. Der zweite native Gast
lieferte die erwarteten Textzellen und RGB332-Bildspeicherwerte;
Tastatur, Backspace, F1, Mausaktion, Cursorposition und die
Zeilendiagnose einer fehlerhaften Quelle wurden überprüft.
Der ursprüngliche Editorpuffer und die Datenträgerdatei
blieben unverändert.
Der abschließende logische Gesamtversuch mit unverändertem
Gast-ROM und dem APPS25-Abbild bestand 63.677.573 Prüfungen
(16.875.214 CPU-Instruktionen), einschließlich des nativen
Moduswechsels und der Rückkehr zur Konsole.


## Beweglicher Cursor und Teilstrings (SDK 0.27)

Ein einfacher Formulartext reicht jetzt als kleines Texteditor-Beispiel:
LINEEDIT.BAS ist eine APP BOTH mit einer Zeichenkette, einem
temporären Puffer und einer nullbasierten Cursorposition P.
Die neuen APP-Operationen `RIGHT$(S$,n)` und `MID$(S$,start,n)`
liefern streng geprüfte Ausschnitte; MID zählt ab 1. Die bisherige
`LEFT$`-Begrenzung bleibt aus Kompatibilitätsgründen erhalten.
Alle Teilstringoperationen entstehen als ATX3-Instruktionen,
nicht als Textmanipulation in JavaScript zur Gastlaufzeit.

Beim Einfügen eines Zeichens wird zuerst der unveränderte Suffix
gesichert. Dann wird der Präfix an der Cursorposition behalten,
das neue Zeichen und der Suffix werden angehängt. Eine
Kapazitätsprüfung vor dem Einfügen verhindert den Überlauf; der
VM-Transaktionsmechanismus verwirft trotzdem alle Änderungen,
wenn ein Teilvorgang fehlschlägt. Das ROM erhält von der APP
dieselbe Zeichenkette und denselben Cursor in TEXT und GUI.

```mermaid
flowchart TD
    A["S$ = Atlas16; P = 5"] --> B["T$ = MID: 16"]
    B --> C["S$ = LEFT: Atlas; Zeichen X anhaengen"]
    C --> F["Gesicherten Suffix anhaengen: AtlasX16; P = 6"]
    F --> G["DRAW TEXT: TEXTVIEW"]
    F --> H["DRAW GUI: TEXTVIEW"]
```

Die Zuordnung der Pfeiltasten zum portablen Ereigniswert
256 (links), 257 (rechts) und Backspace 8 geschieht in der
nativen Shell. Das Beispiel prüft die Grenzen des Cursors
und verwendet F1 als Moduswechsel. Es ist kein neuer
ROM-Editor, sondern zeigt, wie ein eigenes BASIC-Programm
die vorhandene TEXTVIEW-Dienstleistung nutzt.

Grenztests umfassen den maximalen String mit 1024 Zeichen
und den leeren Ausschnitt an Position 1025, fehlerhafte
Längen und überlappende Selbstzuweisungen. 190 alte Programme
blieben byteidentisch. 66 neue gültige Quellprogramme, sieben
ungültige Quellen und 150 native Ereignisse wurden mit dem
Referenzmodell und realem CPU-RTL geprüft (17.900.003
Instruktionen einschließlich Ladepfad). Die Gast-ROM-Version
bleibt unverändert; dies ist keine physische FPGA-Abnahme.
Der abschließende native System-RTL-Test mit der tatsächlichen
Datei LINEEDIT.ATX bestand 79.837.282 logische Prüfungen,
20.598.365 CPU-Instruktionen und 1.864 Bankwechsel. Die Text-
und Grafikframes stimmen mit dem unabhängigen Modell überein.

## Vom Formulartext zur Zahl (SDK 0.28)

Ein numerisches APP-Eingabefeld benötigt neben Cursor und Text
eine Verbindung zur 16-Bit-Arithmetik. Die Funktionen
`VAL(A$)` und `STR$(N)` übernehmen diese Aufgabe. VAL prüft
den vollständigen String, äußere Leerzeichen, optionales
Vorzeichen und den Bereich -32768 bis 32767. STR$ nutzt den
bestehenden nativen Bytecode-Formatter für numerische Labels
und liefert eine kanonische Dezimalfolge im Scratch-Puffer,
die anschließend in die Zielzeichenkette kopiert wird.

Der Parser liest eine Ziffer nach der anderen, prüft vor der
Multiplikation den Grenzwert 3276 und bei Gleichheit die letzte
zulässige Ziffer 7 beziehungsweise 8 für negative Zahlen.
Die Multiplikation mit zehn ist eine Summe aus 2*m und 8*m.
Dadurch bleibt der Überlauf überprüfbar; -32768 ist als
Zweierkomplement 0x8000 darstellbar. Erst nach gültiger
vollständiger Eingabe wird der Zahlenwert verwendet.

```mermaid
flowchart TD
    A["S$ = 21"] --> B["VAL: gepruefter Wert 21"]
    B --> C["N + N = 42"]
    C --> D["STR$: Zeichen 4 und 2"]
    D --> E["R$ = 42"]
    E --> F["Native LABEL in TEXT / GUI"]
```

NUMFIELD.BAS zeigt eine gemeinsame APP mit Texteingabe,
Enter und GUI-Button zum Verdoppeln des Wertes. Die
vorzeichenbehaftete Konvertierung prüft Grenzen, die
normale Addition bleibt wie in Hack+ eine 16-Bit-Wortoperation.
Ungültige Eingaben melden APP_MEMORY (6) ohne eine
Teiltransaktion zu publizieren. Die gemeinsame GUI und das
Gast-ROM werden nicht erweitert; beide Crosscompiler
erzeugen native ATX3-Instruktionen.

65 neue gültige Quellprogramme und fünf ungültige Fälle,
139 native Ereignisse (14.657.917 CPU-RTL-Instruktionen)
und 256 byteidentische ältere Programme wurden geprüft.
Der vollständige native System-RTL-Test bestand 88.368.662
logische Prüfungen mit 22.257.633 CPU-Instruktionen, einschließlich
der numerischen Eingabe und beider Darstellungen. Die echte
DE10-Nano-Abnahme bleibt separat.

## Zeichenketten als Bedingungen (SDK 0.29)

Eine APP kann eine Eingabe nun ohne numerische Umwandlung
als Zeichenkette vergleichen. In IF und WHILE sind sechs
Relationen zulässig, beispielsweise `IF S$ = "YES" THEN`.
Der Vergleich ist case-sensitiv nach ASCII. Die gemeinsame
Vergleichsroutine erhält zwei Zeiger und Längen, liest nur
die gültigen Zeichenbereiche und liefert -1, 0 oder 1.
Bei gleichen Präfixen entscheidet die kürzere Länge.

```mermaid
flowchart TD
    A["Zwei Quellspannen"] --> B["Praefix vergleichen"]
    B --> C{"Ungleich?"}
    C -->|Ja| D["ASCII-Ordnung -1 oder +1"]
    C -->|Nein| E["Laengenordnung -1 / 0 / +1"]
    D --> F["Relation zu Null"]
    E --> F
    F --> G["IF / WHILE"]
```

MATCH.BAS stellt dieselbe Texteingabe und Ergebnisanzeige
in TEXT und GUI dar. YES ergibt Accepted, YEs ergibt
Type YES. Die eigentliche Vergleichsroutine entsteht als
ATX3-Bytecode im Gast; der Compiler führt keine Eingabe
auf dem PC aus. Der native ROM-Renderer bleibt unverändert.

147 neue gültige Quellprogramme, fünf ungültige Fälle,
312 native Ereignisse (29.442.253 CPU-RTL-Instruktionen)
und 321 frühere byteidentische Programme wurden geprüft,
einschließlich eines Vergleichs über 1024 Zeichen.
Der vollständige native System-RTL-Test bestand 87.106.651
logische Prüfungen mit 21.854.196 CPU-Instruktionen und
exakten TEXT-/GUI-Frames. Die physische Abnahme bleibt separat.

## Zwei Zeichenketten sicher zusammenfügen (SDK 0.30)

Die allgemeine Zuweisung `A$=B$+C$` fügt zwei geprüfte
Zeichenbereiche zusammen; auch das Ziel darf mit einem
Operanden identisch sein. Der Spezialfall `A$=B$+A$`
erfordert besondere Sorgfalt, da die ursprünglichen Zeichen
von A$ beim Verschieben sonst überschrieben würden.
Zuerst wird deshalb der Suffix rückwärts an seinen neuen
Platz kopiert, danach der Präfix vorwärts. Die Gesamtlänge
wird vorab geprüft und nach dem Kopieren veröffentlicht.

```mermaid
flowchart TD
    A["B$ = 1; A$ = 23"] --> B["Gesamtlaenge 3 pruefen"]
    B --> C["Suffix rechts nach links verschieben"]
    C --> D["Praefix vorwaerts kopieren"]
    D --> E["Laenge 3 publizieren: A$ = 123"]
```

GREET.BAS zeigt eine editierbare Namenseingabe mit einer
daraus gebildeten Begrüßung in beiden Darstellungsmodi.
Auch dieser Schritt verwendet lediglich Crosscompiler-
Bytecode und die vorhandene native VM-Transaktion.

Nachweis: 468 ältere Compilerfälle byteidentisch, 70 neue gültige
Quellen, 156 native Ereignisse und 75.409.747 Prüfungen im
vollständigen logischen System-RTL. Keine neue physische Abnahme.


## Restbildung mit derselben Divisionsroutine (SDK 0.31)

Auch der APP-Dialekt kennt `MOD`, etwa `N=(N+1) MOD 60` für
einen zyklischen Zähler. Die 16 Schritte der vorhandenen
Division berechnen bereits Quotient und Rest. Der Compiler
speichert bei MOD den ursprünglichen Dividenden-Signwert und
markiert den Aufruf im Rücksprungwort; am Ende wird je nach
Marke der Quotient oder der korrekt vorzeichenbehaftete Rest
auf dem Stapel zurückgegeben. Null als Divisor führt wie bei
Division zu einem kontrollierten transaktionalen Fehler.

```mermaid
flowchart TD
  A["Signed A und B"] --> B["Vorzeichen speichern; Betraege"] --> C["16 Runden: Q und R"]
  C --> D{"MOD-Aufruf?"}
  D -->|Ja| E["R mit Vorzeichen A"]
  D -->|Nein| F["Q mit Vorzeichen A XOR B"]
  E --> G["Ergebnis auf Stapel"]
  F --> G
```

CYCLE.BAS verwendet denselben Wert in TEXT und GUI; von 58
über 59 springt er auf 0. Die reine Divisionssyntax erzeugt
weiterhin byteidentischen Code ohne die zusätzliche Auswahl.

Nachweis: 540 ältere Compilerfälle byteidentisch, 97 neue gültige
Quellen, 198 native Ereignisse und 59.945.407 Prüfungen im
logischen Gesamtsystem-RTL. Die reale Hardware-Abnahme bleibt separat.


## Software: Groß- und Kleinschreibung ohne Verlust des Originaltexts

Das APP-BASIC unterstützt nun zwei vollständige Stringzuweisungen:
`N$=UCASE$(S$)` und `N$=LCASE$(S$)`. Der Quelloperand ist ein
Literal oder eine deklarierte Stringvariable. ASCII-Buchstaben werden
in die gewünschte Schreibweise umgewandelt; Leerstellen, Ziffern und
Satzzeichen bleiben erhalten. Die ursprüngliche Eingabe kann in S$
stehen bleiben; N$ enthält den normalisierten Vergleichswert.

```basic
DIM S$(8)
DIM N$(8)
DIM R$(8)
ON START
 S$="yeS"
 N$=UCASE$(S$)
 IF N$="YES" THEN
  R$="Accepted"
 ENDIF
ENDON
```

Der Compiler erzeugt einen gemeinsam genutzten, begrenzten
ATX3-Helfer. Nach Prüfung des gesamten Längenwertes und der
Zielkapazität liest er die Quelle vorwärts. Für jedes Wort wird
eine Subtraktion um den ASCII-Alphabetanfang mit einem vorzeichenlosen
Bereichstest gegen 26 kombiniert. Nur in diesem Bereich wird 32
addiert (klein) oder subtrahiert (groß). Die Länge wird zuletzt
aktualisiert. Überlauf bricht das Ereignis ohne Zustandsänderung ab.

```mermaid
flowchart LR
  A["Quelle + Länge"] --> B["Kapazität prüfen"]
  B --> C["Zeichen − Alphabetanfang"]
  C --> D{"Unsigned < 26?"}
  D -->|Ja| E["±32"]
  D -->|Nein| F["Unverändert"]
  E --> G["Zielzeichen"]
  F --> G
  G --> H["Länge zuletzt"]
```

Das Hilfsprogramm `CASECHK.BAS` akzeptiert etwa yes und yeS;
der ROM-TextView zeigt weiterhin exakt die ursprüngliche Eingabe.
TEXT und GUI verwenden denselben Zustand. 638 frühere Compilerfälle
bleiben byteidentisch. 206 Ereignisse mit 45.882.392 tatsächlichen
CPU-RTL-Instruktionen einschließlich Ladeprogrammen bestanden die
Prüfung; die native Browser-Gastansicht stimmt mit dem unabhängigen
TEXT-/RGB332-Orakel überein. Der vollständige native System-RTL-Test
bestand 87.061.273 Prüfungen und 22.077.916 CPU-Instruktionen. Das ROM
bleibt unverändert. Dies ist keine physische Freigabe und kein
Unicode- oder nativer BASIC-Interpreter-Zusatz.




## Stichwortregister

Wo findest du schnell eine Erklärung? Die Lektionen sind der Einstieg, die nummerierten Referenzkapitel erläutern Grenzfälle und konkrete Syntax. ATX2, Konsolen-BASIC und APP sind unterschiedliche Dialekte.

| Stichwort | Wo nachschlagen? |
|---|---|
| AtlasAES, AtlasVDI, AtlasDOS, AtlasBIOS | [Systembibliotheken](#grafik--und-dateidienste-aufbau-der-systembibliotheken) |
| APP, TEXT, GUI, BOTH, DRAW | [Lektion 11](#lektion-11--was-ist-der-unterschied-zwischen-interpreter-und-compiler), [Lektion 12](#lektion-12--ereignisse-und-die-zwei-präsentationen), [Referenz 2](#2-grammatik-und-daten) |
| Array, DIM, Index | [Lektion 6](#lektion-6--eine-liste-im-speicher), [Referenz 11](#11-native-arrays-ein-wert-an-jeder-adresse) |
| ASC, CHR$, ASCII | [Lektion 7](#lektion-7--text-besteht-ebenfalls-aus-daten), [Referenz 15](#15-zeichenkettenfunktionen-left-right-mid-asc), [Referenz 25](#25-ein-zeichen-erzeugen-chrausdruck) |
| BUTTON, LABEL, LABELU, LABELBUF, TEXTVIEW | [Lektion 14](#lektion-14--rom-ram-und-die-eingebauten-bedienelemente), [Referenz 6](#6-oberfläche-vollständige-widget-syntax), [App-Grammatik](#vollständige-app-grammatik-und-systemdienste) |
| Ereignis, ON, EVENTKIND, EVENTVALUE, DISPLAYMODE | [Lektion 12](#lektion-12--ereignisse-und-die-zwei-präsentationen), [Lektion 13](#lektion-13--die-systemnahen-abfragen) |
| Fehlermeldung, Budget, Rollback | [Lektion 9](#lektion-9--fehler-grenzen-und-16-bit), [Lektion 15](#lektion-15--warum-ein-misslungener-auftrag-nicht-das-fenster-zerstört), [Referenz 16](#16-fehlerbehandlung-und-direktes-testen), [Referenz 31](#31-fehler-in-der-app-erkennen-und-beheben) |
| FOR, NEXT, STEP | [Lektion 4](#lektion-4--eine-wiederkehrende-aufgabe-automatisieren), [Referenz 10](#10-native-for-schleifen-und-textausgabe) |
| IF, THEN, ELSE, ENDIF | [Lektion 3](#lektion-3--eine-entscheidung-treffen), [Referenz 4](#4-kontrollfluss) |
| INPUT, Eingabeaufforderung | [Lektion 8](#lektion-8--mit-dem-benutzer-sprechen), [Referenz 18](#18-interaktive-eingabe-input), [Referenz 19](#19-eigene-eingabeaufforderungen), [Referenz 21](#21-text-eingeben-mit-input-a) |
| LET, Zahlen, MOD, PRINT | [Lektion 2](#lektion-2--zahlen-und-variablen), [Referenz 3](#3-ausdrücke-und-vergleiche), [Referenz 20](#20-restberechnung-mit-mod) |
| MOUNT, DIR, OPEN, NEW, RUN, BASIC, Dateiexport | [Lektion 10](#lektion-10--dateien-programme-und-dauerhaftes-speichern), [Referenz 9](#9-ein-eigenes-programm-ohne-pc-compiler-speichern), [Referenz 27](#27-kompilieren-und-dauerhaft-speichern) |
| OSVERSION, OSABIVER, OSCAPS, PUTC | [Lektion 16](#lektion-16--systemabfragen-in-älteren-atx2-programmen) |
| STR$, VAL, LEN, LEFT$, RIGHT$, MID$ | [Lektion 7](#lektion-7--text-besteht-ebenfalls-aus-daten), [Referenz 12](#12-zeichenketten-und-len), [Referenz 15](#15-zeichenkettenfunktionen-left-right-mid-asc), [Referenz 22](#22-text-in-zahlen-umwandeln-vala), [Referenz 23](#23-zahlen-als-text-strausdruck) |
| UCASE$, LCASE$ | [Referenz 37](#37-groß--und-kleinschreibung) |
| WHILE, WEND | [Lektion 5](#lektion-5--wiederhole-solange-eine-bedingung-wahr-ist), [Referenz 4](#4-kontrollfluss) |

[Zurück zum Inhaltsverzeichnis](#inhaltsverzeichnis) · [Atlas16-Systemhandbuch](Atlas16-Lehrbuch.pdf)

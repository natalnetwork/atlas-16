# Atlas BASIC
## Programmierhandbuch · App-Dialekt 0.11 und nativer Interpreter

ATLAS 16 / Hack+

Entwicklungsedition zum SDK 0.32 · Dezember 2026

Dieses Handbuch beschreibt den tatsächlich implementierten BASIC-Dialekt für eigene Atlas16-Anwendungen, die neue native Editor-Ausgabe und den nativen Quelltextinterpreter. Es ist ein technischer Nachtrag zum umfangreichen Atlas16-Systembuch, kein Ersatz für dessen PDF.

**Zwei Wege, ein Computer.** Der App-Compiler erstellt ATX3-Programme auf dem PC. Sie nutzen die im Gast-ROM implementierten Bedienelemente in TEXT, GUI oder beiden Modi. Der native BASIC-Befehl interpretiert direkt auf der Hack+-CPU kleine Quelldateien mit Ganzzahlen, Schleifen, Arrays, Textliteralen, unveränderlichen Stringwerten, Zeichenkettenfunktionen, Stringvergleichen und interaktiver numerischer INPUT-Anweisung. Beide Wege sind bewusst beschränkt; sie sind nicht mit vollständigem GFA BASIC gleichzusetzen.

**Abnahmestand:** Der PC-Crosscompiler, die Gast-CPU, die native Widget-Schicht und der PC-Quelltextexport wurden funktional beziehungsweise im CPU-RTL geprüft. Weder der PC-Runtime-Test noch der CPU-RTL-Test ersetzen die Abnahme des vollständigen DE10-Nano-Aufbaus.

<!-- PAGE -->
## 1. Das erste eigene Programm

Entpacke SDK 0.31 in ein neues Verzeichnis. Öffne Atlas16-Desktop-Runtime-0.37.html im Browser und drücke Start. APPS31.IMG und ATLAS.FNT werden automatisch geladen. **Dieser Stand ist nur für den PC-Emulator. Nicht auf den FPGA flashen.**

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

**Wichtig:** Das Bild ist nur lesbar. Die neue Datei auf dem PC entsteht ausschließlich durch bewussten Export, Pack-Befehl oder Abbild-Kopie. Zum mitgelieferten Abbild zurück: APPS31.IMG laden.

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

Noch nicht Bestandteil des App-Dialekts: unbegrenzter String-Heap, Stringarrays, allgemeine Funktionen/Subroutinen, beliebige GOTO-Sprünge, Dateischreib-API und native App-Kompilierung. BASIC App 0.5 ist eine dokumentierte eigene Sprache mit festen Grenzen, kein vollständiger Nachbau von GFA BASIC. OPEN akzeptiert maximal 1024 Bytes pro Dokument, druckbares ASCII, LF oder CRLF (normalisiert zu LF). Einzelnes CR, Tabulator und andere Steuerzeichen werden abgewiesen. Die Ursprungsdatei bleibt unverändert. Der technische Stand ist im Repository und in der SDK-Testcheckliste nachvollziehbar.

<!-- PAGE -->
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
python3 sdk/atlasfs.py copy APPS31.IMG MEIN.IMG MEIN.BAS=MEIN.BAS
```

Eine ausdrücklich verlangte Ersetzung in der neuen Kopie ist mit --replace möglich. Der Kopiervorgang akzeptiert keine Geräte, Symlinks oder doppelte Dateinamen. Es wird keine SD-Karte, kein vorhandenes Abbild und keine laufende Gastdatei beschrieben. PC-Dateisystem und Browser sichern die Kopie als normale Datei, nicht als direkt beschreibbares Gast-Laufwerk.

<!-- PAGE -->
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


<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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
stringvalue = literal | stringvar | slice
slice = LEFT$ "(" stringvar "," expression ")"
      | RIGHT$ "(" stringvar "," expression ")"
      | MID$ "(" stringvar "," expression "," expression ")"
factor = number | target | LEN "(" stringvar ")"
       | ASC "(" stringvar ")"
       | "-" factor | "(" expression ")"
term = factor { ("*" | "/" | " MOD ") factor }
expression = term { ("+" | "-") term }
condition = expression [ comparison expression ]
          | stringoperand comparison stringoperand
stringoperand = stringvar | literal
comparison = "=" | "<>" | "<" | "<=" | ">" | ">="
```

Zusätzlich IF Bedingung THEN / ELSE / ENDIF; WHILE Bedingung / WEND; FOR letter=expression TO expression [STEP expression] / NEXT letter. Die vollständige Blockstruktur wird vor Ausführung geprüft. Es gibt keine Zeilennummern, keine frei adressierbaren Speicherbefehle und keine Inline-Kommentare. Literale 0..65535, unäres Minus; die native Arithmetik verwendet 16-Bit-Wörter; +, - und * laufen modulo 65536, Division rundet gegen null. Vergleiche interpretieren Worte als signed.

2048 Quellzeichen, 256 Zeilen, 128 Zeichen pro Zeile, 32 Blockebenen, 2048 erreichte Zeilen im OS, 64 Ausgaben. Der Editor selbst begrenzt Dokumente auf 1024 ASCII-Zeichen. Die nativen BASIC-Fehlercodes 2 bis 11 sind in Kapitel 7 aufgeführt. Weitere Sprachfunktionen (dynamische Verkettung, eigene Funktionen, native APP-Kompilierung, Dateien und Widget-API) sind bewusst noch nicht als implementiert ausgewiesen.

Die 3-Bank-Variante ist ein neuer Entwicklungsstand. Die ursprüngliche flache Hack+-Hardwarebasis SDK 0.11 bleibt unverändert. Die Sprachtests laufen auf der tatsächlichen synchronen Hack-CPU mit RTL-Overlay, die Benutzeroberfläche im funktionalen Browser-Gast. FPGA-Fit und physische Abnahme sind offen.


<!-- PAGE -->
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

<!-- PAGE -->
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


<!-- PAGE -->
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


<!-- PAGE -->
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


<!-- PAGE -->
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


<!-- PAGE -->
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


<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
## 27. Kompilieren und dauerhaft speichern

APP testen (TEXT) und APP testen (GUI) sind nur bei geeigneten APP-Profilen verfügbar. Teste ARITH.BAS (TEXT), GUIHELLO.BAS (GUI) und APPBAD.BAS (absichtlich unvollständig). Ein gewöhnliches Konsolenprogramm ohne APP-Deklaration nutzt weiter BASIC testen und den Interpreter im Gast-ROM.

Die APP-Vorschau verwendet einen Compiler auf dem PC (im Browser), nicht einen neuen nativen Atlas16-Compiler. Die ausführbare Datei ist jedoch ein normales ATX3-Programm für die native App-Engine. „ATX herunterladen“ liefert genau diese Bytes. Über die gesonderte Abbild-Kopie kann das Programm in einem neuen AtlasFS-Abbild gespeichert werden. Ein bereits vorhandener Name wird nicht überschrieben; Originalabbild und aktueller Editorpuffer bleiben unverändert.

Öffne anschließend eine Kopie des neuen Abbilds, starte RUN USERAPP.ATX bzw. RUNGUI USERAPP.ATX. Standardname ist USERAPP.ATX, frei wählbare Namen sind möglich. Die Dateiendung .ATX in AtlasFS enthält bei APP-Programmen das ATX3-Format. Aktuelle Quelltexte gesondert exportieren.

Der Browser-Crosscompiler ist gegen den unabhängigen Python-App-Compiler getestet: 148 byteidentische gültige Programme und 18 abgelehnte fehlerhafte Programme. Das native APP-Format und die ROM-Widgets haben sich nicht geändert. Die physische FPGA-Abnahme ist davon getrennt.

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
## 30. Stringvariable in ROM-Bedienelementen

LABEL x,y,NAME$ und BUTTON x,y,b,h,id,NAME$ akzeptieren maximal 80 Zeichen. TEXTVIEW x,y,b,h,NAME$,Cursor übernimmt die Textlänge automatisch und kann bis zu 1024 Zeichen darstellen. Die bisherige ARRAY-Variante mit expliziter Länge bleibt erhalten. Der letzte Parameter ist die nullbasierte Cursorposition zwischen 0 und LEN(NAME$), die native Textansicht zeichnet den Cursor und folgt ihm. Die Eingabelogik und Bewegung definiert der App-Programmierer; ein eigenständiges Eingabefeld-Widget mit eigener Ereignislogik ist eine spätere Erweiterung.

Die APP wird nicht durch JavaScript in HTML-Elementen nachgebildet. Der Browser übersetzt die Quelle und startet einen zweiten Hack+-Gast. Der entsprechende ROM-Code verarbeitet die Ereignisse, verwaltet die APP-Zustandsbank und rendert die native TEXT- bzw. RGB332-Oberfläche. F1 verändert lediglich den Darstellungsmodus. Die Testvorschau verändert weder den Quelltext im Haupteditor noch dessen AtlasFS-Abbild.

Alternativ liegt TEXTIN.ATX bereits kompiliert auf APPS31.IMG. Nach Verlassen des Editors startet RUN TEXTIN.ATX im TEXT-Modus oder RUNGUI TEXTIN.ATX im Grafikmodus. Im Editor kannst du TEXTIN.BAS ändern, erneut testen, per ATX herunterladen exportieren oder eine neue Abbild-Kopie erstellen. Das Quellprogramm kannst du auch auf dem PC übersetzen:

```sh
python3 sdk/atlas_basic.py --app examples/TEXTIN.BAS TEXTIN.ATX3
```

148 frühere Programme erzeugen weiterhin exakt denselben Code. 41 neue gültige Quellprogramme, 14 ungültige Fälle, 68 Ereignisse im nativen Hack-Interpreter und im isolierten CPU-RTL wurden unabhängig geprüft. Der Gast-ROM bleibt unverändert. Der vollständige native System-RTL-Test mit 63.677.573 Prüfungen hat auch den Moduswechsel und die Cursorposition verifiziert. Kein neuer nativer Quelltextcompiler, keine physische FPGA-Abnahme.

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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

<!-- PAGE -->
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


<!-- PAGE -->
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

<!-- PAGE -->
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

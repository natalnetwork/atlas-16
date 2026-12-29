# Atlas BASIC
## Programmierhandbuch · App-Dialekt 0.4 und nativer Interpreter

ATLAS 16 / Hack+

Entwicklungsedition zum SDK 0.11 · Dezember 2026

Dieses Handbuch beschreibt den tatsächlich implementierten BASIC-Dialekt für eigene Atlas16-Anwendungen, die neue native Editor-Ausgabe und den numerischen Quelltextinterpreter. Es ist ein technischer Nachtrag zum umfangreichen Atlas16-Systembuch, kein Ersatz für dessen PDF.

**Zwei Wege, ein Computer.** Der App-Compiler erstellt ATX3-Programme auf dem PC. Sie nutzen die im Gast-ROM implementierten Bedienelemente in TEXT, GUI oder beiden Modi. Der native BASIC-Befehl interpretiert direkt auf der Hack+-CPU kleine Quelldateien mit Ganzzahlen, Zählschleifen und Textliteralen. Beide Wege sind bewusst beschränkt; sie sind nicht mit vollständigem GFA BASIC gleichzusetzen.

**Abnahmestand:** Der PC-Crosscompiler, die Gast-CPU, die native Widget-Schicht und der PC-Quelltextexport wurden funktional beziehungsweise im CPU-RTL geprüft. Weder der PC-Runtime-Test noch der CPU-RTL-Test ersetzen die Abnahme des vollständigen DE10-Nano-Aufbaus.

<!-- PAGE -->
## 1. Das erste eigene Programm

Entpacke SDK 0.11 in ein neues Verzeichnis. Öffne Atlas16-Native-Editor-Runtime-0.17.html im Browser und drücke Start. Das schreibgeschützte APPS11.IMG ist eingebettet.

Gib in der AtlasOS-Konsole nacheinander MOUNT, FONT ATLAS.FNT und NEW MEIN.BAS ein. Der native Editor erkennt die Erweiterung, verwendet die konfigurierten BASIC-Farben und rückt nach DRAW, IF und FOR automatisch ein. Klicke in den Bildschirm, um zu schreiben.

```basic
APP TEXT
DRAW TEXT
  LABEL 0,0,"Hallo Atlas16"
ENDDRAW
```

Mit OPEN COUNT.BAS öffnest du eine vorhandene Quelldatei aus dem eingebundenen AtlasFS-Abbild als editierbare Kopie. Die Erweiterung wählt automatisch das Profil. Mit OPEN CALC.BAS erhältst du eine App-Quelle, die du ändern, exportieren und erneut kompilieren kannst. Der Editor ist noch kein natives beschreibbares Dateisystem. Klicke auf „Quelltext exportieren“, um eine PC-Datei atlas-edit.bas herunterzuladen. Der aktuelle Gastpuffer bleibt dabei erhalten. Benenne die heruntergeladene Kopie bei Bedarf in MEIN.BAS um. F1 wechselt die Ansicht, ESC schließt den ungespeicherten Puffer.

Wechsle im Terminal des PCs in das entpackte SDK-Verzeichnis. Die folgende erste Zeile übersetzt den Quelltext in Bytecode; die zweite packt ein neues, lesbares AtlasFS-Abbild. Existierende Ausgabedateien werden nicht überschrieben.

```bash
python3 sdk/atlas_basic.py --app MEIN.BAS MEIN.ATX3
python3 sdk/atlasfs.py pack MEIN.IMG MEIN.ATX=MEIN.ATX3
```

Wähle MEIN.IMG im Browser, drücke Start und gib MOUNT sowie RUN MEIN.ATX ein. Erwartet: „Hallo Atlas16“ an Position 0,0. ESC kehrt zur Konsole zurück. Auf Windows lautet der Python-Befehl gegebenenfalls py -3 statt python3.

**Wichtig:** Das Bild ist nur lesbar. Die neue Datei auf dem PC entsteht ausschließlich durch bewussten Export, Pack-Befehl oder Abbild-Kopie. Zum mitgelieferten Abbild zurück: APPS11 laden.

<!-- PAGE -->
## 2. Grammatik und Daten

Jedes App-Programm beginnt mit APP TEXT, APP GUI oder APP BOTH. DIM legt persistente Variablen und feste Arrays an. Darauf folgen optionale, eindeutige ON-Blöcke und die erforderlichen DRAW-Blöcke. TEXT-Apps benötigen DRAW TEXT; GUI-Apps DRAW GUI; BOTH benötigt beide.

```text
program = APP profile, { dim }, { on-section },
          draw-section, [draw-section];
profile = TEXT | GUI | BOTH;
dim = DIM name, ["(", decimal, ")"];
on-section = ON (START|KEY|ACTION|MODE), block, ENDON;
draw-section = DRAW (TEXT|GUI), block, ENDDRAW;
block = { assignment | if | while | for | widget };
assignment = [LET], name, ["(", expression, ")"],
             "=", expression;
```

Schlüsselwörter und Namen sind ASCII und unabhängig von Groß- und Kleinschreibung. Namen beginnen mit einem Buchstaben und sind höchstens 32 Zeichen lang; danach Buchstaben, Ziffern oder Unterstrich. Reservierte Wörter sind keine Variablennamen. Ein Statement pro Zeile. Kommentare beginnen am Zeilenanfang mit REM oder Apostroph. Leerzeilen sind zulässig; keine Zeilennummern oder Inline-Kommentare.

```basic
DIM X
DIM A(8)
X=7
A(0)=65
A(1)=66
```

Alle Variablen und Arrayelemente sind 16-Bit-Wörter, beim START null. Numerische Literale sind 0 bis 65535; vorzeichenbehaftete Darstellung -32768 bis 32767. Zuweisung und Arithmetik arbeiten modulo 65536. Arrays besitzen feste 1 bis 1024 Wörter, die Indizes beginnen bei 0. Jeder Zugriff und jede Pufferlänge wird geprüft. Ein ungültiger Zugriff bricht das Ereignis ab, auch wenn die Adresse zufällig zu einer anderen Variablen gehört.

Zeichenpuffer sind Arrays aus Wortwerten. LABELBUF oder TEXTVIEW lesen daraus eine begrenzte Länge. Stringliterale sind in Anführungszeichen eingeschlossen; doppelte Anführungszeichen werden verdoppelt. Sie enthalten druckbares ASCII, keine variablenlangen Stringobjekte.

<!-- PAGE -->
## 3. Ausdrücke und Vergleiche

```text
condition = expression, [("="|"<>"|"<"|"<="|">"|">="),
                         expression];
expression = xor-expression, { OR xor-expression };
xor-expression = and-expression, { XOR and-expression };
and-expression = sum, { AND sum };
sum = product, { ("+" | "-"), product };
product = factor, { ("*" | "/"), factor };
factor = decimal | scalar | array "(" expression ")" |
         constant | query "()" | "-" factor |
         NOT factor | "(" expression ")";
```

Rangfolge, von hoch nach niedrig: Klammern, unäres Minus und NOT, * und /, + und -, AND, XOR, OR. Gleichrangige Binäroperatoren sind linksassoziativ. Vergleiche stehen in Bedingungen auf oberster Ebene, nicht mitten in der Arithmetik. Die Ordnungsrelation ist vorzeichenbehaftet; Gleichheit vergleicht die Wortwerte. Wahrheit ist null oder ungleich null. TRUE = 65535, FALSE = 0. AND, XOR, OR, NOT sind bitweise, nicht kurzschließend.

```text
1+12/3*2  = 9
9/-2      = -4
20/3/2    = 3
65535+1  = 0
-32768/-1 = -32768   (16-Bit-Überlauf)
```

Die App-Ganzzahldivision schneidet gegen null ab. Der PC-Compiler erzeugt eine gemeinsame 16-Runden-Divisionsroutine in ATX3. Bei null als Divisor bricht das laufende App-Ereignis mit APP_MEMORY ab. Das ist der bestehende kontrollierte VM-Fehler, kein Zugriff außerhalb der App. Der numerische native BASIC-Interpreter hat selbstständig eine entsprechende Division in der ROM; er meldet Fehler 8.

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

Seit SDK 0.10 unterstützt auch der native Quelltextinterpreter FOR/TO/STEP und NEXT A. Im nativen Modus sind nur einzelne Variablennamen A bis Z möglich; eine DIM-Deklaration ist dort nicht erforderlich.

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

TEXTVIEW zeigt entweder ein Literal (x,y,w,h,"Text",Cursor) oder einen Arraypuffer (x,y,w,h,Array,Länge,Cursor). Die Cursorposition ist ein nullbasierter Index und darf auch am Textende liegen. Die native Komponente kann Zeilenumbrüche anzeigen; nur LF (10) und druckbares ASCII sind zulässig.

```basic
TEXTVIEW 12,60,500,200,"Hallo",3
BUTTON 12,12,80,30,1,"OK"
```

BUTTON verwendet x,y,w,h, eine eindeutige Aktions-ID ungleich null und ein Literal. Nur in DRAW GUI. Maximal 32 Widget-Datensätze pro Frame, höchstens eine TEXTVIEW. LABEL und BUTTON-Literal maximal 80 Zeichen, TEXTVIEW maximal 1024. Rechtecke sind halboffen und müssen vollständig in den jeweiligen Ausgabebereich passen.

Der mitgelieferte CALC.BAS zeigt 9 geteilt durch N. Die Startschleife addiert 5+3+1; N beginnt bei 3. Plus erhöht N bis 16, Minus reduziert es bis 1. Die GUI-Tasten und die Tastatur ändern dieselben persistenten Werte. RUN CALC.ATX und F1 genügen für den ersten Test.

<!-- PAGE -->
## 7. Der native numerische BASIC-Interpreter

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

Native Syntax: [LET] A=Ausdruck, PRINT Ausdruck oder PRINT "Text", EXIT Ausdruck; IF Bedingung THEN / ELSE / ENDIF; WHILE Bedingung / WEND; FOR A=Ausdruck TO Ausdruck [STEP Ausdruck] / NEXT A; REM oder Apostroph. A bis Z, Variablen vor Benutzung zuweisen. Zahlen, unäres Minus, Klammern, +, -, *, /; Vergleich =, <>, <, <=, >, >=. Signed 16 Bit. Textliterale sind keine veränderlichen Strings. Der native Interpreter läuft im TEXT-Modus; APP-Syntax bleibt ein PC-Compiler-Merkmal. DIVDEMO.BAS und DIVZERO.BAS demonstrieren Division und atomare Fehlerbehandlung.

Die korrigierte Auspackroutine bewahrt die Quelldaten auch oberhalb von 770 Bytes. BASIC LONG.BAS demonstriert einen 2011-Byte-Quelltext mit den erwarteten Werten 42 und BASIC OK 42.

Grenzen: 2048 ASCII-Zeichen, höchstens 256 Zeilen, 128 Zeichen pro Zeile, 32 offene Blöcke, 2048 erreichte Zeilen, 64 Ausgabeoperationen (Zahl oder Textliteral). Ein Fehler schließt das Programm mit einer Zeilennummer ab. Status 2 = Syntax/Länge, 3 = Literalenbereich, 4 = undefinierte Variable, 5 = Ausdrucksstack, 6 = Kapazität, 7 = Laufbudget, 8 = Division durch null, 9 = STEP 0. Der normale Abschluss meldet BASIC OK und den Rückgabewert.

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

Noch nicht Bestandteil des Dialekts: dynamische Strings, Funktionen/Subroutinen, beliebige GOTO-Sprünge, Dateischreib-API, native App-Kompilierung, vollständig native BASIC-APP-Syntax. BASIC App 0.4 ist eine dokumentierte eigene Sprache mit festen Grenzen, kein vollständiger Nachbau von GFA BASIC. OPEN akzeptiert maximal 1024 Bytes pro Dokument, druckbares ASCII, LF oder CRLF (normalisiert zu LF). Einzelnes CR, Tabulator und andere Steuerzeichen werden abgewiesen. Die Ursprungsdatei bleibt unverändert. Der technische Stand ist im Repository und in der SDK-Testcheckliste nachvollziehbar.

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
python3 sdk/atlasfs.py copy APPS11.IMG MEIN.IMG MEIN.BAS=MEIN.BAS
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

Ausgabe: 5, 3, 1, Er sagt: "Hallo!". Werte sind signed 16-Bit (-32768 bis 32767). Eine gedoppelte Anführung im Literal ergibt ein einzelnes Anführungszeichen. PRINT "" gibt eine leere Zeile aus. ASCII 32 bis 126; kein Tab innerhalb des Literals. Maximal 128 Zeichen je Quellzeile und 64 Ausgabeoperationen, einschließlich Text und leerer Zeilen. Keine dynamischen Stringvariablen oder TEXT/GUI-APP-Syntax im nativen Interpreter.

**Was der Prozessor tatsächlich tut:** Vor jeder Ausführung legt der Interpreter strukturierte FOR- und NEXT-Datensätze mit gegenseitigen Sprungzielen an. Der erreichte FOR schreibt Endwert und Schrittweite in den zugehörigen NEXT-Datensatz. Dadurch bleibt z.B. STEP S auch dann unverändert, wenn der Schleifenrumpf S verändert. Beim NEXT gelangen Kandidat und Endwert in einen vorzeichenrichtigen Vergleich; nur ein gültiger Kandidat wird in A gespeichert.

Zahlen und Text werden in einer gemeinsamen 64-Elemente-Ausgabeliste gepuffert. Ein Tag 0 steht für eine Zahl; andere Tags kennzeichnen einen geprüften Bereich im unveränderten Quelltext. Erst ein erfolgreicher Programmabschluss gibt die Liste zur Darstellung an AtlasOS frei. FORZERO.BAS und STRBAD.BAS demonstrieren, dass vor einem Fehler kein gepufferter Text veröffentlicht wird.

SDK 0.11: ROM 32728 Wörter (40 frei), BASIC-Sprachumfang unverändert gegenüber SDK 0.10; AtlasWriter hinzugefügt. Quelltextausführung und gepufferte Ausgabe wurden mit tatsächlichem CPU-RTL geprüft, die Bildschirmdarstellung im funktionalen Gast; die physische Abnahme steht aus. FORDEMO.BAS, LITERAL.BAS und die Fehlerfälle sind im SDK enthalten.

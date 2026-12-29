# Atlas BASIC App 0.11 — Sprachreferenz (SDK 0.32)

Diese Referenz beschreibt den tatsächlich unterstützten **APP-Dialekt**
der PC-Crosscompiler (Python und Offline-Browser). Das Kommando BASIC
in AtlasOS verwendet einen separaten nativen Quelltextinterpreter für
Konsolenprogramme. Die APP-Syntax ist bewusst GFA-inspiriert, aber weder
vollständiges GFA BASIC noch ein nativer APP-Quelltextcompiler.
Die ausgegebenen ATX3-Dateien laufen im nativen Hack+-Gast.

## Aufbau und Zeichen

Erste Nicht-Kommentarzeile: APP TEXT, APP GUI oder APP BOTH.
DIM-Deklarationen folgen vor den Ereignis- und Zeichenblöcken.
Namen und Schlüsselwörter sind ASCII und nicht case-sensitiv: A..Z,
danach A..Z, 0..9 oder Unterstrich, bis zu 32 Zeichen; Suffix $ für
Strings. Reservierte Namen sind unzulässig; bare VAL/STR$/RIGHT$/MID$/UCASE$/LCASE$
bleiben von neuen Aufrufen unterscheidbar. Zahlen sind Dezimalwörter
0..65535; negatives Vorzeichen ist ein unärer Operator. Eine Anweisung
pro Zeile, Leerzeilen, Leerzeichen und Tabulatoren, vollständige
Kommentarzeilen REM oder Apostroph. Ein Anführungszeichen in einem
Stringliteral wird durch zwei Anführungszeichen dargestellt.

## Grammatik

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

## Zahlen, Speicher und Strings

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

## Ereignisse, Darstellung und ROM-Dienste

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

## Entwickeln und testen

SDK 0.30: Atlas16-Desktop-Runtime-0.36.html öffnen und Start drücken.
OPEN GREET.BAS, MATCH.BAS, NUMFIELD.BAS, LINEEDIT.BAS, TEXTIN.BAS oder COUNTER.BAS; APP testen
(TEXT) oder APP testen (GUI). F1 in BOTH wechselt nur die Darstellung.
Für eigene Quelle NEW NAME.BAS, Programm eingeben, im gleichen
Editor testen. Der Browser kompiliert zu ATX3, startet einen zweiten
unabhängigen nativen Gast mit unverändertem ROM, zeigt echte native
Textzellen/RGB332-Frames. ATX herunterladen oder neue Abbild-Kopie,
niemals automatisch vorhandene Dateien überschreiben. Abbruch lässt
den Haupteditor und das Originalabbild unangetastet.

CLI: python3 sdk/atlas_basic.py --app NAME.BAS NAME.ATX3.
ATX3-Datei in eine separate AtlasFS-Kopie packen und RUN NAME.ATX
oder RUNGUI NAME.ATX. Konsolen-BASIC ist ein anderer Ausführungspfad.

Compilerfehler enthalten die Quellzeile, Ereignisfehler native
VM-Kategorien (APP_STACK 3, APP_PC 4, APP_BUDGET 5, APP_MEMORY 6,
APP_UI 7, APP_MODE 8, APP_EVENT 9), keine Quellzeilennummern.
Der Browser meldet native APP ERROR 68 getrennt vom normalen
APP CLOSED 69. Physische DE10-Nano-Abnahme und ein nativer
APP-Quelltextcompiler bleiben getrennte Entwicklungsschritte.

## ASCII-Groß-/Kleinschreibung

`Z$=UCASE$(A$)` und `Z$=LCASE$(A$)` konvertieren ASCII a–z
bzw. A–Z. Eine vollständige deklarierte Variable oder ein Literal
ist zulässig, auch wenn sie mit dem Ziel identisch ist. Ziffern,
Leerzeichen, Satzzeichen und alle Zeichen außerhalb des jeweiligen
ASCII-Alphabets bleiben unverändert. Kein Unicode- oder Sprachregelwerk.
Die Zielkapazität (1 bis 1024) wird vor dem Kopieren geprüft; eine
Überschreitung führt zu APP_MEMORY und verwirft den gesamten Event.
Keine Verkettung oder Verschachtelung mit anderen Stringfunktionen.
Diese Funktionen gehören zunächst nur zum APP-Crosscompiler, nicht
zum nativen Batch-Interpreter.

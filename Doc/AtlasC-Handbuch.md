# Atlas C – Programmieren von Anfang an
### Ein eigenständiges Lehrbuch zum Atlas16

**Autor:** Sebastian Schwiebert

**Technische Fortschreibung:** ChatGPT, OpenAI

**Entwicklungsedition:** Atlas C 0.10 · SDK 0.32 · Dezember 2026

Von der ersten Textausgabe bis zum selbst verstandenen Systemaufruf.

- Schritt-für-Schritt-Einstieg ohne vorausgesetzte Programmierkenntnisse.
- Praktische Programme auf dem Atlas16-Emulator.
- Einblicke in die 16-Bit-Architektur, das Betriebssystem und den Compiler.

> Dies ist die achte M11-Entwicklungsedition. Atlas C ist ein bewusst kleiner C89-inspirierter Dialekt. Kompiliert wird auf dem PC, ausgeführt wird auf der emulierten Hack+-CPU. Die endgültige FPGA-Abnahme, native C-Entwicklungsumgebung und Desktop-Apps folgen.

# Vorwort

C entstand als Sprache für systemnahe Software. Ein C-Programm kann einen einzelnen Wert berechnen, einen Text ausgeben oder später ein komplettes Anwendungsprogramm bilden. In diesem Buch bauen wir genau dieses Verständnis auf. Ausgangspunkt ist der Atlas16 und seine von Nand2Tetris inspirierte Hack+-Architektur.

Im [Systemhandbuch](Atlas16-Lehrbuch.pdf) wird erklärt, wie aus Gattern, Registern, Speicher und Bussen ein Computer entsteht. [Atlas BASIC](AtlasBASIC-Handbuch.pdf) ist ein eigenständiger Einstieg in eine weitere Sprache des Computers. Dieses Buch setzt weder das eine noch das andere voraus.

Der erste C-Compiler erzeugt ATX2-Programme. Diese Sprache und das benutzte ROM-System bleiben bewusst begrenzt: Der Compiler ist noch kein vollständiges ANSI C, kennt keine Standardbibliothek und implementiert derzeit keine C-GUI. Die Beispiele funktionieren im PC-Emulator; nicht für einen Hardwaretest auf den FPGA übertragen.

# Inhaltsverzeichnis

- [Lektion 1 – Das erste Programm](#lektion-1--das-erste-programm)
- [Lektion 2 – Zahlen und Zuweisungen](#lektion-2--zahlen-und-zuweisungen)
- [Lektion 3 – Entscheidungen und Schleifen](#lektion-3--entscheidungen-und-schleifen)
- [Lektion 4 – 16 Bits und bitweise Operationen](#lektion-4--16-bits-und-bitweise-operationen)
- [Lektion 5 – Die Schnittstelle zum Betriebssystem](#lektion-5--die-schnittstelle-zum-betriebssystem)
- [Lektion 6 – Aus dem Quelltext wird ein Programm](#lektion-6--aus-dem-quelltext-wird-ein-programm)
- [Lektion 7 – Felder und Indizes](#lektion-7--felder-und-indizes)
- [Lektion 8 – Eigene Funktionen](#lektion-8--eigene-funktionen)
- [Lektion 9 – Vorzeitige Funktionsrückgaben](#lektion-9--vorzeitige-funktionsrückgaben)
- [Lektion 10 – Eine Funktion für mehrere Aufrufe](#lektion-10--eine-funktion-für-mehrere-aufrufe)
- [Lektion 11 – Rücksprünge mit weniger Takten](#lektion-11--rücksprünge-mit-weniger-takten)
- [Sprachreferenz und Grenzen](#sprachreferenz-und-grenzen)

# Lektion 1 – Das erste Programm

Ein Programm besteht aus Anweisungen. Wirklich ausgeführt werden am Ende nur die Maschinenbefehle des Prozessors. C ist eine Hochsprache, in der wir die Aufgabe in lesbaren Anweisungen beschreiben.

Entpacke den Atlas-C-Entwicklungsbausatz 0.10. Öffne START-ATLAS-C.html in deinem Browser und drücke Start. C10.IMG ist bereits eingebaut. Das ist eine neue Kopie des SDK32-Datenträgers mit zehn C-Beispielen. Kein Originaldatenträger wird verändert.

An der Eingabeaufforderung ATLAS> gib ein:

```text
RUN CHELLO.ATX
```

Der Rechner zeigt Hello Atlas16! und die erfolgreiche ATX-Ausführung. Die Quelldatei [CHELLO.c](../Software/sdk/CHELLO.c) sieht so aus:

```c
#include "atlasos.h"

int main(void) {
    atlasos_print_text("Hello Atlas16!\n");
    return 0;
}
```

| Teil | Bedeutung |
|---|---|
| #include "atlasos.h" | Vereinbarung über die verfügbaren AtlasOS-Aufrufe. |
| int main(void) | Startfunktion ohne Argumente, Ergebnis ist eine 16-Bit-Zahl. |
| { } | Begrenzen einen zusammengehörigen Anweisungsblock. |
| atlasos_print_text(...) | Gibt den Text zwischen geraden Anführungszeichen aus. |
| \n | Erzeugt ein Zeilenende. Keine zusätzliche Zeile ohne dieses Zeichen. |
| ; | Beendet die Anweisung. |
| return 0; | Programm endet erfolgreich mit dem Ergebniswort 0. |

**Übung:** Ändere den Text in „Guten Morgen!“ (nur ASCII-Zeichen im C-Programm), kompiliere analog zu Lektion 6 und führe die neue ATX-Datei aus.

**Lösung:** Die Zeile lautet `atlasos_print_text("Guten Morgen!\n");`.

# Lektion 2 – Zahlen und Zuweisungen

Eine Variable ist ein Name für einen veränderlichen Wert. In C geben wir den Typ an. Atlas C 0.10 erlaubt skalare 16-Bit-Wörter – also einzelne Zahlen – sowie kleine Felder aus solchen Wörtern. Sie werden vor den Anweisungen deklariert und initialisiert.

```c
#include "atlasos.h"

int main(void) {
    int a = 12;
    int b = 30;
    int result = 0;
    result = a + b;
    atlasos_print_int(result);
    return result;
}
```

Die Ausgabe ist 42. AtlasOS erhält ebenfalls das Ergebniswort 42. Die Anweisung `result = a + b;` liest zuerst beide Werte, addiert sie und speichert die Summe unter result. Dabei wird kein neuer Speicherbereich belegt; wir verwenden denselben bereits angelegten Variablenplatz.

```mermaid
flowchart LR
 A["a = 12"] --> X["Addition"]
 B["b = 30"] --> X
 X --> R["result = 42"]
 R --> O["Dezimal ausgeben"]
```

Mit `a += 2;` schreibst du kürzer `a = a + 2;`. Die Anweisung `a++;` beziehungsweise `++a;` erhöht den Wert um eins; beide sind hier gleichwertig, weil sie nicht als Teil eines Ausdrucks zulässig sind. Entsprechend verringern -- und -=.

Wichtig: `=` speichert, `==` vergleicht. In einem Ausdruck ist `a == b` genau 1, wenn gleich, sonst 0. Die Compilerentwicklung unterstützt noch kein `int a; a = ...;` ohne vorangegangene Initialisierung und keinen Zuweisungsausdruck.

**Übung:** Ändere result nach der Addition mit `result -= 10;` und gib erst dann aus. **Lösung:** 32.

# Lektion 3 – Entscheidungen und Schleifen

Eine Bedingung entscheidet, ob etwas geschieht. In C ist eine Zahl ungleich Null wahr, Null falsch. Innerhalb von geschweiften Klammern liegen alle Anweisungen, die davon abhängen.

```c
if (a == 12) {
    atlasos_print_text("Ja\n");
} else {
    atlasos_print_text("Nein\n");
}
```

Die for-Schleife lässt einen bestimmten Vorgang wiederholt ausführen. In `for (i = 1; i <= 5; i++)` wird zunächst i auf 1 gesetzt, dann vor jeder Runde geprüft, danach i um eins erhöht. Die Variable muss schon vor dem Schleifenkopf deklariert sein.

```mermaid
flowchart TD
 A["i = 1"] --> B{"i <= 5?"}
 B -->|Ja| C["Inhalt, dann i++"]
 C --> B
 B -->|Nein| E["Weiter"]
```

Mit break verlässt du die innerste Schleife; continue überspringt den Rest der aktuellen Runde. Bei for geht es beim Erhöhungsschritt weiter, bei while bei der Bedingung. Das folgende vollständige Programm [CSUM.c](../Software/sdk/CSUM.c) ist im Datenträger C10.IMG enthalten.

```c
#include "atlasos.h"

int main(void) {
    int i = 0;
    int sum = 0;
    for (i = 1; i <= 5; i++) {
        if (i == 3) {
            continue;
        }
        sum += i;
    }
    atlasos_print_text("Summe ohne 3:\n");
    atlasos_print_int(sum);
    return 42;
}
```

`RUN CSUM.ATX` zeigt die Summe 12 (1+2+4+5) und das Ergebniswort 42. Bei i=3 durchläuft die CPU zwar den Schleifentest, führt aber die Addition nicht aus.

**Übung:** Ersetze continue durch break. **Lösung:** Die Schleife endet bereits bei i=3, Summe 3.

# Lektion 4 – 16 Bits und bitweise Operationen

Der Atlas16 arbeitet mit Wörtern aus 16 Bits. Ein Bit ist entweder 0 oder 1. So entstehen 65536 verschiedene Bitmuster. Die Zahl 1 ist beispielsweise 0000000000000001, die Zahl 4 ist 0000000000000100.

Ein unsigned int interpretiert die Wörter als 0 bis 65535. Ein int interpretiert bei vorzeichenbehafteten Vergleichen und Ausgaben das oberste Bit als Vorzeichen: -32768 bis 32767. Das Bitmuster bleibt identisch. Atlas C 0.10 nutzt modularen Wortüberlauf, bewusst anders als das vollständige ISO C bei vorzeichenbehaftetem Überlauf.

| Zeichen | Operation | Beispiel |
|---|---|---|
| & | UND, Bit in beiden gesetzt | 5 & 4 = 4 |
| \| | ODER, mindestens eines gesetzt | 5 ODER 2 = 7 |
| ^ | XOR, genau eines gesetzt | 5 ^ 4 = 1 |
| ~ | alle Bits umkehren | ~0 = 65535 |
| && | logisches UND, zweiter Ausdruck nur falls nötig | 2 && 7 = 1 |
| \|\| | logisches ODER, zweiter Ausdruck nur falls nötig | 0 ODER 7 = 1 |
| ! | logische Negation | !0 = 1 |

Ein typisches systemnahes Muster ist ein Statuswort mit mehreren unabhängig gesetzten Bits. Wir können eins einschalten oder ausschalten, ohne die anderen Werte zu verändern. In [CBITS.c](../Software/sdk/CBITS.c) dienen die Bits als Übungsdaten, nicht als Zugriff auf ein echtes Geräte-Register.

```c
#include "atlasos.h"

int main(void) {
    unsigned int flags = 0;
    flags |= 0x0004U;
    flags |= 0x0001U;
    if ((flags & 0x0004U) != 0 && (flags & 0x0002U) == 0) {
        atlasos_print_text("Bit 2 gesetzt, Bit 1 frei.\n");
    }
    flags &= ~0x0004U;
    atlasos_print_word(flags);
    return (flags == 1);
}
```

Nach dem Setzen von Bit 2 und Bit 0 enthält flags 5. Der UND-Test sieht Bit 2; Bit 1 fehlt. Nach dem Löschen von Bit 2 bleibt 1. Der Rückgabewert ist ebenfalls 1. Die U-Suffixe legen die ausdrücklich vorzeichenlose Interpretation fest.

**Übung:** Setze zusätzlich Bit 1. **Lösung:** `flags |= 0x0002U;`. Der Bedingungsblock wird nicht ausgeführt; nach Löschen von Bit 2 bleibt 3.

## Multiplizieren und Bits verschieben

**Aufgabe:** Aus Zeilen- und Spaltennummer die Position in einem linearen
Speicher berechnen. Stell dir vor, jede Zeile eines Textfelds enthält 16
Plätze. Die erste Position hat Nummer 0. Zeile 10 beginnt bei 160;
Spalte 5 liegt folglich an Position 165. Das ist zunächst nur eine
Rechnung mit Zahlen, kein Zugriff auf den Grafikspeicher.

**Syntax und Parameter:** `a * b`, `a << b`, `a >> b`. Beide
Operanden sind 16-Bit-Werte. Bei den Verschiebungen gibt b an, um wie
viele Bitpositionen verschoben wird. `*=`, `<<=`, `>>=` weisen
das Ergebnis derselben Variablen wieder zu.

| Ausdruck | Ergebnis | Warum? |
|---|---:|---|
| 10 * 16 | 160 | zehn Zeilen mit je 16 Plätzen |
| 1U << 7 | 128 | Bit 7 der Maske setzen |
| 128U >> 3 | 16 | drei Stellen nach rechts, links Nullen |
| 32768 >> 4 | -2048 | signed: Vorzeichenbit bleibt erhalten |
| 32768U >> 4 | 2048 | unsigned: links Nullen |

**Ergebnis und Grenzen:** Atlas C speichert das Produkt modulo 65536.
Verschiebungen von 0 bis 15 sind normal; ab 16 entsteht bei links und
unsigned rechts Null, bei signed rechts nur das Vorzeichen (0 oder
-1). Auch eine negative Anzahl wird als großes 16-Bit-Wort behandelt.
Das ist eine definierte Atlas-Regel und kein portables ISO C.

**Beispiel:** `RUN CMATH.ATX`. Den kompletten Quelltext findest du als
[CMATH.c](../Software/sdk/CMATH.c).

```c
#include "atlasos.h"

int main(void) {
    unsigned int pitch = 16U;
    unsigned int row = 10U;
    unsigned int col = 5U;
    unsigned int offset = row * pitch + col;
    unsigned int mask = 1U << 7;
    int signed_word = 32768;

    atlasos_print_text("Offset: ");
    atlasos_print_word(offset);
    atlasos_print_text("Maske: ");
    atlasos_print_word(mask);
    atlasos_print_text("Signed: ");
    atlasos_print_int(signed_word >> 4);
    return offset;
}
```

Die Ausgabe lautet Offset: 165, Maske: 128, Signed: -2048; das
Rückgabewort ist 165.

**Versuch:** Verdopple pitch auf 32; der Offset muss 325 werden.
Ändere die Maske in 1U << 3; sie hat nun den Wert 8.

**Unter der Haube:** Hack+ erhält keinen neuen Multiplikationsbefehl.
Der Compiler zerlegt das Produkt in 16 bedingte Additionen. Bei
jedem Durchgang wird der erste Faktor verdoppelt, während eine Maske
das nächste Bit des zweiten Faktors auswählt. Nach dem höchsten Bit
wird die Maske Null und die Schleife endet.

```mermaid
flowchart TD
 A["Faktoren und Maske 1"] --> B{"Bit im zweiten Faktor gesetzt?"}
 B -->|Ja| C["Ersten Faktor zum Ergebnis addieren"]
 B -->|Nein| D["Faktor und Maske verdoppeln"]
 C --> D
 D --> E{"Maske gleich 0?"}
 E -->|Nein| B
 E -->|Ja| F["16-Bit-Produkt"]
```

Beide Operanden werden zuerst auf dem Stapel berechnet. Erst dann nutzt
der generierte Code vier eigene Speicherwörter. So kann eine
Multiplikation innerhalb eines anderen Ausdrucks dieselben Wörter
wiederverwenden, ohne fremde Variablen zu überschreiben. Programme mit
diesen Operationen ohne Division oder Rest haben maximal 57 eigene Variablen. Das Laufzeitlimit
bleibt 4096 ATX-Schritte: viele Produkte in einer Schleife können es
erreichen. Bei einem Fehler wird kein Teilergebnis veröffentlicht.

## Ganze Zahlen teilen

Bei 100 Disketten und sieben Disketten pro Schacht ergeben sich
14 volle Schächte mit zwei übrigen Disketten. Der Operator / ergibt
den ganzzahligen Quotienten, % den Rest. Der Rest ist kein Prozentwert.

```c
#include "atlasos.h"
int main(void) {
    int total=100;
    int group=7;
    int quotient=total/group;
    int remainder=total%group;
    atlasos_print_text("Gruppen: ");
    atlasos_print_int(quotient);
    atlasos_print_text("Rest: ");
    atlasos_print_int(remainder);
    return remainder;
}
```

Starte `RUN CDIV.ATX`. Die Ausgabe lautet Gruppen: 14 und Rest: 2.
Das Programm liefert das Abschlusswort 2. Ändere group auf 9, kompiliere
erneut und erwarte 11 Gruppen und 1 Rest.

| Ausdruck | Ergebnis | Erklärung |
|---|---:|---|
| 7 / 3 | 2 | Der Bruchteil wird abgeschnitten |
| 7 % 3 | 1 | Eine Einheit bleibt übrig |
| -7 / 3 | -2 | Abschneiden erfolgt zur Null hin |
| -7 % 3 | -1 | Rest hat das Vorzeichen des Dividenden |
| 65535U / 2 | 32767 | Vorzeichenloser 16-Bit-Wert |

Mit `a /= 3;` ersetzt du a durch den Quotienten. Mit `a %= 3;`
speicherst du den Rest. Ist mindestens ein Operand unsigned, rechnet
der Compiler mit vorzeichenlosen Wörtern. Beispiel: -7 / 3U behandelt
das Bitmuster von -7 als 65529, also Ergebnis 21843. Verwende deshalb
vergleichbare Typen. Der Sonderfall -32768 / -1 ergibt erneut -32768
als Wort 0x8000, da das positive Ergebnis 32768 nicht als signed int
darstellbar ist; das ist eine definierte Atlas-Regel.

## Wie die CPU dividiert

Wir benötigen keinen neuen Hardwarebefehl. Die Division ähnelt dem
schriftlichen Dividieren im Dezimalsystem, nur mit den Ziffern 0 und 1.
Betrachte 13 (1101 binär) geteilt durch 3:

| Nächstes Bit | Rest vor Abzug | Rest nach Abzug | Quotientenbits |
|---:|---:|---:|---|
| 1 | 1 | 1 | 0 |
| 1 | 3 | 0 | 01 |
| 0 | 0 | 0 | 010 |
| 1 | 1 | 1 | 0100 |

Quotient 4, Rest 1. Im Atlas werden alle 16 Bits so verarbeitet,
einschließlich führender Nullen. Der Zwischenrest wird verdoppelt
und das nächste Bit addiert. Ist der Rest mindestens so groß wie
der Divisor, ziehen wir diesen ab und setzen das nächste Quotientenbit.

```mermaid
flowchart TD
 A["R=0, Q=0, Eingabewort"] --> B["Nächstes Bit: R=2R+Bit; Q=2Q"]
 B --> C{"R mindestens Divisor?"}
 C -->|Ja| D["R=R-Divisor; Q=Q+1"]
 C -->|Nein| E{"16 Bits verarbeitet?"}
 D --> E
 E -->|Nein| B
 E -->|Ja| F["Q oder R; Vorzeichen herstellen"]
```

Sechs temporäre RAM-Wörter speichern die Operanden, Rest, Quotient,
Schleifenmaske und Vorzeichen. Vor jeder neuen Runde sind höchstens
15 Eingabebits verarbeitet, daher ist der Rest höchstens 32767.
Verdoppeln und Addieren eines Bits passt somit sicher in 16 Bits.
Bei signed int werden zuerst die Beträge berechnet und danach das
Vorzeichen des Ergebnisses angepasst. Auch der Betrag von -32768
passt als vorzeichenloses Wort 32768.

**Fehler:** Nie durch null teilen. Der aktuelle Interpreter verwirft
bei einem ausgeführten Nullteiler den gesamten Programmlauf mit
seiner vorhandenen Fehlermeldung `ATX STACK`; weder eine scheinbar
gültige Zahl noch vorher gepufferte Textausgaben erscheinen.
Prüfe den Divisor mit if (divisor != 0) vor der Division. Der
Compiler reserviert bei Division oder Rest sechs statt vier
Hilfswörter; maximal 55 eigene Variablen bleiben verfügbar.

# Lektion 5 – Die Schnittstelle zum Betriebssystem

Ein C-Programm muss für eine Textausgabe nicht selbst einen Pixel oder ein HDMI-Signal erzeugen. Es benutzt einen Systemdienst. Das ROM ist der Instruktionsspeicher mit den fest eingebauten Routinen; RAM ist der Speicher für veränderliche Daten, etwa das Ergebnis einer Rechnung.

```mermaid
flowchart LR
 P["PC: C-Compiler"] --> I["ATX2"]
 I --> V["ROM: SYS4"]
 V --> T["Puffer und Bildschirm"]
```

Das Betriebssystem legt die Bedeutung eines Systemaufrufs fest. Der Compiler übersetzt beispielsweise atlasos_putc in einen ATX2-SYS-Befehl mit der Nummer 4. Die native ROM-Routine erhält einen Wert vom Gast-Stack und erzeugt daraus ein Zeichen im Ausgabepuffer. Dadurch braucht ein Programm nicht zu wissen, wo der Bildschirmcontroller liegt.

| Funktion | SYS-Nr. | Rückgabe oder Wirkung |
|---|---|---|
| atlasos_abi_version() | 1 | Versionswort der Schnittstelle, 256 = 0x0100 |
| atlasos_version() | 2 | OS-Versionswort, aktuell 1 im Referenzprofil |
| atlasos_capabilities() | 3 | Fähigkeiten: Bit 0 für Konsolenausgabe |
| atlasos_putc(code) | 4 | Ein ASCII-Zeichen oder LF, kein Wert |
| atlasos_print_text("...") | 4 mehrfach | Literale Textbytes, kein implizites LF |
| atlasos_print_int(value) | 4 mehrfach | Vorzeichenbehaftete Dezimalzahl und LF |
| atlasos_print_word(value) | 4 mehrfach | Vorzeichenlose Dezimalzahl und LF |

API bedeutet *Application Programming Interface*: vereinbarte Funktionsnamen und deren Wirkung. ABI bedeutet *Application Binary Interface*: genaue binäre Darstellung, Systemdienstnummern und Datenübergabe. Eine API kann in C und BASIC ähnlich aussehen; beide müssen sich bei der übersetzten Binärdatei an dieselbe ABI halten.

Atlas C unterstützt derzeit keine direkten I/O-Register, Zeiger, Dateizugriffe, Interruptbehandlung oder GUI-Widgets. Der ältere opt-in Grafik-Referenzmodus nutzt experimentelle SYS5–9 und ist nicht mit dem echten aktuellen Desktop-App-Profil (ATX3) gleichzusetzen.

**Übung:** Schreibe `atlasos_print_word(atlasos_abi_version());`. Erwartet: 256. Warum ist das nicht die Hardwaretaktfrequenz? Weil es eine Versionsnummer der Schnittstelle ist.

# Lektion 6 – Aus dem Quelltext wird ein Programm

Die Datei .c ist für Menschen lesbar. Der Crosscompiler erzeugt daraus eine .ATX-Datei. Der Compiler arbeitet auf dem PC, der Atlas16 führt das Ergebnis aus. Du kannst bereits vorhandene ATX-Dateien ohne Installation eines Compilers im Emulator laden.

Für eigene Programme benötigst du Python 3 auf dem PC und die mitgelieferte Requirements-Datei. Öffne ein Terminal im entpackten C-Bausatz.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r sdk/requirements-c.txt
python sdk/atlas_c.py examples/CHELLO.c OWN.ATX
python sdk/atlasfs.py copy C10.IMG OWN.IMG OWN.ATX=OWN.ATX
```

Unter Windows verwende `py -3 -m venv .venv` und `.venv\Scripts\activate` (CMD); nach Aktivierung dieselben python-Befehle. Im Browser wähle OWN.IMG statt C10.IMG, Start, dann RUN OWN.ATX. Wenn du erneut kompilierst, benutze einen neuen Dateinamen oder archiviere deinen bisherigen eigenen Output. Der Compiler und der Image-Editor überschreiben absichtlich keine alten Dateien.

Hinter den Kulissen zerlegt die Syntaxanalyse den Text in eine Baumstruktur. Daraus erzeugt der Codegenerator nummerierte ATX-Anweisungen. Beispiel return 42: PUSH 42 lädt ein Wort auf den Stack, HALT übergibt das Ergebnis an AtlasOS. Ein Stack ist ein Stapelspeicher: Zuletzt abgelegt bedeutet zuerst wieder gelesen.

```text
C-Quelltext: return 42;
ATX:        PUSH 42 (1, 42)
            HALT    (0, 0)
```

Die ATX2-Datei enthält einen 16-Byte-Kopf und je vier Bytes pro Instruktion: 16-Bit-Opcode und 16-Bit-Operand im Little-Endian-Format. Das heißt, beim Wort 42 (0x002A) steht das niederwertige Byte 2A zuerst. Das ist noch kein direkter Hack-Maschinenbefehl. Erst der native ATX-Interpreter im ROM führt die Instruktion aus.

# Lektion 7 – Felder und Indizes

Statt vier einzelne Variablen für vier Messwerte anzulegen, verwenden
wir ein Feld (Array). Ein Feld besitzt einen Namen und eine feste Anzahl
gleichartiger Elemente. Bei der Deklaration steht die Anzahl in eckigen
Klammern; bei einem späteren Zugriff steht dort die Position.
Die erste Position ist null, nicht eins!

```c
#include "atlasos.h"
int main(void) {
    int values[4]={9,12,15,6};
    int i=0;
    int sum=0;
    for(i=0;i<4;i++){
        sum+=values[i];
    }
    atlasos_print_text("Summe: ");
    atlasos_print_int(sum);
    return sum;
}
```

Gib im Emulator RUN CARRAY.ATX ein. Die Ausgabe lautet Summe: 42,
der Rückgabewert ist 42. Mit OPEN CARRAY.C kannst du den Quelltext lesen.
Die vier Werte liegen in vier aufeinanderfolgenden lokalen Wörtern.
Der Compiler merkt sich, wo das Feld beginnt. Die Zählvariable i
nimmt nacheinander 0, 1, 2 und 3 an.

| Index i | Wert values[i] | Summe nach Addition |
|---:|---:|---:|
| 0 | 9 | 9 |
| 1 | 12 | 21 |
| 2 | 15 | 36 |
| 3 | 6 | 42 |

```mermaid
flowchart LR
 A["i = 2"] --> B["Indexvergleich"]
 B --> C["Slot 2: 15"]
 C --> D["sum += 15"]
```

Ein Feld darf 1 bis 16 Wörter enthalten. In int values[4]={9};
werden die verbleibenden drei Wörter mit null initialisiert. Mit
values[2]=5 änderst du ein Wort, mit values[2]+=7 addierst du sieben.

**Systemnah betrachtet:** Der aktuelle ATX2-Interpreter kann lokale
Wörter nur über feste Adressen ansprechen. Der Compiler erzeugt daher
eine Reihe von Vergleichen mit erlaubten Indizes; bei Übereinstimmung
wird das richtige lokale Wort auf den Stack geladen (LOAD) oder vom
Stack gespeichert (STORE). Bei einem ungültigen Index wie 4 oder -1
bricht der Interpreter mit ATX STACK ab; kein fremdes Wort wird
gelesen oder verändert und keine Teilausgabe veröffentlicht. Ein
Zeiger auf RAM wäre etwas anderes und ist noch nicht implementiert.

**Übung:** Ändere values[1] nach der Deklaration auf 20; die neue
Summe ist 50. Ändere dann die Schleifenbedingung von i<4 auf i<=4:
statt eines Ergebnisses folgt ein Laufzeitfehler. Warum? Es gibt
keine fünfte Feldposition.

# Lektion 8 – Eigene Funktionen

Eine Funktion gibt einer Teilaufgabe einen Namen. Anstatt eine
Berechnung an mehreren Stellen neu zu schreiben, definierst du sie
einmal und rufst sie mit den benötigten Zahlen auf.

Das Beispiel [CFUNC.c](../Software/sdk/CFUNC.c) steht auf C10.IMG.
Mit OPEN CFUNC.C öffnest du die Quelle; RUN CFUNC.ATX führt das
fertig übersetzte Programm aus. Es meldet Funktion: 42.

```c
#include "atlasos.h"

int add(int a, int b) {
    return a + b;
}

int twice(int n) {
    return add(n, n);
}

int main(void) {
    int result = twice(21);
    atlasos_print_text("Funktion: ");
    atlasos_print_int(result);
    return result;
}
```

`add` hat zwei Parameter, `twice` einen. Jeder Parameter ist eine
lokale Variable, die beim Aufruf ihren Anfangswert erhält. Der Typ
vor dem Funktionsnamen beschreibt die Rückgabe. `return` beendet
hier die Funktion und liefert einen Wert an den Aufrufer. Nur
`return` in main beendet das ganze Programm.

```mermaid
flowchart LR
 M["main: 21"] --> T["twice: n = 21"]
 T --> A["add: a = 21, b = 21"]
 A --> R["Rückgabe 42"]
 R --> T2["twice liefert 42"]
 T2 --> P["main: result = 42"]
```

## Was passiert im Atlas16?

Im Standardmodus expandiert der Compiler jeden Aufruf direkt in den ATX2-Code.
Das heißt Inline-Expansion: Argumente werden von links nach rechts
berechnet, in reservierte lokale Wörter abgelegt und der Funktionsrumpf
ausgeführt. Die Rückgabe liegt auf dem vorhandenen Operandenstack.
Es gibt keinen neuen CALL-Befehl, keine dynamische Rücksprungadresse
und keinen zusätzlichen Laufzeitstack.

```mermaid
flowchart TB
 S["Stack: erstes Argument, zweites Argument"] --> B["STORE b: 21"]
 B --> C["STORE a: 21"]
 C --> D["LOAD a, LOAD b, ADD"]
 D --> E["Stack: 42"]
```

Die Wörter von a und b sind von denen des Aufrufers getrennt.
Eine Änderung des Parameters verändert die ursprüngliche Variable
nicht. Jeder Aufrufort reserviert eigene Wörter; innerhalb einer
Schleife werden die Wörter desselben Aufruforts neu initialisiert.
Dadurch bleibt die Berechnung nachvollziehbar, die Zahl der Aufruforte
ist jedoch durch Speicher und Programmgröße begrenzt. Rekursive
Aufrufe (eine Funktion ruft sich selbst direkt oder indirekt auf)
werden noch nicht übersetzt. Lokale Variablen, Schleifen, Felder und
OS-Ausgabe funktionieren auch innerhalb der Hilfsfunktionen.

**Übung:** Ersetze `twice(21)` durch `twice(30)`. Welcher Wert
erscheint? Schreibe anschließend `int triple(int n) { return add(n,
add(n,n)); }` und verwende nur diesen Helfer sowie add. Das Ergebnis
für 14 ist 42. Nicht mehr verwendete Hilfsfunktionen entfernen.

# Lektion 9 – Vorzeitige Funktionsrückgaben

Mit `return` kann eine Funktion die Bearbeitung beenden, sobald das
Ergebnis feststeht. Stell dir vor, du möchtest eine Zahl auf den
Bereich 0 bis 42 begrenzen. Eine zu kleine Zahl wird auf 0 gesetzt,
eine zu große Zahl auf 42. Dazwischen bleibt ihr Wert unverändert.

Öffne mit OPEN CRETURN.C die neue Beispieldatei. RUN CRETURN.ATX
zeigt Fruehe Rueckgabe: 42 und liefert das Ergebniswort 42.

```c
#include "atlasos.h"

int clamp(int n) {
    if (n < 0) {
        return 0;
    }
    if (n > 42) {
        return 42;
    }
    return n;
}

int main(void) {
    int result = clamp(73);
    atlasos_print_text("Fruehe Rueckgabe: ");
    atlasos_print_int(result);
    return result;
}
```

Der erste Test prüft die Untergrenze. Nur wenn er falsch ist, gelangt der
Rechner zum zweiten Test. Bei einem zutreffenden Test endet der Helfer
sofort; erst der Aufrufer arbeitet weiter. Eine falsche Bedingung
verändert den Stapel nicht. Die folgende Übersicht zeigt die drei Wege.

```mermaid
flowchart TB
 A["n übernehmen"] --> B{"n < 0?"}
 B -->|Ja| C["Rückgabe 0"]
 B -->|Nein| D{"n > 42?"}
 D -->|Ja| E["Rückgabe 42"]
 D -->|Nein| F["Rückgabe n"]
 C --> G["Aufrufer"]
 E --> G
 F --> G
```

## Eine gemeinsame Fortsetzung

Der Compiler erzeugt für jeden eingebetteten Funktionsaufruf seine
eigene Sprungliste. Bei einer frühen Rückgabe liegen schon alle
Argumente und lokalen Werte an ihren fest zugeteilten Stellen.
Ein einzelnes Ergebniswort kommt auf den Operandenstack; dann
führt JMP (ATX-Anweisung 13) zur gemeinsamen Fortsetzung. Der letzte
return braucht keinen zusätzlichen Sprung. Die äußeren Operanden
unter dem Ergebnis bleiben unberührt. Für main führen alle Wege zu
dem einen HALT, das den Rückgabewert dem Betriebssystem übergibt.

```mermaid
flowchart TB
 A["PUSH Ergebnis"] --> B["JMP"]
 C["Letztes Ergebnis"] --> D["Fortsetzung"]
 B --> D
 D --> E["Aufrufer"]
```

| Eingabe | Erster Test | Zweiter Test | Ergebnis |
|---:|---|---|---:|
| -7 | wahr | nicht ausgeführt | 0 |
| 21 | falsch | falsch | 21 |
| 73 | falsch | wahr | 42 |

Ein return in einer Schleife beendet die ganze Funktion, nicht
bloß die Schleife. break dagegen führt hinter die Schleife;
continue springt zur nächsten Iteration. Der Compiler verlangt
weiterhin eine sichere Rückgabe für jeden erreichbaren Fall-through:
Auch eine Schleife mit return im Rumpf kann aus Sicht des Compilers
übersprungen werden. Setze daher nach der Schleife eine Rückgabe.
Wenn beide Zweige eines if/else sicher zurückgeben, ist keine weitere
Rückgabe nötig. Anweisungen nach einer sicher beendeten Folge
werden abgelehnt.

**Übung:** Ändere 73 in -7 oder 21. Prüfe Ausgabe und Ergebnis.
Schreibe eine Funktion, die die erste Schlüsselzahl 7 in der Folge 0
bis n sucht. Verwende eine Schleife, die bei 7 sofort die gefundene
Zahl liefert; gib außerhalb der Schleife -1 zurück, wenn sie nicht
gefunden wurde. Teste n = 6 und n = 8. Das Ergebniswort für -1 ist
65535 (hexadezimal FFFF).

## Wie viele Takte kostet die Rückgabe?

Ein klassisches Programm mit einer lokalen Ergebnisvariablen kann
dieselbe Begrenzungsfunktion ausführen. Wir vergleichen beide
Quellformen mit identischen Eingaben und Ergebnissen. Ein echter
CPU-RTL-Test zählt die Takte vom Start des ATX-Interpreters bis zur
Rückkehr zur Eingabeaufforderung. Der Test verwendet asynchronen
RAM/ROM ohne Wartezyklen; physische FPGA-Takte unter Buslast sind
eine separate Messung.

| Eingabe | Ergebnisvariable | Frühe Rückgabe | Ersparnis |
|---:|---:|---:|---:|
| -7 | 3983 | 3134 | 849 |
| 21 | 4033 | 3512 | 521 |
| 73 | 4266 | 3544 | 722 |

Die kürzere Quellform spart hier ein lokales Wort und drei statische
ATX-Anweisungen. Das ist keine allgemeine Leistungszusage für jede
Funktion. Die [vollständigen Messdaten](../Spec/atlas_c_08_cycle_pairs.json)
zeigen auch die Anzahl ausgeführter ATX-Schritte.

# Lektion 10 – Eine Funktion für mehrere Aufrufe

Bisher fügte der Compiler den Körper einer Funktion an jeder
Aufrufstelle ein. Das ist bei kleinen, häufig aufgerufenen Funktionen
schnell, kostet aber Speicher: Vier Aufrufe können vier Kopien der
Anweisungen und der lokalen Werte erzeugen. Mit Atlas C 0.9 kann der
Programmierer bewusst eine gemeinsame Kopie verwenden.

Öffne OPEN CSHARE.C. Der Helfer legt bei jedem Aufruf ein Feld mit
16 Wörtern an, initialisiert dessen erstes Element mit dem Parameter
und gibt es zurück. Vier Aufrufe sollen 10 + 11 + 12 + 9 = 42 ergeben.

```c
#include "atlasos.h"

int element(int value) {
    int a[16] = {value};
    return a[0];
}

int main(void) {
    int sum = element(10) + element(11)
            + element(12) + element(9);
    atlasos_print_text("Geteilte Funktion: ");
    atlasos_print_int(sum);
    return sum;
}
```

Der normale Compiler lehnt das Beispiel ab, weil vier getrennte
Feldkopien allein schon alle 64 lokalen Wörter verbrauchen.
Die Funktion im geteilten Programm verwendet dagegen ein einziges Feld.
RUN CSHARE.ATX zeigt Geteilte Funktion: 42. Die bereits übersetzte
Datei liegt auf C10.IMG. Für eigene Programme setzt du die Option beim
Aufruf auf dem PC:

```text
python sdk/atlas_c.py examples/CSHARE.c SHARED.ATX --shared-calls
python sdk/atlasfs.py copy C10.IMG OWN.IMG SHARED.ATX=SHARED.ATX
```

Lade OWN.IMG und starte RUN SHARED.ATX.

## Wie findet die Funktion zurück?

Ein Funktionsrahmen enthält die Parameter, die lokalen Werte und
eine Kennzahl für die Aufrufstelle. Der Compiler vergibt diese
Kennzahlen; der Programmierer muss sie nicht selbst verwalten.

```mermaid
flowchart TD
 A["Aufruf: Argumente und Rücksprung-ID speichern"] --> B["Ein gemeinsamer Funktionskörper"]
 B --> C["Ergebnis auf Stack, ID vergleichen"]
 C --> D["Feste Fortsetzung des Aufrufers"]
```

Der Rücksprung ist kein beliebiger Speicherzeiger. Die erlaubten
JMP-Ziele stehen fest im Programm. Eine unbekannte ID führt zu einem
Fehler, nicht zum Sprung an eine erfundene Adresse. Rekursion ist
weiterhin nicht zulässig. Ein erneuter Aufruf derselben Funktion ist
erst erlaubt, wenn ihr vorheriger Aufruf beendet ist. Verschachtelte
Argumentausdrücke wie element(element(42)) werden von innen nach
außen ausgewertet. Das innere Ergebnis ist fertig, bevor die
Parameterplätze des äußeren Aufrufs beschrieben werden.

## Speicher sparen oder Takte sparen?

Drei Testprogramme verwenden dieselbe Begrenzungsfunktion viermal.
Die beiden Compileroptionen liefern identische Werte.

| Eingabe | Inline-ATX | Geteilt-ATX | Inline-Takte | Geteilt-Takte |
|---:|---:|---:|---:|---:|
| -7 | 100 | 76 | 12854 | 19626 |
| 21 | 92 | 68 | 16470 | 23242 |
| 73 | 92 | 68 | 14494 | 21266 |

Die gemeinsame Funktion spart in allen drei Beispielen 24 statische
ATX-Instruktionen (96 Byte), kostet jedoch 41 bis 53 Prozent mehr
logische Takte. Das ist ein gemessener Zielkonflikt. Der Standard
bleibt daher Inline, die geteilte Variante hilft bei knappem lokalen
Speicher oder Codeplatz. Gemessen wurde im synchronisationsfreien
CPU-RTL-Test mit asynchronem RAM/ROM, nicht auf dem DE10-Nano.

**Übung:** Ändere 9 in 12. Welche Summe erwartest du? Übersetze dann
die einfache Funktion `int add(int a,int b){return a+b;}` mit beiden
Optionen. Vergleiche die erzeugten ATX-Dateigrößen. Nicht jede
Funktion spart Platz, wenn sie nur einmal aufgerufen wird.

[Technische Referenz und Messdaten](../Spec/atlas_c_09.md).

# Lektion 11 – Rücksprünge mit weniger Takten

Beim vorigen Beispiel haben wir über Speicherplatz und Geschwindigkeit
entschieden. Nun verbessern wir die Arbeitsweise des Compilers, ohne
die Sprache oder die Hardware zu ändern. Öffne [CFAST.c](../Software/sdk/CFAST.c)
mit OPEN CFAST.C. RUN CFAST.ATX zeigt Direkte Rueckkehr: 42. Auch
dieses Programm verwendet viermal eine Funktion mit einem Feld aus
16 Wörtern. Die Funktion darf nur einen gemeinsamen Rahmen belegen.

Warum kann ein Rücksprung schneller werden? Die bisherige Übersetzung
vergleicht eine Rücksprung-ID mit einer bekannten Nummer. Ist die
Nummer gleich, folgt ein weiterer Sprung zur Fortsetzung. Ein Vergleich
liefert bei Gleichheit alle Bits auf eins. Der schon vorhandene
bedingte Sprung reagiert jedoch genau auf **Null**. Eine Subtraktion
liefert bei Gleichheit bereits Null, ganz ohne diese Umkehr.

| ID gespeichert | Kandidat | Differenz | Entscheidung |
|---:|---:|---:|---|
| 3 | 1 | 2 | nächste Prüfung |
| 3 | 2 | 1 | nächste Prüfung |
| 3 | 3 | 0 | weiter nach Aufruf 3 |
| 65535 | 3 | 65532 | keine Gleichheit |

```mermaid
flowchart TD
 A["Ergebnis liegt auf Stack"] --> B["Gespeicherte ID minus bekannte ID"]
 B --> C{"Differenz = 0?"}
 C -->|Ja| D["Feste Fortsetzung"]
 C -->|Nein| E{"Weitere bekannte ID?"}
 E -->|Ja| B
 E -->|Nein| F["Begrenzter Stackfehler"]
```

Der Compiler benutzt den Vergleich nicht mehr, sondern SUB und
JZ. Die Differenz wird vom bedingten Sprung verbraucht; das eigentliche
Ergebnis bleibt auf dem Stack. Selbst der größte 16-Bit-Wert kann
nicht unabsichtlich zu einer gültigen Rücksprungadresse werden.
Eine unbekannte ID wird weiterhin abgelehnt. Kein neuer ROM-Code nötig.

## Selber messen

```text
python sdk/atlas_c.py examples/CFAST.c FAST.ATX --fast-shared-calls
python sdk/atlasfs.py copy C10.IMG OWN.IMG FAST.ATX=FAST.ATX
```

Wähle OWN.IMG, starte und führe RUN FAST.ATX aus. Ohne die Option
bleibt Inline der Standard; mit --shared-calls erhältst du den
ursprünglichen Verteiler zum Vergleich. Benutze jeweils neue
Ausgabedateinamen. In den drei vierfach aufgerufenen Beispielen
der vorigen Lektion wurden vier ATX-Instruktionen eingespart:

| Eingabe | C09 geteilt: Takte | C10 direkt: Takte |
|---:|---:|---:|
| -7 | 19626 | 18540 |
| 21 | 23242 | 22156 |
| 73 | 21266 | 20180 |

Das ist kein pauschal schnellerer Computer. Bei allen sechs
untersuchten Fällen bleibt Inline schneller; innerhalb der
geteilten Verfahren sinkt aber die Zahl der Takte um 4,67 bis
7,73 Prozent. Gemessen wurde im echten CPU-RTL-Test ohne
Buswartezeiten, nicht auf dem DE10-Nano.

**Übung:** Warum funktioniert SUB auch, wenn die gespeicherte
Nummer 65535 und die erwartete Nummer 1 ist?
**Lösung:** Die Differenz modulo 65536 ist 65534, nicht Null.
Nur das vollständig gleiche 16-Bit-Wort kann den Sprung auslösen.

[Technische Referenz und Messdaten](../Spec/atlas_c_010.md).

# Sprachreferenz und Grenzen

Die überprüfbare [technische Referenz Atlas C 0.8](../Spec/atlas_c_08.md) beschreibt die implementierte Grammatik; [Atlas C 0.9](../Spec/atlas_c_09.md) ergänzt die optionale gemeinsame Funktionsübersetzung; [Atlas C 0.10](../Spec/atlas_c_010.md) ergänzt den direkten Rücksprungverteiler. Dieser Stand verlangt genau ein int main(void) und erlaubt bis zu acht nichtrekursive Hilfsfunktionen mit null bis vier skalaren Parametern, initialisierte lokale int/unsigned/16-Bit-Variablen, skalare und indizierte Zuweisungen, braced if/else/while/for, break/continue innerhalb von Schleifen und explizite wertliefernde return-Anweisungen auf allen Fall-through-Pfaden. Groß-/Kleinschreibung ist relevant. Kommentare `/* ... */` und `//` werden verarbeitet. Multiplikation, Division, Restwertberechnung und Bitverschiebungen einschließlich der Zuweisungsformen sind verfügbar. Feste eindimensionale Arrays (1–16 Elemente) mit Initialisierung und Laufzeitprüfung sind verfügbar. Keine Rekursion, externen Funktionen, Zeiger, Stringvariablen, dynamische Speicherverwaltung oder Präprozessor.

| Grenze | Wert |
|---|---:|
| Quelltext in UTF-8 | 16 KiB |
| Lokale 16-Bit-Wörter (Variablen, Feldpositionen, Funktionsparameter und Rücksprung-IDs) | 64 (61 bei Zahlenausgabe; 57 bei Multiplikation/Verschiebungen; 55 bei Division/Rest) |
| Stack | 64 Wörter |
| ATX-Instruktionsdatei | max. 1.020 Instruktionen |
| Ausführungsbudget | 4.096 ATX-Schritte |
| Ausgabepuffer | 256 Byte |

Ein unbegrenztes Programm wie `for (;;) {}` kann übersetzt werden. Der Gast beendet es mit einem Budgetfehler und veröffentlicht keinen scheinbar erfolgreichen Rückgabewert oder eine teilweise Ausgabe. Fehler bei der Übersetzung erzeugen keine gültige ATX-Datei. Fehler beim Ausführen gehören dagegen zum Laufzeitverhalten des ATX-Interpreters.

Diese Ausgabe ist ein erster eigenständiger C-Band, der mit M11 weiterwächst. Als nächste Stufen folgen weitere Speicherstrukturen und eine hardware- oder runtimegestützte Aufruf-ABI sowie die Anbindung an die gemeinsame AtlasOS-App-API für TEXT und GUI. Erst dann entsteht eine wesentlich umfassendere C-Entwicklungsumgebung.

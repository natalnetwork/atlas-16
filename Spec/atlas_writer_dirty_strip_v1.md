# GFX2b — gebündelte native Cursor-Unterlage (Versuchsvertrag)

GFX2a hat gezeigt, dass für einen unveränderten Writer-Hintergrund die
alte, tatsächlich gespeicherte Cursor-Unterlage exakt wiederhergestellt
und der Cursor ohne Neuzeichnen der Schrift gesetzt werden kann. Die
Einzelwort-Routine überprüft und wechselt jedoch für jedes Zielwort
erneut die Bank. GFX2b prüft stattdessen **einen begrenzten Streifen**.

## Eingrenzung und Vertrag

- Nur 854 × 480, RGB332, zwei Pixel breit, 1 bis 32 Zeilen. X muss in
  0..852 liegen; Y und Y+H müssen vollständig im Bild liegen. Kein Clipping
  eines ungültigen Bereichs, kein frei übergebener DDR-Zeiger. Die bestehende
  native Clip-/Adressroutine liefert Bank, Offset und Byteparität.
- Vor Aufrufen reserviert ein vertrauenswürdiger Kernel-Eigentümer die
  inaktive Fläche und bestätigt das Ende aller konkurrierenden Zugriffe
  einschließlich Scanout. Es gibt noch keinen produktiven Erzeuger dieser
  Quittung. Die Test-Markierung allein ist **kein Beweis**.
- Die Zielnummer muss RAM13721 entsprechen, der bestätigte Frontindex
  RAM13722 ist 0 oder 1 und verschieden vom Ziel. Quarantäne, offene
  Present-Token, ungeeigneter Modus, aktives IRQ-Steuerregister oder
  ausstehender VBlank-IRQ verhindern die Operation; laufender Blitter
  oder anstehender VGA-Wechsel meldet busy. Der Aufrufer garantiert die
  fortdauernde Exklusivität. Diese Vorprüfung ist keine Busarbitrierung.
- Die Operationen sind 0 = Unterlage lesen, 1 = Unterlage zurückschreiben,
  2 = Unterlage lesen und Cursor (RGB332 0x16) malen. Bei X gerade wird pro
  Zeile ein ganzes Wort verwendet. Bei X ungerade werden zwei Wörter in
  Adressreihenfolge mit Masken 00ff beziehungsweise ff00 behandelt.
  Zurückschreiben prüft vor jeder DDR-Operation sämtliche Masken.
- Der eigene Bankselektor wird nur bei Bankwechsel verändert; Schreibschutz
  wird für die ausgewählte inaktive Bank freigegeben. Der alte vollständige
  Selektor inklusive Schreibschutz wird am Ende wiederhergestellt und
  zurückgelesen. Erfolg wird erst **danach** gemeldet.
- Ein Backend-Fehler stoppt den tatsächlichen synchronen CPU-Bank-Adapter;
  der Status bleibt pending, auch wenn bereits Worte verändert wurden.
  Keine Fortsetzung oder Present-Freigabe; kein Rollback versprochen.
  Beide Quittungen verlieren in diesem Fall ihre Gültigkeit. Ein fehlerhafter
  Selektor-Readback liefert einen eigenen Fehler, auch beim Rückstellen.

## Isolierte Schnittstelle

| Test-RAM | Bedeutung |
|---|---|
| 12000–12003 | X, Y, Höhe, Operation |
| 12004–12006 | exklusive/drained Testmarke 1, Rücksprung-PC, Ziel 0/1 |
| 12007 | 0 Erfolg, 1 ungültig, 2 unsicher, 3 busy, 4 Selektor unsicher, 5 pending |
| 12008–12031 | isolierte lokale Variablen |
| 12032–12095 | 64 maskierte Unterlagenwörter; unbenutztes Ende bleibt unverändert |
| 13700–13714 | vorhandene Clip-Schnittstelle |

Diese Testadressen überschneiden sich mit produktivem Textspeicher.
Sie sind **keine neue Allokation** in AtlasOS. Für eine spätere Integration
sind zwei Unterlagenpuffer je 64 Wörter plus Identitäten/Generationen und
eine phasengetrennte Arbeitsspeicherbelegung nötig. Der in Betracht
gezogene RAM3616..3839 überschneidet sich mit der BASIC-Zeilenindexregion
2304..4095; er darf nicht ohne vollständige Lebensdauer-/Overlayprüfung
reserviert werden. Fontwechsel, andere Produzenten, Reset, Moduswechsel,
App-Ende und neue BASIC-Aufrufe müssen alte Quittungen entwerten.
Die normale vierseitige ROM-Version wird nicht verändert.

## Messung und Reproduktion

Die Eingaben kommen aus den exakt gepinnten realen GFX2a-Writer-Captures.
Die Python-Referenz rekonstruiert alle 204960 Wörter der Zielbilder und
vergleicht die neue Unterlage mit der beim echten Renderer vor dem
Cursor erfassten Unterlage. Für jeden der vier Reparaturfälle laufen zwei
native Streifenaufrufe: alte Unterlage zurückschreiben, neue Unterlage
lesen und Cursor malen. Zwei weitere Fälle sind schon korrekt und
benötigen keine Reparatur, aber weiterhin die normale Present-Quittierung.

Die RTL-Prüfung assembliert die native Routine plus den tatsächlichen
Clip-Helfer. Sie verwendet denselben synchronen Hack-CPU-Kern, die
Bank-Bridge und das reale Bankfenster wie GFX2a; deterministisch verzögerte
isolierte Backend-Antworten. Jede Adresse, Richtung, Wortausgabe,
unbenutzte Pufferzelle, Pending-Zustand und Selektor-Rückstellung wird
geprüft. Synthetische Fälle decken beide Flächen, gerade/ungerade X,
Bankgrenze X=505/Y=9, Zeilenende und untere Bildschirmgrenze,
ungültige Parameter, IRQ/Busy/Quarantäne, falsches Ziel, zwei
Selektorfehler und fünf DDR-Fehlerpositionen ab. Die Fehlerpositionen
enthalten Lesefehler und Fehler nach bereits angenommenem Schreiben.
Sechs kompilierende semantische Mutanten müssen scheitern.
Der Produktions-Renderer und seine ROM-Datei bleiben unverändert.

Feste Messung: [atlas_writer_dirty_strip_rtl_v1.json](atlas_writer_dirty_strip_rtl_v1.json).
Vergleichsmaßstab: [GFX2a-Ledger](atlas_writer_dirty_word_rtl_v1.json).
Die vier realen Fälle enthalten exakt 68 Reads und 68 Writes wie zuvor,
nun acht anstatt 136 Bankselektor-Schreibzugriffe. Die isolierte
Reparatur inklusive **neuer** Unterlagenaufnahme kostet 17038–17085
logische Takte statt 23834–24582, also etwa 28,5–30,6 % weniger.
416 neue isolierte ROM-Wörter (vorhandener Clip-Helfer nicht mitgezählt)
gegenüber 199 für die alte Einzelwort-Routine sind der Tradeoff.
Die vollständigen Writer-Ereignisse des funktionalen PC-Emulators
verwenden eine andere Messdomäne; daraus lässt sich keine relative
Beschleunigung der vollständigen Anwendung ableiten. Kein Quartus-Fit,
keine physische Ausführung, kein neues SDK.

```sh
# Erst die GFX2a-Captures wie im GFX2a-Vertrag erzeugen.
python Tools/test_atlas_writer_dirty.py <capture>
python Tools/test_atlas_writer_dirty_word_rtl.py <capture> --verilator <path>
python Tools/test_atlas_writer_dirty_strip_rtl.py <capture> --verilator <path>
```

Der folgende Schritt ist eine sichere, getrennte native
Quittungs-/Pufferverwaltung und Integration in den echten Renderer;
erst dann sind vollständige gepaarte Present- und Writer-Messungen sinnvoll.

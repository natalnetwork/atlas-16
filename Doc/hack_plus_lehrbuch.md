
# Atlas 16 – Ein FPGA-Computer im Stil von Nand2Tetris
### Lehrbuch und Bauanleitung

**Autor:** Sebastian Schwiebert
**Unterstützung:** KI-Assistenten (ursprüngliche Fassung: Claude, Anthropic; technische Fortschreibung: ChatGPT, OpenAI)
**Erstellt:** 2026-03-07 | **Aktualisiert:** 2026-12-29 (Entwicklungsstand, vor Release 1.0)

**Plattform:**
- Terasic DE10-Nano (Intel Cyclone V SoC FPGA)
- HPS-DDR3: exklusiv reservierte 128 MiB (Referenzprofil); XS-D v2.5 als alternative, noch nicht physisch abgenommene Speicheranbindung
- Intel Quartus Prime 25.1 SC Lite Edition
- SystemVerilog (synthesefähige RTL-Teilmenge; Testbenches separat)

> **Empfehlung:** Für die vertiefte Herleitung der Hack-CPU empfiehlt dieses Buch den Abschluss des Kurses
> *Nand2Tetris*, der im Buch *The Elements of Computing Systems*
> von Nisan und Schocken beschrieben ist (im Folgenden: **[N2T]**).<br>
> Nisan, N. & Schocken, S. (2005/2021). *The Elements of Computing Systems:
> Building a Modern Computer from First Principles* (2. Aufl.). MIT Press.

---

# Vorwort

Meine erste Begegnung mit digitaler Schaltungstechnik fand nicht am Computer statt, sondern an einem Lötkolben.

An der Heinrich-Hertz-Kollegschule in Düsseldorf bauten wir im Werkunterricht einen Computer auf Basis des Zilog Z80 — nicht den Prozessor selbst, sondern die Hardware drum herum: Adressdekoder, Speicheranbindung, Ein- und Ausgabeschnittstellen. Wir lernten, wie aus einzelnen Flipflops Register werden, wie Zähler ticken und warum Timing in der Digitalelektronik keine Nebensache ist. Wer einen Flipflop falsch verdrahtet, bemerkt das schnell — und nicht immer schmerzlos. Erste digitale Schaltungen simulierten wir auf dem Atari ST, lange bevor es für Studenten erschwingliche FPGA-Boards gab. Es war eine andere Zeit — langsamer, tastbarer, in gewisser Weise ehrlicher.

Jahre später, als Mikrocontroller für jedermann erschwinglich wurden, fand ich den Weg zurück. Mit dem Arduino begann es, einem kleinen Board das mehr Fragen aufwirft als es beantwortet. Dann der ESP32, der erste ernsthafte Blick auf drahtlose Protokolle und Echtzeitanforderungen. Und schließlich das FPGA — der Punkt an dem mir klar wurde, dass ich nicht nur Programme schreiben, sondern Hardware denken wollte. Die Erinnerungen an die Kollegschule kamen dabei zurück, aber diesmal mit Werkzeugen die damals undenkbar gewesen wären.

Den entscheidenden konzeptionellen Rahmen lieferte dann Nand to Tetris. Noam Nisan und Shimon Schocken haben in ihrem Buch *The Elements of Computing Systems* und dem gleichnamigen Coursera-Kurs gezeigt, dass man einen vollständigen Computer — von der NAND-Gatter-Ebene bis zum laufenden Programm — als zusammenhängendes Lehrwerk begreifen kann. Ich habe den Kurs als Erwachsener absolviert und dabei Dinge verstanden, die mir in der Schule noch gefehlt hatten. Der Hack-Computer wurde für mich nicht nur ein Lernprojekt, sondern ein Ausgangspunkt.

Dieses Buch ist das Ergebnis der Frage, die danach unweigerlich kommt: *Was passiert, wenn man den Simulator weglässt?*

---

# Über dieses Buch und seine Wurzeln

Dieses Buch wäre ohne eine Vorleistung nicht denkbar, die in der Informatikdidaktik ihresgleichen sucht.

Noam Nisan und Shimon Schocken haben mit *The Elements of Computing Systems: Building a Modern Computer from First Principles* (MIT Press, 2. Auflage 2021) ein Lehrwerk geschaffen, das einen vollständigen Computer — von einzelnen Logikgattern bis hin zu einem lauffähigen Betriebssystem — Schicht für Schicht aufbaut und dabei nie den Faden verliert. Begleitet wird das Buch durch den gleichnamigen Kurs auf Coursera (*Build a Modern Computer from First Principles: From Nand to Tetris*, Part I und Part II), der Lernenden weltweit den Zugang zu diesen Inhalten ermöglicht hat und an Schulen und Universitäten auf allen Kontinenten unterrichtet wird.

Der Hack-Computer — die im Nand2Tetris-Projekt entwickelte 16-Bit-Architektur — bildet das Fundament von Atlas 16. Die Hack-CPU, ihre Instruktionsmenge, das Harvard-Speichermodell und die Memory-Map sind direkt aus dieser Arbeit übernommen und werden im vorliegenden Buch vollständig als solche ausgewiesen. Wer *Elements of Computing Systems* gelesen oder den Coursera-Kurs absolviert hat, wird diese Grundlagen wiedererkennen — das ist gewollt. Atlas 16 setzt dort an, wo die simulierte Hardware in die physische Implementierung übergeht.

Andere haben den Hack-Computer vor mir in echter Hardware nachgebaut, und auch diese Projekte verdienen Anerkennung. Atlas 16 verfolgt jedoch ein anderes Ziel. Es geht nicht darum, die simulierte Maschine aus dem Buch auf einem FPGA zum Laufen zu bringen. Es geht darum, den Hack-Computer als Ausgangspunkt zu nehmen und von dort aus ein eigenständiges, erweitertes System zu entwickeln — mit Hardware-Sprites, Blitter-DMA, Mehrkanal-Sound, Echtzeituhr und einem vollständigen Software-Stack — und diesen Prozess so zu dokumentieren, dass er lehrbar ist. Nicht als Kuriosität, sondern als ernsthaftes Lehrwerk über digitale Systemarchitektur.

Nisan und Schocken haben gezeigt, wie man einen Computer vom ersten Prinzip her versteht. Dieses Buch versucht zu zeigen, was man tun kann, wenn man ihn versteht.

---

# Danksagung

Bücher entstehen selten aus dem Nichts, und dieses ist keine Ausnahme.

Mein Dank gilt zuerst **Ulrich Karrenberg**, der an der Heinrich-Hertz-Kollegschule in Düsseldorf mein Interesse an der Digitalelektronik geweckt hat — mit Geduld, mit Praxis und mit dem festen Glauben, dass man diese Dinge anfassen muss um sie zu begreifen. Was damals im Werkunterricht an einem Z80-Computer begann, hat sich durch dieses Buch seinen Weg gebahnt.

Mein besonderer Dank gilt **Noam Nisan** und **Shimon Schocken** für *The Elements of Computing Systems* und den Coursera-Kurs *Build a Modern Computer from First Principles: From Nand to Tetris*. Ihr habt ein Lehrprojekt geschaffen das Menschen auf der ganzen Welt beibringt, wie Computer wirklich funktionieren — von unten nach oben, ohne Abkürzungen. Der Hack-Computer, den ihr entworfen habt, ist das Fundament von Atlas 16. Ich hoffe, dieses Buch erweist sich als würdige Erweiterung eurer Arbeit.

---

# Inhaltsverzeichnis

- Vorwort
- Über dieses Buch und seine Wurzeln
- Danksagung

> **Lesepfade:** Wer Nand2Tetris kennt, kann direkt mit Kapitel 3 und
> 16–19 beginnen. Wer noch keine FPGA-Erfahrung hat, beginnt mit Kapitel 1
> und 4–6. Die Kapitel 1–15 enthalten auch didaktische Entwurfsbeispiele
> aus der ersten Fassung; sie sind keine unveränderte Bauanleitung für
> die aktuelle Hardware. Die aktuelle Architektur, Register und
> Abnahmegrenzen stehen in Kapitel 3, 6 und 16–20. Maßgeblich für
> Implementierung und Build sind die verlinkten Quellen im Repository,
> nicht abgeschriebene Listings aus dem Buch.

> **Die langfristige Idee dieses Systembuchs:** Ein zusammenhängendes
> Lehr-, Entwicklungs- und Nachschlagewerk im Geist der umfassenden
> 16-Bit-Computer-Handbücher. Zu Hardware und Maschinensprache kommen
> später die vollständige AtlasOS-Architektur (Boot, Treiber, Kernel,
> Prozesse, Dateisystem und API) und der C-Compiler (Lexer, Parser,
> Typen, Codegenerierung, ABI und Toolchain). Atlas BASIC ist in einem eigenen
> [Sprachband](AtlasBASIC-Handbuch.pdf) mit Einstieg, Referenz und Implementierung
> dokumentiert. Jede Ebene erhält
> technische Erklärungen, konkrete Quelltextpfade, historische
> Einordnung, Übungen und Nachweise. Jedes Peripheriegerät erhält
> ein eigenes Referenzkapitel nach dem Vorbild klassischer großer
> 16-Bit-Systemhandbücher: Schaltung und Signalablauf, Registerkarte
> mit Adressen, Bitfeldern, Resetwerten, IRQs, Datenformaten, Fehlern
> und Timing; Treiber, Betriebssystemaufrufe und vollständige Beispiele
> in Hack-Assembly, Jack, Atlas BASIC und C, soweit die jeweilige
> Schnittstelle und Sprache tatsächlich verfügbar sind. Der native
> OS-Teil, die C-Dokumentation und der separate BASIC-Band folgen denselben Erklärprinzipien vom
> Einzelelement bis zum Gesamtsystem (z.B. Scanner, Parser,
> Laufzeitbibliothek, Codegenerator und konkrete Maschinenwörter). Noch nicht implementierte
> Funktionen stehen ausdrücklich im Ausblick; keine zukünftige
> Implementierung wird als bereits abgeschlossen beschrieben.

## Teil I – Grundlagen und Entwicklungsumgebung
1. [Umgebung einrichten](#1-umgebung-einrichten)
2. [Motivation und Ziel](#2-motivation-und-ziel)
3. [Die Hack+-Architektur im Überblick](#3-die-hack-architektur-im-überblick)
4. [Was ist ein FPGA?](#4-was-ist-ein-fpga)
5. [Die Hack-CPU in SystemVerilog](#5-die-hack-cpu-in-systemverilog)
6. [Speicher: RAM, ROM und SDRAM](#6-speicher-ram-rom-und-sdram)

## Teil II – Peripherie und Werkzeuge
7. [VGA- und HDMI-Ausgabe](#7-vga--und-hdmi-ausgabe)
8. [Grafik-Coprozessor: Sprite Engine + Blitter](#8-grafik-coprozessor-sprite-engine--blitter)
9. [Sound-Chip und MIDI](#9-sound-chip-und-midi)
10. [Weitere Peripherie](#10-weitere-peripherie)
11. [HPS-Bridge und Bootprozess](#11-hps-bridge-und-bootprozess)
12. [Der Hack+-Assembler](#12-der-hack-assembler-hackasmpy)
13. [Der VM-Übersetzer](#13-der-vm-übersetzer-vm2asmpy)
14. [Projektstruktur und Werkzeuge](#14-projektstruktur-und-werkzeuge)
15. [Atlas 16 und die reale Welt](#15-atlas-16-und-die-reale-welt--erweiterung-durch-arduino)

## Teil III – Der aktuelle Atlas 16
16. [Zeit, Bus und Interrupts](#16-zeit-bus-und-interrupts)
17. [AtlasOS und erste Programme](#17-atlasos-und-erste-programme)
18. [Ethernet im Stil der NE2000](#18-ethernet-im-stil-der-ne2000)
19. [Von der Simulation zum realen Board](#19-von-der-simulation-zum-realen-board)
20. [Ausblick und Weg zur Version 1.0](#20-ausblick-und-weg-zur-version-10)

- Literatur und Quellen

---

# 1 Umgebung einrichten

Bevor wir die erste Logikgatter-Erklärung lesen, richten wir die Arbeitsumgebung
vollständig ein. Dieses Kapitel führt dich vom leeren Schreibtisch zur ersten Offline-Simulation
und erklärt, welche Werkzeuge für die spätere physische Abnahme benötigt werden.

## 1.1 Benötigte Hardware

| Komponente | Hinweis |
|------------|---------|
| Terasic DE10-Nano | Referenzplattform dieses Buches |
| Micro-SD-Karte, ≥ 8 GB | Für das getrennte Atlas16-HPS-Bootmedium |
| Micro-SD-Kartenleser | Zum Flashen vom PC aus |
| USB-Kabel Typ A → Micro-B | Für den eingebauten USB Blaster II |
| HDMI-Kabel + Monitor | Zum Verifizieren der FPGA-Ausgabe |
| Netzwerkkabel (Ethernet) | SSH-Zugang zum HPS |

Ein externes SDRAM-Modul ist für das aktuelle HPS-DDR-Profil nicht nötig.
Für Experimente mit der alternativen XS-D-Anbindung siehe Kapitel 6.

## 1.2 Atlas16-HPS-Bootmedium

Der Cortex-A9 des DE10-Nano startet ein Linux für die technischen
Host-Dienste. AtlasOS selbst läuft als Hack+-Programm im FPGA.
Die beiden Systeme sind nicht dasselbe. Die ältere Idee eines
unveränderten Terasic-Angstrom-Images ist nicht mehr Voraussetzung
für die aktuelle Architektur. Das erprobte Diagnoseprofil nutzt
einen separaten Atlas-Bootdatenträger mit einem Linux-/U-Boot-Unterbau,
aus dem MiSTer-Projekt abgeleitet; die Herkunft des Unterbaus bleibt
sichtbar. Das Atlas16-Branding und die vollständige Gast-ROM sind
getrennte Arbeitsschritte.

Die SD-Karte mit einem bestehenden System bleibt unverändert. Eine
neue Karte wird nur mit einem ausdrücklich freigegebenen, zum Board
und Bitstream passenden Image beschrieben. Vorher Zielgerät, Größe
und Prüfsumme kontrollieren. Kein generischer Schreibbefehl auf
`/dev/sdX`: ein falsches Ziel würde die Festplatte überschreiben.

Der HPS reserviert einen festen 128-MiB-Bereich außerhalb seines
Linux-Arbeitsspeichers. Die FPGA-Seite bleibt bis zur Überprüfung
von Bootprofil, Build-Identität, Bridge-Zustand und Speicherreservierung
gesperrt. Die HDMI-Initialisierung gehört zum jeweiligen FPGA-Profil.
Ein laufender SSH-Dienst oder Login allein beweist weder einen
konfigurierten FPGA noch einen sicheren DDR-Zugriff.

Der aktuelle Vollsystem-Build ist noch **nicht** zum Laden freigegeben
(siehe Kapitel 19). Starte hier zunächst die Offline-Runtime.

## 1.3 Quartus Prime 25.1 SC Lite — FPGA-Toolchain

Quartus Prime ist die Entwicklungsumgebung von Intel/Altera für Cyclone-V-FPGAs.
Die Lite Edition ist kostenlos und für den Atlas 16 ausreichend.

**Download:** [Altera Quartus Prime](https://www.altera.com/products/development-tools/quartus-prime) → Lite / 25.1std.
Passendes Paket für das eigene Betriebssystem und separat den Cyclone-V-Device-Support installieren. Entscheidend ist das Zielgerät 5CSEBA6U23I7.

**Installation unter Linux:**
```bash
chmod +x QuartusLiteSetup-25.1*.run
./QuartusLiteSetup-25.1*.run
# Installationspfad hängt von Version und Auswahl ab.
# Cyclone V Device Support beim Setup auswählen
```

**Installation unter Windows:** Setup-Wizard, Cyclone V Support einschließen.

**USB-Blaster-II-Zugriff (Linux):**
Wenn der Programmer den Blaster nicht findet, zunächst USB-
Verbindung, Installationsversion, Gerätetreiber und Zugriff
über die von Altera dokumentierten udev-Regeln prüfen. Eine
pauschale weltweite Schreibfreigabe für alle Geräte eines
Herstellers ist nicht nötig. Der JTAG-Blaster und die serielle
HPS-Konsole sind unterschiedliche USB-Anschlüsse.

## 1.4 Python 3 — Assembler und VM-Übersetzer

Die Werkzeuge `hackasm.py` und `vm2asm.py` benötigen Python 3 (für die reproduzierten Host-Labore eine aktuelle Python-3-Version).

```bash
# Prüfen ob Python 3 vorhanden ist:
python3 --version

# Linux (falls nicht installiert):
sudo apt install python3    # Debian/Ubuntu
sudo dnf install python3    # Fedora

# macOS/Windows: falls nötig python.org oder Paketverwaltung
```

Keine weiteren Abhängigkeiten — `hackasm.py` und `vm2asm.py` verwenden
ausschließlich die Python-Standardbibliothek.

## 1.5 Icarus Verilog + GTKWave — Simulation (optional)

Für die Simulation der SystemVerilog-Module aus diesem Buch ohne Quartus:

```bash
# Debian/Ubuntu:
sudo apt install iverilog gtkwave

# macOS (Homebrew):
brew install icarus-verilog gtkwave

# Schnelltest:
iverilog -g2005-sv -s tb_nand_to_alu -o atlas-lab.vvp Hardware/hack_cpu.sv Doc/labs/nand_to_alu.sv Doc/labs/tb_nand_to_alu.sv
vvp atlas-lab.vvp
# Erwartet: PASS mit 9238 Vergleichen
```

Icarus Verilog und GTKWave sind Open Source. GTKWave zeigt bei
Tests mit erzeugter VCD-Datei Signalverläufe; das obige
Labor erzeugt einen textuellen Vergleich. Quartus-Fitter
und physisches Timing erfordern eigene Werkzeuge.

## 1.6 Erster Test: die Offline-Runtime

Öffne [Classic Runtime 0.1](../Software/simulator/Atlas-16-Classic-Runtime-0.1.html)
als lokale HTML-Datei (herunterladen und im Browser öffnen).
Wähle die Demonstration „21 + 21“, führe 100 Schritte aus und
kontrolliere RAM[0] = 42 (0x002A). Ein Schritt ist eine *retirierte
Instruktion*, nicht ein FPGA-Takt. Anschließend lade und untersuche
ein eigenes kleines Hack-Assembly-Programm.

Für die weiterführende native ROM siehe Kapitel 17. Erst danach
folgt der echte FPGA-Test (Kapitel 19), mit dem geprüften Quartus-Projekt
und einem positiven Timing-Bericht. Ein schwarzer oder weißer Monitor
allein ist kein Nachweis eines laufenden Computers.

---

# 2 Motivation und Ziel

## 2.1 Der Hack-Computer — Stärken und Grenzen

Der Hack-Computer, den du in *Nand2Tetris* (Kapitel 3–6) aufgebaut hast,
ist ein didaktisches Meisterwerk. Aus einfachsten NAND-Gattern entsteht
Schritt für Schritt ein vollständiger, lauffähiger Computer.

Was Hack kann:
- Beliebige Berechnungen in einer einfachen Maschinensprache ausführen
- Über Memory-Mapped IO auf Bildschirm und Tastatur zugreifen
- Als Basis für einen Assembler, eine VM und einen Compiler dienen

Was Hack **nicht** kann:
- Farbe darstellen (nur Schwarz/Weiß, 1 Bit pro Pixel)
- Sounds ausgeben
- Mit der Außenwelt kommunizieren
- Effizient Grafik berechnen (kein Coprozessor)

## 2.2 Das Ziel: Atlas 16

Das Ziel dieses Projekts ist es, den Hack-Computer auf einem echten
FPGA zum Leben zu erwecken und dabei realistischere Hardware hinzuzufügen —
ohne die elegante Einfachheit der Architektur zu zerstören.

Der Computer trägt den Namen **Atlas 16**.

```mermaid
graph LR
    N2T["Nand2Tetris\nHack Computer\n(Software-Simulation)"] -->|"Basis"| HP["Hack+\nArchitektur"]
    HP -->|"Implementierung"| A16["Atlas 16\n(echter FPGA-Computer)"]
```

**Was Hack+ gegenüber Hack anstrebt bzw. logisch implementiert:**
- Ziel ist der Betrieb auf echtem FPGA-Silizium; derzeit laufen funktionale und RTL-Simulationen sowie separate Board-Diagnosen
- Der Hack+-Bildschirmpfad unterstützt einen 256-Farben-Modus; die physische Abnahme steht aus
- Hardware-Sprites ermöglichen flüssige Spielgrafik
- Sound-RTL und digitale Audioübertragung sind logisch geprüft, die physische Vollsystem-Audioausgabe steht aus
- MIDI-Unterstützung und PCM-Samples

**Was sich nicht ändert:**
- Classic bewahrt die originale Hack-ISA und ALU-Semantik; Hack+ ergänzt Wartezustände und präzise Interrupts
- Originale Hack-Programme sind im Classic-Kompatibilitätsmodus für unveränderte Ausführung vorgesehen; logische Tests liegen vor
- Das Prinzip der Memory-Mapped IO bleibt erhalten
- Die Architektur bleibt verständlich und lehrreich

## 2.3 Lernziele dieses Buches

Nach dem Durcharbeiten dieses Buches wirst du:

1. Verstehen, wie ein FPGA funktioniert und was ihn von einem Mikroprozessor unterscheidet
2. Den Hack-Computer in SystemVerilog implementieren können
3. Verstehen, wie Grafikchips, Sound-Chips und Speicher-Controller intern arbeiten
4. Die Schritte zur vollständigen, physisch geprüften Ausführung auf dem DE10-Nano nachvollziehen
5. Eigene Hack+-Programme schreiben, die die neue Hardware nutzen

---

# 3 Die Hack+-Architektur im Überblick

## 3.1 Gesamtarchitektur

Das Herzstück ist die ursprüngliche Hack-Rechenarchitektur. Der HPS
liefert kontrollierten Zugriff auf die Außenwelt und den großen Speicher;
er führt nicht die AtlasOS-Maschinensprache aus.

```mermaid
flowchart TB
  subgraph FPGA["FPGA – Cyclone V"]
    CPU["Hack / Hack+ CPU"] --> ROM["Instruktions-ROM"]
    CPU <--> RAM["32 KiB RAM + 16 KiB Mono-Framebuffer (M10K)"]
    CPU <--> MMIO["MMIO-Decoder"]
    MMIO <--> BANK["Bankfenster"]
    MMIO <--> IRQ["IRQ-Controller"]
    MMIO --> BLIT["Blitter"]
    MMIO --> VIDEO["Video-Prefetch"]
    MMIO --> SPR["Sprite-Engine"]
    MMIO --> AUDIO["Sound / PCM"]
    BANK <--> ARB["5-Master-Burst-Arbiter"]
    BLIT <--> ARB
    VIDEO <--> ARB
    SPR <--> ARB
    AUDIO <--> ARB
    ARB <--> GUARD["DDR-Guard / Backend"]
    VIDEO --> HDMI["HDMI-Ausgabe"]
    SPR --> HDMI
    AUDIO --> HDMI
    MMIO <--> IO["UART, Timer, RTC, Eingabe, Sektorpuffer"]
    MMIO <--> NIC["NE2000 (Entwurf)"]
  end
  subgraph HPS["ARM Cortex-A9 / Linux"]
    HOST["Kontrollierte Loader-, Medien- und Eingabedienste"]
    DDR["DDR3: 128 MiB exklusiv für Atlas"]
    ETH["Ethernet eth0"]
  end
  IO <--> HOST
  GUARD <--> DDR
  NIC -. "geplant: Frame-Dienst" .-> ETH
```

Der lokale Speicher und die monochrome Anzeige sind vom externen
Speicher unabhängig. Der gemeinsame Speicherbus transportiert
16-Bit-Wörter, nicht CPU-Maschinenbefehle. Der FPGA-HPS-DDR-Guard
schützt den reservierten Bereich. Die Ethernet-Verbindung ist im
Diagramm gestrichelt: sie ist ein getesteter *Offline-Entwurf*, noch
keine im Vollsystem gefittete oder angeschlossene Netzwerkkarte.

Quellen: [Top-Level](../Hardware/atlas16_top.sv),
[DDR-Backend](HPS_DDR_BACKEND.md), [Speicherkarte](../Spec/memory_map.json).

## 3.2 Harvard-Architektur

Wie der Original-Hack verwendet Atlas 16 eine **Harvard-Architektur**:
Instruktions- und Datenspeicher sind physisch getrennte Busse.

```mermaid
graph LR
    CPU -->|"pc (15-bit)\nAdresse"| ROM["Instruction ROM\n(read-only)"]
    ROM -->|"instruction (16-bit)"| CPU
    CPU -->|"mem_addr (15-bit, 16-bit-Port)\nmem_out, mem_write"| RAM["Data Memory\n(RAM + MMIO)"]
    RAM -->|"mem_in (16-bit)"| CPU
```

Der Vorteil ist die Trennung von Instruktions- und Datenpfad. Im aktuellen
FPGA-Top sind beide Speicher synchron. FETCH und EXECUTE benötigen
nominal zwei Systemtakte, externe Speicherzugriffe können weitere
Wartezyklen erfordern. Die architektonische Hack-Semantik bleibt erhalten.

Vergleiche: [N2T] Kapitel 5, Abschnitt 5.4 — *Perspective* erklärt,
warum Hack Harvard statt Von-Neumann verwendet.

## 3.3 Memory Map

Der Datenadressraum enthält 32.768 **16-Bit-Wörter** (64 KiB).
Die A-Instruktion stellt eine 15-Bit-Adresse bereit. Ein Wort ist
zwei Bytes; die folgenden Adressen sind Wortadressen. Hardware
und Assembler verwenden die kanonische Datei
[Spec/memory_map.json](../Spec/memory_map.json), derzeit 190
benannte MMIO-Register. Unbenannte Lücken sind reserviert.

| Wortadresse(n) | Gerät | Modus |
|---|---|---|
| 0x0000–0x3FFF | 16.384 RAM-Wörter = 32 KiB | beide |
| 0x4000–0x5FFF | 8.192 Screen-Wörter = 16 KiB | beide |
| 0x6000 | Tastatur, nur lesbar | beide |
| 0x6001–0x600F | Video, Framebuffer-Konfiguration | Hack+ |
| 0x6100–0x617F | 16 Sprite-Attributblöcke | Hack+ |
| 0x6200–0x620A | Blitter | Hack+ |
| 0x6300–0x6331 | Sound/MIDI | Hack+ |
| 0x6400–0x6401 | UART | Hack+ |
| 0x6410–0x6415 | RTC | Hack+ |
| 0x6420–0x6423 | Timer | Hack+ |
| 0x6430 | BANK_CTRL | Hack+ |
| 0x6440–0x6442 | Maus | Hack+ |
| 0x6450–0x6457 | Mailbox-Reservierung (geplant) | Hack+ |
| 0x6460–0x6463 | Gamepad | Hack+ |
| 0x6470–0x647F | IRQ-Controller samt Vektoren | Hack+ |
| 0x6480–0x6486 | Sektortransport | Hack+ |
| 0x6500–0x651F | reserviert; NE2000-Kandidat, noch nicht zugeteilt | — |
| 0x7000–0x7FFF | Bankfenster: 4.096 Wörter = 8 KiB | Hack+ |

Alle Erweiterungen sind im Classic-Modus wirkungslos. Die Tabelle
beschreibt die Dekodierung; sie bedeutet nicht, dass alle Geräte
bereits physisch abgenommen sind. Die vollständige generierte
Registerübersicht findet sich in [MEMORY_MAP.md](../MEMORY_MAP.md).

---

# 4 Was ist ein FPGA?

## 4.1 Von der programmierbaren Logik zum DE10-Nano

Ein fest verdrahtetes TTL-Gatter (Kapitel 5) hat eine festgelegte
Funktion. PLA und PAL ermöglichen dagegen die Programmierung von
Produkttermen aus UND-/ODER-Logik, etwa für einen Adressdekoder.
Die entscheidende Erweiterung liegt darin, auch die Verbindungen
zwischen vielen Logik- und Speicherblöcken programmierbar zu machen.

Das Patent [US4870302, Ross Freeman, Priorität 1984, erteilt 1989](https://patents.google.com/patent/US4870302A/en)
zeigt diesen Aufbau mit konfigurierbaren Logikelementen und
Verbindungswegen. Der XC2064 der frühen Xilinx-Generation setzte
das Konzept 1985 in einer SRAM-konfigurierten Logikmatrix um.
Der [Xilinx-Datenkatalog von 1989, S. 2-55 ff.](https://bitsavers.org/components/xilinx/_dataBooks/1989_Xilinx_Programmable_Gate_Array_Data_Book.pdf#page=84)
spezifiziert 64 Logikblöcke in einem 8×8-Raster und 58 I/O-Blöcke.
Bei
SRAM-Konfiguration muss der FPGA nach dem Einschalten geladen werden.
Im Unterschied dazu speichern andere Technologien die Konfiguration
nichtflüchtig (z.B. Antifuse oder Flash).

Mit wachsender Komplexität rückten spezialisierte Ressourcen in den
Vordergrund: zunächst konfigurierbare Logik und Routing, später
dedizierte Carry-Ketten, SRAM-Blöcke und DSP-Multiplizierer. Nios
oder MicroBlaze sind Beispiele für Prozessoren in programmierbarer
Logik (Softcores). Ein SoC-FPGA ergänzt sie um ein festes Hard
Processor System (HPS). Auf dem DE10-Nano ist der ARM Cortex-A9
nicht aus unseren HDL-Modulen synthetisiert. Der Atlas-Hack-Prozessor
hingegen ist unsere eigene konfigurierbare Schaltung.

Der [Cyclone-V-Herstellerüberblick](https://docs.altera.com/r/docs/683694/current/cyclone-v-device-overview/summary-of-cyclone-v-features)
beschreibt die heutige Kombination aus Logik, ALM-Registern, DSP,
M10K-Speichern und HPS-Peripherie. Das einzelne DE10-Nano mit
5CSEBA6U23I7 und 1 GiB DDR3 ist deshalb sowohl Entwicklungsplattform
als auch Anschauungsobjekt für Hardware-/Software-Co-Design.

**Entwurfsentscheidung:** Statt den ARM als Emulator eines Hack+
zu benutzen, implementieren wir die CPU und ihre zeitkritischen
Grafik-/Audiopfade in der Fabric. Das HPS übernimmt Dienste, die mit
einer kleinen 16-Bit-CPU unnötig schwer wären (Boot, Linux-Treiber,
SD-Karte, Kommunikation). Die Architektur macht den Unterschied
zwischen dem eigenen Prozessor und einem Host-Dienst sichtbar. Der
volle physische Atlas16 ist noch nicht timing-freigegeben (Kapitel 19).

## 4.2 Von der Simulation zur echten Hardware

Im Nand2Tetris-Kurs hast du Schaltungen in **Hack HDL** beschrieben und
in einem Software-Simulator ausgeführt. Das war bequem zum Lernen, aber
die "Hardware" existierte nur virtuell im Arbeitsspeicher deines Computers.

Ein **FPGA** (Field-Programmable Gate Array) ist anders: Es ist ein echter
Chip aus echten Transistoren, der aber frei konfigurierbar ist.

## 4.3 Aufbau eines FPGA

Ein FPGA enthält:

```mermaid
graph TB
    subgraph FPGA_DIE ["FPGA-Die (vereinfacht)"]
        subgraph LUT_ARRAY ["Raster aus Logic Elements"]
            LE1["Logic Element\n(LUT4 + FF)"]
            LE2["Logic Element\n(LUT4 + FF)"]
            LE3["Logic Element\n(LUT4 + FF)"]
            LE4["..."]
        end
        subgraph DSP ["Dedizierte Blöcke"]
            BRAM["Block RAM\n(BRAM)"]
            DSPC["DSP-Blöcke\n(Multiplizierer)"]
            PLL["PLL\n(Taktgenerator)"]
        end
        IO["I/O-Pins"]
    end
```

**Adaptive Logic Module (ALM):** Die generische LUT-4 oben illustriert das Prinzip einer Wahrheitstabelle. Der tatsächliche Cyclone V verwendet eine teilbare LUT-Struktur mit bis zu acht Eingängen und vier Registern pro ALM sowie dedizierte Arithmetikpfade. Quartus kann mehrere logische Funktionen in eine ALM packen. [Herstellerbeschreibung](https://docs.altera.com/r/docs/683694/current/cyclone-v-device-overview/adaptive-logic-module).

**Block RAM (BRAM):** Eingebaute Speicherblöcke. Auf dem Cyclone V sind
das M10K-Blöcke à 10 Kbit. Wir verwenden sie für ROM und schnellen RAM.

**PLL (Phase-Locked Loop):** Erzeugt aus dem Referenztakt weitere Taktsignale innerhalb der zulässigen Multiplikator-, Teiler-, Frequenz- und Jittergrenzen.

## 4.4 Wie kommt die Schaltung in den FPGA?

```mermaid
graph LR
    SV["SystemVerilog\n.sv Dateien"] -->|"Synthese\n(Quartus)"| NETZ["Netzliste\n(Logik und FPGA-Primitiven)"]
    NETZ -->|"Place & Route\n(Quartus Fitter)"| MAP["Belegungsplan\n(welches LE für was)"]
    MAP -->|"Bitstream-\nGenerierung"| BIT["Bitstream\n.sof Datei"]
    BIT -->|"JTAG\n(USB Blaster)"| FPGA["FPGA\nkonfiguriert"]
```

**Synthese:** Quartus übersetzt SystemVerilog in eine Netzliste aus
logischen Funktionen und Zustands-/Speicherstrukturen. Die Technologiemapping-Phase ordnet sie verfügbaren FPGA-Primitiven zu.

**Place & Route (Fitter):** Der Fitter packt und platziert die Funktionen in ALMs, RAM-, DSP- und anderen Blöcken und verbindet sie über das Routing-Netz. Mehrere Funktionsgatter können in einer einzigen ALM zusammenfallen.

**Bitstream:** Eine Binärdatei, die beschreibt, wie alle LUTs und
Verbindungen konfiguriert sind. Beim Einschalten oder auf Befehl wird
sie in den FPGA geladen.

## 4.5 Vier Arten, dieselbe Schaltung zu beschreiben

Eine HDL ist eine Beschreibung von Hardware. Sie ist keine gewöhnliche
Programmiersprache, in der eine CPU einen Befehl nach dem anderen
abarbeitet. Die Beschreibung wird entweder als Ereignismodell simuliert
oder in eine physische Schaltung übersetzt. Ein AND-Gatter wird also
nicht pro Schleifendurchlauf aufgerufen: Es liegt als Schaltung vor
und sein Ausgang folgt den Eingängen nach der Gatterlaufzeit.

Vergleiche vier **äquivalente kombinatorische** Beschreibungen
von y = a AND b. Die Schnittstellennamen sind hier frei gewählt;
sie bestimmen keine physischen Pins.

### Hack-HDL – Hierarchie von Teilchips

```text
CHIP LehrAnd {
    IN a, b;
    OUT y;
    PARTS:
    Nand(a=a, b=b, out=t);
    Nand(a=t, b=t, out=y);
}
```

Der linke Name innerhalb der Klammern benennt jeweils einen Port
des Teilchips, der rechte das angeschlossene Signal im übergeordneten
Chip. `t` ist ein interner Draht. Beide Nand-Instanzen bestehen
gleichzeitig. Nicht der Simulator-Aufruf, sondern die Verdrahtung
definiert die Logik. Der in Nand2Tetris eingebaute DFF besitzt
dagegen einen Zustand; dessen Takt wird vom Simulator verwaltet.
Siehe die Originalaufgaben [Boolean Logic](https://www.nand2tetris.org/project01)
und [Memory](https://www.nand2tetris.org/project03).

### Klassisches Verilog – Netz und kontinuierliche Zuweisung

```verilog
module lehr_and(input wire a, b, output wire y);
    wire t;
    nand(t, a, b);
    nand(y, t, t);
endmodule
```

`module`/ `endmodule` begrenzen einen Schaltungsbaustein,
`input` und `output` definieren seine Schnittstelle. `wire`
ist ein Netz. Das Verilog-Gatterprimitiv `nand` hat seinen
Ausgang als ersten Anschluss. Man kann dieselbe Funktion
direkt als `assign y = a & b;` schreiben. IEEE 1364 war der
Verilog-Sprachstandard, der später in SystemVerilog integriert
wurde. Quelle: [IEEE 1364-2005](https://standards.ieee.org/ieee/1625/3641/).

### SystemVerilog – RTL mit Typ- und Prozessabsicht

```systemverilog
module lehr_and(input logic a, b, output logic y);
    always_comb begin
        y = a & b;
    end
endmodule
```

`logic` ist ein vierwertiger Datentyp (0, 1, X, Z); er
ersetzt nicht automatisch alle Netztypen. Hier hat `y` genau
einen prozeduralen Treiber. `always_comb` beschreibt einen
kombinatorischen Prozess mit impliziter Sensitivität und
zusätzlichen Regeln, insbesondere vollständiger Zuweisung
und exklusiver prozeduraler Treiberschaft. Bei einer einfachen
Funktion ist `assign y = a & b;` noch direkter.

IEEE 1800-2005 führte die SystemVerilog-Erweiterungen ein;
die 2009-Fassung vereinigte Verilog und SystemVerilog in
einem Standard. Quelle: [IEEE 1800-2009](https://standards.ieee.org/ieee/1800/3989/).
Das Atlas-Projekt orientiert sich an einer für Quartus 25.1
und Icarus geeigneten RTL-Teilmenge, nicht am gesamten
Sprachumfang. Nicht jedes standardkonforme Konstrukt ist
synthesefähig oder von jedem Werkzeug identisch unterstützt.

### VHDL – explizite Schnittstelle und Architektur

```vhdl
library ieee;
use ieee.std_logic_1164.all;

entity lehr_and is
  port (a, b : in std_logic;
        y : out std_logic);
end entity;

architecture rtl of lehr_and is
begin
  y <= a and b;
end architecture;
```

`entity` definiert die Schnittstelle, `architecture`
die Implementierung. Die Signalzuweisung `<=` ist hier
konkurrent (außerhalb eines Prozesses), nicht etwa eine
Flankenbeschreibung. `std_logic` benennt ein mehrwertiges
Logiksignal. VHDL ist als IEEE 1076 standardisiert,
siehe [Sprachstandard](https://standards.ieee.org/ieee/1076/5179/).
VHDL ist keine Vorstufe von Verilog; beide Sprachen
entstanden für die Beschreibung realer digitaler Systeme.
Atlas verwendet SystemVerilog für seine eigene RTL.

## 4.6 Bausteine, Instanzen und Busse

Die folgenden Beispiele sind bewusst klein. Die Verweise führen
zu den tatsächlich verwendeten Konstrukten in der Atlas-RTL.

```systemverilog
module bitwahl #(parameter integer W=16) (
    input  logic [W-1:0] a, b,
    input  logic         sel,
    output logic [W-1:0] y
);
    assign y = sel ? b : a;
endmodule
```

- `#(parameter integer W=16)`: Ein Parameter ist bei Elaboration
  festgelegt; er ist kein zur Laufzeit veränderliches Register.
- `[W-1:0]`: gepackter W-Bit-Vektor, bei W=16 Bits 15 bis 0.
- `sel ? b : a`: Multiplexer; wählt bei sel=0 den ersten Input.
- `assign`: kontinuierliche Zuweisung.
- `bitwahl #(.W(8)) auswahl(.a(r), .b(s), .sel(wahl), .y(d));`:
  Einbettung des Moduls mit acht parallelen Datenbits; kein Funktionsaufruf.

Im [hack_cpu.sv](../Hardware/hack_cpu.sv) sitzt ein realer
ALU-Baustein mit benannten Ports. `alu_y` wählt den zweiten
Operanden aus A oder Memory; dies ist genau ein solches MUX-Prinzip.

Ausdrücke über feste Wortbreiten muss man bewusst lesen:

| Ausdruck | Bedeutung |
|---|---|
| `16'h002A` | 16 Bit, hexadezimal, Wert 42 |
| `6'b000010` | 6 Bit binär, Wert 2 (Hack ALU ADD) |
| `word[15]` | höchstes bzw. Vorzeichenbit |
| `word[14:0]` | niederwertige 15 Bit, z.B. Hack-Adresse |
| `{1'b0, word[14:0]}` | expandiert die Adresse ohne Vorzeichen |
| `&`, `\|`, `^`, `~` | bitweises AND, OR, XOR, NOT |
| `&&`, `\|\|`, `!` | boolesche Verknüpfungen, ein Logikergebnis |
| `\|word` | Reduktion: ist mindestens ein Bit gesetzt? |
| `$signed(word)` | dieselben Bits als vorzeichenbehaftet interpretieren |

Die 16-Bit-Addition arbeitet modulo 65.536, damit ist
0xFFFF + 0x0001 = 0x0000. Bei signed Interpretation ist
0xFFFF gleich −1; unsigned gleich 65.535. Vergleiche,
Überträge und Breite von Zwischenergebnissen müssen
explizit festgelegt werden, sonst ist das Bitmuster
zwar legal, die Aussage aber falsch.

### 4.6.1 Wiederholung durch generate

```systemverilog
genvar i;
generate
    for (i=0; i<16; i=i+1) begin: bitmux
        lab_mux m(a[i], b[i], sel, y[i]);
    end
endgenerate
```

Hier entstehen bei Elaboration sechzehn Bausteine mit
eigenen Netzen. Es gibt keinen Schleifenzähler im späteren
Chip. Im Gegensatz dazu ist ein `for` in einem Taktprozess
eine Beschreibung, die der Synthesizer je nach Struktur
in parallele Hardware überführt. Eine FLIP-Flop-Kette
entsteht nicht schon dadurch, dass eine Schleife im Programm
steht. Unser Quartus 25.1 akzeptierte bei Sound und
Sprite-Modulen die Inline-`genvar`-Form nicht; getrennte
Deklaration und Schleife behoben den Fehler. Siehe
[sound_chip.sv](../Hardware/sound_chip.sv).
Das ist ein Parser-/Werkzeugproblem, keine Änderung der
Logik.

### 4.6.2 Auswahl und Vollständigkeit

```systemverilog
always_comb begin
    result = 16'h0000;
    case (operation)
        2'b00: result = a & b;
        2'b01: result = a + b;
        default: result = 16'h0000;
    endcase
end
```

Die Standardzuweisung und der `default` machen den
Ausgang für jeden Eingabepfad definiert. Fehlt bei einem
Pfad eine Zuweisung, müsste der alte Wert erhalten bleiben:
ein unbeabsichtigter Latch. Das führte in der Entwicklung
des [IRQ-Controllers](../Hardware/atlas_irq_controller.sv)
zu einem Quartus-Fehler bei einer bedingt benutzten
Schleifenvariable. Eine explizite Prioritätsauswahl machte
die kombinatorische Absicht eindeutig.

## 4.7 Zustand, Takt und Reset

```systemverilog
always_ff @(posedge clk) begin
    if (rst)
        q <= 16'h0000;
    else if (load)
        q <= d;
end
```

Dieser Block beschreibt einen Satz Register mit
synchronem Reset und Ladefreigabe. Bei der steigenden
Taktflanke wird zuerst Reset ausgewertet, dann load.
Ist keines aktiv, bleibt q erhalten. Der mathematische
Zustand q(t+1) wird aus den Eingaben vor der Flanke
berechnet.

`=` ist eine blockierende Zuweisung; für die Berechnung
kombinatorischer Zwischenergebnisse im Prozess
ist sie sinnvoll. `<=` ist in einem Verilog-/
SystemVerilog-Taktprozess nichtblockierend: Die rechte
Seite wird aus dem alten Zustand ausgewertet, die
Zustandsänderung später gemeinsam vorgenommen. Beispiel:

```systemverilog
always_ff @(posedge clk) begin
    q1 <= d;
    q2 <= q1;
end
```

Nach der ersten Flanke nimmt q1 den Eingang an, q2 den
vorherigen q1-Wert. Nach der folgenden Flanke kann q2
den neuen Wert sehen. Die Initialisierung ist nicht
implizit garantiert. Bei `always_ff @(posedge clk or posedge rst)`
wäre Reset hingegen asynchron; der Ausgang kann sich
auch ohne Clock ändern. Reset-Freigabe in unterschiedlichen
Taktdomänen erfordert besondere Prüfung. Klassisches Verilog
kann mit `always @(posedge clk)` bzw. `always @*` dieselbe
Hardware beschreiben; SystemVerilog spezifiziert die
Designabsicht stärker. Der Takt selbst darf nicht durch
beliebige kombinatorische Gatter glitchbehaftet werden.

### 4.7.1 Speicher als Array

```systemverilog
logic [15:0] mem [0:4095];
always_ff @(posedge clk) begin
    if (wr) mem[addr] <= data;
    rd <= mem[addr];
end
```

Der gepackte Index `[15:0]` bezeichnet das Wort,
der ungepackte Index `[0:4095]` die 4.096 Wortplätze.
Das sind 65.536 Bits oder 8 KiB. Der Lesewert folgt
nach der Taktflanke, nicht unmittelbar. Bei gleichzeitigem
Lesen/Schreiben derselben Adresse muss der Vertrag
(read-first/write-first bzw. bei gemischten Takten
möglicherweise undefiniert) ausdrücklich zum RAM-Typ
und dessen Instanz passen.

Das Array darf nicht unbedacht komplett per Reset
gelöscht werden: Dann kann der Synthesizer statt
M10K-Speichern Tausende Flipflops erzeugen. Genau das
führte zunächst zu einem Ressourcenfehler im Atlas.
Die Top-Variante [hack_ram.sv](../Hardware/hack_ram.sv)
liest danach synchron und verhindert Stores während Reset.
Sie garantiert keine Nullbytes für alle RAM-Adressen
unmittelbar nach Hardware-Reset. Die ROM-/RAM-Geometrie
in Kapitel 6 bezieht sich auf Wörter, nicht Byteadressen.

### 4.7.2 Clock Domain Crossing (CDC)

```
Domäne A           Domäne B, eigener Takt
 Quelle ─────► FF 1 ─────► FF 2 ─────► Empfänger
               ↑           ↑
           Takt B       Takt B
```

Ein asynchron eintreffendes Signal kann die Setup-/Hold-
Zeiten des ersten Flipflops verletzen und vorübergehend
nicht eindeutig 0 oder 1 sein (Metastabilität). Ein
zweistufiger Synchronisierer reduziert die Wahrscheinlichkeit,
dass dies bis zum Empfänger durchschlägt. Er garantiert
aber weder, dass ein kurzer Puls erkannt wird, noch
konsistente Mehrbitdaten. Dazu sind z.B. Toggle/Handshake,
stabile Daten bis Ack oder asynchrone FIFOs nötig.
In Atlas ist [atlas_irq_vblank.sv](../Hardware/atlas_irq_vblank.sv)
ein konkreter Übergang zwischen Pixel-/Systemtakt.
Simulation allein beweist weder Metastabilitäts-Festigkeit
noch die physische Platzierung.

### 4.7.3 Testbench ist nicht Hardware

```systemverilog
initial begin
    a = 1; b = 0;
    #1;
    assert (y === 1'b0) else $fatal(1,"AND falsch");
    $finish;
end
```

`initial` startet die Sequenz in der Simulation,
`#1` wartet eine Zeiteinheit; `===` vergleicht auch
X/Z exakt. `assert` prüft das beobachtete Resultat.
`$fatal` beendet bei Fehler; `$finish` beendet den Test.
Ein FPGA erzeugt dadurch keine physische Sekunde,
keine Textausgabe und keinen Prüfer von selbst.
Einige FPGA-Synthesewerkzeuge erlauben spezielle
Initialisierungskonstrukte für RAMs; das ist kein
allgemeines Syntheseversprechen für beliebige Testbenches.
Die Labordatei in [Kapitel 5](#5-die-hack-cpu-in-systemverilog)
verwendet diese Trennung.

### 4.7.4 Drei unterschiedliche Fehlerklassen

1. **Parser oder Elaboration:** Kennt das Werkzeug die Syntax,
   Module, Typen und Instanzen? Ein erfolgreicher Fix für
   eine Inline-`genvar`-Deklaration beweist noch nicht,
   dass die Funktion korrekt ist.
2. **Synthese/Fitter:** Kann die Logik in die realen Ressourcen
   abgebildet werden? Ein Test mit asynchronem RAM kann
   logisch stimmen, aber keine eingebetteten RAM-Blöcke
   zulassen.
3. **Timing:** Werden nach der Platzierung alle Taktfristen
   erfüllt? Ein negativer Setup-Slack ist ein echter
   ungelöster Fehler, auch bei erfolgreicher Simulation und
   passendem Ressourcenverbrauch. Ein voller Build
   ist noch kein freigegebener Bitstream.

---


# 5 Die Hack-CPU in SystemVerilog

> Die folgenden Listings erklären die ursprüngliche Logik. Die tatsächlich verwendete CPU mit synchronem ROM, Hold und Interrupt-Erweiterung steht in [hack_cpu.sv](../Hardware/hack_cpu.sv); siehe Kapitel 16.

## 5.0 Von der Schaltalgebra zum Rechner – ein praktischer Grundkurs

### 5.0.1 Warum ein NAND-Gatter?

Digitaltechnik begann nicht beim Mikroprozessor. Mit Relais, deren
Kontakte sich elektrisch schließen und öffnen lassen, kann man
eine boolesche Aussage durch eine Schaltung ausdrücken.
Claude Shannon zeigte in seinem 1938 veröffentlichten
[Aufsatz über Relais- und Schaltkreise](https://ieeexplore.ieee.org/abstract/document/5057767/),
wie sich solche Netzwerke mathematisch analysieren und vereinfachen
lassen. Ein Kontakt in Reihe mit einem zweiten entspricht bei
geschlossenem Stromkreis einem AND, parallele Kontakte einem OR.
Bei Transistoren sind die physikalischen Details anders, die
booleschen Zusammenhänge bleiben.

Ein konkretes Beispiel aus der Ära der diskreten Computerlogik
ist der [Texas Instruments SN7400](https://www.ti.com/product/SN7400):
vier bipolare 2-Eingang-NAND-Gatter in einem IC. Spätere TTL-
Familien wie LS und S sowie CMOS-Varianten wie HC behielten diese
logische Funktion, änderten aber u.a. Leistungsaufnahme,
Geschwindigkeit und elektrische Grenzwerte. Der [SN74ACT00](https://www.ti.com/product/SN74ACT00-Q1)
ist ein Beispiel für CMOS mit TTL-kompatiblen Eingängen.
Gleiche Wahrheitstabelle bedeutet nicht gleiche Spannung,
Ausgangsstrom oder Pin-Kompatibilität. Historische ICs
werden hier nicht unmittelbar an das FPGA angeschlossen.

| A | B | AND | NAND | OR | XOR |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 1 | 0 | 0 |
| 0 | 1 | 0 | 1 | 1 | 1 |
| 1 | 0 | 0 | 1 | 1 | 1 |
| 1 | 1 | 1 | 0 | 1 | 0 |

NAND(a,b) = ¬(a ∧ b). Daraus lassen sich alle
kombinatorischen booleschen Funktionen aufbauen. Wir
verwenden NAND deshalb als *didaktisches* elementares
Gatter. Eine echte CMOS-NAND-Stufe lässt sich als zwei
parallel geschaltete p-Kanal-Transistoren zum positiven
Versorgungspotenzial und zwei n-Kanal-Transistoren in
Reihe zur Masse denken. Erst wenn beide Eingänge logisch
hoch sind, ist der Pull-down leitend. Das ist eine
vereinfachte Funktionsbeschreibung, keine elektrische
FPGA-Transistornetzliste.

### 5.0.2 Jeder Knoten: NOT, AND, OR, XOR und Multiplexer

![NOT, AND und OR in IEC-Gatterdarstellung](figures/nand-grundgatter.svg)

Das Rechteck mit & bezeichnet die AND-Funktion; der Kreis
am Ausgang invertiert sie zu NAND. Gleich benannte
Signale in den Schaltbildern sind mit demselben elektrischen
Netz verbunden. So lassen sich alle Verbindungen ohne
mehrdeutige Leitungskreuzungen nachvollziehen.

Wir beschreiben alle folgenden Gatter nur mit NAND.
Jede Zeile ist eine Verdrahtung, die zur gleichen
Zeit wie die anderen Zeilen existiert.

```text
NOT(a):
  y = NAND(a,a)

AND(a,b):
  t = NAND(a,b)
  y = NAND(t,t)

OR(a,b):
  na = NAND(a,a)
  nb = NAND(b,b)
  y  = NAND(na,nb)

XOR(a,b):
  t = NAND(a,b)
  u = NAND(a,t)
  v = NAND(b,t)
  y = NAND(u,v)
```

```mermaid
flowchart LR
  A["a"] --> T["NAND t"]
  B["b"] --> T
  A --> U["NAND u"]
  T --> U
  B --> V["NAND v"]
  T --> V
  U --> Y["NAND y"]
  V --> Y
```

![XOR aus vier NAND-Gattern mit benannten Netzen](figures/xor-nand.svg)

Rechne XOR für a=1 und b=0 durch:
t=1, u=0, v=1, y=1. Bei a=b=1 ergibt sich t=0,
u=v=1, y=0. Die vier NAND-Gatter implementieren
den Unterschied der beiden Eingänge.

Der Multiplexer ist der elektronische Wechselschalter.
Bei s=0 wird a, bei s=1 b ausgewählt.

```text
ns = NAND(s,s)
t  = NAND(a,ns)
u  = NAND(b,s)
y  = NAND(t,u)
```

![Multiplexer mit vier NAND-Gattern](figures/mux-nand.svg)

| s | Ausgewählter Eingang | y |
|---:|---|---|
| 0 | a | a |
| 1 | b | b |

Der Demultiplexer verteilt dagegen Eingang d auf zwei
Ausgänge: y0 = d ∧ ¬s, y1 = d ∧ s. Ein Decoder für
z.B. zwei Adressbits erzeugt vier solche Auswahl-
terme (00, 01, 10, 11). Genau dieses Prinzip entscheidet
später, welcher RAM-Bereich oder welches I/O-Register
angesprochen wird.

**Übung:** Welche NAND-Knotenwerte liefert der MUX bei
a=0, b=1, s=1? ns=0, t=1, u=0, y=1. Bei s=0
sind ns=1, t=1, u=1, y=0.

### 5.0.3 Der Halbaddierer

Wir addieren zunächst nur zwei einzelne Bits. 1 + 1
ergibt im Binärsystem 10: ein Summenbit 0 und einen
Übertrag 1. XOR liefert das Summenbit; AND liefert
den Übertrag.

| A | B | Summe | Übertrag |
|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 |
| 0 | 1 | 1 | 0 |
| 1 | 0 | 1 | 0 |
| 1 | 1 | 0 | 1 |

```
 a ─┬─────► XOR ───► sum
 b ─┤
    └─────► AND ───► carry
```

Mit dem vorherigen XOR- und AND-Aufbau kann jedes
Element des Halbaddierers auf NAND zurückgeführt werden.

### 5.0.4 Der Volladdierer und seine neun NAND-Gatter

In einer mehrstelligen Addition kommt ein dritter Eingang
hinzu: cin ist der Übertrag aus der niedrigeren Stelle.
Der Volladdierer berechnet p = a XOR b, s = p XOR cin,
cout = (a AND b) OR (p AND cin).

| a | b | cin | s | cout |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 0 |
| 0 | 0 | 1 | 1 | 0 |
| 0 | 1 | 0 | 1 | 0 |
| 0 | 1 | 1 | 0 | 1 |
| 1 | 0 | 0 | 1 | 0 |
| 1 | 0 | 1 | 0 | 1 |
| 1 | 1 | 0 | 0 | 1 |
| 1 | 1 | 1 | 1 | 1 |

Mit gemeinsam genutzten Zwischensignalen genügen neun
NAND-Gatter (siehe auch [Labormodul](labs/nand_to_alu.sv)):

```text
gbar = NAND(a,b)
u    = NAND(a,gbar)
v    = NAND(b,gbar)
p    = NAND(u,v)
hbar = NAND(p,cin)
w    = NAND(p,hbar)
z    = NAND(cin,hbar)
sum  = NAND(w,z)
cout = NAND(gbar,hbar)
```

```mermaid
flowchart LR
  A["a"] --> G["NAND gbar"]
  B["b"] --> G
  A --> U["NAND u"]
  G --> U
  B --> V["NAND v"]
  G --> V
  U --> P["NAND p"]
  V --> P
  P --> H["NAND hbar"]
  C["cin"] --> H
  P --> W["NAND w"]
  H --> W
  C --> Z["NAND z"]
  H --> Z
  W --> S["NAND sum"]
  Z --> S
  G --> O["NAND cout"]
  H --> O
```

![Volladdierer: neun NAND-Gatter und vollständige Netzbezeichnungen](figures/volladdierer-nand.svg)

Für a=1, b=0, cin=1 sind gbar=1, u=0,
v=1, p=1, hbar=0, w=z=1, sum=0 und cout=1.
Die binäre Summe ist 10, wie erwartet.

### 5.0.5 Vom Ein-Bit-Addierer zum 16-Bit-Wort

```text
 cin=0
   │
   ▼
 [FA 0] ─c1─► [FA 1] ─c2─► ... ─c15─► [FA 15] ─► c16
   │             │                         │
  s0            s1                        s15
```

Jeder FA erhält a[i], b[i] und den eingehenden Übertrag.
Wir beginnen am niederwertigsten Bit i=0. In einem
einfachen Ripple-Carry-Addierer läuft die Übertragsinformation
im schlechtesten Fall durch alle Stellen. Beispiel:
0x00FF + 1. Erst werden Bits 0 bis 7 von 1 auf 0 gesetzt;
Bit 8 empfängt den Übertrag, wird 1 und stoppt die Kette.
Das Ergebnis ist 0x0100. Hack verwendet feste 16 Bit;
ein Übertrag c16 wird verworfen. 0xFFFF + 1 ergibt 0.

Historisch wurden solche arithmetischen Funktionen
auch als spezialisierte TTL-Bausteine angeboten. Die
[74LS181-ALU](https://www.ti.com/lit/ds/symlink/sn54ls181.pdf)
bearbeitet jeweils vier Bits; mehrere ICs lassen sich
über Übertragssignale zu breiteren Datenpfaden verbinden.
Dazu gab es separate Carry-Lookahead-Bausteine der
182-Familie für schnellere Übertragsbildung.
Beim FPGA steht ein anderer Weg offen:
Die Cyclone-V-ALM enthält dedizierte Addierer
und schnelle interne Übertragsverbindungen
([Herstellerbeschreibung](https://docs.altera.com/r/docs/683375/current/cyclone-v-device-handbook-volume-1-device-interfaces-and-integration/arithmetic-mode)).
Darum darf unsere Produktions-RTL einfach `x2 + y2`
schreiben; Quartus kann die passende Hardware abbilden.
Neun NAND je Volladdierer sind eine Rechenhilfe,
keine Aussage über die Anzahl physischer FPGA-Gatter.

### 5.0.6 Zustand aus Rückkopplung: SR-Latch, D-Latch und DFF

Ein NAND ist zustandslos. Werden zwei NAND-Ausgänge
gegenseitig zurückgeführt, entsteht ein Speicher mit
zwei stabilen Zuständen:

```mermaid
flowchart LR
  S["S̅"] --> N1["NAND 1"]
  R["R̅"] --> N2["NAND 2"]
  N1 --> Q["Q"]
  N2 --> QB["Q̅"]
  Q --> N2
  QB --> N1
```

Q = NAND(S̅,Q̅), Q̅ = NAND(R̅,Q). S̅ und R̅
sind aktiv-low. Der Querbalken bezeichnet invertierte
Logik.

| S̅ | R̅ | Q nach Einschwingen | Funktion |
|---:|---:|---|---|
| 0 | 1 | 1 | Set |
| 1 | 0 | 0 | Reset |
| 1 | 1 | bisheriges Q | Halten |
| 0 | 0 | ungültiger Zustand | vermeiden |

Warum hält 1,1 den Zustand? Wenn Q zuvor 1 und Q̅
0 war, liefern NAND(1,0)=1 und NAND(1,1)=0
wieder dieselben Werte. Für den anderen Zustand
gilt es umgekehrt. Bei der Freigabe des verbotenen
Zustands kann ein reales Latch unbestimmt werden.

Ein D-Latch vermeidet die verbotene Kombination im
idealen stabilen Fall: S̅=NAND(D,E), R̅=NAND(¬D,E).
Bei E=1 folgt Q dem Eingang; bei E=0 bleibt das
letzte Q gespeichert.

```text
          D ──────► NAND(D,E)      ───► S̅ ┐
          D ─NOT──► NAND(NOT D,E) ───► R̅ ├► SR-Latch ► Q
          E ────────────────► beide       ┘
```

Zwei gegensinnig freigegebene D-Latches bilden das
funktionale Master-Slave-Modell eines flankengesteuerten DFF:

```
  D ─► [Master: E = NOT clk] ─► [Slave: E = clk] ─► Q
```

Vor der steigenden Flanke ist der Master transparent,
der Slave hält. Bei der Flanke sperrt der Master;
der Slave übernimmt dessen gespeicherten Wert.
Der reale Schaltkreis verlangt Setup-/Hold-Zeiten,
nicht-überlappende interne Steuersignale bzw. eine
geeignete Flipflop-Implementierung. Die gezeichnete
Rückkopplung ist ein Lernmodell! Ein **wirkliches**
FPGA-Design soll nicht durch beliebige asynchrone
NAND-Schleifen oder invertierte frei erzeugte Takte
nachgebaut werden. Es nutzt die dedizierten Flipflops.
Nand2Tetris behandelt den DFF als eingebautes Primitiv;
in SystemVerilog entspricht die übliche synchrone
RTL-Beschreibung `always_ff @(posedge clk) q <= d;`.
Das historische [SN74LS74A-Datenblatt](https://www.ti.com/product/SN74LS74A)
zeigt ein reales 2-DFF-IC mit zusätzlichem asynchronem
Preset/Clear. Die spätere CMOS-Variante [SN74HC74](https://www.ti.com/product/SN74HC74)
ist funktionsverwandt, aber elektrisch anders.

### 5.0.7 Ein Register, ein Program Counter, ein RAM

Ein Register mit Ladefreigabe besteht funktional aus
einem MUX und DFF pro Bit. Bei load=0 wird Q selbst
als D-Eingang gewählt, bei load=1 der neue Datenwert.

```mermaid
flowchart LR
  D["D"] --> M["MUX"]
  L["load"] --> M
  M --> FF["DFF"]
  CLK["clk"] --> FF
  FF --> Q["Q"]
  Q --> M
```

Sechzehn parallele Elemente bilden das A- oder
D-Register des Hack, fünfzehn das Adressregister PC.
Ein programmierbarer Zähler hat zusätzlich einen
Addierer (+1) und Multiplexer, die zwischen Halten,
Inkrementieren, Laden und Reset wählen:

```
                 +1
                 ↑
 aktueller PC ───┴────► MUX ─► 15 DFF ─► neuer PC
 Sprungziel ──────────► │
 Null ─────────────────► │
             Steuerung: Hold, Jump, Reset
```

Bei einer Blockade verändert sich PC nicht; nach
der nächsten vollständig ausgeführten Instruktion
erhält er normalerweise PC+1 modulo 32.768.
Ein Sprung ersetzt PC durch die Adresse aus A.
Viele adressierbare Register ergeben RAM: Ein
Decoder selektiert das zu schreibende Wort, der
Lesemultiplexer liefert das ausgewählte Wort.
Praktisch verwenden wir eingebettete synchrone
M10K-RAM-Blöcke statt 16.384 einzeln beschriebenen
RAM-Registern. Instruktions-ROM hat im Atlas 32.768
Worte ×16 Bit = 64 KiB und einen kontrollierten
Host-Ladeport, der im normalen Gastbetrieb inaktiv
bleibt.

**Historischer Zusammenhang:** Die Aufteilung einer
CPU in Datenpfad und Steuerwerk existierte vor
einzelnen Mikroprozessorchips. Intel stellte 1971
seinen programmierbaren 4004 für ein Rechnersystem
aus vier Chips vor; der 8008 (1972) und 8080 (1974)
erweiterten das Anwendungsfeld zu 8-Bit-Systemen,
der 8086 (1978) brachte die 16-Bit-x86-Linie.
Quellen: [Intel zum 4004](https://timeline.intel.com/1971/the-first-programmable-microprocessor%3A-the-4004),
[Intel zum 8008](https://www.intel.com/content/www/us/en/history/virtual-vault/articles/the-8008.html),
[Intel zum 8080](https://timeline.intel.com/1974/launching-a-classic%3A-the-8080),
[Intels historische Prozessortabelle](https://www.intel.com/pressroom/kits/quickrefyr.htm).
Nicht alle dieser CPUs besitzen dieselbe Architektur;
Hack ist kein Nachbau des 8086. Die gemeinsame Idee
ist, dass Maschinenbefehle Rechenweg und Datenbewegung
steuern, statt für jede Anwendung neue Schaltungen
zu verdrahten. Bereits IBM System/360 (1964) zeigte
den Wert einer gemeinsamen programmseitigen Architektur
über unterschiedliche Hardwaremodelle hinweg
([Herstellerhistorie](https://www.ibm.com/history/system-360)).
Entsprechend ist die Classic-Kompatibilität ein bewusstes
Designziel des Atlas und kein zufälliger Nebeneffekt.

### 5.0.8 Das Praktikum: echte RTL mit einem NAND-Modell vergleichen

[Lab-Quelltext](labs/nand_to_alu.sv) und
[Testbench](labs/tb_nand_to_alu.sv) sind ein eigenständiges
Lernmodell, nicht Bestandteil des Boardbuilds. Sie bilden
alle kombinatorischen ALU-Stufen mit NANDs nach. Das
16-Bit-Resultat sowie zr/ng werden gegen die reale,
kompaktere `hack_alu`-Instanz verglichen. Das
Registermodell wird separat mit Clock, Reset und load
getestet.

Vom Repository-Root aus unter Linux/Windows mit einer
installierten Icarus-Verilog-Toolchain:

```sh
iverilog -g2005-sv -s tb_nand_to_alu -o atlas-lab.vvp Hardware/hack_cpu.sv Doc/labs/nand_to_alu.sv Doc/labs/tb_nand_to_alu.sv
vvp atlas-lab.vvp
```

Beobachtet: **9.238 vollständige Vergleiche PASS**
(16 Gatter-/Volladdierer-Eingangstupel,
64 Steuerkombinationen ×12×12 Operanden,
6 Registerprüfungen). Die originale CPU-Referenzsuite
prüft zusätzlich dokumentierte ALU-Funktionen und
Instruktionssemantik. Das Lab zeigt funktionale
Äquivalenz auf ausgewählten Testvektoren, keine
elektrische Äquivalenz jedes Transistors und keinen
formalen Beweis aller 2³² Operandenpaare.

**Übung:** Ändere ausschließlich die Laborkopie so,
dass der letzte NAND im XOR irrtümlich ein AND ist.
Der Test muss nun fehlschlagen. Stelle den ursprünglichen
Zustand wieder her. In einer späteren Übung kannst du
einen Breakpoint der [Classic Runtime](../Software/simulator/Atlas-16-Classic-Runtime-0.1.html)
benutzen, um A, D, PC bei einem Maschinenbefehl
zu beobachten. So unterscheiden wir Gatterfunktion
und Instruktionsverhalten.


## 5.1 Wiederholung: Was macht die Hack-CPU?

Die Hack-CPU kennst du aus [N2T] Kapitel 5 (Computer Architecture),
Abschnitt 5.2–5.3. Hier eine kurze Wiederholung.

Die Hack-CPU hat drei Register:

| Register | Bits | Funktion |
|----------|------|----------|
| A        | 16   | Adress- und Datenregister |
| D        | 16   | Datenregister |
| PC       | 15   | Programmzähler |

Sie versteht zwei Instruktionstypen, die du aus [N2T] Kapitel 4
(Machine Language) kennst:

### A-Instruction

```
Bit 15: 0 (Kennzeichen)
Bits 14–0: 15-bit Wert

Effekt: A ← Wert
```

Beispiel: `@42` → binär `0000000000101010` → A = 42

### C-Instruction

```
Bits 15–13: 111 (Kennzeichen)
Bit 12:     a-Bit (0=A als ALU-Eingang, 1=Memory als ALU-Eingang)
Bits 11–6:  comp  (ALU-Funktion, 6 Bit)
Bits 5–3:   dest  (Zielregister: A, D, M)
Bits 2–0:   jump  (Sprungbedingung)

Effekt: dest = comp(D, A oder M)
        wenn Sprungbedingung zutrifft: PC ← A
```

Für eine vollständige Beschreibung der comp-, dest- und jump-Felder
→ [N2T] Kapitel 4, Abschnitt 4.2 (Hack Machine Language Specification).

## 5.2 Die ALU

Die ALU (Arithmetic Logic Unit) kennst du aus [N2T] Kapitel 2
(Boolean Arithmetic), Abschnitt 2.2–2.3.

Sie nimmt zwei 16-bit Operanden x und y sowie 6 Steuerbits
(zx, nx, zy, ny, f, no) und berechnet daraus eine Ausgabe:

| zx | nx | zy | ny | f | no | Funktion |
|---:|---:|---:|---:|---:|---:|---|
| 1 | 0 | 1 | 0 | 1 | 0 | 0 |
| 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| 1 | 1 | 1 | 0 | 1 | 0 | −1 |
| 0 | 0 | 1 | 1 | 0 | 0 | x |
| 1 | 1 | 0 | 0 | 0 | 0 | y |
| 0 | 0 | 1 | 1 | 0 | 1 | NOT x |
| 1 | 1 | 0 | 0 | 0 | 1 | NOT y |
| 0 | 0 | 1 | 1 | 1 | 1 | −x |
| 1 | 1 | 0 | 0 | 1 | 1 | −y |
| 0 | 1 | 1 | 1 | 1 | 1 | x+1 |
| 1 | 1 | 0 | 1 | 1 | 1 | y+1 |
| 0 | 0 | 1 | 1 | 1 | 0 | x−1 |
| 1 | 1 | 0 | 0 | 1 | 0 | y−1 |
| 0 | 0 | 0 | 0 | 1 | 0 | x+y |
| 0 | 1 | 0 | 0 | 1 | 1 | x−y |
| 0 | 0 | 0 | 1 | 1 | 1 | y−x |
| 0 | 0 | 0 | 0 | 0 | 0 | x AND y |
| 0 | 1 | 0 | 1 | 0 | 1 | x OR y |

→ Vollständige Tabelle in [N2T] Kapitel 2, Abschnitt 2.2.

### ALU-Datenfluss

```mermaid
graph LR
    X["x (D-Register)"] --> ZX{"zx=1?\nx:=0"}
    ZX --> NX{"nx=1?\nx:=NOT x"}
    Y["y (A oder mem_in)"] --> ZY{"zy=1?\ny:=0"}
    ZY --> NY{"ny=1?\ny:=NOT y"}
    NX --> F{"f=1?\nADD\nf=0?\nAND"}
    NY --> F
    F --> NO{"no=1?\nout:=NOT out"}
    NO --> OUT["out"]
    NO --> ZR["zr = (out==0)"]
    NO --> NG["ng = out[15]"]
```

### 5.2.1 Die ALU-Stufen am konkreten Signal

Die echte [hack_alu](../Hardware/hack_cpu.sv) arbeitet
ohne eigene Taktleitung. Ihre Eingänge x und y sind
16 Bit breit, comp ist ein 6-Bit-Vektor.
Die Zuweisung
`assign {zx, nx, zy, ny, f, no} = comp;`
zerlegt comp[5:0] in sechs Leitungen. Das ist keine
Softwareliste: sechzehn Datenleitungen pro Operand
und die Steuerleitungen existieren parallel.

Beispiel x=D=21 (0x0015), y=A=21, comp=000010
(addieren):

| Leitung | Wert | Erklärung |
|---|---|---|
| x1 | 0x0015 | zx=0, x bleibt |
| x2 | 0x0015 | nx=0, keine Invertierung |
| y1 | 0x0015 | zy=0, y bleibt |
| y2 | 0x0015 | ny=0, keine Invertierung |
| fout | 0x002A | f=1, Summe 42 |
| pre_out | 0x002A | no=0 |
| zr/ng | 0 / 0 | nicht null, Vorzeichenbit null |

Subtraktion benötigt keinen eigenständigen Subtrahierer.
Beispielsweise comp=010011 für x−y:
x2=NOT x, y2=y, fout=(~x+y) modulo 65536,
pre_out=NOT fout. Mit ~x=−x−1 gilt
~(~x+y)=−(−x−1+y)−1=x−y. Beispiel x=21, y=42
liefert 0xFFEB, als Zweierkomplement −21,
also zr=0 und ng=1. Das ALU-Flag ng ist das
höchste Bit, kein separater Overflow-Indikator.

Die 18 dokumentierten Logikfunktionen der Tabelle
sind eine Auswahl aus den 64 möglichen Steuerworten.
Der Assembler legt das a-Bit zusätzlich fest,
separat von comp[5:0]. Die beiden Rechenpfade
ADD und AND und die MUXe reichen damit aus;
die Auswahl vermeidet eine komplexe Befehlsdekodierung
in der ALU selbst. Die eigentliche Addition wird in
der Hardwarebeschreibung als `+` formuliert,
während das vorstehende NAND-Labor die funktionale
Struktur offenlegt.

### 5.2.2 Der Datenpfad der tatsächlichen CPU

```mermaid
flowchart TB
  ROM["ROM: 16-Bit-Instruktion"] --> DEC["Decoder: A / C, a, comp, dest, jump"]
  AR["A-Register: 16 Bit"] --> AM["A oder M – MUX"]
  AR --> ADDR["Low 15 Bits – Datenadresse"]
  ADDR --> MEM["RAM / Screen / MMIO"]
  MEM --> AM
  DR["D-Register: 16 Bit"] --> X["x"]
  AM --> Y["y"]
  X --> ALU["hack_alu"]
  Y --> ALU
  DEC --> ALU
  ALU --> OUT["16-Bit-Resultat"]
  OUT --> W["Ziel-MUXe / Store beim retire"]
  W --> AR
  W --> DR
  W --> MEM
  ALU --> FLAGS["zr/ng"]
  FLAGS --> J["Sprungdecoder"]
  DEC --> J
  AR --> J
  J --> PC["PC: 15 Bit, +1 / Sprung"]
  DEC --> W
  PC --> ROM
```

Der MUX für den PC benutzt das alte A-Register.
Bei einer A-Instruktion kommt die neue A-Belegung
direkt aus instruction[14:0]. Bei einer C-Instruktion
legt dest fest, ob A, D und/oder M die ALU-Ausgabe
übernehmen. Die in der RTL definierten Netze
`next_a`, `next_d`, `next_pc` beschreiben den
Zustand nach Abschluss desselben Befehls; ein
`always_ff` übernimmt sie bei der nächsten
zuständigen Flanke.

Für eine C-Instruktion sind die Sprungbits keine
Adresse, sondern eine Bedingungsmaske: JGT erfordert
!ng && !zr, JEQ erfordert zr, JLT erfordert ng;
ein unbedingt gewählter Sprung ignoriert beide.
Der Sprungdecoder ist kombinatorisch; der PC
verändert sich dennoch erst an der Flanke.

#### Ein vollständiges Programm verfolgen

```asm
@21
D=A
@21
D=D+A
@0
M=D
```

| PC vor Retire | Instruktion | Maschinenwort | A danach | D danach | RAM[0] |
|---:|---|---|---:|---:|---:|
| 0 | @21 | 0x0015 | 21 | 0 | 0* |
| 1 | D=A | 0xEC10 | 21 | 21 | 0* |
| 2 | @21 | 0x0015 | 21 | 21 | 0* |
| 3 | D=D+A | 0xE090 | 21 | 42 | 0* |
| 4 | @0 | 0x0000 | 0 | 42 | 0* |
| 5 | M=D | 0xE308 | 0 | 42 | 42 |

* Die Tabelle startet in einer bewusst genullten
  Simulationsfixture. Physisch ist der RAM nach Reset
  nicht pauschal null. Für diesen Programmablauf
  spielt der alte RAM[0]-Wert keine Rolle.

Bei `D=D+A` (0xE090) sind die Bits:
111 | 0 | 000010 | 010 | 000. Also C-Befehl,
zweiter Operand A, ADD, Ziel D, kein Sprung.
Beim Befehl `M=D` ist die Zielmaske 001; die
Schreibfreigabe wird aus `retire && mem_write_intent`
gebildet. Der in Kapitel 4 beschriebene Multiplexer
und die Flipflops reichen aus, die ganze
Maschineninstruktion nachzuvollziehen.

**Übung:** Vor einer C-Instruktion sei A=100 und D=42.
`AM=D;JMP` speichert 42 in RAM[100], setzt A=42 und
springt nach PC=100, nicht nach 42. Grund: Adresse
und Sprungziel verwenden das alte A, die neuen
Zielregister übernehmen erst an der Flanke den
Ausgabewert. Das ist besonders wichtig bei der
Kompatibilitätsprüfung.

### 5.2.3 FETCH, EXECUTE und Hold: der Übergang zu echter Hardware

Im Top-Level werden `SYNC_ROM=1`, `STALLABLE=1` und
`IRQ_EXT=1` für die CPU-Instanz gewählt. Classic-Modus
inhibiert die IRQ-Erweiterung. Die Instruktions-ROM
[liest synchron](../Hardware/hack_rom.sv): Ein anliegender
PC wird erst an der Flanke in einen Instruktionswert
übersetzt. Analog liest der synchron konfigurierte
[hack_ram](../Hardware/hack_ram.sv) die schon stabile
Adresse A. Die CPU hat deshalb die zusätzlichen
FETCH-/EXECUTE-Phasen.

| Phase vor Flanke | Hold | Aktion |
|---|---:|---|
| FETCH | 0 | ROM und lokaler RAM lesen; Übergang zu EXECUTE |
| EXECUTE | 0 | Instruktion vollständig übernehmen, ggf. Store; FETCH |
| FETCH | 1 | Phasenzustand/Register halten |
| EXECUTE | 1 | kein Retire, kein Store, Register und Phase halten |

Bei einer externen Transaktion hält der Controller
den passenden gelesenen M-Wert bis Retire. Die ALU bleibt
kombinatorisch; die CPU führt nicht erneut einen
Schreibpuls aus, solange sie blockiert ist. Die
extra Flipflop-Zustände `saved_a`, `saved_d`,
`saved_pc` und `context_valid` werden nur in der
IRQ-Erweiterung verwendet; die eigentliche Hack-ALU
hat sich dadurch nicht verändert. Zur präzisen
IRQ-Eintritts- und Rückkehrsemantik siehe Kapitel 16.4.

Damit verstehen wir, warum der Atlas keinen komplett
neuen Prozessor brauchte, um große Speicher und Geräte
anzubinden: Der sichtbare Befehlsvertrag bleibt stabil,
die internen Zeit- und Busverträge werden erweitert.


## 5.3 SystemVerilog-Implementierung

Jetzt übersetzen wir die Hack-CPU in echtes SystemVerilog.
Wir beginnen mit einem **Package** — einer Sammlung gemeinsamer
Typdefinitionen, die von allen CPU-Modulen geteilt werden.

### 5.3.1 Package: `hack_cpu_pkg`

```systemverilog
// hack_cpu.sv — Package-Deklaration
package hack_cpu_pkg;

    // ---------------------------------------------------------------
    // Instruktionstyp
    // In Hack ist Bit 15 der Instruktion das Unterscheidungsmerkmal:
    // Bit 15 = 0 → A-Instruction
    // Bit 15 = 1 → C-Instruction
    // Das 'enum' macht diesen Unterschied im Code explizit sichtbar.
    // ---------------------------------------------------------------
    typedef enum logic {
        A_INST = 1'b0,
        C_INST = 1'b1
    } inst_type_t;

    // ---------------------------------------------------------------
    // C-Instruction als Packed Struct
    // Ein 'struct packed' erlaubt uns, die 16-bit Instruktion in
    // ihre benannten Felder zu zerlegen — ohne manuelle Bit-Masken.
    // Vergleiche: [N2T] Kapitel 4, Abschnitt 4.2.3
    // ---------------------------------------------------------------
    typedef struct packed {
        logic        marker;  // Bit 15: immer 1 (C-Instruction)
        logic [1:0]  ones;    // Bits 14-13: immer 11
        logic        a_bit;   // Bit 12: 0=ALU liest A, 1=ALU liest M
        logic [5:0]  comp;    // Bits 11-6: ALU-Funktion (zx nx zy ny f no)
        logic [2:0]  dest;    // Bits 5-3: Ziel (A=Bit2, D=Bit1, M=Bit0)
        logic [2:0]  jump;    // Bits 2-0: Sprungbedingung
    } c_inst_t;

    // ---------------------------------------------------------------
    // Dest-Bits (Bit 5-3 der C-Instruction)
    // dest[2]=A, dest[1]=D, dest[0]=M
    // Mehrere können gleichzeitig gesetzt sein: z.B. dest=011 → D und M
    // ---------------------------------------------------------------
    localparam logic [2:0] DEST_NULL = 3'b000;
    localparam logic [2:0] DEST_M    = 3'b001;
    localparam logic [2:0] DEST_D    = 3'b010;
    localparam logic [2:0] DEST_MD   = 3'b011;
    localparam logic [2:0] DEST_A    = 3'b100;
    localparam logic [2:0] DEST_AM   = 3'b101;
    localparam logic [2:0] DEST_AD   = 3'b110;
    localparam logic [2:0] DEST_AMD  = 3'b111;

    // ---------------------------------------------------------------
    // Jump-Bits (Bits 2-0 der C-Instruction)
    // Sprung findet statt wenn: Bedingung UND inst_type==C_INST
    // ---------------------------------------------------------------
    localparam logic [2:0] JMP_NULL = 3'b000; // nie
    localparam logic [2:0] JMP_JGT  = 3'b001; // out > 0
    localparam logic [2:0] JMP_JEQ  = 3'b010; // out = 0
    localparam logic [2:0] JMP_JGE  = 3'b011; // out >= 0
    localparam logic [2:0] JMP_JLT  = 3'b100; // out < 0
    localparam logic [2:0] JMP_JNE  = 3'b101; // out != 0
    localparam logic [2:0] JMP_JLE  = 3'b110; // out <= 0
    localparam logic [2:0] JMP_JMP  = 3'b111; // immer

endpackage
```

### 5.3.2 Modul: `hack_alu`

Die ALU ist rein **kombinatorisch** — sie hat keinen Takt und kein
Gedächtnis. Für jeden Eingangsvektor liefert sie sofort (innerhalb
einer Gatterverzögerung) das Ergebnis.

```systemverilog
// ---------------------------------------------------------------
// hack_alu: Die Hack ALU
//
// Eingänge:
//   x    : erster Operand (D-Register)
//   y    : zweiter Operand (A-Register oder Memory)
//   comp : 6 Steuerbits [zx, nx, zy, ny, f, no]
//
// Ausgänge:
//   out  : Ergebnis der ALU-Operation
//   zr   : 1 wenn out == 0  ("zero flag")
//   ng   : 1 wenn out < 0   ("negative flag", = Bit 15)
//
// Referenz: [N2T] Kapitel 2, Abschnitt 2.2
// ---------------------------------------------------------------
module hack_alu (
    input  logic [15:0] x,
    input  logic [15:0] y,
    input  logic  [5:0] comp,
    output logic [15:0] out,
    output logic        zr,
    output logic        ng
);
    // Steuerbits benennen — lesbarer als comp[5], comp[4], ...
    logic zx, nx, zy, ny, f, no;
    assign {zx, nx, zy, ny, f, no} = comp;

    // ---------------------------------------------------------------
    // Stufe 1: x vorverarbeiten
    // zx=1: x wird auf 0 gesetzt (MUX: wähle 0 statt x)
    // nx=1: x wird bitweise negiert (NOT)
    // ---------------------------------------------------------------
    logic [15:0] x_after_zx;
    logic [15:0] x_after_nx;

    assign x_after_zx = zx ? 16'h0000 : x;
    assign x_after_nx = nx ? ~x_after_zx : x_after_zx;

    // ---------------------------------------------------------------
    // Stufe 2: y vorverarbeiten (identische Logik wie x)
    // ---------------------------------------------------------------
    logic [15:0] y_after_zy;
    logic [15:0] y_after_ny;

    assign y_after_zy = zy ? 16'h0000 : y;
    assign y_after_ny = ny ? ~y_after_zy : y_after_zy;

    // ---------------------------------------------------------------
    // Stufe 3: Funktion anwenden
    // f=0: bitweises AND
    // f=1: Addition (16-bit, der Überlauf wird ignoriert)
    // ---------------------------------------------------------------
    logic [15:0] func_out;
    assign func_out = f ? (x_after_nx + y_after_ny)
                       : (x_after_nx & y_after_ny);

    // ---------------------------------------------------------------
    // Stufe 4: Ausgabe nachverarbeiten
    // no=1: Ergebnis bitweise negieren
    // ---------------------------------------------------------------
    logic [15:0] pre_out;
    assign pre_out = no ? ~func_out : func_out;

    // ---------------------------------------------------------------
    // Ausgabe + Flags
    // ng: Bit 15 ist das Vorzeichen-Bit (Zweierkomplement)
    // zr: alle 16 Bits sind 0
    // ---------------------------------------------------------------
    assign out = pre_out;
    assign ng  = pre_out[15];
    assign zr  = (pre_out == 16'h0000);

endmodule
```

**Warum keine `always`-Blöcke?** Diese ALU verwendet ausschließlich
`assign`-Anweisungen. Das sind direkte Verbindungen — wie Drähte mit
eingebauten Gattern. In Hardware entspricht jede Zeile einem
Schaltkreis, der parallel und sofort reagiert.

### 5.3.3 Modul: `hack_cpu`

```systemverilog
// ---------------------------------------------------------------
// hack_cpu: Die vollständige Hack CPU
//
// Schnittstelle exakt nach [N2T] Kapitel 5, Abschnitt 5.2.4:
//
//   instruction : 16-bit Instruktionswort (vom Instruction ROM)
//   mem_in      : 16-bit Eingabe vom Datenspeicher (Memory[A])
//   reset       : synchroner Reset — setzt PC auf 0
//
//   mem_out     : Schreibwert für Datenspeicher
//   mem_addr    : Adresse des Datenspeichers (= Register A)
//   mem_write   : Schreibfreigabe (1 = schreiben)
//   pc          : Programmzähler (Adresse der nächsten Instruktion)
//
// Implementierungshinweis: [N2T] Kapitel 5, Abschnitt 5.3.2
// ---------------------------------------------------------------
module hack_cpu
    import hack_cpu_pkg::*;
(
    input  logic        clk,
    input  logic        rst,
    input  logic [15:0] instruction,
    input  logic [15:0] mem_in,
    output logic [15:0] mem_out,
    output logic [15:0] mem_addr,
    output logic        mem_write,
    output logic [14:0] pc
);

    // ---------------------------------------------------------------
    // Interne Register (flip-flop-basiert → always_ff)
    // A und D sind 16-bit breite Register — wie in [N2T] Kapitel 3
    // PC ist 15-bit (Hack hat max. 32K Instruktionen im ROM)
    // ---------------------------------------------------------------
    logic [15:0] reg_a;
    logic [15:0] reg_d;
    logic [14:0] reg_pc;

    // ---------------------------------------------------------------
    // Instruktion dekodieren
    // inst_type_t'(...) ist ein Type-Cast: wir interpretieren Bit 15
    // als den enum-Typ inst_type_t.
    // ---------------------------------------------------------------
    inst_type_t inst_type;
    assign inst_type = inst_type_t'(instruction[15]);

    // Das C-Instruction-Struct über die Instruktion legen
    c_inst_t c;
    assign c = c_inst_t'(instruction);

    // ---------------------------------------------------------------
    // ALU-Eingänge verdrahten
    //
    // x ist immer D-Register (der zweite Operand in Hack)
    //
    // y hängt vom a-Bit ab:
    //   a_bit = 0 → y = A-Register   (z.B. D+A, D&A)
    //   a_bit = 1 → y = Memory[A]    (z.B. D+M, D&M)
    //
    // Wichtig: comp-Bits werden nur bei C-Instructions ausgewertet.
    // Bei A-Instructions ist das comp-Feld bedeutungslos.
    // ---------------------------------------------------------------
    logic [15:0] alu_y;
    assign alu_y = (inst_type == C_INST && c.a_bit) ? mem_in : reg_a;

    logic [15:0] alu_out;
    logic        alu_zr, alu_ng;

    hack_alu alu_inst (
        .x    (reg_d),
        .y    (alu_y),
        .comp (c.comp),
        .out  (alu_out),
        .zr   (alu_zr),
        .ng   (alu_ng)
    );

    // ---------------------------------------------------------------
    // Datenspeicher-Schnittstelle
    //
    // mem_addr = A-Register: Die CPU gibt immer die aktuelle
    // Adresse aus — das Lesen ist kostenlos (kombinatorisch).
    //
    // mem_write: nur bei C-Instruction mit gesetztem dest[0] (M-Bit)
    // ---------------------------------------------------------------
    assign mem_addr  = reg_a;
    assign mem_out   = alu_out;
    assign mem_write = (inst_type == C_INST) && c.dest[0];

    // ---------------------------------------------------------------
    // Sprunglogik (kombinatorisch)
    //
    // Wir prüfen die jump-Bits gegen die ALU-Flags.
    // Ein Sprung findet statt, wenn:
    //   1. Wir eine C-Instruction ausführen (inst_type == C_INST)
    //   2. Die Bedingung erfüllt ist (do_jump == 1)
    //
    // Wenn gesprungen wird: PC ← A (Sprungziel steht immer in A)
    // ---------------------------------------------------------------
    logic do_jump;

    always_comb begin
        unique case (c.jump)
            JMP_NULL: do_jump = 1'b0;
            JMP_JGT:  do_jump = ~alu_ng & ~alu_zr;  // out > 0
            JMP_JEQ:  do_jump =  alu_zr;             // out = 0
            JMP_JGE:  do_jump = ~alu_ng;             // out >= 0
            JMP_JLT:  do_jump =  alu_ng;             // out < 0
            JMP_JNE:  do_jump = ~alu_zr;             // out != 0
            JMP_JLE:  do_jump =  alu_ng | alu_zr;   // out <= 0
            JMP_JMP:  do_jump = 1'b1;                // immer
        endcase
    end

    logic jump_taken;
    assign jump_taken = (inst_type == C_INST) && do_jump;

    // ---------------------------------------------------------------
    // Register-Updates — synchron zur steigenden Taktflanke
    //
    // Hier verwenden wir always_ff, weil das Flip-Flops sind.
    // In Hardware: Jedes Register ist ein D-Flip-Flop (DFF), wie in
    // [N2T] Kapitel 3 eingeführt.
    //
    // A-Register wird geladen bei:
    //   - A-Instruction: lade den 15-bit Wert der Instruktion
    //   - C-Instruction mit dest[2] gesetzt: lade ALU-Ausgabe
    //
    // D-Register wird geladen bei:
    //   - C-Instruction mit dest[1] gesetzt: lade ALU-Ausgabe
    //
    // PC wird geladen bei:
    //   - Sprung: PC ← A (Bits 14:0)
    //   - kein Sprung: PC ← PC + 1
    //   - Reset: PC ← 0
    // ---------------------------------------------------------------
    always_ff @(posedge clk) begin
        if (rst) begin
            reg_a  <= 16'h0000;
            reg_d  <= 16'h0000;
            reg_pc <= 15'h0000;
        end else begin
            // A-Register
            if (inst_type == A_INST)
                reg_a <= {1'b0, instruction[14:0]};
            else if (c.dest[2])
                reg_a <= alu_out;

            // D-Register
            if (inst_type == C_INST && c.dest[1])
                reg_d <= alu_out;

            // Program Counter
            if (jump_taken)
                reg_pc <= reg_a[14:0];
            else
                reg_pc <= reg_pc + 15'h0001;
        end
    end

    assign pc = reg_pc;

endmodule
```

## 5.4 Timing-Diagramm: Eine C-Instruction ausführen

Betrachten wir, was bei der Instruktion `D=D+A` passiert
(comp=`000010`, dest=`010`, jump=`000`, a_bit=`0`):

```
Takt:          __|‾‾|__|‾‾|__|‾‾|

instruction:   [  D=D+A  ][nächste]
               ──────────────────

(kombinatorisch, sofort):
alu_y:         [   reg_a  ]
alu_out:       [   D+A    ]
do_jump:       [   0      ]
mem_write:     [   0      ]

(bei steigender Flanke gespeichert):
reg_d:         [alt]──────[D+A]──
reg_pc:        [n] ────── [n+1]──
```

Die ALU rechnet **während des gesamten Taktzyklus** kombinatorisch.
Erst an der steigenden Taktflanke werden die Ergebnisse in die
Register übernommen. Dies entspricht genau dem Prinzip aus
[N2T] Kapitel 3, Abschnitt 3.1 (Time Matters).

## 5.5 Testbench

Siehe `Hardware/tb_hack_cpu.sv` — die Testbench simuliert 8 Test-
szenarien und überprüft automatisch die Ausgaben.

Ausführen in Quartus: `Simulation → Run Functional Simulation`

---

# 6 Speicher: RAM, ROM und SDRAM

## 6.1 Von der Speicherzelle zum adressierten Wort

Kapitel 5 hat gezeigt, wie ein Flipflop ein Bit am Takt übernimmt.
Ein 16-Bit-Register besteht funktional aus 16 solcher Zellen.
Wie wird daraus RAM? Wir geben jedem Register eine Nummer und
ergänzen zwei Schaltungen: Adressdekoder und Lesemultiplexer.

### 6.1.1 Ein RAM4 aus Registern

Vier 16-Bit-Register benötigen 64 Zustandsbits. Zwei Adressbits
wählen eines der vier Wörter. Mit Adresse A1:A0 und Schreibfreigabe
WE ist beispielsweise das Lade-Signal L2 = WE ∧ A1 ∧ ¬A0.

| A1 | A0 | gewähltes Wort | Load-Vektor bei WE=1 (L3..L0) |
|---:|---:|---:|---:|
| 0 | 0 | 0 | 0001 |
| 0 | 1 | 1 | 0010 |
| 1 | 0 | 2 | 0100 |
| 1 | 1 | 3 | 1000 |

Bei WE=0 sind alle vier Ladesignale null. Der Ausgangsmultiplexer
wählt unabhängig davon eines der vier gespeicherten Wörter.

```text
 A[1:0] ──┬──> 2:4-Decoder ──┬─ L0 ──> Register 0 ──┐
 WE ──────┘                  ├─ L1 ──> Register 1 ──┤
                             ├─ L2 ──> Register 2 ──┼─> MUX4 ──> Q[15:0]
 D[15:0] ───────────────────>└─ L3 ──> Register 3 ──┘      ↑
       D geht an ALLE Register                           A[1:0]
```

Beispiel: A=2, D=0x1234, WE=1 bei der steigenden Taktflanke.
Nur Register 2 übernimmt das Wort. Danach liest A=2 den Wert
0x1234. Der Speicherinhalt bleibt bestehen, bis ein neuer Schreib-
zugriff erfolgt. Das ist das logische Prinzip, nicht die tatsächliche
Transistorschaltung eines dichten SRAM-Chips.

### 6.1.2 Von Kernspeicher über DRAM zu FPGA-BRAM

Bei magnetischem Kernspeicher codiert die Magnetisierung eines
kleinen Ringkerns das Bit. Ein Lesevorgang kann den Zustand
zerstören; der Speichercontroller stellt ihn anschließend wieder her.
1967 reichte Robert Dennard sein [IBM-Patent US3387286](https://patents.google.com/patent/US3387286A/en)
für dynamische Halbleiterspeicherzellen ein. Die kompakte
Ein-Transistor-/Kondensator-Variante ist ein Grundprinzip späterer DRAMs.

Der Intel 1103 (1970) ist ein historisch bedeutendes frühes
1024-Bit-DRAM. Wie der zeitgenössische [Intel-Datenkatalog 1978, S. 3-4 ff.](https://www.bitsavers.org/components/intel/_dataBooks/1978_Intel_Component_Data_Catalog.pdf)
zeigt, war die Schnittstelle noch weit von einem heutigen
einfachen SRAM-Port entfernt. Speicherleitungen, Auffrischung und
Takt-/Steuerbedingungen mussten externe Schaltungen erzeugen.
Das [Original der 1103-Werbung im Computer History Museum](https://www.computerhistory.org/revolution/digital-logic/12/280/1466)
zeigt, gegen welche etablierte Speichertechnologie Intel antrat.
Ein 16-Bit-Wort aus 1-Bit-Chips erforderte 16 Chips parallel.
Heute integriert ein Chip Millionen bis Milliarden Bits und
organisiert sie in Bänken, Zeilen und Spalten.

```text
 SRAM-Zelle (Prinzip)         DRAM-Zelle (1T1C-Prinzip)

  Bitline   Bitline#              Wordline ── Gate
     |          |                              |
  Zugriff    Zugriff             Bitline ── Schalter ── C
     |          |                                      |
     Q <─INV── Q#                                 Referenz
       ──INV─>
      stabile Rückkopplung       Ladung nachlesen + auffrischen
```

SRAM hält den Zustand bei vorhandener Versorgung durch positive
Rückkopplung; DRAM braucht periodische Auffrischung. SRAM ist
für kleine schnelle Speicher sinnvoll. DRAM ermöglicht bei
gleicher Chipfläche eine höhere Bitdichte. Beide sind flüchtig.
ROM bezeichnet dagegen die *Nutzungsart* eines Speichers,
nicht automatisch eine bestimmte physische Zelle. Der [Intel 1702A
im Datenkatalog von 1975, S. 3-11 ff.](https://www.bitsavers.org/components/intel/_dataBooks/1975_Intel_Data_Catalog.pdf)
speicherte 256 achtbittige Wörter und ließ sich außerhalb des
normalen Lesebetriebs programmieren und per UV-Licht löschen.
Zum Nachladen des Hack-Programms brauchen wir weder EPROM noch
UV-Licht: Der HPS schreibt das FPGA-Block-RAM über einen
gesonderten Port.

### 6.1.3 Block-RAM statt tausender Flipflops

Ein ALM ist nicht einfach ein einzelnes NAND-Gatter. Der [Cyclone-V-
Hersteller](https://docs.altera.com/r/docs/683694/current/cyclone-v-device-overview/adaptive-logic-module)
beschreibt teilbare LUT-Strukturen, Register und schnelle
Arithmetikpfade. Für eine große, regelmäßig adressierte
Speicherbank wäre eine Implementierung aus solchen Registern
ineffizient: zusätzlich zu allen Zustandsbits entstünden große
Dekoder und Lesemultiplexer. M10K-Blöcke enthalten physisch je
10.240 Bit SRAM und eigene Adress-/Datenports, MLABs kleinere
verteilte Speicher (siehe [Embedded Memory Modes](https://docs.altera.com/r/docs/683375/current/cyclone-v-device-handbook-volume-1-device-interfaces-and-integration/embedded-memory-modes)
und [Konfigurationen](https://docs.altera.com/r/docs/683375/current/cyclone-v-device-handbook-volume-1-device-interfaces-and-integration/embedded-memory-configurations)).

| Lokaler Speicher | Wörter × Wortbreite | Kapazität | logische Ports |
|---|---:|---:|---|
| Instruktions-ROM | 32768 × 16 | 64 KiB | CPU-Lesen, HPS-Schreiben |
| Datenspeicher | 16384 × 16 | 32 KiB | CPU-Lesen/-Schreiben |
| Classic Screen | 8192 × 16 | 16 KiB | CPU-Lesen/-Schreiben, Pixel-Lesen |

Das ergibt 917.504 Speicherbits, aber nicht genau 90 M10K:
Wortbreite, erlaubte Portmodi und Blockpackung können zusätzlichen
Platz benötigen. Im vollständigen Fitter-Bericht sind 992.512
eingebettete Bits und 149 RAM-Blöcke belegt; das umfasst auch
andere Speicher. Die konkrete Zuordnung ist aus dem Fitter-Bericht
abzulesen, nicht aus einer Division der Gesamtkapazität.

### 6.1.4 Die echten Module und ihre Taktschnittstellen

[Hardware/hack_rom.sv](../Hardware/hack_rom.sv) trennt den
15-Bit-PC vom HPS-Schreibport. Der Worttyp ist 16 Bit. Es
gibt kein Reset, das alle ROM-Wörter löscht; die HPS-Loader-Logik
verhindert die gleichzeitige Ausführung eines halbfertigen Programms.

```systemverilog
// Aus dem echten Modul, auf den Speicherpfad reduziert:
logic [15:0] rom_mem [0:ROM_DEPTH-1];
always_ff @(posedge clk)
    instruction <= rom_mem[pc];
always_ff @(posedge clk)
    if (wr_en) rom_mem[wr_addr] <= wr_data;
```

[Hardware/hack_ram.sv](../Hardware/hack_ram.sv) besitzt die
Variante SYNC_READ=1; [atlas16_top.sv](../Hardware/atlas16_top.sv)
wählt sie ausdrücklich aus. Der ältere asynchrone Lesemodus bleibt
für eigenständige Lehr-/Kompatibilitätstests bestehen. Der echte
Fitter konnte zunächst die Speicher aus dem asynchronen
Vollsystem nicht als RAM-Blöcke abbilden. Die Fehlermeldung
276003 erklärte sich durch die zu große Zahl verbleibender
Register. Eine Änderung der Speicherport-Semantik musste den
bereits vorhandenen FETCH-/EXECUTE-Vertrag bewahren.

| Flanke | PC / A | RAM-/ROM-Wirkung | CPU-Wirkung |
|---|---|---|---|
| FETCH | stabil | Instruktion und lokales M werden gelesen | noch keine Instruktionsausführung |
| EXECUTE | Ergebnis des FETCH liegt an | ggf. Schreiben an die alte A-Adresse | A/D/PC werden aktualisiert |
| nächster FETCH | neues A, neuer PC | neue Wörter werden gelesen | nächster Zyklus |

Das getrennte SCREEN-Leseregister läuft am Pixeltakt; bei exakt
gleichzeitigem Lesen und Schreiben desselben Wortes über beide
Taktdomänen ist das Ergebnis der Kollision nicht definiert,
der nächste Scan erhält den neuen Inhalt.
Die CPU kann SCREEN auch zurücklesen. Reset verhindert Writes,
löscht RAM und SCREEN nicht; der Software-Start muss benötigte
Bereiche selbst initialisieren.

**Adressdekoder:** Von den 15 CPU-Adressbits reichen im lokalen
Bereich 14 für RAM, 13 für SCREEN. Ist Adresse 0x4012 gewählt,
wird SCREEN-Offset 0x12 gelesen oder geschrieben, nicht RAM 0x12:
die oberen Bits entscheiden über den Zielbaustein.

```text
 CPU-Adresse ───► Decoder ─┬─ 0000..3FFF → RAM (A[13:0])
                          ├─ 4000..5FFF → SCREEN (A[12:0])
                          ├─ 6000       → KBD (nur lesen)
                          ├─ 6001..6FFF → MMIO (nur Hack+)
                          └─ 7000..7FFF → Bankadapter (nur Hack+)
 Die ausgewählte Quelle → Lesemultiplexer → M-Eingang der CPU
```

Die vollständige Zuordnung einschließlich aller reservierten
Lücken steht in [Spec/memory_map.json](../Spec/memory_map.json).
Adresse 0x6000 ist im Classic-Modus die letzte belegte
Geräteadresse; reservierte Lesezugriffe ergeben null. Kein
beliebiges Peripheriemodul darf auf die gleiche Schreibadresse
reagieren. Der 16-Bit-Port des RAM-Moduls liefert bei außerhalb
des 15-Bit-Raumes liegenden Adressen 0xDEAD; eine normale
Hack-CPU kann solche Adressen nicht ausgeben.

### 6.1.5 Übung: RAM-Port statt Einzelregister

Skizziere einen Register-RAM8 und die Dekodierfunktion für Wort 7.
Lösung: 3 Adressbits, L7 = WE ∧ A2 ∧ A1 ∧ A0.
Warum muss die Assembler-Instruktion AM=D gleichzeitig
den alten A-Wert für die Schreibadresse verwenden? Der
CPU-Zustand und der Schreibzugriff werden an derselben
EXECUTE-Flanke festgelegt. Vergleiche Kapitel 5 und
[tb_hack_sync_ram.sv](../Hardware/tb_hack_sync_ram.sv).

## 6.2 SDRAM: Externer Hauptspeicher

### 6.2.1 Zeilen, Spalten und Burst

Im SDR-SDRAM sind die Datenzellen nach Bank, Zeile und Spalte
organisiert. Eine Zeile wird in den Sense-Amplifier-/Zeilenpuffer
übernommen. READ und WRITE wählen Spalten daraus. Mehrere
aufeinanderfolgende Daten eines Bursts nutzen dieselbe Zeile.
PRECHARGE bereitet die Bank wieder auf einen Zeilenwechsel vor.
REFRESH frischt die gespeicherten Ladungen auf.

```text
  Bank n   [Zeile 0...............]
           [Zeile 1...............] ── ACT ──> Zeilenpuffer
           [Zeile 2...............]                |
                                                  READ + Spalte
                                                   |
                                             DQ0..DQ15
```

| Befehl | Wirkung | Relevante Wartebedingung |
|---|---|---|
| ACTIVATE | Zeile öffnen | tRCD bis zum READ/WRITE |
| READ | Spalte und Burst lesen | CAS-Latenz bis erste Daten |
| WRITE | Daten in aktive Zeile | tWR vor PRECHARGE |
| PRECHARGE | Zeile schließen | tRP vor nächstem ACT |
| AUTO REFRESH | Auffrischzyklus | tRFC, Refreshintervall einhalten |

Diese Namen sind keine frei wählbaren Software-Delays; die
Mindestabstände ergeben sich aus dem Datenblatt, dem Takt
und der Controllerarchitektur. Bei 50 MHz dauert ein Takt
20 ns; für eine beispielhafte Mindestzeit von 45 ns braucht
man mindestens ceil(45/20)=3 Takte. Das ist ein Rechenbeispiel,
keine bestätigte Einstellung für das konkrete Modul.
SDR gibt Daten mit einer Taktflanke aus, DDR mit beiden
Flanken; DDR3 verwendet darüber hinaus eigene Protokolle,
Kalibrierung und spezialisierte Controller.

### 6.2.2 Zwei physische Backends, eine logische Schnittstelle

Ursprünglich war das XS-D-v2.5-Modul am GPIO0-Header vorgesehen.
Nach [Original-XSD-Entwurfsanalyse](SDRAM_XSD_V25_RESEARCH.md)
werden zwei 512-Mibit-Chips mit gemeinsamem 16-Bit-Datenpfad
separat ausgewählt. Der [XSD-Pinplan](../Spec/XSD_V25_GPIO0.csv)
dokumentiert die genaue Revision. Das [Alliance-Datenblatt
AS4C32M16SB Rev.1.4](https://www.alliancememory.com/wp-content/uploads/AllianceMemory_512M_SDRAM_Bdie_AS4C32M16SB-7TXN-6TIN-7BIN__Rev1.4_June2024NK.pdf)
beschreibt vier Bänke und Refresh. Wegen der Fehler am eigenen
physischen XSD-Modul wurde dieses Profil nicht freigegeben;
die Ursache (z.B. Moduldefekt, Timing oder Kontakt) bleibt offen.

Das alternative Referenzprofil verwendet den bereits vorhandenen
HPS-DDR3-Speicher des DE10-Nano. Der ARM bootet Linux, dessen
RAM-Zuordnung 128 MiB exklusiv für Atlas reserviert. Der FPGA
greift über einen dedizierten HPS-DDR-Port darauf zu, nicht durch
ein ARM-Programm pro Wort. Das erhält den 26-Bit-Adressvertrag.
Kapitel 11 behandelt die Host-Schnittstelle.

```mermaid
flowchart LR
  M["26-Bit-Wortadresse / 16-Bit-Daten"] --> A["Arbiter"]
  A --> G["DDR-Guard: Freigabe und Bereich"]
  G --> B["DDR-Backend / Avalon-MM"]
  B --> D["HPS-DDR3, exklusiv 128 MiB"]
  A -. "alternatives Profil" .-> X["XSD-Controller"]
```

### 6.2.3 Bank Switching: Wie passen 128 MiB zu einer 16-Bit-CPU?

Die CPU sieht maximal 32.768 Wortadressen gleichzeitig. Ein
4.096 Wörter (8 KiB) großes Fenster bei 0x7000–0x7FFF wird
auf eine von 16.384 externen Bänken geschaltet. Ein Bankregister
ersetzt also die oberen Adressbits. Das ähnelt dem Prinzip der
Speichererweiterungen oberhalb eines begrenzten CPU-Adressraums;
es ist keine paginierende MMU und kennt keine Prozessisolation.

| Adresse | Register/Bits | Zugriff | Reset/Verhalten |
|---|---|---|---|
| 0x6430 | BANK_CTRL[13:0] | R/W | 0; Bank 0–16383 |
| 0x6430 | BANK_CTRL[14] | R/W | 0; 1 unterdrückt CPU-Fensterwrites |
| 0x6430 | BANK_CTRL[15] | RAZ/WI | liest 0, Write ignoriert |
| 0x7000–0x7FFF | externes Wort[15:0] | R/W | Inhalt nicht durch Reset definiert; Write-Protect siehe oben |

RAZ/WI bedeutet Read As Zero / Write Ignored. Das Bankregister
erzeugt keinen eigenen IRQ. Der Schutz gilt für das CPU-Fenster;
er ist kein Schutz gegen andere DMA-Master. Eine unterdrückte
Schreiboperation ist ein erfolgreicher No-op (kein Busfehler).
Classic isoliert Register und Fenster vollständig.

```text
 BANK_CTRL[13:0]         Fensteradresse[11:0]
         14 Bit    ┌───────────┐    12 Bit
             ─────>│concatenate│<─────
                   └─────┬─────┘
                  26-Bit-Wortadresse

word = bank * 4096 + (CPU-Adresse − 0x7000)
byte = 2 * word
```

Beispiel: Bank 5, CPU-Adresse 0x7123 ergibt Wortadresse
0x5123 und Byteoffset 0xA246. Bank 16383, Fensterende
0x7FFF ergibt 0x3FFFFFF als Wortadresse: 67.108.863,
das letzte Wort des 128-MiB-Bereichs.

```asm
// Hack+; Beispiel für Zugriff in Bank 5; nicht mit physischem
// DDR ausführen, bevor die volle Hardware dafür freigegeben ist.
@5
D=A
@BANK_CTRL
M=D
@28963  // 0x7123
D=M
```

Der Projektassembler erkennt BANK_CTRL als Symbol. Andere
Sprachen müssen denselben Adressraum respektieren. Ein
Studienbeispiel für die Original-Jack-Sprache (Nand2Tetris-VM/
OS, **nicht** als AtlasOS-Treiber freigegeben) ist
`do Memory.poke(25648, 5);` gefolgt von
`let value = Memory.peek(28963);`. Dabei ist `Memory`
die Bibliothek des Nand2Tetris-OS; eine native Atlas-BASIC-/C-API
ist noch nicht implementiert. Eine solche spätere API muss
Bankwechsel und IRQ-Kontext schützen und Banknummern sichern
und wiederherstellen, falls mehrere Treiber das Fenster nutzen.
In Classic-Testumgebungen ist dieser Bankzugriff kein Nachweis
eines externen RAMs.

### 6.2.4 Was passiert mit einer CPU-Instruktion, die warten muss?

[atlas_cpu_bank.sv](../Hardware/atlas_cpu_bank.sv) erkennt einen
gültigen M-Zugriff im Bankfenster oder auf BANK_CTRL. Er hält die
CPU an und erfasst die ursprüngliche Adresse. [atlas_bank_window.sv](../Hardware/atlas_bank_window.sv)
speichert Bank und Schreibschutz und reicht die Anfrage am
26-Bit-Port weiter. Beide arbeiten am Systemtakt.

| CPU-Bridge-Zustand | Funktion |
|---|---|
| IDLE | Auswahl eines Bankzugriffs und Adressübernahme |
| READ_SEND / READ_WAIT | Lesetransaktion anbieten / Ergebnis abwarten |
| WRITE_PREP | ALU-Ergebnis nach erfasstem M-Operand übernehmen |
| WRITE_SEND / WRITE_WAIT | Write anbieten / bestätigen |
| DONE | hold fällt, genau eine Instruktion wird abgeschlossen |
| FAILED | CPU bleibt bei Backendfehler stehen bis CPU-Reset |

Bei M=M+1 wird zuerst das alte externe Wort gelesen, dann die
ALU-Summe bestimmt und geschrieben. PC/A/D bleiben während
hold unverändert. Ein Loader-Reset darf ein bereits angebotenes
Backendkommando nicht zurückziehen. Die Bridge verwirft
dessen Rückgabe nach dem Drain, bevor die neue CPU-Instruktion
beginnt. Gemeinsamer Board-Reset ist ein eigener Vorgang.

## 6.3 Der Bus: Wer bekommt wann Zugriff auf RAM?

### 6.3.1 Ready/Valid auf Signalebene

Ein Bus besteht nicht nur aus Adress- und Datenleitungen.
Der Empfänger muss melden, wann er bereit ist; der Sender
muss seine Anfrage bis zur Annahme stabil halten. Jede
Richtung hat ihre eigene Flusskontrolle.

```text
Flanke              1      2      3      4      5      6
req_valid           1      1      1      0      0      0
req_ready           0      0      1      -      -      -
req_addr            X      X      X      -      -      -
Annahme             -      -     JA      -      -      -
rsp_valid           0      0      0      1      1      1
rsp_ready           -      -      -      0      0      1
rsp_data            -      -      -      Q      Q      Q
Antwortannahme      -      -      -      -      -     JA
```

X bezeichnet hier *denselben gültigen Adresswert*, Q dasselbe
Antwortwort, nicht den HDL-Unbekanntwert x. Ein Sender darf
nicht auf ready warten, bevor er überhaupt valid anbietet.
Die Annahme ist exakt die steigende Taktflanke mit valid∧ready.
Weder Angebot noch bloße Antwortgültigkeit zählt bereits als
Transfer. Auch ein Write erhält eine Abschlussantwort.

### 6.3.2 Fünf Master, ein Arbiter

Im aktuellen Top [atlas16_top.sv](../Hardware/atlas16_top.sv)
gibt es genau fünf Master; die Bitposition der zusammengesetzten
Port-Vektoren bestimmt die Nummer.

| Master-ID | Baustein | Richtung | Länge |
|---:|---|---|---|
| 0 | CPU-Bank | Lesen/Schreiben | 1 |
| 1 | Blitter | Lesen/Schreiben | 1 |
| 2 | Videoprefetch | Lesen | 1–32 |
| 3 | Audio/PCM | Lesen | 1 |
| 4 | Sprite-Kacheln | Lesen | 1–32 |

```mermaid
flowchart LR
  C["CPU-Bank 0"] --> A
  BL["Blitter 1"] --> A
  V["Video 2"] --> A
  S["PCM 3"] --> A
  SP["Sprite 4"] --> A
  A["Round-Robin / Eigentümerregister"] <--> D["Speicher-Backend"]
  A --> R["Antwortpuffer: nur an gespeicherten Master"]
```

[atlas_mem_burst_arbiter.sv](../Hardware/atlas_mem_burst_arbiter.sv)
arbeitet mit einem global ausstehenden Kommando. Eine
Round-Robin-Suche beginnt bei next_master und überspringt
nicht anfragende Teilnehmer. Nach Annahme wird owner gespeichert
und next_master auf den Nachfolger gesetzt. Die Antwort
geht ausschließlich an den Eigentümer, bis ihr letztes Wort
vom Eigentümer angenommen ist.

```text
IDLE -- gültiges Kommando --> SEND -- Backend bereit --> STREAM
  ^                                                      |
  |------------- letztes Wort konsumiert ----------------|
  |
  +-- LOCAL_ERR (ungültige Länge/Adresse, keine DDR-Anfrage)
STREAM -- fehlerhafte Framing-Antwort --> FAILED (nach Fehlerbeat)
```

Gültige Länge: 1..32 **Wörter**, kein Bytecount, keine
Nullcodierung für 32. Schreibkommandos müssen Länge 1 haben.
Vor der Weiterleitung berechnet das RTL die letzte Adresse
mit 27 statt 26 Bits. Ein Leseauftrag bei 0x3FFFFFE mit
Länge 3 wird deshalb abgewiesen, statt am Anfang des RAMs
weiterzulesen. Ein Fehler vom Backend darf einen Burst
vorzeitig mit error=1 und last=1 beenden. Ein fehlendes last
oder ein vorzeitiges last ohne error verletzt das Protokoll;
der Arbiter gibt einen Fehler aus und stoppt bis zum gemeinsamen
Reset. Der interne Ein-Wort-Puffer lässt gleichzeitiges
Konsumieren und erneutes Füllen zu.

**Fairness ist keine Echtzeitgarantie.** Wenn alle anderen
Master ständig anfragen, können vor einem wartenden Master 0
höchstens vier andere Kommandos erteilt werden, sofern alle
Beteiligten ihre Transfers beenden. Beim aktuellen Mastermix
können diese zusammen bis zu 66 Wörter enthalten
(1+32+1+32). Doch Refresh, Controllerlatenz und ein nicht
konsumierter Antwortbeat können jeden Transfer verlängern.
Daher brauchen Bild und Ton Vorlaufpuffer und messbare
Deadline-Tests; faire Reihenfolge allein verhindert keine
Bild-/Tonstörung. Kapitel 7–9 zeigen die jeweiligen Puffer.

### 6.3.3 Vom 16-Bit-Wort zum 256-Bit-DDR-Port

Das RTL [atlas_hps_ddr_backend.sv](../Hardware/atlas_hps_ddr_backend.sv)
wandelt die logische Adresse in eine 32-Byte-Linienadresse
(16 Atlas-Wörter) und einen Laneindex. Für ein zugelassenes
Fenster mit Basis B (Linienadresse) gilt:

```text
line = B + (word >> 4)
lane = word & 15
bits = 16*lane +: 16
byteenable für Write = 0x00000003 << (2*lane)
```

Beispiel: Wort 0x5123 hat Linienoffset 0x512 und Lane 3.
Der Write benutzt Bits 63:48 und Byteenable 0xC0; die anderen
30 Bytes der Zeile bleiben unangetastet. Lesen erhält die
ganze 256-Bit-Linie und reicht die angeforderten Wörter einzeln
weiter. Wird Lane 15 überschritten, fordert der Controller
die nächste Linie an. Der Avalon-Port benutzt einzelne Linien
(burstcount=1), auch wenn der logische Atlas-Read mehrere
Wörter umfasst; daraus folgt gerade nicht eine feste
Wortlatenz. waitrequest hält das Kommando stabil,
readdatavalid meldet später den tatsächlichen Rücklauf.

[atlas_hps_ddr_guard.sv](../Hardware/atlas_hps_ddr_guard.sv)
besitzt kein für den Gast programmierbares Basisregister.
Er erhält vom vertrauenswürdigen Host die geprüfte Reservierung
und eine Freigabe. Drei Zustände regeln den Besitz:

| Zustand | Neue Speicheroperationen | Bereits akzeptierte Operation |
|---|---|---|
| DISABLED | keine physischen Zugriffe; logischer Fehler möglich | keine |
| ACTIVE | nach Bereichsprüfung zulässig | weiterführen |
| DRAIN | gesperrt | Antwort bis zum letzten Beat abholen |

Die Reservierung darf erst freigegeben werden, wenn quiescent
bestätigt ist. Das ist eine Sicherheits- und Datenintegritäts-
eigenschaft des Speichercontrollers, keine OS-Konvention.
Der tatsächliche 128-MiB-Diagnosetest auf dem DE10-Nano hat
67.108.864 Wörter mit vier Patterns beschrieben und zurückgelesen:
268.435.456 Schreib- und ebenso viele Leseprüfungen, null Fehler.
Der Guard wurde anschließend wieder geschlossen und Drain
bestätigt. Das ist ein realer Board-Nachweis für das separate
Diagnoseprofil, **kein** Leistungs- oder Timingnachweis des
vollständigen Computers.

### 6.3.4 Labor: Bankgrenzen und Bus-Eigentümer überprüfen

Die folgenden Tests arbeiten ausschließlich in RTL-Simulation
und benötigen keinen FPGA. Aus dem Repository-Wurzelverzeichnis
mit installiertem Icarus:

```sh
python3 Tools/test_memory_map.py
python3 Tools/test_hack_rtl.py
iverilog -g2012 -s tb_hps_ddr_backend -o ddr-lab.vvp Hardware/atlas_hps_ddr_backend.sv Hardware/tb_hps_ddr_backend.sv
vvp ddr-lab.vvp
iverilog -g2012 -s tb_hps_ddr_guard -o guard-lab.vvp Hardware/atlas_hps_ddr_backend.sv Hardware/atlas_hps_ddr_guard.sv Hardware/tb_hps_ddr_guard.sv
vvp guard-lab.vvp
```

Untersuche [tb_bank_window.sv](../Hardware/tb_bank_window.sv),
[tb_cpu_bank.sv](../Hardware/tb_cpu_bank.sv),
[tb_mem_burst_arbiter.sv](../Hardware/tb_mem_burst_arbiter.sv),
[tb_hps_ddr_backend.sv](../Hardware/tb_hps_ddr_backend.sv)
und [tb_hps_ddr_guard.sv](../Hardware/tb_hps_ddr_guard.sv).
Spezifische Übungen:

1. Rechne den ersten und letzten Offset der Bänke 0, 5 und
   16383 in Byteadressen um. Begründe, warum Bank 16383,
   Fensterende 0x7FFF bei Byteoffset 0x7FFFFFE endet
   (das zweite Byte des Worts bei 0x7FFFFFF).
2. Setze in der Simulation CPU-RSP-ready für mehrere Takte
   auf null. Beobachte, dass owner, rsp_valid, Daten und
   last stabil bleiben. Der nächste Master wartet auch bei
   freiem Backend auf die konsumierte Abschlussantwort.
3. Überlege, was bei einem 128-KiB-Farb-Framebuffer
   (512×256×8 Bit) passiert: Er umfasst 16 Bänke. Ein
   Videomaster adressiert ihn direkt und muss die CPU-Bank
   nicht verändern. Welche Gefahr entstünde, wenn er
   stattdessen den momentanen BANK_CTRL-Wert der CPU benutzt?
4. Prüfe Lane 0, 3 und 15 mit dem Linienmodell. Byteenable
   muss genau zwei Bits setzen. Byteoffset und Wortadresse
   dürfen nicht verwechselt werden; eine fehlerhafte Maskierung
   betrifft sonst benachbarte Pixel oder Daten.

**Nachprüfbare Ergebnisse:** Der DDR-Backend-Test zählt 48.557
Vergleiche, 1.012 Reads und 17 Writes; der Guard-Test 37
Vergleiche und vier native Kommandos. Der Assembler übersetzt
die sechs Instruktionen im Bankbeispiel (unter anderem 0x6430
als A-Instruktion). Die 9 Memory-Map-Tests prüfen auch
Register-/Fenstergeometrie und die erzeugten Bindings.

**Abnahmegrenze:** Die RTL-Tests prüfen die logische Schnittstelle,
Adressgrenzen, Buslast und Fehlerpfade. Die separat real geprüfte
DDR-Diagnose und der gelungene Fitter sind wichtige weitere
Schritte; erst positive Setup-/Hold-Margen aller relevanten
Pfadgruppen und der echte Vollsystemtest machen daraus eine
freigegebene Hardware (Kapitel 19).

---

# 7 VGA- und HDMI-Ausgabe

## 7.1 Vom Elektronenstrahl zum Bildspeicher

Ein Rasterbild entsteht aus einzelnen Bildpunkten. Schon beim
Röhrenmonitor musste der Rechner die horizontale Zeile und den
vertikalen Bildwechsel zeitlich vorgeben. Moderne Flachbildschirme
empfangen digitale Pixel, aber die Folge von aktiver Bildzeit,
horizontalem und vertikalem Blanking besteht fort. Ein Rechner
kann an einer Speicheradresse Daten verändern, während ein
zweiter Schaltungsteil sie kontinuierlich und in fester
Reihenfolge zum Bildschirm überträgt.

### 7.1.1 Historische Entwicklung: Zeichen, Bitplanes, Packed Pixels

Bei einfachen Textadaptern liest ein Rastercontroller nicht
jedes Pixel aus dem RAM: Er liest Zeichennummer und Attribut
und benutzt die Zeilennummer innerhalb des Zeichens zur Auswahl
des Zeichengenerators. Das spart Speicher. Der 6845 ist ein
historisches Beispiel eines programmierbaren Rastercontrollers.
IBM erläuterte die CGA-kompatible 6845-Registerprogrammierung
in seiner [Technical Reference von 1984, S. 33 ff.](https://bitsavers.org/pdf/ibm/pc/cards/Technical_Reference_Options_and_Adapters_Volume_3.pdf#page=37).
Die CPU programmierte dort ein Index- und Datenregister;
die Hardware erzeugte das zeitliche Raster.

Beim TMS9918A waren Zeichen-/Mustertabellen und Hardware-Sprites
bereits Teil eines eigenen Videochips (Kapitel 8). Mit Bitplanes
ließ sich Farbtiefe skalieren: Jede Ebene liefert ein Bit zur
Farbnummer, beispielsweise vier parallele Bitplanes für 16
Farbwerte. Die [IBM PS/2-Vorträge, Mai 1987, VGA-Abschnitt](https://www.bitsavers.org/pdf/ibm/pc/IBM_Personal_Computer_Seminar_Proceedings/PC_Seminar_V05_N04_198705.pdf#page=21)
zeigen den Übergang zu VGA mit einer größeren Auswahl
programmierbarer Grafikmodi und Farbzuordnung. Wichtig ist die
Unterscheidung zwischen Farbindex und physischem RGB-Wert:
Eine VGA-Palette ordnet einem Index einen RGB-Wert zu.
Atlas RGB332 benutzt dagegen die acht Bits des Pixels direkt
als RGB-Felder, also keine frei programmierbare 256-Farbpalette.

Der [Yamaha V9958 im LSI-Katalog 1989, S. 52](https://www.bitsavers.org/components/yamaha/1989_Yamaha_LSI_Condensed_Catalog.pdf#page=52)
zeigt den weiteren Weg: Bitmapgrafik, größere Farbtiefe,
mehr Spritefunktionen und eingebaute Grafikbefehle in einem
Videochip. Spätere 2D-/3D-Grafikprozessoren erweitern dieses
Prinzip um spezialisierte Renderpipelines und parallele
Speicherzugriffe. Atlas ist bewusst ein 2D-Lerncomputer,
kein VGA-Registerklon und kein 3D-Beschleuniger.

## 7.2 Framebuffer und Double Buffering

### 7.2.1 Die drei tatsächlich vorhandenen Bildpfade

| Betriebsart | Speicher | Layout | Farbausgabe |
|---|---|---|---|
| Classic (Hack) | lokales SCREEN, CPU 0x4000–0x5FFF | 512×256, 1 Bit pro Pixel, Bit 0 links | 0=schwarz, 1=weiß im Atlas |
| Hack+, VGA_MODE=0 | externer Speicher ab aktivem FB_BASE | 512×256, 1 Bit pro Pixel, Bit 0 links | zwei RGB332-Farben |
| Hack+, VGA_MODE=1 | externer Speicher ab aktivem FB_BASE | 512×256, 8 Bit pro Pixel, High-Byte links | 256 feste RGB332-Codes |

„Hack+-Monochrom“ ist nicht der Classic-Modus. Der echte
Top-Level [atlas16_top.sv](../Hardware/atlas16_top.sv) schaltet
das Videosignal abhängig vom gelatchten Systemmodus zwischen
dem lokalen [vga_ctrl_a.sv](../Hardware/vga_ctrl_a.sv) und
dem erweiterten [vga_controller.sv](../Hardware/vga_controller.sv)
um. In Classic nimmt das Video den lokalen SCREEN-Leseport,
nicht den externen Bus. In Hack+ ist der externe Bildspeicher
ein eigener Bereich; ein lokales SCREEN-Write wird nicht
automatisch in den externen Framebuffer gespiegelt.

### 7.2.2 Pixeladresse und Bit-/Byteauswahl

```
  1bpp: ein 16-Bit-Wort = 16 Pixel, Bit 0 steht links
  Bit 0   Bit 1   Bit 2 ... Bit 15
   x=0     x=1     x=2      x=15

  8bpp: ein 16-Bit-Wort = 2 Pixel
   15             8 7              0
  |    gerades x   |    ungerades x |
  |     RGB332     |      RGB332    |
```

| | 1bpp | 8bpp |
|---|---:|---:|
| Wörter pro Zeile | 32 | 256 |
| Wörter pro Frame | 8192 | 65536 |
| Bytes pro Frame | 16384 | 131072 |
| Wortoffset (x,y) | 32*y + floor(x/16) | 256*y + floor(x/2) |
| Auswahl im Wort | x mod 16 | High-Byte bei geradem x |

Für den Punkt (17,3) ist der 1bpp-Offset 3*32+1=97
(0x61) und Bit 1. Im Classic liegt das Wort also bei
0x4061. Der entsprechende 8bpp-Punkt liegt bei
3*256+8=776 (0x308) im Low-Byte. Bei RGB332 bedeutet
das Wort 0xE003 einen roten linken und einen blauen
rechten Pixel. Es ist keine Aussage über die Reihenfolge
der Bytes auf einem HPS-Bus; die Pixelreihenfolge ist
ausdrücklich durch die Bits im 16-Bit-Wort definiert.

**RGB332-Logik:** Drei Bits Rot, drei Grün, zwei Blau.
Das HDL vervielfältigt die Bits zur 8-Bit-Komponente:
R = {r2,r1,r0,r2,r1,r0,r2,r1}; G entsprechend;
B = {b1,b0,b1,b0,b1,b0,b1,b0}. Das ist billige
Verdrahtung ohne Multiplikator, die Minimal- und Maximalwerte
exakt abbildet.

| RGB332 | R8 | G8 | B8 | Farbe |
|---|---:|---:|---:|---|
| 0x00 | 0 | 0 | 0 | Schwarz |
| 0xE0 | 255 | 0 | 0 | Rot |
| 0x1C | 0 | 255 | 0 | Grün |
| 0x03 | 0 | 0 | 255 | Blau |
| 0xFF | 255 | 255 | 255 | Weiß |

### 7.2.3 Zwei Bilder im Speicher

Die CPU und der Blitter zeichnen in den Backbuffer, während
der Scanout Front liest. Nach Abschluss **aller** Writes wird
die Darstellung an der nächsten Bildgrenze umgeschaltet.
Danach gehört der alte Frontbuffer wieder dem Zeichner.
Das verhindert das sichtbare Umspringen mitten im Bild
(Tearing), aber nur wenn die Software die Eigentumsregel
einhält: Das Hardware-Commit allein schützt den Frontbuffer
nicht vor fremden DMA-/CPU-Writes.

```mermaid
flowchart LR
  CPU["CPU / Blitter"] --> B["Backbuffer (128 KiB)"]
  F["Frontbuffer (128 KiB)"] --> V["Display DMA"]
  B -. "nach Abschluss + COMMIT an Bildgrenze" .-> F
  F -. "nach Acknowledge wieder frei" .-> B
```

Die [Grafik-Spezifikation M7a](../Spec/atlas_graphics_v1.md)
schlägt dafür zwei softwareseitig reservierte Flächen mit
Wortbasis 0x10000 und 0x20000 vor. Sie verwenden je 16
Speicherbänke (Kapitel 6), dürfen aber nicht mit frei
vergebenem Benutzer-RAM überlappen. Das ist zunächst ein
Vertrag der geplanten Grafikbibliothek, kein bereits
implementierter globaler Speicherschutz oder Desktop.

## 7.3 Kompatibilitätsmodus (VGA_MODE = 0) und das Raster

### 7.3.1 Zwei Zähler und sechs Vergleiche

Der Pixeltakt im Entwurf ist 25 MHz aus dem 50-MHz-Systemtakt,
also 40 ns pro Pixel. [atlas_video_clock.sv](../Hardware/atlas_video_clock.sv)
teilt den Takt um zwei und hält den Divider auch während
Reset in Betrieb; der Reset wird in der Pixeldomäne erst
nach zwei Flanken freigegeben. Eine Option verschiebt die
Dividerphase um 10 ns (tatsächlicher HPS-Board-Wrapper).
Dies erfordert passende Clock-Constraints und ist
keine alleinige Garantie für physische Timing Closure.

| Horizontal ab h=0 | Dauer in Pixeltakten | Bereich |
|---|---:|---|
| aktive Bildzeit | 640 | 0–639 |
| Front Porch | 16 | 640–655 |
| HSYNC aktiv 0 | 96 | 656–751 |
| Back Porch | 48 | 752–799 |
| gesamt | 800 | |

| Vertikal ab v=0 | Dauer in Zeilen | Bereich |
|---|---:|---|
| aktive Bildzeit | 480 | 0–479 |
| Front Porch | 10 | 480–489 |
| VSYNC aktiv 0 | 2 | 490–491 |
| Back Porch | 33 | 492–524 |
| gesamt | 525 | |

```
  h   0       64              575     639 656       752 799
  DE  |============= aktive Zeit ======|__________________|
  Bild        |<--- 512 Pixel --->|
  HS  ─────────────────────────────────────┐         ┌─────
                                          └─────────┘
  v   0      112              367     479 490 492    524
             |<--- 256 Bildzeilen -->|
```

Zwei 10-Bit-Zähler implementieren das Raster: bei h=799
wird h null und v erhöht; bei v=524 beginnt der nächste
Frame. Die sichtbare Atlas-Fläche ist genau h=64..575,
v=112..367. DE ist im ganzen 640×480-Bereich aktiv, auch
am schwarzen Rand. Die Ausgänge HS, VS, DE und RGB werden
auf derselben Pixelflanke aus den **vorherigen** Zählerwerten
registriert; dadurch bleiben die Signale zeitlich zueinander
passend. Die 25 MHz ergeben 420.000 Takte/Frame,
16,8 ms bzw. ca. 59,52 Hz. Die Zielgeometrie ist VGA-artig;
kein Anspruch, dass jeder HDMI-Monitor exakt diesen
Entwicklungstakt akzeptiert.

### 7.3.2 Vom Raster zum HDMI-Kabel

```mermaid
flowchart LR
  C["Rasterzähler"] --> P["Pixel-/Farbauswahl"]
  S["lokales SCREEN oder getaggter Zeilenpuffer"] --> P
  P --> R["registriertes RGB888 + HS + VS + DE"]
  C --> R
  R --> H["ADV7513 auf dem Board"]
  I["I2C-Konfiguration"] --> H
  H --> M["HDMI / TMDS an Monitor"]
```

Der ADV7513 enthält den eigentlichen HDMI-Sender und
empfängt parallele digitale Videodaten, Takt und Sync.
Das [Herstellerdatenblatt Rev. B](https://www.analog.com/media/en/technical-documentation/data-sheets/adv7513.pdf)
verdeutlicht die getrennten Video-, Audio- und I²C-Pfade.
Das FPGA erzeugt hier keine eigene TMDS-Serialisierung.
Der [HPS-DDR-Board-Wrapper](../Hardware/hps_ddr_board/atlas_hps_ddr_board_top.sv)
gibt die invertierte Core-Pixeltaktphase an den Sender;
die Capture-Flanke liegt damit gegenüber dem Update der
RGB-Register. Das I²C-Interface ist Open-Drain: Der Treiber
zieht Leitungen auf 0 oder lässt sie hochohmig. Die
Initialisierungs-/AV-Module steuern den Sender; HDMI-Audio
wird in Kapitel 9 erläutert.

## 7.4 Vollständige VGA-Registerreferenz (Hack+)

Alle Adressen in den Registertabellen sind hexadezimale
CPU-**Wortadressen** (z.B. 6001 = 0x6001). Die registergenaue
Quelle ist [memory_map.json](../Spec/memory_map.json);
der Lesemux und die Schreiblogik befinden sich in
[atlas16_top.sv](../Hardware/atlas16_top.sv).
Nur VGA_STATUS ist lesbar, andere VGA-Zugriffe lesen 0.

| Adresse | Register | R/W | Reset | benutzte Bits / Bedeutung |
|---|---|---|---:|---|
| 6001 | VGA_MODE | W | 0 | [0] 0=1bpp, 1=RGB332 |
| 6002 | VGA_FB_BASE_LO | W | 0 | [15:0] untere Wortadressbits |
| 6003 | VGA_FB_BASE_HI | W | 0 | [10:0] obere Wortadressbits; Bit 26 muss für gültigen Bereich 0 bleiben |
| 6004 | PALETTE_0 | W | 0 | [7:0] RGB332 für Bit 0 in 1bpp |
| 6005 | PALETTE_1 | W | FF | [7:0] RGB332 für Bit 1 in 1bpp |
| 6006 | VGA_COMMIT | W | 0 | [0]=1 akzeptiert Snapshot, wenn nicht busy |
| 6007 | VGA_STATUS | R | 0 | [0] busy, [1] rejected, [2] last applied invalid |
| 6008–600F | keine definierten Register | — | — | keine Wirkung, liest null |

Schreiben in MODE/BASE/PALETTE verändert **Shadow-Register**,
nicht den laufenden Frame. [atlas_vga_commit.sv](../Hardware/atlas_vga_commit.sv)
überträgt den gesamten 44-Bit-Snapshot über eine gebündelte
CDC-Mailbox: Req-Toggle synchronisieren, Snapshot in der
Pixeldomäne aufnehmen, bei frame_start anwenden, Ack
zurück. Die Payload muss bis Ack stabil gehalten werden.
Schreibt die CPU während busy einen weiteren Commit, wird
er abgewiesen; rejected bleibt gesetzt bis zum nächsten
akzeptierten Commit. Shadow darf währenddessen für einen
späteren Commit verändert werden, ohne den bereits gesendeten
Snapshot zu verändern. Invalid wird mit der Bestätigung der
Anwendung sichtbar. Der Renderer prüft in erweiterter
Arithmetik base + 8191 bzw. base + 65535 <= 0x3FFFFFF.
Ungültige Frames fordern keine Bildwörter an.

| IRQ | Ereignis | Wirkung |
|---:|---|---|
| 3 | VBlank-Beginn am Rasterpunkt (0,480) | Ereignis per CDC zum IRQ-Controller |
| — | Frame-Commit-Bestätigung | per VGA_STATUS abfragen, nicht gleich VBlank-IRQ |
| — | Scanout underflow / Cachefehler | interne Diagnose, kein zusätzliches Gast-MMIO in obiger Karte |

Frame_start (0,0) und VBlank (0,480) sind verschieden.
Der IRQ-Controller und die Quittierung folgen in Kapitel 10/16.

### 7.4.1 Beispiel: fertigen RGB332-Backbuffer präsentieren

Voraussetzung: Die besessene Fläche ab Wortadresse 0x10000
ist vollständig initialisiert und alle DMA-Schreibvorgänge
sind bestätigt. Die folgende Registersequenz beweist beim
Assemblieren die Symboladressen, nicht die physische
Anzeigefunktion. Ein realer Treiber serialisiert die
Commit-Anfragen und besitzt eine Zeitüberwachung.

```asm
(BEFORE)
@VGA_STATUS
D=M
@1
D=D&A
@BEFORE
D;JNE
@VGA_MODE
M=1
@VGA_FB_BASE_LO
M=0
@1
D=A
@VGA_FB_BASE_HI
M=D
@VGA_COMMIT
M=1
(WAIT_FRAME)
@VGA_STATUS
D=M
@1
D=D&A
@WAIT_FRAME
D;JNE
@VGA_STATUS
D=M
@6
D=D&A
@FAIL
D;JNE
(OK)
@OK
0;JMP
(FAIL)
@FAIL
0;JMP
```

Der Maskenwert 6 kombiniert die Statusbits 1 und 2;
erst nach busy=0 ist der angewendete Snapshot bestätigt.
Erfolg bedeutet hier, dass die Konfiguration angewendet
und nicht als ungültig erkannt wurde, nicht dass jeder
Pixel rechtzeitig aus DDR geliefert werden konnte.


## 7.5 SystemVerilog: zeitgerechter Scanout mit DDR

Der [vga_controller.sv](../Hardware/vga_controller.sv) fordert
aus einem Pixelkoordinatenwert ein bestimmtes Wort an.
Dieser Lookup ist **kein** DDR-Handshake. Erst die
[atlas_vga_pipeline.sv](../Hardware/atlas_vga_pipeline.sv)
verbindet ihn mit dem Systembus.

```mermaid
flowchart LR
  T["Raster/Frame-ID (25 MHz)"] --> F["Frame-Mailbox + Rasterfortschritt"]
  F --> B["Burst-Prefetch Q16 (50 MHz)"]
  B <--> A["Arbiter / DDR"]
  B --> L0["Zeilen-Slot 0: 256 Wörter"]
  B --> L1["Zeilen-Slot 1: 256 Wörter"]
  L0 --> X["1 Pixel Lookahead + Tag-Prüfung"]
  L1 --> X
  X --> V["Renderer"]
  T --> X
```

| Modul | Aufgabe | Takt |
|---|---|---|
| [atlas_vga_frame_mailbox](../Hardware/atlas_vga_frame_mailbox.sv) | kohärente Frame-ID, Mode, Basis, Fehler über CDC | Pixel/System |
| [atlas_vga_progress](../Hardware/atlas_vga_progress.sv) | Frame-/Zeilenfortschritt an Producer melden | Pixel/System |
| [atlas_vga_burst_prefetch](../Hardware/atlas_vga_burst_prefetch.sv) | Q16 Reads, abgelaufene Zeilen überspringen, alte Requests drainen | System |
| [atlas_vga_line_slot](../Hardware/atlas_vga_line_slot.sv) | 256×16 RAM; ganze Zeile füllen, per Req/Ack übergeben | System/Pixel |
| [atlas_vga_line_pool](../Hardware/atlas_vga_line_pool.sv) | zwei unabhängig gehaltene Slots, pro Zeile Auswahl fixieren | System/Pixel |
| [vga_controller](../Hardware/vga_controller.sv) | genaue Wort-/Frame-Tags, Pixelbits, Zähler und RGB | Pixel |

Ein Slot darf erst nach der letzten akzeptierten
Speicherantwort publiziert werden. Nach der Übergabe gehört
er dem Pixelconsumer; Producer darf ihn erst nach Ack
erneut schreiben. Im Pool wird eine Zeile anhand von
Frame-ID, Mode, Basis und Zeilennummer verifiziert. Der
Lesepfad benötigt eine Taktflanke: h=63 liest das Wort
für den ersten Bildpunkt h=64. Der Renderer prüft
word_valid, word_frame und word_tag. Bei einem Miss
zeichnet er den Hintergrund schwarz (ein passend getaggtes
Sprite kann weiterhin sichtbar sein). Er wartet niemals
auf DDR, denn der Monitor kann nicht angehalten werden.
Der nächste korrekte Pixel bleibt am richtigen Ort.
Ein Underflow bleibt bis Frame_start sichtbar.

**Entwicklungstagebuch:** Die erste gemeinsame Busvariante
lieferte bei identischer simulierter Konkurrenz nur
1.024 richtige Pixel. Abgelaufene Zeilen wurden daraufhin
übersprungen, was 33.280 richtige Pixel ergab; das war
noch keine Lösung für alle 131.072 Bildpixel. Die weitere
Umstellung auf begrenzte Read-Bursts (Q16 im Top) und
vorausgefüllte Zeilenpuffer erlaubte anschließend missfreie
Frame-Tests unter genau definierter simulierter Buslast.
Der reine Scanout-Test umfasst mehr als elf Millionen
Signal-/Rastervergleiche, nicht elf Millionen unabhängige
Bildszenarien. Ein erneuter Test des aktuellen Scanout
zählte 12.153.147 Prüfungen über 262.144 Bildpixel und
sechs absichtlich eingefügte Misses.

| Q16-Burst-Pipeline (Simulationsfixture) | richtige Bildpixel | bewusst fehlende Pixel |
|---|---:|---:|
| 1bpp | 131.072 | 0 |
| 8bpp ohne dauernde Konkurrenz | 131.072 | 0 |
| 8bpp mit verzögertem Backend + zwei Dauer-Mastern | 131.072 | 0 |
| 8bpp mit eingespritztem Backendfehler | 0 | 131.072 (Schwarz) |
| erneutes 1bpp nach Fehler | 131.072 | 0 |

In Frame 3 waren es 4.096 Videoanfragen, 65.536
Videowörter und 43.854 / 43.853 abgeschlossene
Konkurrenten-Requests. Die vollständige Testreihe
umfasste 6.300.030 Prüfungen. Die genaue Frame-3-Last
ist nicht mit beliebiger realer Systemlast gleichzusetzen. Der separate 128-MiB-DDR-Diagnosetest
war physisch erfolgreich; das Vollsystem muss jedoch noch
die negative Setup-Marge korrigieren (Kapitel 19).
Weder die 25 MHz Zielpixelrate noch die DDR-Diagnose
belegen bereits missfreie reale Farbausgabe.

**Rechenübung:** 131.072 Bytes × 59,52 Frames/s ≈
7,80 MB/s rein für den Hintergrund. Dazu kommen
Sprite-Lesezugriffe, CPU, Blitter, Ton und Controller-
Overhead; die maximale Speicherlatenz pro Zeile ist
entscheidender als eine isolierte Peak-Bandbreite.

### 7.5.1 Programmieren: Hack und Jack

Das folgende Classic-Beispiel setzt im lokalen SCREEN
am Ursprung die ersten 16 Pixel auf Bit 1. Es lässt sich
mit dem unveränderten Hack-Befehlssatz assemblieren:

```asm
@SCREEN
M=-1
(END)
@END
0;JMP
```

Ein einzelner Pixel in Original-Jack mit der Nand2Tetris-
OS-Bibliothek: `do Screen.setColor(true);`,
`do Screen.drawPixel(17, 3);`. Oder bewusst auf
Wortebene `do Memory.poke(16481, 2);`: Das schreibt
Bit 1 in Wort 0x4061 und löscht die übrigen 15 Bits,
im Unterschied zum Zeichenaufruf mit Read/Modify/Write.
Ein vollständiges kleines Jack-Programm für die Original-
Nand2Tetris-OS-Umgebung (Project 12):

```jack
class Main {
    function void main() {
        do Screen.setColor(true);
        do Screen.drawRectangle(16, 3, 31, 4);
        return;
    }
}
```

Der Zeichenaufruf setzt die 16×2 Bildpunkte inklusive
Endkoordinaten, die übrigen Pixel bleiben unverändert.
Der Originalsimulator zeigt gesetzt üblicherweise schwarz,
der Atlas-Classic-Renderer weiß. Der Speichervertrag ist
derselbe; optische Polarität und Betriebssystembibliothek
sind unterschiedliche Ebenen. Das Jack-Listing dient der
Lehre, wurde mangels Jack-Compiler hier nicht neu übersetzt.
Es ist kein Nachweis einer AtlasOS-Jack-Laufzeit. Das externe Hack+-Bild braucht
Bankwechsel, Format und Commit; Atlas BASIC und C
sollen später dieselbe High-Level-Grafikschnittstelle
verwenden, sind **noch nicht** als native API verfügbar.

### 7.5.2 Der Ausbau auf 720×480: ein Bandbreitenexperiment

Am 27. Dezember kam der Wunsch nach einem größeren
Farbbild. Das [experimentelle 720×480-Profil](../Spec/atlas_video_720_profile.md)
behält den Hack-SCREEN für Classic bei: 512×256
Monochrompixel und unveränderte Wort-/Bitadressen.
Der 256-Farben-Modus erhält dagegen 345.600 echte
Bildpunkte, keine bloß hochskalierten 131.072.

| Größe | bisher | neues Profil |
|---|---:|---:|
| RGB332-Auflösung | 512×256 | 720×480 |
| Wörter pro Zeile | 256 | 360 |
| Bytes pro Hintergrund | 131.072 | 345.600 |
| Pixeltakt | 25 MHz | 27 MHz (nominal) |
| Raster inkl. Austastung | 800×525 | 858×525 |
| Hintergrunddaten bei ca. 60 Hz | 7,8 MB/s | 20,7 MB/s |
| geprüfte Burst-Größe unter Last | 16 | 32 Wörter |

Warum 27 MHz? 858 × 525 × 59,94 ≈ 27 Millionen
Pixeltakte pro Sekunde. Der FPGA-Systemtakt bleibt
50 MHz. Die zwei Takte sind unterschiedliche
Domänen, insbesondere ist 27 MHz nicht durch einen
einfachen ganzzahligen 50-MHz-Teiler herstellbar.
Die spätere Platine braucht einen qualifizierten
PLL-Takt, neue Clock-Constraints und den tatsächlichen
Quartus-Zeitnachweis.

```mermaid
flowchart LR
  F["720×480 RGB332 / 172800 Worte"] --> A["32-Wort-Burst-Arbiter"]
  S["Sprites / PCM / CPU / Blitter"] --> A
  A --> Z0["Zeilenpuffer A / 360×16"]
  A --> Z1["Zeilenpuffer B / 360×16"]
  Z0 --> D["27-MHz-Pixel-Domäne"]
  Z1 --> D
  D --> H["HDMI / 720x480p"]
```

Die 360 Wörter einer Zeile benötigen einen 9-Bit-
Index. Elf 32-Wort-Bursts plus acht Wörter füllen
genau eine Zeile; kein Burst läuft in die nächste.
Im Renderer wird die Zeilenbasis nach einer vollständigen
Zeile um 360 erhöht. So braucht der Pixelpfad
keine Multiplikation für jede Position. Die
prefetchende Zeilenadresse berechnet 360 = 256+64+32+8
mit Verschiebungen und Additionen. Da 720×480 die
gesamte sichtbare Höhe belegt, wird der neue Frame
bereits am Anfang der vertikalen Austastlücke
übernommen. In den 45 unsichtbaren Zeilen stehen
Zeit für Zeile 0 und Sprite-Daten bereit. Der letzte
Pixeltakt der vorherigen Rasterzeile liest das erste
Wort der nächsten Zeile.

**Entwicklungstagebuch:** Wir haben die bisherige
16-Wort-Größe zuerst beibehalten. Ohne Zusatzlast
war das breite Bild fehlerfrei. Unter gleicher
synthetischer Fünf-Master-Last fehlten aber 142.323
von 345.600 Hintergrundpixeln. Statt das Bild zu
verkleinern oder den Systemtakt zu erhöhen,
vergrößerten wir die Burst-Transfers auf 32 Wörter.
Das reduziert die Anzahl der Kommandos von 11.040
auf 5.760 je Farbbild und damit die Verwaltungszeit
am gemeinsam genutzten Speicherbus.

| Test, synthetisches DDR-Latenzmodell | Treffer | Fehlpixel |
|---|---:|---:|
| 720×480, Q16, ohne Zusatzkonkurrenten | 345.600 | 0 |
| 720×480, Q16, mit Zusatzkonkurrenten | 203.277 | 142.323 |
| 720×480, Q32, mit Zusatzkonkurrenten | 345.600 | 0 |

Der [vollständige RTL-Test](../Tools/test_atlas_ddr_load.py)
mit Option --wide prüft vier Frames, darunter zwei
vollständige Farbbilder, mit 16 Sprite-Tiles,
vier PCM-Stimmen und zwei konkurrierenden
Speichermastern. Bei Q32 wurden 14.212 Antworten je
zusätzlichem Master geliefert und 12.808 exakte
PCM-Samples verglichen. Der
[Blittertest](../Tools/test_wide_blitter.py)
prüft zudem die neue 360-Wort-Schrittweite,
172.800 Schreibzugriffe für eine vollständige Füllung
und die ungeraden Randpixel. Die Sprite-Koordinaten
sind auf zehn horizontale und neun vertikale Bits
erweitert. Die Software benötigt größere, getrennte
Flächen; 0x10000 und 0x40000 sind die Kandidaten
für die breite Version.

Dieses Ergebnis ist kein physischer 480p-Nachweis:
unser Latenzmodell ist unabhängig, aber keine
Messung des realen HPS unter Last. Die geprüfte
Logik ist als optionaler Parameter vorhanden;
der Legacy-Platinenstand bleibt unverändert,
bis PLL, HDMI-Konfiguration und tatsächliche
Setup-/Hold-Analyse das größere Profil freigeben.


### 7.5.3 Vom 50-MHz-Oszillator zum echten 27-MHz-Pixeltakt

Ein PLL (Phase-Locked Loop, Phasenregelkreis) enthält
einen Phasen-/Frequenzvergleicher, einen geregelten
Oszillator und Teiler in Rückkopplung. Im FPGA lässt
man das Quartus-IP die realen PLL-Parameter wählen,
statt einen unregelmäßig toggelnden Flipflop als
vermeintlichen 27-MHz-Takt zu benutzen. Mit
50 MHz Referenz und 27 MHz Ausgang liegen die
Perioden bei 20 ns und etwa 37,037 ns.

```mermaid
flowchart TD
    OSC["50 MHz Quarzoszillator"] --> SYS["Atlas-System / HPS DDR"]
    OSC --> PLL["Cyclone V PLL: 27 MHz angefordert"]
    PLL --> PIX["Pixelregister / 858 x 525 Raster"]
    PIX --> INV["Invertierter HDMI-Takt"]
    INV --> ADV["ADV7513"]
    PLL --> LOCK["LOCKED: pulsgestreckt"]
    LOCK --> SYNC["2 Systemtakt-Synchronisierer"]
    SYNC --> HOST["HPS-Hoststeuerung: ARM / START"]
    HOST --> DRAIN["Guard + Client-Bridge: Drain bei Verlust"]
```

Der [Board-Wrapper](../Hardware/hps_ddr_board/atlas_hps_ddr_board_top.sv)
fasst kurze Lock-Verluste in einer vierstufigen
Kette und synchronisiert die Freigabe über zwei
weitere Flipflops. Das ergibt nominal sechs
50-MHz-Flanken bis zur Freigabe bei stabilem LOCKED.
Die HPS-Transaktionslogik erhält ein synchrones
Zustandssignal. Bei erkanntem Lock-Verlust wird die
Gast-CPU gehalten, die DDR-Freigabe widerrufen und
ein bereits angenommener Speicherzugriff vollständig
abgewickelt. Das ist kein Rückgängigmachen eines
Schreibzugriffs: Die Reservierung bleibt bis zum
Drain erhalten. Eine erneute PLL-Synchronisierung
allein darf die CPU nicht wieder starten. Der
[RTL-Versuch](../Hardware/tb_hps_wide_clock.sv)
zeigt diesen Vorgang mit echtem Guard und Client-Bridge.

Der ADV7513 erhält die 480p-4:3-Einstellung in einer
34-Schreibtransaktionen umfassenden I²C-Sequenz:
Audio-/NCTS-Pakete aus, RGB-AVI mit 4:3, automatische
VIC-Erkennung. Der erwartete Videomodus-Code ist 2;
die 720×480 Bildpunkte werden im 4:3-Modus nicht
als quadratische Pixel dargestellt. Erst der
reale Empfänger bestätigt das Bildformat. Die
[ADV7513-Primärdokumentation](https://www.analog.com/media/en/technical-documentation/user-guides/adv7513_programming_guide.pdf)
beschreibt die Register in §§4.3.3, 4.3.4 und 4.3.8.1.

Das getrennte [720×480-Fit-Projekt](../Hardware/hps_ddr_board/START-WIDE-FIT.txt)
verwendet echte PLL-IP und die aus dem Fit abgeleiteten
Taktnetz-Constraints, nicht einen simulierten Oszillator.
Rechenaufgabe: Bei 27 MHz und 858×525 Raster ergeben
sich 27.000.000/(858×525) ≈ 59,94 Bilder/s. Warum ist
das kein Beweis für die Versorgung des Zeilenpuffers?
Weil die DDR-Transporte zusätzlich beliebig verzögert
werden können. Auch der reale Übergang zwischen den
50- und 27-MHz-Domänen ist mit dem alten 10-ns-Halbtakt
nicht beschrieben. Erst TimeQuest und der Hardwaretest
untersuchen die tatsächliche Taktverteilung, Setup/Hold,
CDC und Bildstabilität. Der aktuelle Stand ist
**Fit-Kandidat, noch keine Hardwarefreigabe**.


### 7.5.4 Warum die DDR-Latenz wichtiger als die reine Bandbreite ist

Eine Rasterzeile bleibt bei 27 MHz rund 31,78 µs lang
(858 × 37,037 ns), also stehen für sie nominell 1589
Systemtakte zur Verfügung. Die 360 Worte des
Farbbildes werden in Q32 in zwölf Kommandos geholt.
Der HPS-DDR-Controller liest nativ je 256 Bit
(16 Atlas-Worte), ohne über Kommando-Grenzen hinweg
die eingelesene Zeile beizubehalten. Entscheidend sind
deshalb nicht nur die 720 Byte pro Bildzeile, sondern
auch die Zeit vom angenommenen nativen Lesekommando
bis zum Datenwort und zusätzliche Wartezeiten vor
der Annahme.

```mermaid
flowchart LR
    A["Request"] --> W["waitrequest: Annahme verzögert"]
    W --> R["Native 256-Bit-Leseanforderung angenommen"]
    R --> D["Latenz bis readdatavalid"]
    D --> B["16-Bit-Worte einzeln an Zeilenpuffer"]
    B --> P["Pixelfrist der nächsten Zeile"]
```

Im [Messprogramm](../Tools/atlas_ddr_margin.py)
variieren wir die synthetischen Diensteigenschaften
des Modells, nicht den 50-MHz-Takt der CPU. In jedem
Siebenerzyklus sind W Annahmephasen gesperrt; D ist
die Basisverzögerung nach Annahme. Im Versuchsaufbau
wird die tatsächlich beobachtete Antwortlatenz
D plus Annahmephase plus zwei Takte gemessen.
Die bisherigen strikten Bild-, Sprite-, PCM- und
Bus-Tests bleiben aktiv. Ein Aussetzer lässt den
Test mit einem Fehler enden, er wird nicht nachträglich
als erfolgreicher Test umgedeutet.

Die 13 Lastprofile ergeben folgende Messwerte
(alle mit Q32, zusätzlicher Last durch vier PCM-Kanäle,
16 Sprites und im dritten Frame zwei gesättigte
konkurrierende Master):

| D | W | Antwort (Takte) | Fehlpixel ohne Zusatzlast | Fehlpixel unter Zusatzlast | Ergebnis |
|---:|---:|---:|---:|---:|---|
| 0 | 0 | 2–8 | 0 | 0 | Bestanden |
| 4 | 2 | 6–12 | 0 | 0 | Bestanden |
| 6 | 2 | 8–14 | 0 | 0 | Bestanden |
| 8 | 2 | 10–16 | 0 | 0 | Bestanden |
| 9 | 2 | 11–17 | 0 | 0 | Bestanden |
| 10 | 2 | 12–18 | 0 | 0 | Bestanden |
| 11 | 2 | 13–19 | 0 | 0 | Bestanden |
| 12 | 2 | 14–20 | 0 | 77.868 | Bildfrist verfehlt |
| 16 | 2 | 18–24 | 0 | 182.170 | Bildfrist verfehlt |
| 20 | 2 | 22–28 | 0 | 182.609 | Bildfrist verfehlt |
| 32 | 2 | 34–40 | 154.308 | — | Bildfrist verfehlt |
| 4 | 4 | 6–12 | 0 | 0 | Bestanden |
| 4 | 6 | 6–6 | 0 | 0 | Bestanden |

Neun vollständige Profile bestehen alle Prüfungen
(je 6.362.865 Rasterchecks und 953.344 Bildpixel).
Bei zwei blockierten Phasen pro sieben Takte
erreicht D=11 noch sämtliche 345.600 Farbpixel
pro Bild. Die beobachtete Antwortzeit nach Annahme
lag bei 13–19 Takten (260–380 ns); die Annahme
wartete höchstens weitere zwei Takte (40 ns).
Bei D=12 kamen unter voller Last noch sämtliche
172.800 Farbworte an, aber 77.868 Pixel verfehlten
ihre Frist. Genau daran erkennt man, warum eine
reine Durchsatzmessung des Speichers nicht genügt.
Ein Pixel, dessen Daten nach seinem Bildschirmzeitpunkt
ankommen, lässt sich in diesem Frame nicht nachträglich
darstellen. In den vier abgebrochenen Tests traten bis
zum Abbruch keine PCM- oder Protokollfehler auf;
das belegt keine dauerhafte Störungsfreiheit nach dem
Abbruch. Die [Versuchsspezifikation](../Spec/atlas_video_720_profile.md)
enthält die vollständigen Messwerte einschließlich
bedienter konkurrierender Master.

Der Zusammenhang zwischen Wartezeit und Gesamtdurchsatz
ist in diesem periodischen Modell nicht monoton.
Bei W=6 ist nur Annahmephase 0 zulässig, das reduziert
gleichzeitig die schwankende Latenz nach Annahme.
Das ist eine Eigenschaft des künstlichen Tests und
keine Aussage, dass sechs Wartezyklen im echten
DDR schneller als vier seien.

Eine mögliche technische Verbesserung ist die
Ausrichtung der Burst-Grenzen auf die 16-Wort-DDR-Zeilen.
Der Framebuffer beginnt bei ausgerichteter Basis
gerade, doch durch 360 Worte Zeilenbreite beginnt
jede zweite Bildzeile acht Worte in einer nativen Zeile.
Ein starrer 32-Wort-Block beginnt dann in einer
nativen Zeile und benötigt drei statt zwei native
Lesevorgänge. Die nächste Anforderung liest dabei
erneut die überlappende DDR-Zeile. Statt 32+32+...
könnte das erste Kommando 24 Worte holen, danach
32er-Kommandos und zuletzt 16 Worte. Dadurch bliebe
die Zahl der Video-Kommandos konstant, während
doppelte native Leserunden entfielen. Dies ist der Ausgangspunkt des folgenden
Alignment-Experiments und noch kein geänderter
Hardware-Fit-Stand.

### 7.5.5 Native Burst-Grenzen: warum dieselbe DDR-Zeile zweimal lesen?

Eine native DDR-Zeile des HPS-Ports ist 256 Bit breit;
sie enthält 16 unserer 16-Bit-Worte. Um die Wirkung
der Burst-Grenze sichtbar zu machen, nummerieren wir
fünf Speicherzeilen mit A bis E. Beginnt ein Video-
Kommando bei A8 und fordert 32 Worte, muss der
Controller A, B und C lesen. Der nächste Burst beginnt
bei C8 und benötigt C nochmals.

```mermaid
flowchart LR
  subgraph FIXED["Starr: Q32"]
    direction TB
    F1["32 Worte A8 bis C7<br/>DDR-Lesen A · B · C"]
    F2["32 Worte C8 bis E7<br/>DDR-Lesen C · D · E"]
    F1 --> F2 --> F3["C wird zweimal gelesen"]
  end
  subgraph ALIGNED["Ausgerichtet: Q32"]
    direction TB
    G1["24 Worte A8 bis B15<br/>DDR-Lesen A · B"]
    G2["32 Worte C0 bis D15<br/>DDR-Lesen C · D"]
    G1 --> G2 --> G3["Keine doppelte Zeile"]
  end
  style F3 fill:#f9e1c8,stroke:#a56b33
  style G3 fill:#ddf0df,stroke:#477c4e
```

Die Hardware braucht dafür keine neue Speicherbank,
keinen zusätzlichen Cache und keinen schnelleren Takt.
Die niederwertigen vier Bits der Wortadresse sind der
Offset innerhalb der 16-Wort-Zeile. Der Preloader
bildet die erste Burstanforderung mit

```systemverilog
wire [5:0] first_limit =
    6'd32 - {2'b0, next_base[3:0]};
```

Die Konkatenation `{2'b0, next_base[3:0]}`
erweitert vier Bits auf sechs. Die Subtraktion
ergibt 17 bis 32 statt eines starren Bursts mit 32.
Wie zuvor bleibt die gesamte Anforderung auf die
restlichen Worte der Bildzeile begrenzt. Danach
folgen normale 32-Wort-Bursts und zuletzt die
verbleibenden Worte. Das Signal wird zusammen mit
der Adresse gespeichert: solange Ready fehlt, dürfen
sich weder Länge noch Adresse ändern. Bei einem
Framewechsel wird ein bereits angebotenes Kommando
weiter abgewickelt; Daten der alten Zeile werden
verworfen, nicht in eine neue Zeile geschrieben.

Bei einer ausgerichteten Framebuffer-Basis werden
die geraden Bildzeilen mit 32, zehn weiteren
32-Wort-Kommandos und acht Schlussworten gelesen.
Die ungeraden beginnen acht Worte versetzt: 24,
zehnmal 32 und schließlich 16. Es bleiben 12
Kommandos pro Bildzeile und 360 Nutzworte.
Das Rechenmodell beschreibt nur die Zahl der
nativen DDR-Leseoperationen, nicht deren Latenz.

Der zusätzliche Parameter `NATIVE_LINE_ALIGN`
ist standardmäßig 0 und wird im physisch
ausgelieferten Quartus-Projekt nicht aktiviert.
Im Versuch mit Q32 werden alle 16 möglichen
Startoffsets im Mono- und Farbmodus geprüft.
Der bereits ausgegebene FPGA-Fit-Kandidat bleibt
unverändert.

**Ergebnis des RTL-Versuchs:** Beide vollständigen
Farbframes benötigen nun 11.040 statt 13.680 native
Leseoperationen, also 19,3 Prozent weniger.
Unter derselben periodischen Speicherlast, die zuvor
77.868 Fehlpixel verursachte, kommen nun alle
345.600 Pixel rechtzeitig an; alle vier PCM-Stimmen
und 16 Sprites bleiben korrekt. Die größte getestete
bestandene Basislatenz steigt von D=11 auf D=14
(16–22 Systemtakte nach Annahme, 320–440 ns).
Ab D=15 wurden wieder Fehlpixel beobachtet.
Das ist ein praktischer Gewinn aus der Organisation
der Daten, ohne die Taktrate zu ändern. Es ist
ausdrücklich noch keine Messung auf dem FPGA.
Die vollständige [Messreihe](../Spec/atlas_video_720_profile.md)
zeigt auch die fehlgeschlagenen Profile. Die
vorherige Schaltung wurde bei deaktiviertem
Alignment-Parameter mit Yosys formal auf unverändertes
Verhalten geprüft.


### 7.5.6 Das Ziel für AtlasOS: 1280 × 720 im Format 16:9

Die Auflösung von 1280 × 720 Pixeln ist ein sinnvoller
Kompromiss für einen 16-Bit-Computer mit grafischer
Benutzeroberfläche, Fensterverwaltung und modernem
HDMI-Monitor. Wir behalten 256 Farben (RGB332) und
speichern weiterhin je zwei Pixel in einem 16-Bit-Wort.
Die Bildspeichergröße steigt von 337,5 KiB auf 900 KiB;
zwei Bildspeicher benötigen zusammen nur rund 1,76 MiB.

Bei 60 Hz sind es jedoch 55,3 MB/s reine Bilddaten.
Unser 50-MHz-Wortbus kann theoretisch 100 MB/s
transportieren, wenn in jedem Takt genau ein Wort
übertragen wird. Ein kompletter neuer Bildinhalt bei
jedem VBlank würde nochmals 55,3 MB/s für den
Blitter benötigen. Zusammen sind das bereits mehr als
100 MB/s. Ein Fenster, ein Mauszeiger oder ein
Textcursor erfordern dagegen nicht, dass der gesamte
Bildspeicher neu geschrieben wird.

| Eigenschaft | 720×480 | 1280×720 @ 60 Hz | 1280×720 @ 30 Hz |
|---|---:|---:|---:|
| Pixeltakt | 27 MHz | 74,25 MHz | 74,25 MHz |
| Systemtakte pro Rasterzeile | 1588,9 | 1111,1 | 2222,2 |
| Nutzworte pro Zeile | 360 | 640 | 640 |
| Native DDR-Lesezeilen pro Frame | 11.040 | 28.800 | 28.800 |
| Rohdaten pro Sekunde | 20,7 MB | 55,3 MB | 27,65 MB |

```mermaid
flowchart TD
    A["Heute: einzelner nativer DDR-Lesezugriff"] --> B["Auf 256-Bit-Antwort warten"]
    B --> C["16 Worte nacheinander ausgeben"]
    C --> A
    D["Entwurf: mehrere native Zeilen vorladen"] --> E["Puffer A / Puffer B"]
    E --> F["Worte ausgeben, nächste Zeile parallel laden"]
    F --> D
```

Der 720p-Speicherlastversuch benutzt echte
Atlas16-DDR- und Arbiter-RTL, den vorhandenen Blitter
sowie die vier PCM-Kanäle. Die Videoanforderungen
werden von einer zweizeiligen Fristen-Fixture
erzeugt, noch nicht von einem fertigen 720p-
Bildgenerator. Die Testdaten jedes einzelnen
Lese- und Schreibvorgangs werden verglichen.
Der Blitter zeichnet einen großen separaten
720×480-Füllblock, um die reale Wort-DMA zu belasten;
er wurde noch nicht auf 1280×720 erweitert.

Bei 60 Hz und typischer simulierter DDR-Latenz
D=4 schafft der aktuelle serielle Controller
bereits ohne zusätzliche Last nur 673 von
720 Zeilen vollständig bis zum Rasterende.
Bei 30 Hz und derselben Last mit Blitter,
PCM und zwei weiteren Testlasten werden
alle 720 Zeilen rechtzeitig geladen, sogar
bei D=11. Der Blitter verarbeitet in diesem
letzten bestandenen Versuch 17.299 16-Bit-
Worte (34.598 Pixel einer Fülloperation),
während 460.800 Videoworte und 6.399
PCM-Samples geprüft werden. Dies sind
Fristen für vollständige Zeilen, keine
Aussage über sichtbare Fehlpixel eines
echten 720p-Rasters. Verspätete Zeilen werden
bewusst weitergelesen, um fehlende dauerhafte
Speicherleistung erkennbar zu machen.

Für die angestrebten 60 Hz müssen wir die
native DDR-Ausgabe parallelisieren. Wir wollen
mehrere native Zeilen vorladen und damit
Wartezeit und Ausgabe überlappen. Das ist
der nächste Architekturversuch. Der
[Versuchsbericht](../Spec/atlas_video_720p_target.md)
enthält Ergebnisse, Randbedingungen und
die konkreten Abnahmekriterien.


### 7.5.7 Doppelter DDR-Lesepuffer und die Auflösung 854 × 480

Ein zweiter 256-Bit-Puffer erlaubt uns, die nächste native
Speicherzeile anzufordern, während die vorherige Zeile
Wort für Wort ausgegeben wird. Nur ein nativer Lesezugriff
darf gleichzeitig auf seine Antwort warten. Damit eine
Antwort niemals einen belegten Puffer überschreibt,
wird der Platz bereits bei Annahme der Anforderung
reserviert. Der Zeiger auf die nächste Adresse ist
ein Bit breiter als der native Adressraum: Nach der
letzten zulässigen Speicherzeile muss ein Endwert entstehen,
nicht ein ungewollter Sprung an die Adresse Null.

```mermaid
flowchart TD
    A["Native DDR-Port: 256 Bit"] --> B["Puffer A: 16 Worte"]
    A --> C["Puffer B: 16 Worte"]
    B --> D["FIFO-Kopf / Wortwahl"]
    C --> D
    D --> E["Atlas16-Bus: 16 Bit"]
    F["Belegung + reservierte Antwort ≤ 2"] --> A
    E --> G["Zeile vollständig ausgegeben: Platz freigeben"]
    G --> F
```

Der experimentelle DDR-Controller hat alle 122.858
Prüfungen des unabhängigen Tests bestanden. Bei
1280×720 @ 60 Hz ist das Bild-Lesen ohne Zusatzlast
im D=4-Test jetzt vollständig möglich. Mit drei
logischen Zeilenpuffern funktioniert es auch mit
Blitter und Audio, doch unter zusätzlicher CPU- und
Sprite-Last werden die Zeilenfristen weiterhin
verfehlt. Wir möchten einen Desktop mit genügend
Reserve für Fenster und Programme bauen, nicht nur
einen leeren Bildspeicher auslesen.

Unser Rückfallprofil für Version 1.0 ist daher
854×480 in 256 Farben. Seine 409.920 Byte Bilddaten
beanspruchen nur 44,48 Prozent des 720p-Bildspeichers.
Der moderne Monitor erhält ein normgerechtes 1280×720-
Signal mit 60 Hz, auf das die 854×480 logischen Pixel
abgebildet werden sollen. Die eigentliche Skalierung
wird erst im folgenden Schritt implementiert.

Für jedes Ausgabe-Pixel (x,y) ergibt sich das
Quellpixel aus den ganzzahligen Ausdrücken

```text
sx = floor(x * 427 / 640)
sy = floor(y * 2 / 3)
```

Das ist keine Fließkomma-Multiplikation im FPGA.
Ein kleiner Akkumulator addiert beispielsweise
427 pro horizontalem Pixeltakt; erreicht die
Summe 640, wird 640 abgezogen und sx erhöht.
Vertikal werden abwechselnd zwei bzw. eine
Ausgabezeile pro Quellzeile dargestellt. Wichtig:
die Quellzeile darf erst nach ihrem letzten
Ausgabezeilendurchlauf wieder befüllt werden.

```mermaid
flowchart LR
    A["Quellzeile 0"] --> B["Ausgabezeilen 0 + 1"]
    C["Quellzeile 1"] --> D["Ausgabezeile 2"]
    E["Quellzeile 2"] --> F["Ausgabezeilen 3 + 4"]
```

Das abwechselnde Zeitfenster erklärt, weshalb
zwei logische Zeilenplätze bei höherer Wartezeit
trotz ausreichenden durchschnittlichen Durchsatzes
nicht genügen. Drei logische Plätze (insgesamt
2.562 Byte Bilddaten) erlauben das Vorladen über
eine kurze Ausgabezeile hinweg. Dies ist unabhängig
von den beiden nativen 256-Bit-Lesepuffern.

Im Zeilenfristversuch mit drei logischen Plätzen
besteht sogar der bisherige, serielle DDR-Controller
alle 480 Zeilen bei D=14 unter voller modulierter
Last. Er hat dabei 1.191 Systemtakte kleinste
Fristenreserve. Der experimentelle Doppel-Lesepuffer
erhöht diese Reserve auf 1.554 Takte, entsprechend
31,08 µs bei 50 MHz. Alle 204.960 Videoworte und
3.200 PCM-Samples stimmen; der tatsächliche
Blitter führt 11.095 Wort-Schreiboperationen aus.
Weitere Tests sind notwendig, bis echte
Bildskalierung und 74,25-MHz-HDMI auf dem
DE10-Nano laufen. Der [854×480-Versuchsbericht](../Spec/atlas_video_854_profile.md)
beschreibt die gemessenen Profile, die beiden
unterschiedlichen Puffertypen und die Abnahmekriterien.


### 7.5.8 Ein echtes Pixelraster und drei unabhängige Zeilenspeicher

Der Atlas16-Scanout für das neue Profil ist nun tatsächlich
als SystemVerilog-Schaltung vorhanden. Er erzeugt ein
720p60-Raster mit 1.650 Takten pro Rasterzeile und
750 Zeilen pro Bild: 1.237.500 Pixeltakte. Während
1.280 × 720 aktiven Pixeln wird ein logisches 854×480-
Bild dargestellt. Die HDMI-Daten, das Datengültigkeitssignal sowie die positiven Horizontal- und Vertikal-
Synchronimpulse werden gemeinsam an derselben Taktflanke
registriert. Die physische 74,25-MHz-PLL ist damit
noch nicht implementiert oder auf der Platine gemessen.

Das Doppelpufferverfahren des nativen DDR-Ports ist
von den drei logischen Zeilenspeichern zu unterscheiden.
Jeder dieser drei kann eine vollständige Quellzeile
mit 427 16-Bit-Worten aufnehmen. Der Produzent
schreibt diese Worte im Systemtakt, der Verbraucher
liest sie im Pixeltakt. Erst die vollständig
geschriebene Zeile wird mit ihrer Bildnummer,
Quellzeilennummer und Startadresse angeboten.

```mermaid
flowchart TD
    A["System: freier Zeilenplatz"] --> B["427 Worte schreiben"]
    B --> C["Toggle + unveränderliche Tags"]
    C --> D["Pixel: synchronisierte Übernahme"]
    D --> E["Wort für Ausgabe lesen"]
    E --> F{"Letzte Wiederholung dieser Quellzeile?"}
    F -->|Nein| E
    F -->|Ja| G["Quittung zurück an System"]
    G --> A
```

Der folgende Punkt ist wichtig: Die Schaltung vergibt
einen Zeilenplatz für eine **logische** Quellzeile.
Wenn zwei physische Ausgabezeilen dieselbe Quellzeile
wiederholen, muss derselbe Puffer über die horizontale
Austastlücke hinweg erhalten bleiben. Ein später
eintreffender zweiter Puffer mit derselben Zeilen-
nummer darf die erste Auswahl nicht ersetzen.
Die Tests prüfen genau diese Situation mit unterschiedlich
gefärbten doppelten Zeilen. Falsche Bildnummer,
falsche Zeilenbasis, bereits abgelaufene Zeile
und abgebrochene Teilfüllung werden verworfen.

Die Adressrechnung ist wieder ein gutes Beispiel
dafür, dass ein FPGA keine Rechenoperation als
Software ausführt. Zum Überprüfen einer Quellen-
zeilenadresse zerlegen wir die Zahl 427 in

```text
427 = 256 + 128 + 32 + 8 + 2 + 1
```

Es reichen also feste Bitverschiebungen und Addierer.
Der laufende Bildgenerator addiert 427 nur beim
Wechsel der logischen Zeile. Die neue Wortadresse
wird schon einen Pixeltakt vorher angeboten, sodass
ein synchroner Zeilen-RAM nicht kombinatorisch
ausgelesen werden muss. Im Fall eines fehlenden
oder falsch getaggten Wortes erscheint ein schwarzer
Hintergrund statt eines verschobenen Rasters.

Im isolierten RTL-Test werden drei vollständige
physische Raster geprüft: 2.764.800 sichtbare
Ausgabe-Pixel einschließlich einer absichtlich
ungültigen Bildadresse sowie vier absichtlich
fehlerhaft getaggter oder fehlender Wort-Antworten.
Alle 409.920 Pixel des gültigen Quellbildes erscheinen.
Anschließend füllt ein unabhängiger Produzent die
drei tatsächlichen Dual-Clock-RAMs mit 480
Quellzeilen und prüft das gesamte Bild einschließlich
der Wiederholung. Dies ist ein aktiver Pixel-
und RAM-Test, noch keine vollständige DDR-
oder FPGA-Lastprüfung. Die
[Testspezifikation](../Spec/atlas_video_854_profile.md)
beschreibt die Schaltung und das genaue Prüfergebnis.


### 7.5.9 Der vollständige Weg vom DDR-Modell zum Pixel

Im nächsten Test wurden die tatsächlichen 854×480-
Komponenten verbunden. Der Prefetcher fordert
jeweils eine ganze Quellzeile in mehreren
adressgenauen Q32-Leseanforderungen an. Der
erste Burst endet an einer nativen 16-Wort-
Grenze, die folgenden Burst-Kommandos sind
ausgerichtet, ohne über das Zeilenende hinauszulesen.
Da die Zeile 427 Worte lang ist, durchläuft
die Startadresse alle 16 möglichen Offsets
innerhalb der 256-Bit-Speicherzeilen.

```mermaid
flowchart TD
    A["Pixeltakt: neuer Frame / Quellzeilenfortschritt"] --> B["CDC: unveränderliche Bildnummer + Fortschritt"]
    B --> C["Prefetcher: 427 Worte, Q32"]
    C --> D["Arbiter + geschützter DDR-Port"]
    D --> E["Drei Quellzeilen-RAMs"]
    E --> F["Adress-Tags + Skalierung"]
    F --> G["HDMI-Pixel, Timing im RTL"]
```

Der vollständige Versuch liefert bei 60 Hz
921.600 korrekte Ausgabe-Pixel ohne Fehlpixel.
Er benötigt genau 6.720 Video-Kommandos,
204.960 gelesene 16-Bit-Worte und 13.260
native DDR-Zeilen. Gleichzeitig arbeiten
der tatsächliche Blitter, vier PCM-Stimmen
und zwei zusätzliche Lastquellen für CPU-
und Sprite-Lesezugriffe. Der gesamte Raster-
Test umfasst je Durchlauf 4.634.104 Prüfungen.

| Speicherpfad, Test D/W | Fehlpixel | Blitter-Schreibworte | PCM-Proben |
|---|---:|---:|---:|
| Seriell D4/W2 | 0 | 18.811 | 3.200 |
| Seriell D14/W2 | 0 | 8.409 | 3.200 |
| Vorladen D14/W2 | 0 | 11.097 | 3.200 |

Damit ist nicht nur die Zeilenfrist im Modell
bestanden, sondern auch die tatsächliche
RGB-Ausgabe des simulierten Datenpfads.
Der DDR3-Controller erhält allerdings noch
ein künstliches, exakt messbares Service-
Verhalten, und die neuen Blitter- und
Sprite-Geometrien fehlen weiterhin. Wir
können daher mit dem nächsten Schritt
fortfahren, haben aber noch kein physisch
freigegebenes FPGA-Design.

### 7.5.10 Vom Pixeltakt über den HDMI-Sender zum Monitor

Der Textmodus ist ein gutes Labor für den gesamten physikalischen
Bildpfad. Seine 106 × 34 Zeichen belegen 854 × 480 logische Pixel;
der Monitor erhält aber ein normiertes 1.280 × 720-Raster. Der
[Linux-DRM-Moduskatalog (VIC 4)](https://github.com/torvalds/linux/blob/v6.12/drivers/gpu/drm/drm_edid.c)
enthält genau dieselben Rastergrenzen wie unsere
[atlas_854_scanout.sv](../Hardware/experimental/atlas_854_scanout.sv).
VIC bedeutet Video Identification Code. Das Bild ist progressiv:
jede Zeile wird in jedem Bild vollständig übertragen.

| Rasterabschnitt | Horizontal (Pixeltakte) | Vertikal (Zeilen) |
|---|---:|---:|
| Sichtbar / DE aktiv | 0–1279 (1280) | 0–719 (720) |
| Vordere Austastlücke (Front Porch) | 1280–1389 (110) | 720–724 (5) |
| Synchronimpuls, positiv | 1390–1429 (40) | 725–729 (5) |
| Hintere Austastlücke (Back Porch) | 1430–1649 (220) | 730–749 (20) |
| Gesamt | 1650 | 750 |

Die Austastlücken stammen historisch aus der Zeit der Röhrenmonitore:
sie gaben dem Strahl Zeit zum Rücklauf. Auch ein Digitalmonitor braucht
die vereinbarten Rastergrenzen und erhält in der Austastung
Steuerinformationen. DE (Data Enable) wird nur im aktiven Bereich
gesetzt, HS einmal pro Zeile, VS einmal pro Bild. Aus der Tabelle
leiten wir ohne Schätzung ab:

```text
Bildtakt fV = 60 Hz
Zeilentakt fH = 750 × 60 = 45.000 Hz
Pixeltakt fP = 1.650 × 45.000 = 74.250.000 Hz
Tpixel = 1/fP ≈ 13,468 ns
Tzeile = 1/45.000 ≈ 22,222 µs
Tbild = 1/60 ≈ 16,667 ms
Aktiv: 1280 × 720 × 60 = 55.296.000 Pixel/s
```

Ein Wechsel der logischen Auflösung allein ändert den physikalischen
Pixeltakt keineswegs. 854 wächst auf 1280 per rationalem Abtastschritt,
480 auf 720. Deshalb wird bei der einfachen Nearest-Neighbor-Skalierung
ein logischer Bildpunkt teils einmal, teils zweimal angezeigt. Ein
8-Pixel-Zeichen kommt im Mittel etwa auf 12 Ausgabepixel Breite;
einzelne Striche können unterschiedlich breit erscheinen. Das ist
keine Font-Verfälschung in der Zeichen-ROM, sondern eine Folge der
nicht ganzzahligen Skalierung.

![Exakte Rasterabschnitte, DE/HS/VS und invertierter HDMI-Takt](figures/atlas-720p-timing.svg)

#### Wie eine PLL ihren Takt erzeugt

Der Quarzoszillator des DE10-Nano liefert 50 MHz. Ein Flipflop kann
diesen Takt halbieren, wie im Classic-Profil. Für 74,25 MHz genügt
ein einfacher binärer Teiler nicht. Eine Phase-Locked Loop (PLL)
vergleicht die Phase eines geteilten Referenztakts mit ihrem
geteilten internen Oszillatortakt. Der Regler korrigiert die
Oszillatorfrequenz, bis beide phasenstarr gekoppelt sind. Ideal gilt:

```text
fVCO = fref × M / N
fout = fVCO / C = fref × M / (N × C)
fout / fref = 74,25 / 50 = 297 / 200
```

M, N und C sind reale PLL-Zähler, nicht frei erfundene Werte.
Die Cyclone-V-PLL bietet auch einen Fractional-Modus mit zusätzlichem
Bruchanteil im Rückkopplungsfaktor. Das IP-Werkzeug wählt, abhängig
von den erlaubten VCO-Frequenzen und Zählern, einen tatsächlich
realisierbaren Satz. Das [Cyclone-V Device Handbook, Kapitel 4](https://www.intel.com/programmable/technical-pdfs/683375.pdf#page=95)
beschreibt diesen Aufbau. Wir fordern in Quartus 50 MHz Referenz,
74,250 MHz Ausgang, Nullphase, 50 % Tastverhältnis sowie rst und
locked an. Der erste reale Quartus-Fit wählte Integer-N,
M=49, N=3, C=11. Daraus folgen etwa 816,667 MHz intern und
74,242424 MHz am Ausgang (−0,0102 % gegenüber Soll).
TimeQuest zeigt 13,469 ns Periodendauer und 50 % Tastverhältnis.
Das ist eine Werkzeugrechnung, noch keine Oszilloskopmessung.

```mermaid
flowchart TD
    O["50 MHz Referenz"] --> N["Referenzteiler N"]
    N --> P["Phasen- und Frequenzvergleicher"]
    P --> L["Regler / Schleifenfilter"]
    L --> V["Geregelter Oszillator VCO"]
    V --> M["Rückkopplungsteiler M"]
    M --> P
    V --> C["Ausgangsteiler C"]
    C --> Q["74,25 MHz geforderter Pixeltakt"]
    P --> K["Lock-Erkennung"]
    K --> R["Qualifikation und Reset"]
```

Warum ist das LOCKED-Signal wichtig? Eine PLL ist nach Einschalten
oder Referenztaktstörung zunächst nicht synchron. Ohne Lock darf
der Bildpfad keinen gültigen Datenstrom vortäuschen. Im
[isolierten 720p-Testtop](../Hardware/text720_selftest/atlas_text720_diag_top.sv)
löscht ein Lock-Verlust auch dann die Freigabekette, wenn er kürzer
als ein Systemtakt ist. Vier aufeinanderfolgende 50-MHz-Flanken
qualifizieren den neuen Lock, zwei Pixelflanken geben den
Pixelreset frei. Der CPU- und Textzustand beginnt neu. Der
weitergeleitete Takt wird nicht durch ein Logikgatter abgeschaltet:
er wird invertiert weitergereicht. Bei Reset werden RGB, DE und
Sync-Daten gesperrt. Der vollständige HPS-Guard bleibt ein eigener
Integrationsschritt; er muss bei Lock-Verlust zusätzlich laufende
Speichertransaktionen drainen.

#### Der elektrische Bildpfad und das Halbtaktbudget

```mermaid
flowchart TD
    A["Pixeltakt und Zähler h/v"] --> B["Logische Koordinaten 854 x 480"]
    B --> C["Zeichen-RAM: Zeichen + Attribut"]
    C --> D["Synchroner Font-ROM: Glyphenzeile"]
    D --> E["Bitwahl und RGB332-Palette"]
    E --> F["RGB888 + DE + HS + VS / Ausgangs-FF R2"]
    A --> G["HDMI_TX_CLK invertiert"]
    F --> H["27 parallele FPGA-Ausgänge"]
    G --> I["ADV7513 auf DE10-Nano"]
    H --> I
    J["50 MHz: I2C-Konfiguration"] --> I
    I --> K["TMDS: 3 Datenpaare + Taktpaar"]
    K --> L["HDMI-Monitor"]
```

Das FPGA sendet 24 parallele Farb-Bits (8 je R, G, B), DE, HS,
VS und den separaten Pixeltakt an einen fertigen HDMI-Transmitter.
Alle Pixel- und Steuersignale erfahren dieselbe zweistufige
Pipeline-Verzögerung im Renderer und seit Revision R2 zusätzlich
eine gemeinsame Ausgangsregisterstufe. So bleibt das Farbbild
gegenüber HS und DE ausgerichtet. Der
[ADV7513](https://www.analog.com/media/en/technical-documentation/data-sheets/ADV7513.pdf)
formt den parallelen RGB-Datenstrom in die drei seriellen,
differentiellen TMDS-Kanäle um, mit einem vierten Taktpaar.
Bei 8 Bit pro Farbkomponente bildet TMDS während der aktiven
Bildübertragung ein 10-Bit-Symbol pro Kanal; 74,25 MHz ergeben
742,5 Mbit/s pro Datenpaar. Während der Austastung werden andere
Steuer- und Paketsymbole gesendet. Der FPGA muss also keine eigene
Hochgeschwindigkeitsserialisierung für die HDMI-Leitung bauen.

Die Datenregister ändern ihren Zustand mit dem steigenden
Pixeltakt. Der ADV7513 sieht den invertierten weitergeleiteten
Takt und übernimmt seine Eingänge nominell auf der halben
Periode dazwischen, etwa 6,734 ns. Clock-to-output-Verzögerung,
Laufzeit und Schieflage von Takt gegenüber den 27 Datenleitungen,
PLL-Jitter und die Eingangs-Setup-/Hold-Zeit verringern dieses
Budget. Die [SDC-Datei](../Hardware/text720_selftest/atlas_text720_diag.sdc)
fordert reale abgeleitete PLL- und HDMI-Clocks, nicht ein
ideales simuliertes Taktnetz. Sie rechnet vorläufig mit 1,8 ns
Setup und 1,3 ns Hold aus dem ADV7513-Datenblatt plus einer
2-ns-Platinen-Skew-Annahme, die nicht als gemessene Eigenschaft
des Boards zu verstehen ist. Die tatsächliche Clock-Phase am
Eingang des Senders hängt auch von dessen interner Takteinstellung
ab. Setup und Hold müssen in allen PVT-Modellen (Prozess,
Spannung, Temperatur) passen.

#### Aus dem Labor: Warum ein bestandener Fit noch nicht genügt

Der erste reale Fitter-Lauf mit generierter PLL stoppte zunächst,
weil die alte SDC sowohl den internen VCO als auch den eigentlichen
Ausgangstakt auswählte. Der konkrete, vom Werkzeug erzeugte
PLL_OUTPUT_COUNTER/divclk wurde daher als eindeutig zu prüfender
Pixel-Clock gewählt. Der nachfolgende Fitter-Lauf bestand mit
400 ALMs, 335 Registern, 132 M10K-RAM-Blöcken, einer PLL und
38 belegten FPGA-Signalpins. Der Timingbericht war dennoch negativ.

| Tatsächliche Prüfung, schlechtester Corner | Reserve R1 | Reserve R2 |
|---|---:|---:|
| Setup Pixel-Domäne | −6,008 ns | +6,131 ns |
| Setup System-Domäne | −5,520 ns | +5,559 ns |
| Setup HDMI-Ausgänge | −1,969 ns | +1,495 ns |
| Recovery der Pixel-Resetkette | −5,040 ns | +9,552 ns |
| Hold (Minimum aller Corners) | +0,166 ns | +0,162 ns |
| Removal (Minimum aller Corners) | +0,437 ns | +0,330 ns |
| Mindestimpulsbreite | +0,612 ns | +0,612 ns |

Fmax für ausschließlich gleich getaktete Registerpfade betrug
67,24 MHz im System und 108,66 MHz im Pixelbereich. Die
Detailberichte wiesen fünf negative Datenpfade zwischen den
beiden Clocks ausschließlich zu den ersten FFs der vier
Synchronisatorketten nach. Ein aus der PLL abgeleiteter Takt
hat nicht automatisch an jedem beliebigen Systemtakt eine
brauchbare Setup-Phase: in diesem Fall lagen zwei Flanken im
untersuchten Verhältnis nur etwa 0,407 ns auseinander.

```mermaid
flowchart LR
  A["Quell-FF"] --> B["Stufe 0 / asynchroner Übergang"] --> C["Stufe 1 / getaktet"]
  C --> D["Empfängerlogik"]
  B -. "R2: nur dieser Eingangspfad ausgenommen" .-> E["CDC"]
  C -. "Stufe-zu-Stufe bleibt geprüft" .-> F["Timing / MTBF"]
```

R2 nimmt genau diese vier ersten Stufen und die beiden
asynchronen Reset-Synchronisationspfade aus der normalen
Flankenprüfung heraus. Reset wird weiterhin sofort
assertiert, aber synchron in der Pixeldomäne freigegeben.
Alle nachfolgenden Registerpfade und die HDMI-Setup-/Hold-
Bedingungen bleiben geprüft; es gibt keine pauschalen
Clock-Group-Ausnahmen. Die wirklichen Quartus-
Synchronisatorzuweisungen ersetzen für die Timingoptimierung
die vom Werkzeug nicht verstandenen generischen HDL-Attribute.

Am HDMI-Ausgang führte vor R2 ein zusätzliches Freigabegatter
direkt auf die Pins. Zeit zum nächsten invertierten Takt
ging in dieser Logik und der internen Verdrahtung verloren.
Deshalb registrieren wir nun RGB, HS, VS und DE gemeinsam
direkt vor dem Ausgang, mit asynchroner Schwarz-/Reset-
Assertion und schnellem Ausgangsregister als Fitter-Vorgabe.
Der erneute RTL-Test enthielt 6.375.338 Prüfungen, alle
921.600 aktiven Pixel waren byteidentisch. Der anschließende echte Quartus-Fit von R2
bestätigte die Korrektur: **alle 44 Timing-Prüfungen in den vier
PVT-Modellen sind positiv, Total Negative Slack ist null**.
Der Fitter platzierte alle 27 Ausgangsregister wie gefordert
und nutzte 395 ALMs, 371 Register, 132 M10K-RAM-Blöcke und eine PLL.
Der vorgesehene 74,242424-MHz-Pixeltakt blieb unverändert. Die
gleichgetakteten Fmax-Werte betrugen nun im Slow-100-°C-Modell
69,39 bzw. 137,72 MHz; sie sind keine Freigabe für eine
höhere System- oder Pixelclock.

Der isolierte, temporäre JTAG-Monitortest wurde durchgeführt.
Auf einem echten Monitor erschien der zweite native, gelb-blaue
Textframe mit Latin-1-Zeichen, Spalten- und letzter-Zeile-Test.
Damit ist der Bildpfad praktisch sichtbar bestätigt, allerdings
ohne separate Messung von EDID/VIC oder LED-/Reset-Zuständen.
Die vom 854×480-Quellraster umgerechnete Schrift wirkte unruhig
und zu dünn. Als nächster Designschritt wird ein Bitmapfont
direkt im nativen 1280×720-Raster erprobt, ohne fraktionale
Skalierung; eine 12×21-Zelle erhält 106×34 Zeichen. Der
[Native-Zellkoordinatengenerator](../Hardware/experimental/atlas_720_cell_coords.sv)
ist bereits separat geprüft: vier horizontale Randpixel je Seite,
drei vertikale je Seite; 1272×714 aktive Zellpixel. Zähler
für die 12 Spaltenpixel und 21 Zeilenpixel ersetzen Divisionen
auf dem kritischen Signalpfad; nach jeder 21. Zeile steigt die
Basisadresse um 106 Wörter. Über alle 1650×750 Rasterpositionen
bestanden 7.095.711 RTL-Prüfungen. Diese neue Geometrie wurde anschließend mit einem separaten
nativen Text-Renderer verbunden, nicht mit dem bereits
bestandenen Projekt vermischt. Die Schriftwahl fiel auf den
kräftigen **Atlas Native Bold**-Rasterfont, abgeleitet vom
unveränderten Liberation Mono Bold 2.1.5 (SIL OFL).
Die 12×21-Zelle enthält das exakt ausgewählte einfarbige
Glyphenraster (18 px, Baseline 16, Schwelle 128), ohne nachträgliche
Vergrößerung. Das ROM nutzt 256 Zeichen × 32 Zeilen mit jeweils
12 Bits, davon 21 sichtbare Zeilen und 11 Nullzeilen. Die 5-Bit-
Glyphenzeile und der 8-Bit-Zeichencode bilden die ROM-Adresse.
Ein vollständiger Vergleich aller 98.304 ROM-Bits mit dem
ursprünglichen gerasterten Font bestand.

Der [neue Renderer](../Hardware/experimental/atlas_720_text_mode.sv)
verwendet unverändert die Zwei-Bank-Publikation und die 3.604
16-Bit-Zellwörter. Zeichencode und Attribute werden wie bisher
aus dem Text-RAM geholt, der synchrone Font-ROM und die Palette
bilden alle 12 realen Pixel der Glyphenzeile ab. Die gemeinsame
R2-Ausgangsregisterstufe bleibt erhalten. Der echte CPU/ROM-
Boardwrapper-Test des neuen Kandidaten lief mit 8.056 ROM-Wörtern,
zwei vollständigen Textbänken und 6.375.338 Prüfungen PASS:
alle 921.600 aktiven Pixel, Sync/DE, kurze Lockverluste und
I²C-NACK. Das nächste Bild ist der tatsächliche neue RTL-Frame.

![Nativer 720p-Rasterausgang, Atlas Native Bold](figures/atlas-text720-native-rtl.png)

Das [neue Fit-Projekt](../Hardware/text720_native_selftest/START-HIER.txt)
übernimmt die bereits erzeugte Vendor-PLL, dieselben 38 Pinzuordnungen
und die R2-Clock-/CDC-/HDMI-Bedingungen mit angepasstem
Renderer-Instanzpfad. Der erste Syntheseversuch zeigte einen Lexer-Fallstrick:
Quartus interpretierte das direkt an `10'd749` angehängte Fragezeichen
als Teil des Zahlenliterals. Trennendes Leerzeichen vor dem
ternären Operator behebt das ohne Logikänderung. Die anschließende
reale Quartus-25.1-Fit-/TimeQuest-Runde des nativen, isolierten
Projekts bestand alle 44 Zeitprüfungen (TNS stets null):
Setup +1,472 ns, Hold +0,168 ns, Recovery +8,566 ns,
Removal +0,459 ns, minimale Pulsbreite +0,612 ns.
Belegt sind 371 ALMs, 345 Register, 140 M10K-Blöcke,
1.131.136 RAM-Bits und eine PLL (74,242424 MHz); alle 27
HDMI-Ausgangsregister wurden in I/O-Zellen gepackt. Der Bericht
erkennt den nativen 8192×12-Glyphen-ROM und beide Textbanken.
Das echte Monitorbild der alten skalierten Terminus-Variante ist
als Rückfallmodus akzeptiert. Ein Foto mit den neuen Bezeichnungen
»1280 × 720 native pixels« / »Atlas Native Bold« fehlt noch;
die native Anzeigequalität darf nicht aus dem Fit abgeleitet werden.
Der Report ist noch keine Bestätigung der elektrischen
Signalqualität oder der vollständigen Atlas16-Hardware. Die
MTBF-Berechnung des Werkzeugs erreicht für ausgewertete Ketten
ihre Anzeigegrenze von einer Milliarde Jahren; bei 3 von 14
erkannten Ketten war keine Berechnung möglich. Dieser Wert
ist keine Zuverlässigkeitsgarantie. Unbeschränkte externe
Taster-, I²C- und LED-Pfade sowie noch nicht gemessene
Leitungslaufzeiten sind bei einer späteren Serienfreigabe
gesondert zu betrachten. Das komplette HPS/DDR-System muss
ebenfalls als eigener Fit abgenommen werden.

#### MODE: Text und Grafik ohne neuen Pixeltakt

AtlasOS soll per `MODE TEXT` und `MODE GRAPHICS` umschalten.
`MODE` fragt den tatsächlich bestätigten Zustand ab. Dafür ist
nicht das klassische Hack/Hack+-DIP-Bit und auch nicht das
Grafiklayoutregister bei 0x6001 zuständig: der Monitor soll
weiterhin denselben 1280×720-Raster mit 1650×750 Gesamtpositionen
sehen. Statt einen Takt umzuschalten, wählen wir nur die
RGB-Datenquelle im vertikalen Dunkelintervall.

```mermaid
flowchart TD
    K["AtlasOS MODE"] --> W["0x6084 Auftrag 0/1"]
    W --> S["50 MHz: Auftrag halten / Busy"]
    S --> C["2 FF: Pixel-Domäne"]
    C --> V["VBlank: Quelle übernehmen"]
    T["Nativer Text 12x21"] --> M["RGB-Mux"]
    G["854x480 RGB332 Scanout"] --> D["2 Pixelregister"]
    D --> M
    V --> M
    T --> H["Gemeinsames HS/VS/DE"]
    M --> H
    H --> O["HDMI 720p"]
    V --> A["2 FF: Quittung zurück"]
    A --> R["0x6085 Status"]
    R --> K
```

Der [experimentelle Umschalter](../Hardware/experimental/atlas_720_display_select.sv)
verwendet einen D-Flipflop für das gehaltene Anforderungsbit,
zwei Synchronizer-FF pro Richtung und einen D-FF für die
ausgewählte Quelle. Das neue [MMIO-Paar](../Hardware/experimental/atlas_720_display_mmio.sv)
liegt außerhalb der kanonischen Hardwarekarte und ist nur
bei aktiviertem Hack+-Profil sichtbar:

| Wortadresse | Zugriff | Bedeutung |
|---|---|---|
| 0x6084 | W | 0 = Text, 1 = Grafik; andere Werte werden verworfen |
| 0x6085 | R | Bit 15 Fähigkeit; Bit 2 aktive Quelle; Bit 1 Reject; Bit 0 Busy |

Die zwei Pixeltakte Pipeline-Differenz zwischen 854-Scanout
und nativer Glyphen-ROM-Ausgabe werden auf der Grafikseite
mit zwei RGB-Registern ausgeglichen. Der Textpfad liefert
unabhängig vom Modus die unveränderten Sync-/DE-Signale.
Der Registerstatus bestätigt nur die Quellenauswahl, nicht
fehlerfreie DDR-Pixel. Die [ROM-Routine](../Software/os/shell_mode720.asm)
wartet kooperativ auf die Quittung, prüft das gelesene
Modusbit und meldet fehlende Fähigkeit, Busy, Fehler oder
Timeout. Bei einem Timeout kann ein bereits angenommener
Auftrag noch ausstehen; eine weitere Abfrage ist nötig.
Die [ABI-Spezifikation](../Spec/atlas_display_720_v1.md)
trennt diesen experimentellen Stand von der endgültigen
physischen Freigabe. Gemeinsame C-, BASIC-, Jack- und
AtlasPython-API-Aufrufe werden erst mit dem echten
Grafikdienst implementiert, nicht als fiktive Beispiele.

Der [gemeinsame native Renderer](../Hardware/experimental/atlas_720_shared_display.sv)
verbindet inzwischen den echten 854-Scanout und dessen
DDR-Zeilenpuffer mit dem nativen Textpfad. Die Simulation
des gemeinsamen Fünf-Master-Arbiters umfasst vier PCM-Stimmen,
den auf 427 Wörter Zeilenbreite umgestellten Blitter und
zusätzliche CPU-/Sprite-Last. Zwei modellierte DDR-Latenzen
(6–12 und 16–22 Systemtakte) bestanden je 21.327.313
Vergleiche, drei vollständige 720p-Bilder ohne Fehlpixel:
zuerst noch schwarzer Text, danach native Glyphen und
anschließend die DDR-Grafik. Eine vierte Bildfolge prüfte
den CPU-Halt: Text-MMIO wird gesperrt, eine unvollständige
Textbank verworfen und der Textmodus erst im nächsten
Dunkelintervall wieder aktiv. Der gemeinsame Raster und
angenommene DDR-Transfers laufen weiter (28.436.419 Prüfungen).
Das sind **logische** Tests mit modelliertem DDR, keine
Messwerte des physischen Speichercontrollers.

```mermaid
flowchart LR
  B["CPU Bank / Blitter"] --> A["5-Master-Arbiter"]
  S["4 PCM / Sprite"] --> A
  R["854 Zeilen-Prefetch"] --> A
  A --> G["HPS-DDR Guard"]
  G --> D["DDR-Backend"]
  D --> R
  R --> Q["3 Zeilen-RAMs"]
  Q --> M["854 Scanout"]
  T["Native Text-RAM / Font"] --> X["MODE-Mux"]
  M --> X
  X --> V["Gemeinsamer 720p-Output"]
```

Auch der Classic-Modus erhält im neuen opt-in Profil
denselben festen HDMI-Takt: Der
[Classic-Renderer](../Hardware/experimental/atlas_720_classic_scanout.sv)
vergrößert das ursprüngliche 512×256-Bild exakt um Faktor
zwei, also 1024×512, mit horizontalem Rand 128 und
vertikalem Rand 104 Pixel. Für Pixel `(h,v)` im Bild
gilt `x=(h-128)/2`, `y=(v-104)/2`; Wortadresse
`y*32+x/16`, Bit `x mod 16`. Diese Divisionen durch
Zweierpotenzen sind im RTL Ausschnitte von Leitungen.
Es bleibt dieselbe synchrone Bildschirm-RAM-Schnittstelle,
keine DDR-Anforderung und keine Änderung am Hack-Programm.
Die vollständige Rasterprüfung bestätigte 524.288
Classic-Bildpixel und insgesamt 3.712.503 Vergleiche.
Die VGA-Konfigurationsschnittstelle des nativen Hack+-
Profils setzt RGB332 voraus: Modusbit 1, Basis plus
204.959 Wörter muss in der 26-Bit-Adresse liegen.
Eine 0-Konfiguration wird im neuen Profil explizit
abgewiesen; Classic-Mono bleibt separat verfügbar.

Das neue opt-in `NATIVE_720P` des
[Atlas16-Kerns](../Hardware/atlas16_top.sv) verbindet den
Renderer mit dem tatsächlichen geschützten Video-Master
des vorhandenen Arbiters. Ein echtes, über das HPS-ROM-
Ladeprotokoll übertragenes
[74-Wort-Testprogramm](../Tools/atlas_native720_top_probe.asm)
ließ die CPU eine komplette Textbank erzeugen, die
Grafikquelle umschalten und ein Sprite aus einem eigenen
DDR-Tile-Bereich darstellen. Im vollständigen RTL-Kern
bestanden 2.641.430 Prüfungen, inklusive Classic-
Bildschirmwort, 252 exakten Glyphenpixeln, 446.431
Video-Wortantworten, 28.898 nativen Modell-Reads (16
davon Sprite-Reads) und der tatsächlichen Sprite-
Überlagerung auf dem ausgewählten Grafikpixel.
Der DDR-Guard wurde vor dem Kernreset entleert.
Das ist CPU-/Bus-/RTL-Abnahme auf dem Speichermodell.
Im neuen separaten HPS-Board-Profil sind qualifizierter
Pixeltakt und AV-Initialisierung inzwischen gebunden;
physische Timingprüfung und Hardwareabnahme fehlen noch.



#### I²C konfiguriert das Gerät, nicht jeden Pixel

Über den 50-MHz-Systembereich wird der HDMI-IC durch einen
Open-Drain-I²C-Master angesprochen. Ein Schreibvorgang überträgt
die 7-Bit-Geräteadresse 0x39 plus Write-Bit (das Adressbyte
ist also 0x72), die Registeradresse und den Registerwert.
Nach jedem Byte erwartet der Master ein ACK. NACK oder blockiertes
SCL beenden den Versuch mit Fehler und freigegebenen Busleitungen.
Die 37 Schreibvorgänge für den neuen reinen Videomodus im
[atlas_diag_hdmi_init.sv](../Hardware/video_selftest/atlas_diag_hdmi_init.sv)
bauen auf dem bisherigen Board-Init auf:

| Register | Wert | Bedeutung im neuen Profil |
|---|---|---|
| 0x44 | 0x01 | AVI, Audio- und N/CTS-Pakete vor Konfiguration aus |
| 0x17 | 0x02 | Eingabe 16:9, externe DE/Sync weiterverwenden |
| 0x55 | 0x10 | RGB, aktive Bildformatinformation |
| 0x56 | 0x28 | 16:9, aktives Format entspricht dem Bildformat |
| 0x57 | 0x08 | RGB-Vollbereich angekündigt |
| 0x3B | 0x80 | automatische VIC-/Pixelrepetition, reserviertes Bit 7 = 1 |
| 0x4A | 0x80 | automatische Paketprüfsumme, kein Update-Hold |
| 0x44 | 0x11 | AVI-Pakete an, Audio/N/CTS bleiben aus |

Der [ADV7513 Programming Guide, Rev. B](https://www.analog.com/media/en/technical-documentation/user-guides/ADV7513_Programming_Guide.pdf)
erläutert diese Register in §§4.3.2, 4.3.4, 4.3.8.1 und der
Main Register Map. Beim neuen Test soll der Transmitter aus
dem stabilen Raster automatisch VIC 4 erkennen. Die AVI-
Information benennt das Bildformat, nicht den Taktgenerator.
DDC/EDID und Hot-Plug-Detect am Stecker sind davon zu unterscheiden:
der aktuelle Write-only-Diagnosetest liest weder die EDID des
Monitors noch den erkannten VIC zurück. Ein ACK beweist lediglich,
dass das beschriebene Gerät auf dem Bus antwortete. Empfängermodus,
Full-Range-Auslegung und echtes Bild bedürfen des physischen Tests.

#### Das isolierte Hardwarelabor und der diskrete Nachbau

Der Test-ROM mit 8.076 nativen Worten verwendet echte synchrone
Instruction- und Daten-RAMs und den nativen Texttreiber. Er
publiziert zwei vollständige Textbänke, ohne HPS, externes DDR
oder Audio. Die [RTL-Prüfung](../Tools/test_text720_diag.py)
verglich 6.375.338 Bedingungen, darunter alle 921.600 aktiven
RGB-Ausgabepixel samt Sync/DE, sowie einen kurzen Lock-Verlust und
einen NACK nach neuer Taktqualifikation. Die unten gezeigte
Ausgabe stammt aus diesen RTL-Ausgangsdaten, nicht aus einer
gezeichneten Oberfläche. Die PLL in der Simulation ist ein
Verhaltensmodell; die separat erzeugte [Fit-Anleitung](../Hardware/text720_selftest/START-HIER.txt)
verlangt das reale Quartus-IP, Timing-Berichte und Pinabgleich.
Die bisherige 25-/27-MHz-Hardware bleibt unverändert.

![Tatsächlich simulierte native 720p-Ausgabe des neuen Diagnose-ROM](figures/atlas-text720-rtl.png)

Ein diskreter Atlas16-Lehrcomputer wäre keineswegs sinnlos.
NAND, MUX, Register, ALU und Bus lassen sich funktional aus
CMOS-Logik (beispielsweise 74HC) und SRAM aufbauen; ein EEPROM
kann als nachschlagbare kombinatorische Wahrheitstabelle oder als
ROM dienen, ersetzt jedoch kein getaktetes Register. Die FPGA-
LUTs sind ebenfalls programmierbare kombinatorische Logik,
die Flipflops und RAMs übernehmen den Zustand. Ein langsamerer
didaktischer Nachbau mit modularen, selbst herstellbaren Platinen
und Oszilloskop-Messpunkten bleibt deshalb möglich. Der 74,25-MHz-
Takt, DDR3 und differentielles HDMI benötigen aber kontrollierte
Leitungsimpedanzen, passende Taktverteilung und Spezialbausteine.
Ein Nachbau auf selbst geätzten Platinen sollte diese Bausteine
als fertige Module auslagern und nicht die vollständige FPGA-
Systemgeschwindigkeit versprechen.

**Übung:** Wie viele Bits pro Sekunde liefert der parallele
24-Bit-Videobus in der sichtbaren Bildzeit? Antwort:
55.296.000 × 24 = 1.327.104.000 bit/s aggregiert über die
24 Leitungen, nicht pro Leitung. Der TMDS-Sender verarbeitet
zusätzlich die Austastzeit und die Codierung. Für den
Halbtaktvergleich berechne 6,734 − 3,8 = 2,934 ns
als rein idealisierte Setup-Restzeit vor den internen
FPGA-Verzögerungen; das ist keine erzielte TimeQuest-Reserve.



# 8 Grafik-Coprozessor: Sprite Engine + Blitter

## 8.1 Was sind Hardware-Sprites?

Ein Punkt, der sich vor einem Hintergrund bewegt, könnte
vollständig in den Bildspeicher kopiert und bei jeder
Bewegung wieder gelöscht werden. Ein Sprite ist eine andere
Lösung: Der Hintergrund bleibt unverändert. Ein eigener
Pixelpfad berechnet aus Position und Muster den sichtbaren
Vordergrund. Das vermeidet einen kompletten Neuaufbau des
Bildspeichers nur für bewegte Objekte.

Der [Texas Instruments TMS9918A Data Manual 1982, §2.4.5](https://www.bitsavers.org/components/ti/TMS9900/TMS9918A_TMS9928A_TMS9929A_Video_Display_Processors_Data_Manual_Nov82.pdf#page=34)
beschreibt 32 Sprites, eine Attribut- und Mustertabelle
sowie die Begrenzung auf vier sichtbare Sprites pro Zeile.
Genau die Trennung von Position/Attribut und Pixelmuster
ist für Atlas interessant. Der [Yamaha V9958](https://www.bitsavers.org/components/yamaha/1989_Yamaha_LSI_Condensed_Catalog.pdf#page=52)
erweiterte den VDP-Ansatz; der Amiga besaß zusätzlich eine
eigene DMA-Architektur für Sprites und einen Blitter.
Unser Entwurf ist keine Replik eines dieser Chips:
fest 16 Sprites, je 16×16 Pixel, RGB332, Color Key,
Spiegelung und eine klare Reihenfolge. Keine Skalierung,
Rotation, Kollisionsregister oder 3D. Begrenzte Größe
macht Speicherbedarf und Abnahme überschaubar.

## 8.2 Sprite-Parameter und vollständige Registerkarte

Je Sprite (n=0..15) ist B=0x6100+8*n. Die sechs
tatsächlich belegten Register sind Write-only, Reset 0.
Die beiden übrigen Wortadressen je Sprite haben keine
Wirkung; Lesen liefert 0. Die kanonische Karte listet
alle 96 benannten Register einzeln, die Formel fasst nur
identische Feldgruppen zusammen.

| Offset | Symbolmuster | Bits | Funktion |
|---:|---|---|---|
| 0 | SPRITE_n_X | [8:0] | Bild-X 0..511 |
| 1 | SPRITE_n_Y | [7:0] | Bild-Y 0..255 |
| 2 | SPRITE_n_ADDR_L | [15:0] | Basis des Musters (Wortadresse) |
| 3 | SPRITE_n_ADDR_H | [9:0] | obere 10 Bits; eines von [15:10] gesetzt markiert ungültige Basis |
| 4 | SPRITE_n_FLAGS | [3:0] | Bit 0 enable, 1 flip-X, 2 flip-Y, 3 hinter nichtschwarzem Hintergrund |
| 5 | SPRITE_n_CKEY | [7:0] | transparente Farbe, Default 0 |
| 6,7 | reserviert | — | keine Wirkung |

Positionen sind relativ zum Atlas-Bild, nicht dem
640×480-Raster. Überzählige X/Y-Bits werden im aktuellen
RTL nicht als negative Koordinaten interpretiert,
sondern abgeschnitten. Bei einer Basis über dem zulässigen
26-Bit-Wortbereich oder einem 128-Wörter-Tile, das
sein Ende überschreitet, wird das Tile als fehlerhaft
markiert. Es besteht kein eigener Sprite-IRQ oder
Gast-Statusregister für tile_errors / deadline_miss;
diese Signale sind interne Diagnosen.

## 8.3 Priorität und Compositing

16×16×8 Bits = 256 Bytes je Tile, also 128 Wörter.
Eine Tilezeile enthält acht Wörter. Für Bildschirm-
koordinate (x,y), Spriteposition (sx,sy) und
dx=x−sx, dy=y−sy tritt ein Sprite nur in Betracht,
wenn dx,dy in 0..15 liegen. Bei horizontaler
Spiegelung wird tx=15−dx, sonst tx=dx; ty entsprechend.

```
   Tile-Wortindex = 8*ty + floor(tx/2)
   Pixel = high byte, wenn tx gerade, sonst low byte

   Sprite 0 ── Treffer? ──┐
   Sprite 1 ── Treffer? ──┤
   ...                    ├─> Prioritätsmux ──> Sprite oder Hintergrund
   Sprite 15 ─ Treffer? ──┘
```

Für einen Sprite-Kandidaten müssen zusätzlich Cachetag
und Rasterkoordinate stimmen sowie Enable und Present
aktiv sein. CKEY blendet jeden Pixel genau dieser Farbe
aus, unabhängig von dessen Position. Flag 3 („hinter
Hintergrund“) unterdrückt einen Kandidaten, wenn der
getaggte Hintergrund vorhanden und dessen RGB332-Farbe
ungleich 0 ist. Sprite 0 ist der höchstpriorisierte gültige
Kandidat; der erste passende Index 0..15 gewinnt.
Die Sprite-Farbe wird nicht erneut als Hintergrund-Opacity
verwendet, sonst entstünde eine kombinatorische Schleife.

| Hintergrund | Sprite 0 | Sprite 1 | Ergebnis |
|---|---|---|---|
| 1C | E0, aktiv | FF, aktiv | E0 |
| 1C | CKEY, transparent | FF, aktiv | FF |
| 1C | E0, hinter BG | FF, aktiv | FF |
| 00 | E0, hinter BG | FF, aktiv | E0 |
| beliebig | falscher Frame | deaktiviert | Hintergrund |

Zum Beispiel ergibt bei Spriteposition (10,20) der Pixel
(13,25) ohne Spiegelung dx=3, dy=5, Index 41 (Low-Byte).
Mit beiden Spiegelungen wird tx=12, ty=10, Index 86
(High-Byte).

Das ist genau die Funktion des
[atlas_sprite_compositor.sv](../Hardware/atlas_sprite_compositor.sv).
Die beiden Compositor-Instanzen im Pipeline-Modul berechnen
zunächst die Speicherindex-Lookahead-Werte für den nächsten
Pixel, dann den sichtbaren Pixel mit dem registrierten
Cache-Ergebnis.

Beim 854×480-Quellbild ist das nächste HDMI-Pixel nicht
notwendigerweise das nächste logische Pixel: bei der
rationalen Skalierung können x oder y wiederholt werden.
Der neue native Spritepfad bekommt deshalb den tatsächlichen
`look_x/look_y`-Wert samt Gültigkeit direkt vom Scanout.
Ein EEPROM-artiger Lookup oder synchroner Tile-RAM benötigt
einen Lesetakt; das aktuelle Bildpixel wird nur mit exakt
passendem Frame- und Koordinaten-Tag überlagert. Die Sprite-
Positionen sind 10 Bit für x (bis 853), 9 Bit für y (bis 479).
Ein Test mit echtem Tile-Loader, Zwei-Bank-Cache, 16
Sprites, überlappenden und abgeschnittenen Kanten sowie
dem echten 854→720-Raster zählte 9.280.573 Prüfungen,
12.122 skalierte Sprite-Pixel und 4.096 gelesene Tile-Wörter
über zwei vollständige Frames. Diese neue Geometrie
verändert die alten 512/720-Modi nicht.

## 8.4 Der Blitter

### 8.4.1 Historisches Vorbild und Entwurfsentscheidung

Der Blitter (Block Image Transfer) verändert Speicherwerte,
anders als ein Sprite-Compositor. Das
[Amiga Hardware Reference Manual, 3. Auflage, Kapitel 6](https://www.ikod.se/wp-content/uploads/2020/08/Amiga_Hardware_Reference_Manual_3rd_Edition.pdf)
beschreibt den Blitter im Agnus, der Blocktransfers, logische
Kombinationen mehrerer Quellen und Linien unterstützt.
Seine DMA-Zugriffe konkurrieren mit anderen DMA-Kanälen.
Atlas übernimmt diese Idee der eigenständig laufenden
Speicheroperation, nicht Amiga-Register, Bitplane-Format oder
dessen vollständigen Funktionsumfang. Wir benutzen einen
gepackten RGB332-Framebuffer mit fester Zeilenlänge von
256 Wörtern. Das vereinfacht Wortoperationen und erlaubt
FILL ohne Lesen des Zielworts für die volle Pixelpaarbreite.
Das Grundprofil bleibt bei 512×256 (256 Wörter/Zeile).
Für 720×480 sind es 360, für die neue optionale
854×480-Grafikfläche 427 Wörter/Zeile. Das physische
720p-Timing von 1280×720 ändert diesen Speicherabstand nicht.
Der Blitter berechnet 427 als 256+128+32+8+2+1 über
Verschiebungen und Additionen; seine Rechteckprüfung bleibt
auf 26-Bit-Wortadressen beschränkt. Der neue 854-RTL-Test
prüfte alle 204.960 FILL-Wörter am Ende des Adressraums
sowie COPY, transparentes STAMP und ungerade Randpixel
(205.016 Prüfungen). Das ist noch kein Buslast- oder
Zeitmesswert für die reale neue Grafikhardware.

### 8.4.2 Vollständige Blitter-Registertabelle

| Adresse | Register | Zugriff | Reset | Felder |
|---|---|---|---:|---|
| 6200 | BLIT_SRC_LO | RW | 0 | [15:0] Quell-Wortadresse |
| 6201 | BLIT_SRC_HI | RW | 0 | [10:0] obere Wortadressbits (Bereichsprüfung!) |
| 6202 | BLIT_DST_LO | RW | 0 | [15:0] Ziel-Wortadresse |
| 6203 | BLIT_DST_HI | RW | 0 | [10:0] obere Wortadressbits |
| 6204 | BLIT_WIDTH | RW | 512 | [15:0] Pixelbreite, zulässig 1..512 |
| 6205 | BLIT_HEIGHT | RW | 256 | [15:0] Zeilen, zulässig 1..256 |
| 6206 | BLIT_COLOR | RW | 0 | [7:0] Füllfarbe |
| 6207 | BLIT_COLORKEY | RW | 0 | [7:0] transparente Quellfarbe |
| 6208 | BLIT_OP | RW | 0 | [15:0] 0=COPY, 1=FILL, 2=STAMP |
| 6209 | BLIT_START | W | 0 | [0]=1 startet im Leerlauf |
| 620A | BLIT_BUSY | R | 0 | [0] busy, [1] sticky error |

Das obere Adressregister speichert elf Bits; effektiver
Speicherbus erlaubt 26 Bit insgesamt. Bit 26 als Teil
einer ungültigen Adresse wird durch Bereichsprüfung
abgewiesen, Bits 15:11 des High-Registers werden dagegen
nicht gespeichert. Die Rechteckgrenzen werden **vor** dem
ersten DMA geprüft. Während busy werden alle weiteren
Schreibzugriffe einschließlich START ignoriert. Beim
akzeptierten gültigen Start löscht sich der Fehlerstatus,
beim ungültigen Start oder Backendfehler setzt er sich.
Das IRQ-Ereignis ist genau ein Puls: Source 4 Fehler,
Source 5 erfolgreiches Ende. BLIT_BUSY[1] ist kein
dauernd erneut ausgelöster Interrupt.

### 8.4.3 Datenpfade und Zustandsautomat

```mermaid
flowchart LR
  S["SRC / DST / WIDTH / HEIGHT / OP"] --> Q["Bereichsprüfung + Zähler"]
  Q --> B["DMA-Bridge / Shared Bus"]
  B --> R["Quellwort-Register"]
  B --> D["Zielwort-Register"]
  R --> M["Pixelweiser MUX / Color Key"]
  D --> M
  C["Füllfarbe doppelt"] --> M
  M --> B
  Q --> I["DONE oder ERROR"]
```

| Operation | vollständiges Pixelpaar | ungerades letztes Pixel |
|---|---|---|
| FILL | direkt {color,color} schreiben | Ziel lesen, Low-Byte erhalten |
| COPY | Quelle lesen, ins Ziel schreiben | Quelle + Ziel lesen, Low-Byte erhalten |
| STAMP | Quelle + Ziel lesen, Color Key je Byte vergleichen | zusätzlich Low-Byte erhalten |

Beispiel: Quelle E003, Ziel 1CFF, Color Key E0.
STAMP erhält links 1C und übernimmt rechts 03, also
1C03. Ist es das letzte Wort einer ungeraden Breite,
muss auch das rechte Zielbyte erhalten bleiben:
Ergebnis 1CFF. FILL mit Farbbyte 03 und einem
einzigen Pixel ergibt aus 1CFF den Wert 03FF.

Wörter pro Rechteckzeile = ceil(width/2).
Die Adressen steigen pro Wort um eins, nach dem letzten
Wort einer Zeile um (256−word_width+1). Für ein
Rechteck von 5×2 Pixeln ab Wort 0x10000 sind das
drei Wörter pro Zeile: 0x10000..0x10002,
0x10100..0x10102; Low-Byte in beiden letzten
Wörtern bleibt erhalten.

```text
 IDLE -- START gültig --> WORD_START
   ^                          |
   |         FILL_REQ / COPY_RD_REQ / DST_RD_REQ
   |                       WAIT auf Antwort
   |                          |
   |         ggf. DST_RD_REQ, COPY_WR_REQ / WAIT
   |                          |
   +-- letztes Wort -- NEXT_WORD --> WORD_START
        Fehler: zurück zu IDLE + sticky error
```

Im echten [blitter.sv](../Hardware/blitter.sv) startet
IDLE nur mit gültigem vollständigen Rechteck:
last = base+(height−1)*256+word_width−1
in 28-Bit-Arithmetik, maximal 0x3FFFFFF.
FILL braucht keine gültige Quelle. Ein Fehler während
einer laufenden Operation kann bereits geschriebene
Wörter nicht rückgängig machen. Copy liest vor dem
Schreiben des jeweiligen Worts, läuft jedoch nur
vorwärts; für überlappende Quell-/Zielrechtecke ist
kein memmove garantiert. Es gibt auch keine
automatische Flächen-/Zeilen-Clippinglogik: Der
Treiber muss die Grafikfläche und Zielgrenzen einhalten.
Startposition ist wortausgerichtet, also gerades X.
Das oben gezeigte Read/Modify/Write ist nicht atomar
gegen fremde Schreibmaster. Der Treiber muss die
Zielregion besitzen und Writer serialisieren.

[atlas_dma_word_bridge.sv](../Hardware/atlas_dma_word_bridge.sv)
setzt die Geräteanfrage in den ready/valid-Wortbus um;
der Blitter ist Master 1. Er lässt die CPU außerhalb
des gemeinsamen Speichers weiterlaufen; die CPU muss
dann nicht jeden Pixel selbst berechnen.
Für eine vollständige FILL-Fläche sind 65.536 logische
Writes nötig. Selbst bei hypothetisch einem Write pro
50-MHz-Takt wäre das mindestens 1,31 ms. Das RTL hat
eigene Request-, Antwort- und Zustandswechsel und
konkurriert um DDR, also ist diese Zahl nur eine
theoretische Untergrenze und kein Benchmark. Bei COPY
kommen mindestens 65.536 Reads hinzu, bei STAMP auch
Ziel-Reads.

### 8.4.4 Programmierbeispiel: rotes Pixelrechteck

Das Beispiel zeigt die echte Registerfolge für ein
5×2-Rechteck auf der Kandidatenfläche 0x10000.
Es ist ein isoliertes Assembly-Lernlisting für Hack+
und logisch auf die echte Schnittstelle abgestimmt;
es darf erst im dafür freigegebenen Grafikprofil und
in einer besessenen, nicht aktiven Fläche ausgeführt
werden. Vor Start busy prüfen, anschließend **bitweise**
auf busy und Fehler prüfen (Status kann 2 sein!).

```asm
(READY)
@BLIT_BUSY
D=M
@1
D=D&A
@READY
D;JNE
@BLIT_DST_LO
M=0
@1
D=A
@BLIT_DST_HI
M=D
@5
D=A
@BLIT_WIDTH
M=D
@2
D=A
@BLIT_HEIGHT
M=D
@224
D=A
@BLIT_COLOR
M=D
@BLIT_OP
M=1
@BLIT_START
M=1
(WAIT)
@BLIT_BUSY
D=M
@1
D=D&A
@WAIT
D;JNE
@BLIT_BUSY
D=M
@2
D=D&A
@FAIL
D;JNE
(OK)
@OK
0;JMP
(FAIL)
@FAIL
0;JMP
```

Eine echte Betriebssystemroutine braucht zusätzlich
Timeout-/Abbruchbehandlung, eine Flächenreservation
und einen IRQ-Wartepfad, soweit vorhanden. Diese
Schleife demonstriert Hardware-Polling; sie ist weder
ein Treiber mit Scheduling noch eine Garantie, dass
das Hardwareprofil bereit ist. Original-Jack könnte
denselben Registerzugriff mit `Memory.poke(25092, 5)`
(BLIT_WIDTH) und `Memory.peek(25098)` ausdrücken;
in Jack werden Bits mit `&` geprüft. Ohne passende
Hack+-Runtime und Treiber läuft das nicht als native
AtlasOS-Anwendung. BASIC/C-Beispiele werden bei
implementierter Sprach-/OS-API ergänzt, statt
hypothetische Funktionsnamen als Standard zu erfinden.

## 8.5 Hardware-Sprites: von Tile-DMA zur Pixelentscheidung

Das historische Listing sprite_engine.sv zeigt einen
früheren Ansatz. Der gültige Full-Top instanziiert
tatsächlich [atlas_sprite_pipeline.sv](../Hardware/atlas_sprite_pipeline.sv)
und die folgenden drei Module.

```mermaid
flowchart LR
  R["96 Sprite-Register"] --> S["Frame-Snapshot"]
  S --> T["Tile Loader Q16"]
  T <--> D["DDR / Master 4"]
  T --> C["2 Cache-Bänke zu 16 Tiles"]
  C --> P["Lookahead + Tag + Prioritätsmux"]
  B["getaggter Hintergrund"] --> P
  P --> V["Renderer Pixel"]
```

- [atlas_sprite_tile_loader.sv](../Hardware/atlas_sprite_tile_loader.sv):
  bei angenommener Frame-Beschreibung wird der gesamte
  Attributsatz erfasst. Pro aktivem Sprite 128 Worte, in
  acht Q16-Bursts. Die Voraussetzungen werden vor
  Trunkierung der Basis geprüft. Bei Fehler bleibt dieses
  Tile ungültig. Bei Framewechsel werden akzeptierte oder
  angebotene Bursts nicht einfach zurückgezogen, sondern
  beendet und die alte Publikation verworfen.
- [atlas_sprite_cache.sv](../Hardware/atlas_sprite_cache.sv):
  getrennte Producer-/Consumer-Bank, 16 Tiles × 128 Wörter
  pro Bank, also insgesamt 8 KiB Tile-RAM. Synchrones Lesen,
  getaggt nach Frame und exakter Rasterkoordinate.
  Gültigkeit und Besitz werden beim Reset aufgehoben;
  ein altes RAM-Wort wird nicht allein durch Reset gelöscht.
- [atlas_sprite_compositor.sv](../Hardware/atlas_sprite_compositor.sv):
  16 Kandidaten vergleichen parallel die Koordinaten,
  bestimmen die Tileindizes, prüfen Color Keys und wählen
  die höchste Priorität. Zwei Instanzen in der Pipeline
  trennen Lookahead und Ergebnis. Sprites sind im
  8bpp-Modus sichtbar, nicht in Classic oder 1bpp.
  Verpasster Cachetermin führt nicht zur Verwendung eines
  alten Tiles mit falschem Frame-Tag.

16 komplette Tiles erfordern 4096 Byte pro Frame,
bei 59,52 Hz rund 244 kB/s reine Payload zusätzlich zum
8bpp-Hintergrund. Das schließt die Zugriffslatenzen und
Buskontention nicht ein. Der Sprite-Cache vermeidet
dennoch einen externen DDR-Zugriff pro Sprite und Pixel.

### 8.5.1 Labor: vom Pixel zur Rechteckplanung

Die erste Grafikbibliothek M7a1 enthält ein unabhängiges
[Python-Modell](../Tools/atlas_graphics.py), das Clipping
und Wortplanung abbildet. Beispiel:

```python
from atlas_graphics import Rect, plan_fill, rgb332
plan = plan_fill(0x10000, Rect(3, 15, 4, 2), rgb332(255,0,0))
print(plan)
```

Beim ungeraden Start x=3 muss die erste Spalte je Zeile
über CPU-Read/Modify/Write im Low-Byte gefüllt werden.
Danach kann der Blitter den Rest (x=4..6, Breite 3)
übernehmen. Erwartete Adressen: Edge 0x10F01,
Blit 0x10F02; Höhe jeweils 2. Die rechte Nachbarspalte x=7
bleibt erhalten. Das Modell clippt vorher an die Bildgrenze
und denselben optionalen Clip-Rechteckvertrag, noch keine
native Grafikbibliothek. Die native Umsetzung M7a2/M7a3
und der spätere Desktop folgen erst nach den jeweiligen
Abnahmeschritten.

Reproduziere die Modelle und echte RTL-Tests:

```sh
python3 Tools/test_atlas_graphics.py
python3 Tools/test_hack_rtl.py
```

Relevante Testbenches:
[tb_blitter_dma](../Hardware/tb_blitter_dma.sv),
[tb_vga_commit](../Hardware/tb_vga_commit.sv),
[tb_vga_line_pool](../Hardware/tb_vga_line_pool.sv),
[tb_vga_burst_pipeline](../Hardware/tb_vga_burst_pipeline.sv),
[tb_atlas_sprite_compositor](../Hardware/tb_atlas_sprite_compositor.sv),
[tb_atlas_sprite_pipeline](../Hardware/tb_atlas_sprite_pipeline.sv),
[tb_vga_ddr_audio_sprite_pipeline](../Hardware/tb_vga_ddr_audio_sprite_pipeline.sv).
Diese Tests isolieren erst die jeweilige Schaltung und
prüfen schließlich die Kombination mit simuliertem
Speicher und konkurrierenden Busmastern. Bei der erneuten
isolierten Ausführung bestanden Frame-Commit (89),
Line-Pool (11.921), Compositor (3.102) und Blitter
(13.158 Vergleiche, 36 Blitter-Reads, 797 Writes,
324 konkurrierende Requests). Das Python-Grafikmodell
bestand fünf Testfunktionen mit 122 vollständigen
Pixelvergleichsfällen plus Adress-/Farb-/Fehlertests.
Die drei Assembly-Listings ließen sich in 32, 4 bzw.
44 Maschinenwörter übersetzen. Das Classic-Beispiel
wurde im unabhängigen Hack-Orakel ausgeführt; die
anderen beiden sind geprüfte Assemblier-/Registerbeispiele,
keine physisch ausgeführten Grafikprogramme. Ziehe beim
Blitter gleiche und ungerade Pixelbreiten heran, vergleiche
jedes Pixel mit einem unabhängigen Rastermodell und
beobachte die beiden IRQ-Ereignisse. Beim Sprite
ändere die Attribute während eines laufenden Frame,
prüfe, dass der aktive Cache-Snapshot gleich bleibt,
und schalte Flip-X, Flip-Y sowie CKEY einzeln.

**Abnahme heute:** Die ermittelten RTL-Funktionen
und der physische separate DDR-Test sind bestanden,
aber es gibt noch keine Freigabe des physischen
Atlas16-Farbmodus unter realer Buslast. Der Vollsystem-
Fitter passt; die kritischen Timingpfade müssen
nachbearbeitet und danach auf dem Board gemessen werden.

---

### 8.5.2 Nativer Rechteck-Treiber und getrennte Bildflächen

Für das neue 854×480-Raster enthält ein Bild 204.960
externe 16-Bit-Wörter, also 409.920 Bytes. Die Zeile hat
427 Wörter, nicht 360 oder 256. Das unveränderte Resetbild
liegt bei Wort 0. Die beiden zukünftigen, ausschließlich
vom Grafik-Kernel verwalteten Flächen sind bewusst davon
getrennt:

| Fläche | Wortadresse Anfang | Wortadresse Ende einschließlich |
|---|---|---|
| Reset-/Hilfsbild | 0x00000 | 0x3209F |
| A | 0x40000 | 0x7209F |
| B | 0x80000 | 0xB209F |

Das ist logischer Speicher, keine neue physische DDR-Reservierung.
Die [native Geometrie](../Spec/atlas_graphics_v1.md) wurde
mit 82 unabhängigen Vergleichen geprüft. Die Originalprofile
bleiben unverändert.

Der [echte Hack-Assembler-Helfer](../Software/os/graphics_native_clip.asm)
nimmt x und y als signed 16-Bit-Worte, Breite und Höhe
als 0..32.767 und RGB332 als 0..255. Er schneidet das
Rechteck ohne signed Überlauf zu. Für einen positiven
Ursprung vergleicht er die Breite mit 854−x, statt x+w zu
addieren. Bei negativem Ursprung haben die Summanden
entgegengesetzte Vorzeichen. Der relative Wortindex ist
`y*427+floor(x/2)`. Neun Bitprüfungen addieren die
Konstanten 427×2^k, getrennt nach 4096-Wort-Bank und Rest.
Die bisherige wiederholte Addition benötigte im Test
bis zu 13.103 Befehle, die neue Variante nur bis zu 333.
279 Fälle und 7.112 Bedingungen auf der wirklichen CPU-RTL
bestanden; der Helfer enthält noch keinen Zugriff auf MMIO.

Der [native Rechteck-Treiber](../Software/os/graphics_native_fill.asm)
verwendet anschließend dieselben Ergebnisse und prüft die
vom Kernel ausgewählte Rückfläche, die Capability und den
Blitter-Busy-Zustand. Bei ungeradem x wird zunächst pro
Zeile das bestehende Wort gelesen und nur dessen niedriges
Byte überschrieben. Der hohe Pixelwert bleibt unverändert.
Danach erhält der Blitter die verbleibende gerade
Startkoordinate; bei ungerader Restbreite schützt er
selbstständig das letzte Nachbarpixel.

```mermaid
flowchart TD
  IN["x,y,w,h,RGB332"] --> CL["Clip + Bank/Offset"]
  CL --> B{"Backfläche erlaubt? Blitter frei?"}
  B -->|nein| F["Fehler, keine Freigabe"]
  B -->|ja| O{"x ungerade?"}
  O -->|ja| CPU["BANK_CTRL sichern / low-byte RMW / wiederherstellen"]
  O -->|nein| DMA["FILL mit geradem Start"]
  CPU --> DMA
  DMA --> DONE{"Busy=0 und Error=0?"}
  DONE -->|ja| BACK["Backfläche fertig; noch nicht sichtbar"]
  DONE -->|nein| F
```

Der echte HPS-DDR-/CPU-/Blitter-RTL-Test füllte alle 204.960
Wörter einer vollständigen Fläche und verglich 8.471.976
Bedingungen, dabei wurden parallel 751.947 Video-Wortantworten
gezählt. Weitere zwölf Fälle einschließlich Clip,
Bankgrenze, ungerader Kanten und Classic-Isolation
zählten 92.876 Bedingungen und 519 veränderte Wörter.
Diese Speichermodelldaten sind keine Messung der Bildrate
auf echter Hardware.

Wird ein CPU-Bankzugriff durch einen Backendfehler gestoppt,
bleibt die CPU vor Retirement angehalten. Dann kann Software
den ursprünglichen Bankselektor nicht mehr selbst
wiederherstellen; der HPS muss kontrolliert eingreifen.
Der Blitter hat dagegen einen auslesbaren Errorstatus. Ein
Timeout bedeutet auch dort nicht, dass alle Daten geschrieben
wurden. In keinem Fehlerfall darf die Rückfläche als
vollständiger neuer Frame freigegeben werden.

# 9 Sound-Chip und MIDI

Unser Ausgangspunkt ist die Frage: Wie wird aus einer 16-Bit-Instruktion
eine Luftdruckschwingung, ohne dass die CPU für jedes einzelne
Ausgabebit ein Programm abarbeiten muss? In Kapitel 5 hat uns
die CPU beschäftigt, in Kapitel 8 die Entlastung durch Grafik-DMA.
Bei Audio wird dieselbe Idee zur Echtzeitanforderung: Wenn ein
Sample zu spät kommt, hören wir gegebenenfalls einen Aussetzer.

> **Stand 27.12.2026:** Zwei Rechteckgeneratoren, vier PCM-Stimmen,
> MIDI-Empfang und ein digitaler Misch-/I²S-Pfad sind in RTL
> implementiert und simuliert. Die erste physisch gefittete
> HPS-DDR-Vollsystemkonfiguration ist ausdrücklich **Video-only**:
> HDMI-Audio und die externen Legacy-Audio-Ausgänge sind deaktiviert.
> Die vollständige Timing- und reale AV-Abnahme stehen noch aus.
> Der Soundchip ist weder eine bitgenaue SID-/Paula-/OPL-Emulation
> noch ein fertiger MIDI-Synthesizer.

## 9.1 Von der Lautsprecherleitung zum programmierbaren Soundchip

Ein einfacher Computer kann einen Ausgang zwischen zwei Pegeln
umschalten. Verwendet die CPU dafür eine Warteschleife, ändert
sich der Ton sofort, wenn andere Arbeit die Schleife unterbricht.
Ein autonomer Zähler dagegen muss nur einmal programmiert werden.

| Historische Station | Architektur und Bedeutung für Atlas |
|---|---|
| CPU-gesteuerter Einbit-Ton | Das Programm oder ein Timer setzt eine Leitung. Sehr wenig Hardware, aber einfache Wellenform und bei Software-Timing hohe CPU-Last. |
| General Instrument AY-3-8910/8912, Datenhandbuch 1979 | Programmable Sound Generator (PSG): drei unabhängig einstellbare Tonperioden, Rauschgenerator, Hüllkurve und digitale Lautstärkestufen. Die CPU schreibt Register, der Chip erzeugt den Ton autonom. Das ist das Vorbild unserer beiden einfachen Rechteckkanäle, nicht ihrer Portbelegung. |
| MOS Technology 6581 SID, Commodore 64 in den 1980ern | Drei Oszillatoren, mehrere Wellenformen, Hüllkurven und analoger Filter. Damit wird ein steuerbarer Synthesizer aus dem Tongenerator. Atlas übernimmt nicht die Filter oder SID-Register; eine spätere Erweiterung wäre ein eigenständiges Instrumentenmodul. |
| Commodore Amiga / Paula, Mitte der 1980er | Vier 8-Bit-Audiokanäle mit DMA; der Speicher enthält Samplewerte statt reiner Tonfrequenzen. Pointer, Länge, Periode, Pegel und Geräteereignisse steuern die Ausgabe. Dieses Modell inspirierte die vier Atlas-PCM-Stimmen. Das historische Amiga-Format ist vorzeichenbehaftet; unser PCM ist unsigned und wird erst im Mischer zentriert. |
| Yamaha YM3812 / OPL2, spätere 1980er | FM-Synthese: Operatoren mit Phasenentwicklung, Hüllkurven und Modulation; neun melodische Stimmen oder sechs plus Rhythmusgruppe. Ein Modulator verändert die Phase eines Trägers, wodurch komplexe Klangspektren entstehen. Keine Samplebibliothek nötig, aber wesentlich mehr Syntheselogik. |
| Yamaha YMF262 / OPL3, Datenblatt 1994 | Erweiterte FM-Architektur mit Vierkanalausgabe und OPL2-Registerkompatibilität. Spätere digitale Audiopfade und PCM-Karten kombinieren Synthese, Samplewiedergabe und softwaregesteuerte Mischung. |

Zeitgenössische Herstellerquellen (die verlinkten Scans sind
Originalhandbücher, keine übernommenen Schaltungen):
[General Instrument, AY-3-8910/8912 Data Manual (1979)](https://pub.intvprime.com/ba4ef/ie/Programming/AY-3-8910-8912-Programmable-Sound-Generator-Data-Manual.pdf);
[Commodore MOS 6581 SID-Datenblatt](https://myoldcomputer.nl/Files/mos_6581_sid.pdf);
[Commodore-Amiga Hardware Manual, Audio-Kapitel](https://retro-commodore.eu/files/downloads/amigamanuals-xiik.net/eBooks/Amiga%20Hardware%20Manual%20-%20eBook-ENG.pdf#page=135);
[Yamaha YM3812](https://www.ardent-tool.com/datasheets/Yamaha_YM3812.pdf);
[Yamaha YMF262](https://www.bitsavers.org/components/yamaha/YMF262_199411.pdf).

Warum PSG **und** PCM? Zwei sehr kleine Zähler erlauben unmittelbare
Signaltöne ohne Zugriff auf externen RAM. PCM kann beliebige
eigene diskrete Samplewerte wiedergeben, solange Bus und FIFO sie
rechtzeitig bereitstellen. ADSR, Rauschen, Instrumentenprogramme,
Wavetable-Synthese und FM wären weitere Entwurfsentscheidungen.
Insbesondere OPL hat derzeit weder ein implementiertes
RTL-Modul noch einen zugeteilten Registerbereich: Die frühere
Idee 0x7000–0x74FF kollidiert mit dem Bankfenster. Siehe
[Memory Map](../MEMORY_MAP.md). Wir verbauen keine erfundene
Soundkarte in der Software.

## 9.2 Zwei Tongeneratoren aus Zähler, Register und Multiplexer

Eine Rechteckschwingung mit 50 % Tastverhältnis entsteht, wenn
die Phase in gleichen Abständen umklappt. Der gespeicherte Teiler
N ist hier die Anzahl Systemtakte pro **Halbperiode**.

```text
clk (jede steigende Flanke)  1  2  3  4  5  6  7  8  9
count bei N=3 (nach Flanke)  2  1  0  2  1  0  2  1  0
phase                        1  1  1  0  0  0  1  1  1
Amplitude                   +A +A +A -A -A -A +A +A +A
                             <--- T/2 --->  T = 6 Takte
```

Der 16-Bit-Zähler besteht funktional aus einem Register,
einem Subtrahierer (Addierer mit Zweierkomplement), einer
Nullerkennung und einem Multiplexer. Bei Null lädt er N−1
statt count−1. Ein Flipflop speichert das Phasenbit. Ein Inverter
und Multiplexer wechseln es nur, wenn der Zähler abgelaufen ist.
Die Schaltung benötigt keinen separaten Audio-Clock für jede Stimme.

```mermaid
flowchart LR
  N["SQn_FREQ: N"] --> SUB["N−1"]
  C["count-Register"] --> DEC["count−1"]
  C --> ZERO["Nullerkennung"]
  ZERO --> MUX["MUX Reload/Decrement"]
  SUB --> MUX
  DEC --> MUX
  MUX --> C
  ZERO --> P["Phasen-Flipflop"]
  P --> NOT["NOT"]
  NOT --> P
  V["SQn_VOL[3:0] × 256"] --> SIGN["MUX ±A"]
  P --> SIGN
  SIGN --> MIX["Signierter Mischer"]
```

Die reale Implementierung in [sound_chip.sv](../Hardware/sound_chip.sv)
verwendet `generate` für zwei identische Instanzen:

```systemverilog
// Didaktisch gekürzter Auszug eines Kanals, nicht zusätzliches RTL.
always_ff @(posedge clk) begin
    if (rst || divider == 0) begin
        count <= 0;
        phase <= 0;
    end else if (count == 0) begin
        count <= divider - 16'd1;
        phase <= ~phase;
    end else count <= count - 16'd1;
end
```

Takt `f_sys = 50 MHz` (nominal), somit
`f_ton = f_sys/(2N)` für N=1..65535. N=0 hält den Kanal stumm,
unabhängig vom Lautstärkeregister. Bei N=25.000 ergibt sich exakt
1 kHz unter der Annahme eines genauen 50-MHz-Takts. Für 440 Hz
ist N=56.818 ein Näherungswert; das sind zwar gültige 16-Bit-Daten,
aber keine einzelne Hack-A-Instruktion (nur 15 Bit Literal).
Bei N=1 toggelt die Logik mit 25 MHz; das bedeutet nicht, dass
der 48-kHz-HDMI-Sink diesen Ton korrekt wiedergeben kann. Für
hörbare Töne und Messungen bleibt man weit unter der Nyquist-Grenze.

Amplitude `A = 256 × VOL[3:0]`: 0 stumm, 15 ergibt ±3840.
Lautstärke ist **nicht** das Tastverhältnis. Der Mischer liefert
die positive oder negative Amplitude passend zur Phase. Teiler
und Pegel können im Betrieb geschrieben werden; eine neue
Periode wird beim nächsten Reload eingelesen, der Pegel wirkt
direkt. Es existiert keine zusätzliche Hüllkurvenautomatik.

## 9.3 PCM: Abtastung, Quantisierung und Sample-Speicherung

Pulse Code Modulation beschreibt ein Signal als Folge von
Zahlenwerten. Einschreiben ist nicht gleich Abspielen:
Jeder Zahlenwert benötigt einen Zeitpunkt und eine definierte
Darstellung. Ein 8-Bit-unsigned-Sample reicht von 0 bis 255;
die Nullachse der Atlas-PCM-Stimme liegt bei 128 (0x80).
Das ist keine 8-Bit-PCM-kompatible Paula-Datei ohne Konvertierung.

```text
Wordadresse     15..8      7..0        Abspielreihenfolge
0x0000400        00         80         Sample 0, Sample 1
0x0000401        FF         80         Sample 2, Sample 3
                                      [-128, 0, +127, 0] zentriert
```

Die **Wortadresse** bezieht sich auf den externen 26-Bit-RAM-Bus,
nicht auf die CPU-MMIO- oder Bankfensteradresse. Das höherwertige
Byte eines 16-Bit-Worts wird zuerst gespielt. Bei ungerader
`LEN` wird nur das letzte High-Byte verwendet; das unbenutzte
Low-Byte ist kein zusätzliches Sample. Ein Little-Endian-Host
muss beim Packen auf die ausdrücklich definierte Reihenfolge
achten, statt rohe Bytes blind umzudeuten.

`RATE` ist der Abstand zwischen zwei Samplezeitpunkten in
Systemtakten: `f_sample = 50.000.000 / RATE`. Bei RATE=1000
sind es 50 kSample/s, nicht 1000 Hz. RATE=1042 ergibt rund
47.984,6 Samples/s; diese Rate liegt nahe, aber nicht genau
bei der späteren 48-kHz-HDMI-Transportfrequenz. RATE=0 und
LEN=0 sind ungültig. Die Anzahl zu lesender Wörter beträgt
`ceil(LEN/2)` (maximal 32.768). Eine verbreiterte Addition
in [atlas_pcm_voice.sv](../Hardware/atlas_pcm_voice.sv)
prüft, dass auch das letzte Wort in 0x0000000..0x3FFFFFF
liegt. Eine ungültige Adresse darf nicht durch Abschneiden
auf eine andere gültige Adresse aliasen.

### 9.3.1 Datenfluss und Echtzeit

```mermaid
flowchart TD
  CPU["Hack+ CPU: ADDR/LEN/RATE/VOL/CTRL"] --> V["4 × atlas_pcm_voice"]
  V --> ARB["4-Stimmen Round Robin"]
  ARB --> DMA["Audio-Master (global Master 3)"]
  DMA --> DDR["Externer RAM: HPS-DDR (oder XSD-Fixture)"]
  DDR --> DMA
  DMA --> ARB
  ARB --> FIFO["Je Stimme 4 × 16 Bit FIFO"]
  FIFO --> BYTE["High/Low-Byte-MUX"]
  RATE["Sampletimer"] --> BYTE
  BYTE --> REG["sample + sample_valid"]
  REG --> SCALE["(sample−128) × VOL / 8"]
  SCALE --> SUM["19-Bit Mischsumme"]
  PSG["2 Rechteck-Oszillatoren"] --> SUM
  SUM --> OUT["16 Bit L = R"]
  V --> IRQ["IRQ 0 Fault / IRQ 1 Blockgrenze"]
```

`sound_chip.sv` verbindet vier Stimmen über einen eigenen
[Einzelwort-Arbiter](../Hardware/atlas_mem_arbiter.sv) mit dem
gemeinsamen [Burst-Arbiter](../Hardware/atlas_mem_burst_arbiter.sv).
Innerhalb des Audiochips bleibt nur ein Speicherauftrag gleichzeitig
beim Backend offen. Die Antwort muss der Stimme zugeordnet werden,
die den Auftrag erteilt hat. Jede Stimme hat einen Ring-FIFO mit
vier 16-Bit-Wörtern, Kopf, Ende und Belegungszähler. Die Kapazität
beträgt also bis zu acht Samples, bei 50 kSample/s bis zu 160 µs
Vorrat (kein garantierter Latenzbudget-Nachweis). Vier Stimmen
zu je 50 kSample/s lesen ideal 200 kB/s reine Sample-Nutzdaten,
d.h. 100.000 16-Bit-Wörter/s ohne Transaktionsoverhead.
Der hohe Videobusbedarf und die Wartezeit sind getrennte Größen.

Ein Startbefehl wird nur im Leerlauf mit gültiger vollständiger
Konfiguration angenommen. Erst das Eintreffen eines Worts
startet den periodischen Sampletimer; vorher bleibt der
Ausgang neutral. Adressbasis, LEN, RATE und LOOP werden beim
gültigen Start eingefroren. VOL bleibt live, so dass der Pegel
während des Abspielens verändert werden kann.

```mermaid
stateDiagram-v2
  [*] --> IDLE
  IDLE --> OFFER: aktiv, Vorrat Platz, noch Fetch-Wörter
  OFFER --> OFFER: ready = 0, Adresse bleibt stabil
  OFFER --> WAIT: valid & ready
  WAIT --> WAIT: Antwort noch nicht gültig
  WAIT --> IDLE: gültige Antwort, Wort in FIFO
```

Der Fetch-Zustand ist unabhängig vom Sampletimer. STOP leert
die Stimme und neutralisiert ihr Sample; im Zustand OFFER
oder WAIT darf ein bereits angebotener Zugriff nicht einfach
verschwinden. Die alte Antwort muss gedraint (angenommen und
verworfen) werden. BUSY bleibt dabei gesetzt. Erst danach
kann ein neuer Auftrag ohne Verwechselung beginnen.
Ein ungültiger oder bereits beschäftigter Start setzt FAULT
und erzeugt ein Ereignis; der bestehende Auftrag wird durch
einen bloß zurückgewiesenen Start nicht ersetzt.

Ist das FIFO zum Samplezeitpunkt leer, wird 0x80 ausgegeben,
FAULT gesetzt und die Byteposition **nicht** weitergeschaltet.
Beim nächsten Samplezeitpunkt wird erneut versucht; die
Reihenfolge der Nutzbytes bleibt erhalten, die Echtzeitlücke
ist dennoch hörbar beziehungsweise messbar. Ein Fehler vom
Backend dagegen beendet die Stimme und setzt FAULT. Bei
einem einmaligen Block bleibt der letzte Wert noch seine
volle Periode stehen, danach wird die Stimme inaktiv.
Bei LOOP=1 beginnt der eingefrorene Block erneut. In beiden
Fällen gibt es ein Blockgrenzenereignis und das Sticky-Bit DONE.
Das Signal `irq_refill` bezeichnet hier die **Blockgrenze**,
keinen Interrupt für jedes einzeln nachgeladene FIFO-Wort.

### 9.3.2 Signed arithmetic, Mischer und Ausgabe

Die Hardware zentriert jedes Byte auf neun Bit signed:
`c = signed({0,sample}) − 128`. Dann wird mit der 8-Bit-
Lautstärke multipliziert. Durch neun Bit signed für den
vorzeichenlos erweiterten Pegel bleibt 255 positiv.
Das Produkt wird arithmetisch um drei Bit nach rechts
geschoben (Division durch acht mit Abrundung bei negativen
Werten). Ein logisch rechts schiebender Operator würde
negative Produkte verfälschen.

| PCM-Byte | Zentriert | VOL=255: signed Ergebnis |
|---|---:|---:|
| 0x00 | −128 | −4080 |
| 0x80 | 0 | 0 |
| 0xFF | +127 | +4048 |

Die vier Stimmen werden nur bei `sample_valid` addiert.
Dazu kommen bis zu zwei Rechteckkanäle mit ±3840. Somit
liegt die rechnerische Gesamtsumme zwischen −24.000 und
+23.872. Das passt in das signed-16-Bit-Intervall
−32.768..+32.767. Im aktuellen Mischschema ist deshalb
keine Sättigungslogik erforderlich. Die 19-Bit-Zwischensumme
wird erst am Ende auf 16 Bit reduziert. Werden später weitere
Stimmen oder Gain-Stufen hinzugefügt, müssen Grenzberechnung,
Clipping/Sättigung und Tests entsprechend erweitert werden.

Die identischen digitalen Werte `mix_left` und `mix_right`
sind ein **Mono-Mix auf zwei Kanälen**, kein Stereo-Panorama.
Der Legacy-Pfad erzeugt aus `mix ^ 0x8000` über einen
17-Bit-Akkumulator ein Einbit-Sigma-Delta-Signal. Seine mittlere
Pulsdichte folgt dem um 32768 verschobenen Samplewert;
es ist nicht der feste Duty-Cycle-PWM-Entwurf der frühen Buchfassung.
Mathematisch gilt für den unteren 16-Bit-Akkumulator
`a_next=(a+level) mod 65536`; der Übertrag ist das nächste
Pulsbit (im RTL um einen Registertakt verzögert).
Kein Lautsprecher oder 5-V-Signal gehört direkt an einen
FPGA-GPIO. Für echte Analogausgabe wären ein freigegebener
elektrischer Ausgang, Filter, DAC/Verstärker und Pegelprüfung
nötig. In der HPS-DDR-Full-Fit-Konfiguration ist der Legacy-Pfad
am Board deaktiviert; bei XSD ist GPIO0 für den Speicher reserviert.

## 9.4 I²S, Clock-Domain Crossing und HDMI

Das digitale I²S-Protokoll wurde bei Philips 1986 spezifiziert;
der rekonstruierte [NXP-Standard UM11732](https://www.nxp.com/docs/en/user-manual/UM11732.pdf)
beschreibt die Serialisierung mit einer Bit-Verzögerung
zwischen Wortselektwechsel und MSB. Das ist keine PCM-Speicher-
Schnittstelle. Der [ADV7513 Hardware User Guide](https://www.analog.com/media/en/technical-documentation/user-guides/ADV7513_Hardware_User_Guide.pdf#page=26)
erläutert, wie der HDMI-Sender das digitale Audiosignal in
Pakete für den HDMI-Link überführt. Der FPGA generiert keine
analoge Audiowellenform auf dem HDMI-Kabel.

```mermaid
flowchart LR
  SYS["50 MHz: Mischer L/R"] --> BOX["32-Bit Snapshot / Req-Ack CDC"]
  BOX --> TX["12,288 MHz MCLK: I²S serializer"]
  PLL["Audio-PLL + Lock"] --> TX
  TX --> ADV["ADV7513 I²S0 / SCLK / LRCLK / MCLK"]
  I2C["I²C Konfiguration + Freigabe"] --> ADV
  ADV --> HDMI["HDMI A/V zum Sink"]
```

Der I²S-Pfad enthält drei voneinander getrennte Zeitebenen:

| Signal | Sollwert | Rolle |
|---|---:|---|
| MCLK | 12,288 MHz | Audio-PLL-Ausgang; kein aus angenähertem Logikteiler erzeugter Takt |
| BCLK / SCLK | 3,072 MHz | MCLK/4: ein serielles Bit je Periodendauer |
| LRCLK / WS | 48 kHz | BCLK/64: ein Links/Rechts-Paar mit zwei 32-Bit-Slots |

Je Slot werden 16 Bits signed sample MSB zuerst übertragen,
die übrigen Bitpositionen sind Null. LRCLK=0 bedeutet links,
LRCLK=1 rechts. Der Datenwechsel erfolgt auf fallender
BCLK-Flanke, der Empfänger tastet auf steigender Flanke ab.

```text
BCLK-Abtastposition im Slot:   0    1    2  ...  16  17 ... 31
LRCLK                          L    L    L       L   L     L
SDATA                          0  L15  L14 ...  L0   0 ...  0
                               ^ ein Bit Abstand bis zum MSB
Nächster Slot: LRCLK=1; dieselbe Reihenfolge für R15..R0.
```

Der Mischer und I²S laufen in verschiedenen Taktdomänen.
Einzelne Synchronisierer auf jedem Bit eines Samples könnten
Bits aus zwei verschiedenen Zeitpunkten zusammenmischen.
[atlas_audio_mailbox.sv](../Hardware/atlas_audio_mailbox.sv)
verwendet stattdessen ein Toggle-Anfrage-/Bestätigungsprotokoll:
Die Audiodomäne toggelt eine Anfrage, die im Systemtakt über
zwei Flipflops erfasst wird. Das System kopiert genau ein
32-Bit-Stereopaar in ein Halteregister und bestätigt den
Toggle. Die Audiodomäne übernimmt nach synchronisierter
Bestätigung den stabilen Bus als Paar; das Ergebnis bleibt
bis zur Annahme gültig. Eine weitere Anfrage ist erst
danach möglich. Die Quell- und Zielseite benötigen
gemeinsame Reset-Qualifikation und reale CDC-Pfadprüfung.
Das RTL ist keine bandbegrenzte Resampling-Engine: Es
übernimmt Momentaufnahmen des gehaltenen Mixwerts; die
PCM-RATE und die feste HDMI-Samplerate bleiben unabhängig.

[atlas_i2s_tx.sv](../Hardware/atlas_i2s_tx.sv) übernimmt
das komplette Paar beim Wechsel zum linken Slot. Ist
noch kein gültiges Paar verfügbar, serialisiert es Null.
Die erste Mailbox-Füllung gilt in
[atlas_hdmi_audio_bridge.sv](../Hardware/atlas_hdmi_audio_bridge.sv)
nicht als Fehler; danach wird ein Unterlauf als Ereignis
in den Systemtakt übertragen. [atlas_hdmi_audio_link.sv](../Hardware/atlas_hdmi_audio_link.sv)
setzt bei PLL-Lockverlust beide Taktdomänen zurück,
mit asynchroner Assertion und je Domäne synchroner Freigabe.
Die I²S-Leitungen gehen in den definierten Ruhezustand,
MCLK selbst wird nicht durch ein Logikgatter unterbrochen.

[atlas_hdmi_av_transport.sv](../Hardware/atlas_hdmi_av_transport.sv)
koordiniert die I²C-Initialisierung des HDMI-Senders
und den Audiopfad; ein klebender Transportfehler verhindert
bis zum Boardreset eine erneute Freigabe. Die unabhängige
Audio-Diagnose und die Kombination aus Vollsystem und
A/V-Transport sind verschiedene Abnahmeschritte. Das
[HPS-DDR-Board-Top](../Hardware/hps_ddr_board/atlas_hps_ddr_board_top.sv)
besitzt die optionale Audio-PLL-Instanz; die
[Full-Fit-QSF](../Hardware/hps_ddr_board/atlas_hps_full_fit.qsf)
setzt `ENABLE_HDMI_AUDIO=0` und `ENABLE_LEGACY_GPIO_AUDIO=0`.
Ein gültiges SOF oder die erfolgreich geprüften 128 MiB DDR
beweisen daher kein hörbares Audio. Der Hardwaretester
meldete am 28.12. funktionierende HDMI-Tonausgabe auf dem realen
Board. Welcher Bitstream, welche Kanalzahl und welches Signal
getestet wurden, ist dabei nicht protokolliert. Der kombinierte
720p-Vollsystemtest mit vier PCM-Kanälen, Blitter und Grafik-DMA
bleibt ein eigener Abnahmeschritt.

### 9.4.1 Gemeinsame native 720p-Ausgabe mit HDMI-Audio

Das neue [native HPS-Fit-Profil](../Hardware/hps_ddr_board/atlas_hps_native_fit.qsf)
setzt gleichzeitig `NATIVE_720P=1`, `ENABLE_HDMI_AUDIO=1`
und lässt GPIO0-Audio deaktiviert. Der historische Video-only-Fit
bleibt davon unberührt. Das Board-Top enthält zwei echte
Quartus-IP-Instanzen, nicht zwei in Logik erzeugte Taktteiler.

```mermaid
flowchart LR
  REF["50 MHz Quarz"] --> P1["Pixel-PLL 74,25 MHz"]
  REF --> P2["Audio-PLL 12,288 MHz"]
  REF --> SYS["CPU / DDR-Guard / Mischer"]
  P1 --> PG["Lock qualifizieren"]
  PG --> SYS
  P1 --> PIX["Native Raster / 27 Ausgangs-FF"]
  SYS --> PIX
  P2 --> I2S["Req/Ack + I²S"]
  SYS --> I2S
  PG --> CFG["Ein I²C-Besitzer / 50 Writes"]
  P2 --> CFG
  CFG --> PIX
  PIX --> ADV["ADV7513"]
  I2S --> ADV
  CFG --> ADV
```

Die Ausgabebank `atlas_native720_hdmi_out` erfasst alle
27 Signale (24 RGB und HS, VS, DE) auf derselben Pixelflanke.
Dadurch wird die gesamte Ausgabe um genau einen Pixeltakt
verzögert, nicht aber RGB gegen Sync verschoben. Der
invertiert weitergeleitete HDMI-Takt tastet die Bank
eine halbe Periode später ab. Roh-Lock-Verlust setzt
die Bank asynchron auf Null, die Freigabe erfolgt nach
zwei lokalen Pixeltakten. Die CPU-/DDR-Freigabe wird
getrennt im 50-MHz-Bereich synchron entzogen; bereits
akzeptierte Speichertransfers gehören bis zum terminalen
Resultat dem Guard. Erneuter PLL-Lock ist keine neue
DDR-Berechtigung.

Die kombinierte Initialisierung des ADV7513 beginnt erst
mit qualifiziertem Pixel- **und** Audiotakt. Das tatsächliche
Bildraster läuft nach Freigabe und Start des Atlas-Kerns.
Es gibt nur **einen** Schreiber auf dem I²C-Bus. Beim Profil
HD+Audio bleiben die 35 gemeinsamen HD-Schritte einschließlich
des anfänglichen Paketstopps erhalten; 15 zusätzliche
Audio-Writes ersetzen den Video-only-Abschluss. Die Reihenfolge
der letzten Audio-Schritte lässt sich direkt im RTL verfolgen:

| Index (0-basiert) | Register/Wert | Zweck |
|---:|---|---|
| 0 | 0x44=0x01 | AVI, N/CTS und Audio-Pakete aus |
| 32–34 | 0x17=0x02, 0x3B=0x80, 0x57=0x08 | 16:9, automatische VIC, RGB-Vollbereich |
| 35–38 | 0x0A=0x01, 0x0B=0x2E, 0x0C=0x84, 0x0E=0x01 | I²S0, externer MCLK, automatisches CTS, Stereo |
| 39–41 | 0x12=0x20, 0x13=0x00, 0x14=0x02 | Kanalstatus: 48 kHz, 16 Bit LPCM |
| 42–48 | 0x4A und 0x73–0x77 | InfoFrame vorbereiten und gemeinsam publizieren |
| 49 | 0x44=0x79 | AVI, N/CTS und Audio-Pakete erst jetzt an |

Ein Pixel-Lock-Verlust unterbricht die AV-Freigabe und
veranlasst die komplette erneute Konfiguration, nicht aber
einen willkürlichen Reset der Audio-PLL. Alte I²S-Samplepaare
dürfen im Transport noch auslaufen; anschließend wird Null
gesendet. Ein Audio-PLL-/Transportfehler dagegen bleibt
bis zum Boardreset gespeichert. Der [I²C-/AV-Test](../Tools/test_atlas_hdmi_av_transport.py)
verglich exakt alle 50 Writes (104 Bedingungen), 4.145
Bedingungen am seriellen Audiosignal einschließlich
237 Slots, Lock-Verlust, Relock und NACK sowie 413
Bedingungen der synchronen Video-Ausgabebank. Die
bisherigen Profile behalten ihre eigenen Registerfolgen.
Ein Test durch das [tatsächliche Board-Top](../Tools/test_native_av_board.py)
verband den echten Avalon-Agenten, DDR-Guard, CPU und
Audio-Pinpfad mit simulierten PLLs und Speicher. Der
82-Wort-Test-ROM erzeugte native Schrift, wechselte auf
DDR-Grafik und lieferte gleichzeitig signierte I²S-Samples.
64.265 Prüfungen, 28.442 native Modell-Reads, 3.544
Audio-Slots und 100 I²C-Writes (einschließlich erneutem
Lock) bestanden. Das ist kein gemessener HDMI-Sink.

**Timingübung:** Gemäß [ADV7513-Datenblatt Rev. B, S. 4](https://www.analog.com/media/en/technical-documentation/data-sheets/adv7513.pdf#page=4)
benötigen sowohl I²S0 als auch LRCLK mindestens 2 ns Setup
und 2 ns Hold gegenüber der SCLK-Abtastflanke. Der nominale
halbe SCLK-Zyklus ist 162,76 ns. Der erste neue SDC-Entwurf
verwendet 4 ns für Setup und −4 ns für Hold als vorläufige
Grenzen mit einer angenommenen ±2-ns-Leitungsreserve.
Das ist noch keine gemessene Platinenreserve. Der generierte
SCLK wird aus dem echten Audio-PLL-Takt abgeleitet; der
RTL-Teiler startet mit Null und wechselt BCLK erst bei
gesetztem Divider-Bit. In TimeQuest muss insbesondere
die durch Clock-Enables und Reset bedingte Phase überprüft
werden. Ein Modell oder eine bestandene SDC-Tcl-Fixture
garantiert keine echten FPGA-Register- und Pinpfade.

Der [Fit-Ordner](../Hardware/hps_ddr_board/START-NATIVE-FIT.txt)
verlangt die tatsächlich erzeugten Pixel- und Audio-QIPs,
vollständige Takt-/Pin-/RAM-/Timingberichte und eine gesonderte
Freigabe vor dem Programmieren. Weder die externe
SDRAM-Steckkarte noch ein GPIO-Analoganschluss sind dafür
notwendig. Eine tatsächliche Bild-/Tonabnahme erfolgt erst
danach auf dem realen Gerät.

## 9.5 MIDI: Daten statt Klangwellen

MIDI überträgt Steuerinformationen zwischen Instrumenten.
Die [MIDI 1.0 Detailed Specification](https://midi.org/midi-1-0-detailed-specification)
definiert Nachrichten; die [DIN-Elektrikspezifikation](https://midi.org/5-pin-din-electrical-specs)
ist davon getrennt. MIDI 1.0 hat seit 1983 eine gemeinsame
Instrumentenschnittstelle etabliert. MIDI ist weder PCM noch
I²S: ein Note-On kann zum Auslösen eines Synthesizers dienen,
enthält aber keine Samples.

Der logische Empfänger [atlas_midi_rx.sv](../Hardware/atlas_midi_rx.sv)
hat 31.250 Bit/s, 8N1, einen synchronisierten Eingang und
einen Einbyte-Puffer. Bei 50 MHz sind das 1.600 SYS-Takte pro
Bit, 32 µs/Bit, 320 µs für Start+8 Daten+Stop. Er prüft das
Startbit in der Mitte, liest die acht Bits LSB zuerst jeweils
nach einer Bitperiode und verlangt ein High-Stoppbit.

```text
Ruhe  Start  D0 D1 D2 D3 D4 D5 D6 D7  Stop
  1     0     x  x  x  x  x  x  x  x    1
         ^ Startmitte; Datenmitten jeweils 1600 SYS-Takte später
```

```mermaid
stateDiagram-v2
  IDLE --> START: fallender RX-Pegel
  START --> IDLE: Mitte nicht Low
  START --> DATA: Mitte Low
  DATA --> DATA: je Bit, LSB zuerst
  DATA --> STOP: 8 Bits
  STOP --> IDLE: Byte oder Framing Error, IRQ 7
```

Bei gültigem Byte und freiem Puffer setzt er READY. Ist
das vorige Byte noch ungelesen, bleibt dieses erhalten und
OVERRUN wird gesetzt. Ein ungültiges Stoppbit setzt
FRAMING_ERROR. Eine qualifizierte CPU-Leseoperation auf
MIDI_RX löscht READY, MIDI_STATUS löscht nur die beiden
Fehlerflags. Ein gleichzeitiger gültiger Empfang kann das
gelesene Byte atomar ersetzen; ein neuer Fehler darf nicht
durch gleichzeitiges Lesen verlorengehen. Es gibt keinen
TX-Sender. GPIO_1_MIDI_RX ist der logische Eingang, kein
fertiger DIN-MIDI-Anschluss. Die dafür nötige elektrisch
normgerechte Empfangsstufe (Isolation/Pegel) muss als
gesonderte Hardware geprüft werden.

Ein späterer **Softwareparser** muss aus dem Bytestrom erst
Nachrichten zusammensetzen. Beispiele einzelner Nachrichten
(kein Musikstück):

| Nachricht | Status | Datenbytes |
|---|---|---|
| Note Off | 0x8n | Notennummer, Velocity |
| Note On | 0x9n | Notennummer, Velocity (0 entspricht Note Off) |
| Control Change | 0xBn | Controller, Wert |
| Program Change | 0xCn | Programmnummer |
| Pitch Bend | 0xEn | LSB, MSB (14-Bit-Wert) |

n=0..15 ist der kodierte Kanal, üblicherweise als Kanal 1..16
angezeigt; Statusbytes haben Bit 7 gesetzt, Datenbytes
nicht. Laufender Kanalstatus (Running Status) erlaubt bei
passenden Kanalnachrichten, das wiederholte Statusbyte
wegzulassen. Echtzeitnachrichten können dazwischen auftreten
und dürfen die begonnene Nachricht nicht zerstören. System-
Common-/SysEx-Behandlung, message lengths und Running-Status-
Regeln müssen entsprechend der MIDI-Spezifikation umgesetzt
werden. Bei Framing/Overrun muss der spätere Treiber
unvollständige Nachrichten verwerfen und sauber neu
synchronisieren. MIDI_RX selbst interpretiert **keine**
Notennummer: Die Verbindung Note→Instrument→PCM-Adresse
oder PSG-Teiler, Velocity, Mehrstimmigkeit und Note Off
sind Aufgaben des geplanten Treibers/Synthesizers.

## 9.6 Vollständige Sound-MMIO-Referenz

Quelle: [kanonische Memory Map](../Spec/memory_map.json)
und [sound_chip.sv](../Hardware/sound_chip.sv).
Alle Adressen sind CPU-**Wortadressen** (kein ×2).
Der Bereich 0x6300..0x6331 ist nur in Hack+ aktiv.
Classic hält den Soundchip im erweiterten Reset und
erzeugt dort keine Sound-DMA-/IRQ-Wirkung. Reads aus nicht
implementierten Registern liefern im Gerät null, Writes ohne
Wirkung. Alle aufgeführten Register resetten auf 0.

| Name | Wortadresse | Zugriff | Bedeutung |
|---|---|---|---|
| SQ0_FREQ | 0x6300 | RW | N[15:0], 0 stumm |
| SQ0_VOL | 0x6301 | RW | Bits 3:0, 0..15 |
| SQ1_FREQ | 0x6302 | RW | N[15:0], 0 stumm |
| SQ1_VOL | 0x6303 | RW | Bits 3:0, 0..15 |

0x6304..0x630F sind unbenutzt. Die PCM-Register sind
für alle vier Stimmen gleich aufgebaut. Basis
`B(n)=0x6310+6n`:

| Feld | Stimme 0 | Stimme 1 | Stimme 2 | Stimme 3 | Zugriff | Bits/Funktion |
|---|---:|---:|---:|---:|---|---|
| ADDR_LO | 0x6310 | 0x6316 | 0x631C | 0x6322 | RW | Wortbasis[15:0] |
| ADDR_HI | 0x6311 | 0x6317 | 0x631D | 0x6323 | RW | Wortbasis[25:16] in Bits 9:0; [15:10] müssen null sein |
| LEN | 0x6312 | 0x6318 | 0x631E | 0x6324 | RW | Anzahl Samplebytes, 1..65535 |
| RATE | 0x6313 | 0x6319 | 0x631F | 0x6325 | RW | Takte je Sample, 1..65535 |
| VOL | 0x6314 | 0x631A | 0x6320 | 0x6326 | RW | Bits 7:0, 0..255 |
| CTRL | 0x6315 | 0x631B | 0x6321 | 0x6327 | RW | Write bit 0: 1=Start, 0=Stop; bit 1=Loop. Read bit 0=Active, bit 1=Loop-Schattenspeicher |

SQ-/PCM-VOL ignorieren obere Bits bei der tatsächlichen
Pegelberechnung; das rohe Schreibwort bleibt ablesbar.
Bei CTRL werden höhere Bits nicht gespeichert. Während
eine Stimme aktiv ist, wirken spätere ADDR/LEN/RATE-Schreibungen
erst auf den nächsten gültigen Start. Das lesbare CTRL-Loop-Bit
ist der gespeicherte letzte Schreibwert; die laufende Stimme
verwendet den beim gültigen Start eingefrorenen LOOP-Wert.

| Name | Wortadresse | Zugriff | Bedeutung |
|---|---:|---|---|
| PCM0_STATUS | 0x6328 | RO | Bit 0 ACTIVE, 1 BUSY, 2 DONE, 3 FAULT |
| PCM1_STATUS | 0x6329 | RO | dieselben Bits für Stimme 1 |
| PCM2_STATUS | 0x632A | RO | dieselben Bits für Stimme 2 |
| PCM3_STATUS | 0x632B | RO | dieselben Bits für Stimme 3 |
| PCM_ACK | 0x632C | WO | Write-1 in Bits 3:0 löscht DONE/FAULT je Stimme |
| MIDI_RX | 0x6330 | RO | Bits 7:0 empfangenes Byte; Read löscht READY |
| MIDI_STATUS | 0x6331 | RO | Bit 0 READY; Bit 1 immer 0 (TX nicht vorhanden); Bit 2 Framing; Bit 3 Overrun; Read löscht Fehlerbits |

0x632D..0x632F sind unbenutzt. Ein read-only Datenregister
kann einen alten Wert halten, obwohl READY=0; das ist kein
zweites empfangenes Byte. PCM_STATUS-DONE/FAULT sind sticky,
d.h. sie bleiben bis PCM_ACK oder neuem gültigem Start/Reset
erhalten. DONE kann während LOOP aktiv sein. BUSY schließt
das Drain eines abgebrochenen DMA-Zugriffs ein. Ein Treiber
wartet daher auf BUSY=0 vor dem nächsten Start, nicht nur
auf ACTIVE=0.

### 9.6.1 IRQ-Quellen und Treibervertrag

| Quelle | Maske | Auslöser und Quittierung |
|---|---:|---|
| 0 | 0x0001 | PCM-Fehler, optional HDMI-Audio-Transportfehler; PCM_STATUS lesen, die betroffenen Stimmen via PCM_ACK quittieren |
| 1 | 0x0002 | PCM-Blockgrenze, einmalig oder Loop; DONE prüfen, Pufferbesitz beachten |
| 7 | 0x0080 | MIDI-Byte/Framing/Overrun; STATUS nur einmal lesen und Ergebnis behalten, READY ggf. durch RX-Lesen konsumieren |

Der [IRQ-Controller](../Hardware/atlas_irq_controller.sv)
speichert Ereignisse getrennt von den Geräteflags
(Kapitel 16). Ein PCM_ACK löscht daher nicht automatisch
das zugehörige IRQ-Pending. Der Handler prüft Geräteursachen,
quittiert diese, bestätigt die IRQ-Quelle in IRQ_ACK und
kehrt über IRQ_RETURN zurück. Polling- und Interrupt-Treiber
dürfen nicht unkoordiniert dasselbe Read-to-clear-Register
lesen. Da mehrere Ereignisse in einem Pending-Bit
zusammenfallen können, ist das Bit kein Ereigniszähler.
Bei echtem HDMI-Lock-/Konfigurationsfehler ist das Gerät
muted, ein PCM_ACK ersetzt keine Link-Neuqualifikation.

## 9.7 Programmierlabor: vom MMIO-Befehl zur Sampleflanke

Die begleitenden Programme liegen unter [Doc/labs](labs/README.md).
Sie verwenden keine Musikaufnahme oder Melodie, sondern isolierte
Register- und Samplemarker. Sie sind für eine kontrollierte
RTL-Simulation beziehungsweise später einen freigegebenen
Labortest gedacht. Kein vorhandener DDR-Puffer darf überschrieben
werden; die normale Board-Konfiguration gibt noch keinen Ton aus.

### 9.7.1 Hack-Assembly: Rechteckgenerator

```asm
@SQ0_VOL
M=0       // zuerst stumm
@25000
D=A
@SQ0_FREQ
M=D       // 1 kHz bei 50 MHz
@3
D=A
@SQ0_VOL
M=D       // ±768
```

Die vollständige Datei
[audio_register_probe.asm](labs/audio_register_probe.asm)
wartet eine kurze Zählschleife und setzt am Ende beide
Register wieder auf null. Die Schleife misst **keine**
kalibrierte Dauer; sie dient der Beobachtung von Schreibflanken.
Die tatsächliche Tonfrequenz wird vom Hardwarezähler, nicht
von der Zahl der Instruktionen pro Sekunde bestimmt.
Weil der Lautstärkewert zuerst 0 ist, gibt es keine
ungewollte laute Ausgabe bei der Konfiguration.

### 9.7.2 Hack-Assembly: Samplemarker und Fehlerbehandlung

[pcm_byte_probe.asm](labs/pcm_byte_probe.asm) schreibt die
vier synthetischen Testbytes 00 80 FF 80 in zwei ausdrücklich
reservierte externe RAM-Wörter 0x400/0x401 über Bank 0.
Hier ist das nur eine Testfixture, keine allgemeine
Speicherallokation von AtlasOS. Es setzt ADDR_LO=0x400,
ADDR_HI=0, LEN=4, RATE=1000 und VOL=255, startet die
Stimme und wartet auf BUSY=0. R1 enthält danach STATUS
(DONE=4 bei idealer Erfolgsfixture, FAULT=8 bei nicht
verfügbarem Backend). Das Beispiel quittiert PCM_ACK bit 0.
Ein produktiver Treiber braucht zusätzlich ein Zeitlimit,
explizites Speicher-/Guard-Eigentum, Fehlerauswertung und
Abbruch/Drain vor Wiederverwendung des Buffers.

```sh
python3 Software/tools/hackasm.py Doc/labs/audio_register_probe.asm -o /tmp/audio_probe.hack
python3 Software/tools/hackasm.py Doc/labs/pcm_byte_probe.asm -o /tmp/pcm_probe.hack
```

Der separate [Full-Top-Test](../Hardware/tb_atlas_audio_top.sv)
lädt tatsächlich ein Hack-Programm in das ROM, schreibt
Samplewörter durch die CPU, überprüft die PCM-Byte-Reihenfolge,
den Sampletimer und den Kontext bei IRQ-Eintritt/Return.
Die XSD-Variante ist ein verzögertes Chipkommandomodell;
die Variante ohne Backend erwartet einen Fehler statt
scheinbar abgespielter Samples.

### 9.7.3 Jack: dieselben Register aus einer Hochsprache

In Jack arbeitet eine Funktion mit 16-Bit-Integern.
Die Werte 25344 und 25345 sind die dezimalen Adressen
0x6300 und 0x6301. `Memory.poke(address,value)` gehört
zur ursprünglichen Nand2Tetris-Bibliothek. Hier verwenden wir
diese Schnittstellenidee bewusst als Beispiel für MMIO –
ein AtlasOS-Treiber muss ihre Bedeutung auf der Atlas-Hardware
erst sicher bereitstellen.

```jack
class AudioProbe {
    function void start() {
        do Memory.poke(25345, 0);
        do Memory.poke(25344, 25000);
        do Memory.poke(25345, 3);
        return;
    }
    function void stop() {
        do Memory.poke(25345, 0);
        do Memory.poke(25344, 0);
        return;
    }
}
```

Datei [AudioProbe.jack](labs/AudioProbe.jack).
Der vorhandene **Host**-Jack-Compiler
[JackCompiler.java](../Software/atlas16/src/main/java/br/com/natalnetwork/atlas16/jack/JackCompiler.java)
übersetzt dieses Beispiel in Stack-VM-Code. Zum Beispiel
die zweite `do`-Anweisung:

```text
push constant 25344
push constant 25000
call Memory.poke 2
pop temp 0
```

Zwei Argumente auf dem Stack, Aufruf der Funktion mit zwei
Argumenten, danach Verwerfen ihres Rückgabewertes. Das
ist die Verbindung zu Kapitel 13. Es belegt die Übersetzung
des Jack-Listings in VM; **nicht** die Verfügbarkeit einer
nativen Jack-Laufzeit mit MMIO unter AtlasOS. Die entsprechende
Bibliothek und der Link-/Laufzeittest gehören zur späteren
AtlasOS-Abnahme.

Später soll dieselbe Übung als native Atlas-BASIC- und
C-Beispiele in das Systembuch: typisierte Portadressen,
blockierende und nichtblockierende Audio-API, Buffer-
Eigentum und IRQ-Handler. Funktionsnamen, POKE-Befehle
und ABI werden erst festgehalten, wenn diese tatsächlich
implementiert und geprüft sind.

### 9.7.1 Erster AtlasOS-Tontest: BEEP

Der optionale ROM-Befehl BEEP (Build-Option --sound-test) benutzt
den vorhandenen Rechteckgenerator 0, keinen Musikplayer. Bei
50 MHz Systemtakt und Teiler 25.000 entsteht eine Rechteckfrequenz
von 1.000 Hz, denn die Phase kippt erst nach jeder halben Periode.
Lautstärke 3 ergibt eine digitale Amplitude ±768 (etwa −32,6 dBFS).
Andere Stimmen bleiben unangetastet; läuft bereits ein Signal auf
Kanal 0 oder ist der Timer nicht exklusiv durch AtlasOS eingerichtet,
antwortet der Befehl SOUND BUSY. Nach 200 Millisekunden Timerzeit
setzt er Frequenz und Lautstärke auf null. Eine begrenzte
Ersatzwartezeit stellt auch bei ausbleibendem Timer den Ton ab.
Die [Assembler-Routine](../Software/os/shell_sound_test.asm)
und der [Gast-Orakeltest](../Tools/test_atlas_beep_shell.py)
prüften den Teiler, die 200 Zeitmarken einschließlich
16-Bit-Überlauf, die Ablehnung konkurrierender IRQ-Konfiguration
und das sichere Verstummen. Der [tatsächliche CPU/IRQ/PSG-Test](../Tools/test_atlas_beep_rtl.py)
bestand 796.204 Prüfungen: 12 Oszillatorflanken mit exakt
25.000 Systemtakten pro Halbperiode, 200 echte Timerereignisse
(mit verkürztem Timerintervall für die Simulation) und Nullpegel
vor/nach dem Test. Die physische HDMI-Audioausgabe
muss am Monitor noch mit dem tatsächlichen FPGA-Build abgenommen
werden.

## 9.8 Übungen und Abnahme

1. **Frequenzteiler:** Berechne N für 2 kHz bei einem
   50-MHz-Systemtakt. Lösung: 12.500; eine vollständige
   Periode dauert 25.000 Takte.
2. **Samplepacking:** Drei Bytes 10 80 F0, Dauer bei
   RATE=1000? Lösung: SRAM-Wörter 0x1080 und 0xF000
   (Low-Byte unbenutzt), LEN=3, 60 µs nominelle Wiedergabe
   nach Auffüllen des FIFOs, wenn keine Unterläufe auftreten.
3. **Grenzen:** Darf ein Block mit Basis 0x3FFFFFF und
   LEN=3 starten? Nein: zwei Wörter nötig, das zweite
   überschreitet die 26-Bit-Grenze. LEN=2 passt exakt.
4. **IRQ/Vorrat:** Kann ein FIFO-Unterlauf mit IRQ 1
   gleichgesetzt werden? Nein, IRQ 0 meldet Fault,
   IRQ 1 Blockgrenze. Bei Loop bleibt ACTIVE gesetzt.
5. **Mischung:** PCM-Byte 0x40 bei VOL=128 ergibt
   (64−128)×128/8=−1024. Dazu PSG0 mit Phase=1 und VOL=3
   ergibt −256, also 0xFF00 als 16-Bit-Zweierkomplement.
6. **I²S:** Warum ist BCLK 64×LRCLK? Zwei 32-Bit-Slots
   pro Paar; das enthaltene Sample hat nur 16 Nutzbits.
   LRCLK-Wechsel und MSB dürfen nicht gleichzeitig liegen.
7. **MIDI-Puffer:** Welches Zeitfenster gibt es bei lückenloser
   Folge? Ein Byte alle 320 µs. Der Treiber muss die Einbyte-
   Mailbox rechtzeitig bedienen; ein IRQ allein garantiert
   das nicht. Bei Overrun wird das alte Byte erhalten.

Testquellen und Ergebnisse stehen in
[TEST_REPORT.md](../TEST_REPORT.md). Die beiden Assembly-Beispiele
und die Jack-Übersetzung können unabhängig geprüft werden:

```sh
python3 Doc/labs/check_audio_examples.py --jack
python3 Tools/test_audio_diag.py
```

Der erste Test prüft die CPU-Schreibfolge mit einer ausdrücklich
synthetischen PCM-Statusfixture; der zweite benötigt Icarus und
prüft tatsächlich die digitale Audio-Diagnoseschaltung. Beide
werden ohne ein angeschlossenes Board ausgeführt.
Die Prüfungen umfassen FIFO und Sampleposition,
DMA-Drain, Fehlerfälle, IRQ/Classic-Isolation, genaue Pegel,
MIDI-Framing und Overrun, I²S-Bitfolge, kohärente CDC-Paare
und PLL-Lockverlust in der **logischen** Simulation.

Der reale Debug-Pfad lautet: erst korrektes Registerverhalten,
dann exakter Samplefluss am Mischer, dann qualifizierter
PLL-/I²S-Takt, ADV7513-Konfiguration, gültige Pin- und
Timing-Reports, schließlich reale HDMI-Ausgabe und
gleichzeitige Bild-/Audio-/CPU-Last. Ein Soundtest im Simulator
ersetzt diese Schritte nicht.

---

# 10 Weitere Peripherie

Die CPU allein kennt weder Uhrzeit noch serielle Zeichen noch einen
Joystick. In Kapitel 6 haben wir gesehen, wie ein Adressdecoder aus
einer Wortadresse die Auswahlleitung eines Geräts macht. Jetzt
untersuchen wir die Schaltungen hinter diesen Leitungen. Diese
Register gelten im Hack+-Modus; der ursprüngliche Tastaturport
bleibt auch im Classic-Modus gültig. Alle angegebenen Gastadressen
sind **16-Bit-Wortadressen**, keine ARM-Byteadressen. Die verbindliche
Quelle ist [memory_map.json](../Spec/memory_map.json).

## 10.1 UART Terminal

### 10.1.1 Von der Fernschreibmaschine zum UART

Bei der Fernschreibmaschine und später beim Modem musste ein Zeichen
über eine serielle Leitung statt über acht parallele Datenleitungen
reisen. Die Empfänger sollten dafür keinen gemeinsam geführten Takt
benötigen: Ein Startbit gibt den zeitlichen Bezugspunkt, die vereinbarte
Bitdauer gibt die Abtastzeitpunkte vor. Ein UART (Universal
Asynchronous Receiver Transmitter) vereinigt Sender und Empfänger.

Die IBM-PC-Generation verwendete UARTs der 8250-Familie für serielle
Schnittstellen. Der 16450 und die spätere 16550-Familie behielten das
Prinzip bei; entscheidend für schnellere Rechner war der Zeichen-FIFO:
Die CPU muss nicht mehr nach jedem einzelnen Zeichen reagieren.
Der [TI TL16C550D](https://www.ti.com/lit/ds/symlink/tl16c550d.pdf)
besitzt konfigurierbare Daten-/Stopp-/Paritätsformate, Baudgenerator,
FIFO und Modem-/Flusssteuerungssignale. Heute stecken solche Funktionen
oft in einem SoC oder einem USB-Seriell-Adapter. Der Atlas-UART ist
bewusst kleiner: kein 8250- oder 16550-Registerkompatibilitätsversprechen,
kein Hardware-Handshake, kein FIFO, fester 8N1-Frame. Wir können daher
bis zum Schieberegister jedes Element nachvollziehen. Einen FIFO
können wir später anhand messbarer Überläufe begründen.

### 10.1.2 Vom Datenbit zum Zeichen

Das Byte 0x41 (ASCII A) wird least significant bit first gesendet.
8N1 bedeutet 8 Datenbits, keine Parität, ein Stoppbit. Die Leitung
ist im Leerlauf logisch 1.

```text
Zeit →     Idle Start D0 D1 D2 D3 D4 D5 D6 D7 Stop Idle
Pegel        1    0    1  0  0  0  0  0  1  0   1    1
                      |------- 0x41 ---------|
Ein Bit: 434 Systemtakte, etwa 8,68 µs bei 50 MHz
```

[UART-RTL](../Hardware/uart.sv) benutzt CLK_HZ/BAUD als ganzzahligen
Teiler, normalerweise 50.000.000/115.200 = 434.
Die tatsächliche Nennrate bei idealem 50-MHz-Takt ist damit rund
115.207,37 Bit/s (Abweichung +0,0064 %), ein Frame besteht aus zehn
Bitzeiten, etwa 86,8 µs; maximal etwa 11.520 Zeichen/s ohne zusätzliche
Lücken. Das ist die Leitungsrate, keine garantierte Programmdatenrate.

```mermaid
flowchart LR
    W["CPU: DATA schreiben"] --> S["8-Bit TX-Register"]
    S --> M["Bit-MUX, Index 0…7"]
    C["434-Takt-Countdown"] --> FSM["IDLE → START → DATA → STOP"]
    FSM --> M --> TX["TX"]
    RX["RX"] --> FF1["DFF 1"] --> FF2["DFF 2"]
    FF2 --> F["Startmitte prüfen; Datenmitten; Stopp"]
    F --> B["8-Bit-Schiebespeicher"]
    B --> R["Ein-Byte-Mailbox und READY"]
    R --> CPU["CPU: DATA lesen"]
```

Der Bitmultiplexer liest `tx_shift[tx_bit_idx]`; nach acht
Datenbits folgt STOP, danach IDLE. Der Zähler lädt jeweils
CLKS_PER_BIT-1 und arbeitet bis Null. Der Empfang verwendet
[atlas_midi_rx.sv](../Hardware/atlas_midi_rx.sv) mit anderem
Teiler statt einer zweiten Kopie der 8N1-Schaltung. Zwei
Flipflops synchronisieren den externen Eingang. Die Mitte des
Startbits muss noch 0 sein; danach wird jeweils in der Mitte
eines Datenbits abgetastet. Ein Stoppbit mit 0 setzt den
Framingfehler, das Zeichen wird nicht übernommen. Ein
gültiges neues Byte bei ungeleertem Register setzt Overrun:
Das alte Byte bleibt erhalten. Treffen Lesen und neuer
gültiger Empfang zusammen, gewinnt der neue Empfang. Ein
TX-Schreibversuch außerhalb IDLE wird nicht gespeichert,
sondern setzt TX_OVERRUN. Im Reset liegt TX auf 1.

Achtung: Eine UART-Logikleitung ist noch keine RS-232- oder
USB-Schnittstelle. Der [Boardentwurf](../Hardware/hps_ddr_board/atlas_hps_full_fit.qsf)
weist GPIO_1_UART_TX und RX als 3,3-V-LVTTL aus. Die HPS-UART-
Konsole am USB-Seriell-Anschluss ist ein *anderes* Gerät. An
GPIO keine RS-232-Pegel anschließen; eine reale Verbindung benötigt
geprüfte Pegel, Masse und Anschlussbelegung. Der vollständige
Guest-UART ist logisch geprüft, aber noch nicht am Board abgenommen.

### 10.1.3 Vollständige Register und Treibervertrag

| Adresse | Register | Zugriff | Reset | Bitfelder |
|---|---|---|---|---|
| 0x6400 | UART_DATA | RW | 0x0000 | 7:0 lesen = zuletzt empfangenes Byte; schreiben = senden; 15:8 lesen 0, schreiben ignoriert |
| 0x6401 | UART_STATUS | RO | 0x0001 | 0 TX_READY; 1 RX_AVAILABLE; 2 RX_FRAMING; 3 RX_OVERRUN; 4 TX_OVERRUN; 15:5 = 0 |

Ein DATA-Lesezugriff leert nur RX_AVAILABLE, der Datenwert
selbst wird nicht gelöscht. Ein STATUS-Lesezugriff löscht
die drei gespeicherten Fehlerflags, nicht die Ready-Bits.
**Nur eine tatsächlich retirierte CPU-Instruktion mit
M-Leseabsicht** erzeugt diesen Leseimpuls; ein Adresswert
während FETCH oder HOLD darf keinen Empfang konsumieren.
Siehe [atlas16_top.sv](../Hardware/atlas16_top.sv):
`cpu_retire && cpu_read_intent && sel_uart && !bank_owned`.
Ein neues Fehlerereignis gewinnt im selben Takt gegen das
Löschen. STATUS-Schreiben hat keine Wirkung. IRQ-Quelle 6
signalisiert Empfangsabschluss (auch Fehler), TX-Abschluss
oder TX-Overrun; es gibt keine getrennten UART-Masken.
Darum liest der Treiber STATUS **einmal** und speichert das
Ergebnis, bevor er Bits einzeln testet.

Senden: STATUS & 1 abfragen; nur bei 1 DATA schreiben.
Empfangen: STATUS speichern, Fehlerbits protokollieren,
bei STATUS & 2 DATA lesen. Kein RX-FIFO: Bei dauerhaft
voller Leitung muss der Treiber ein Zeichen rechtzeitig
abholen. Ein IRQ-Handler muss auch TX-Abschluss als legitimes
Ereignis ohne RX-Daten behandeln. IRQ_ACK quittiert nur den
zentralen Controller. Ein gepufferter Terminaltreiber,
Flusssteuerung sowie VT100-/ANSI-Interpretation sind
weitere Softwareaufgaben; native AtlasOS-API noch nicht freigegeben.

**Labor.** [uart_echo_once.asm](labs/uart_echo_once.asm)
wartet auf ein Byte und sendet dieses bei TX_READY zurück,
speichert den ersten empfangsbereiten STATUS in R0 und das
empfangene Byte in R1. Das ist ein isoliertes Bare-Metal-
Unterrichtsprogramm, keine vollständige Terminalroutine;
ein Produktionstreiber muss auch Fehlersituationen während
des Wartens protokollieren. [PeripheralProbe.jack](labs/PeripheralProbe.jack)
enthält den lesbaren Jack-Gegenpart für den einfachen
Sendezustand (Memory.peek/poke aus der Nand2Tetris-
Bibliothek, nicht eine bereits vorhandene native AtlasOS-ABI).

**Übung.** Warum genügt eine FIFO-Füllstandsanzeige nicht, wenn
die CPU zu lange keinen Speicherbus erhält? Bei der 1-Byte-
Mailbox kommt nach ungefähr 86,8 µs das nächste Zeichen.
Ohne Lesen des alten Bytes geht das neue verloren; ein
16-Zeichen-FIFO würde mehr Latenz tolerieren, aber Überlast
nicht beliebig lange auffangen.

## 10.2 Echtzeituhr (RTC)

### 10.2.1 Uhrzeit und Kalender statt bloßer Zeitintervalle

Ein Zähler, der 50 Millionen Takte abzählt, kennt noch keine
Schaltjahre. Ein Computer braucht neben monotonen Intervallen
eine Kalenderuhr, beispielsweise für Dateizeitstempel. Frühe
Systeme mussten die Zeit nach dem Einschalten oft neu erhalten.
Das Motorola MC146818 verband Uhr, Alarm, periodische Ereignisse
und CMOS-Speicher; die [Motorola-Anwendungsnotiz AN-856 (1982)](https://www.bitsavers.org/components/motorola/_appNotes/AN-0856_Low_Power_Considerations_MC146818.pdf)
beschreibt unter anderem energiearmen Betrieb mit 32,768-kHz-
Quarz. Im [IBM PC AT Technical Reference (1985)](https://bitsavers.trailing-edge.com/pdf/ibm/pc/at/6139362_PC_AT_Technical_Reference_Sep85.pdf#page=71)
ist dieses Bauteil als Uhr und Konfigurationsspeicher dokumentiert.
Spätere RTC-/SoC-Lösungen integrieren die Kalenderfunktion und
oft eine separate Backup-Versorgung. Atlas benötigt kein zusätzliches
batteriegepuffertes Modul für diesen Lehrentwurf: Linux kann die
Uhr initialisieren, der FPGA zählt anschließend selbst weiter.
Ohne gültige Host-Zeit oder nach Stromausfall ist der Resetwert
keine Aussage über die reale Uhrzeit. Es gibt auch keine
MC146818-Registerkompatibilität, Alarmfunktion oder Zeitzone.

### 10.2.2 Zählerkaskade und Kalenderlogik

[rtc.sv](../Hardware/rtc.sv) arbeitet synchron. Ein 26-Bit-
Zähler reicht für 0…49.999.999. Der Vergleich mit TICKS_PER_SEC-1
erzeugt genau einen Sekundenfortschritt und startet den Zähler
bei Null neu. Die Zählerstufen sind Register mit Rückkopplung
über Addierer, Vergleich und MUX.

```mermaid
flowchart LR
    CLK["50 MHz"] --> C["26-Bit Tick-Zähler"]
    C --> EQ{"=49.999.999?"}
    EQ -->|ja| SEC["Sekunde mod 60"]
    SEC -->|Übertrag| MIN["Minute mod 60"]
    MIN -->|Übertrag| H["Stunde mod 24"]
    H -->|Übertrag| D["Tag"]
    Y["Jahr"] --> L["Tage im Monat / Schaltjahr"]
    MO["Monat"] --> L --> D
    D -->|Übertrag| MO -->|Übertrag| Y
    HOST["Gültige HPS-Zeit"] --> M["Update-MUX"]
    M --> SEC
    M --> D
```

Die Funktion days_in_month setzt Februar auf 28 oder 29,
April/Juni/September/November auf 30, die übrigen Monate
auf 31. Gregorianisches Schaltjahr: durch 4 teilbar, außer
durch 100 teilbar und nicht durch 400 teilbar. Also 1900
kein, 2000 ein, 2100 kein Schaltjahr. Das Jahr läuft am
Ende 9999 auf 1 zurück. Kein Schaltsekundenmodell.

| Adresse | Register | Zugriff | Reset | Bitfelder / gültige Werte |
|---|---|---|---|---|
| 0x6410 | RTC_SEC | RO | 0 | 7:0 Sekunden 0–59; 15:8=0 |
| 0x6411 | RTC_MIN | RO | 0 | 7:0 Minuten 0–59; 15:8=0 |
| 0x6412 | RTC_HOUR | RO | 0 | 7:0 Stunden 0–23; 15:8=0 |
| 0x6413 | RTC_DAY | RO | 1 | 7:0 Kalendertag 1–31, monatsabhängig |
| 0x6414 | RTC_MON | RO | 1 | 7:0 Monat 1–12; 15:8=0 |
| 0x6415 | RTC_YEAR | RO | 2026 | 15:0 Jahr 1–9999 |

Keine BCD-Kodierung, keine Schreibwirkung für Gastregister,
kein RTC-IRQ. Host-Zeit wird in zwei Mailbox-Registern
bereitgestellt: relativ zum **Host-Mailbox-Registerfenster**
Byteoffset 0x10 Stunde[23:16], Minute[15:8], Sekunde[7:0];
0x34 Jahr[31:16], Monat[15:8], Tag[7:0]. CMD 0x03 übernimmt
nur Uhrzeit, CMD 0x05 übernimmt gültige Uhrzeit und Datum
gleichzeitig; ein gültiges Update gewinnt gegen den
Sekundentick und setzt die Subsekundenphase zurück. Ein
ungültiges Update hat keinen Effekt (ein anstehender
normaler Tick findet trotzdem statt).
Quelle: [hps_mailbox.sv](../Hardware/hps_mailbox.sv) und
[rtc.sv](../Hardware/rtc.sv). Dies sind logische Offsets,
keine Anleitung für direkten physischen Zugriff auf den
DDR-geschützten Host.

Der Gast liest sechs einzelne Register. Ein Zeitwechsel
zwischen den Lesezugriffen kann eine widersprüchliche
Kombination erzeugen. Ein einfacher Treiber liest die
Sekunde, dann die übrigen Felder, dann erneut die Sekunde.
Bei Differenz beginnt er erneut. Das funktioniert, wenn
die Abtastung weniger als eine Minute dauert und kein
gleichzeitiges willkürliches Host-Update die Zeit zurückstellt.
Ein allgemein atomarer Snapshot braucht ein zusätzliches
Protokoll (etwa eine Versionsnummer oder Latch). Noch
nicht implementiert. Die Jack-Methode im Labor liest
nur die Sekunde; sie behauptet keine atomare Kalenderzeit.

**Übung:** 28.02.2000, 23:59:59 → 29.02.2000, 00:00:00.
28.02.2100, 23:59:59 → 01.03.2100, 00:00:00.
Prüfe beide Fälle in [tb_atlas_rtc.sv](../Hardware/tb_atlas_rtc.sv).
Im realen Computer müssen Taktgenauigkeit, Uhrzeitquelle und
Neustartverfahren separat abgenommen werden.

## 10.3 Timer

### 10.3.1 Historischer PIT und der 16-Bit-Countdown

Der [Intel 8253/8253-5 (Peripheral Design Handbook, 1979)](https://bitsavers.trailing-edge.com/components/intel/_dataBooks/1979_Intel_Peripheral_Design_Handbook.pdf#page=47)
enthielt drei unabhängige 16-Bit-Zähler mit mehreren Modi.
Der nachfolgende 8254/82C54 ergänzte Möglichkeiten des
Auslesens und höhere Taktfrequenzen; siehe
[Intels Funktionsübersicht](https://intel-vintage-developer.eu5.org/DESIGN/PERIPHRL/OVERVIEW/7178.HTM).
Solche PITs dienten im PC unter anderem der Systemzeit,
dem Speicherrefresh und dem Lautsprecher. Moderne SoCs
integrieren Timer und oft mehrere Zeitbasen. Atlas verwendet
vorerst den kleinsten periodischen Countdown, weder 8253-
Treiberkompatibilität noch mehrere Kanäle. Der Unterschied
zur RTC ist wesentlich: Der Timer misst Intervalle und
meldet Ablaufereignisse, nicht das Datum.

[Timer-RTL](../Hardware/timer.sv): Ein 16-Bit-Register CNT
wird bei Enable um 1 vermindert; bei Null wird RELOAD
übernommen. Der Comparator liefert das Ablaufereignis,
ein FF speichert das OVERFLOW-Bit. Ein zweiter FF-Block
im IRQ-Controller hält das Ereignis auch bei gesperrtem
Interrupt fest.

```text
                +--------+
RELOAD -------->|  MUX   |--> CNT-Register --> CNT-1 --+
                | Z==0?  |<----------------------------+
                +--------+      |
                                +--> (CNT==0) AND Enable
                                      |--> IRQ 2 event
                                      +--> OVERFLOW FF
```

| Adresse | Register | Zugriff | Reset | Bitfelder |
|---|---|---|---|---|
| 0x6420 | TMR_CNT | RO | 0xFFFF | 15:0 aktueller Zähler |
| 0x6421 | TMR_RELOAD | RW | 0xFFFF | 15:0 Reloadwert |
| 0x6422 | TMR_CTRL | RW | 0x0000 | Bit 0 Enable; Rest ignoriert/0 |
| 0x6423 | TMR_STATUS | RW1C | 0x0000 | Bit 0 Overflow; 1 schreiben löscht, Rest ignoriert/0 |

Wichtig: Ein RELOAD-Schreibzugriff lädt CNT nicht unmittelbar;
Enable friert den bestehenden Wert ein bzw. lässt ihn weiterzählen.
Die erste Phase nach Reset beginnt daher immer bei 65535.
Eine laufende Null-Phase lädt den vorher gültigen RELOAD-Wert
(selbst bei gleichzeitigem RELOAD-Schreiben). Danach beträgt
die Periode (RELOAD+1)/50 MHz. Beispiel 49.999 → 50.000 Takte
→ 1 ms; der erste Ablauf aus dem Reset dauert 65.536 Takte
→ 1,31072 ms. Der größte Reload entspricht ebenfalls nur
1,31072 ms, für eine Sekunde braucht der Treiber beispielsweise
1000 Perioden der 1-ms-Einstellung. Er darf ein Pending-Bit
nicht als verlustfreien Ereigniszähler missverstehen: Mehrere
Abläufe werden zusammengefasst. Ein zu spät bedienter Tick
lässt sich nicht allein aus dem Overflow-Bit rekonstruieren.
Das Ablaufereignis entsteht bei Enable und CNT=0 für jede
Periode auch bei schon gesetztem Overflow. Ablauf und W1C
in derselben Flanke: Ablauf gewinnt.

```text
RELOAD=3 (eingeschwungener Zustand):
Flanke   0    1    2    3    4    5
CNT      3    2    1    0    3    2
Event                       ^   (beim Übergang 0 → 3)
```

**Labor:** [timer_poll_once.asm](labs/timer_poll_once.asm)
setzt RELOAD=49.999 über die 16-Bit-Konstante ~15536,
aktiviert den Timer, wartet auf Overflow, deaktiviert ihn
und löscht das Flag. Warum nicht `@49999`? Ein A-Befehl
enthält nur 15 Bits. `@15536; D=A; D=!D` erzeugt 49999.
Das Experiment erwartet einen vorherigen Reset und exklusiven
Zugriff auf den Timer. Die IRQ-Maske bleibt im Reset aus.
[PeripheralProbe.jack](labs/PeripheralProbe.jack) zeigt
dieselbe 16-Bit-Konstante mit dem Jack-Komplementoperator
`~`. Ein nativer Zeitscheduler ist spätere OS-Arbeit.

## 10.4 Eingabegeräte: Tastatur, Maus und Gamepad

### 10.4.1 Vom Kontakt zur Gastadresse

Bei einer klassischen Computertastatur wird eine Matrix
von Schaltern zeilenweise abgetastet; ein Controller
entprellt und kodiert die Taste. Der PC AT hatte dafür
einen eigenen Tastaturcontroller und serielle Tastaturkommunikation
(siehe [IBM PC AT Technical Reference](https://bitsavers.trailing-edge.com/pdf/ibm/pc/at/6139362_PC_AT_Technical_Reference_Sep85.pdf)).
Mechanische Mäuse lieferten Achsbewegungen, spätere
serielle bzw. PS/2-Mäuse kodierte Bewegungsdaten. USB HID
vereinheitlicht Gerätebeschreibungen und Reports; die
[USB-IF HID-Spezifikation 1.11](https://www.usb.org/sites/default/files/hid1_11.pdf)
definiert sogar Bootprotokolle für Tastatur und Maus.
Ein USB-Interrupttransfer ist dabei nicht automatisch
ein Interrupt für die Hack+-CPU.

Atlas verwendet den HPS-USB-Controller und Linux-Treiber.
Der FPGA braucht weder USB-Stack noch Tastaturmatrix-
Scanner. [input_daemon.c](../Software/tools/input_daemon.c)
liest Linux-evdev-Ereignisse (siehe
[Kernel-Dokumentation](https://docs.kernel.org/input/event-codes.html))
und übersetzt sie in einfache Gastzustände. Beim Start
klassifiziert er Geräte anhand ihrer Fähigkeiten. Der
Stage-A-Pfad unterstützt nur Tastatur, der erweiterte
Pfad auch Maus und Gamepad. Der Gast hat keine direkte
USB- oder Linux-API.

```mermaid
flowchart LR
    K["USB-Tastatur / Maus / Pad"] --> H["HPS USB-Host / Linux"]
    H --> E["evdev: EV_KEY / EV_REL / EV_ABS"]
    E --> D["input_daemon: Tastencode, Position, Bitmasken"]
    D --> B["Host-Mailbox, 32-Bit Byteoffsets"]
    B --> FF["16-Bit Register im FPGA"]
    FF --> AM["Gast-Wortadressdecoder"]
    AM --> CPU["Hack+ CPU liest M"]
```

Die Legacy-Stage-A- und Extended-Bridgelayouts sind
unterschiedlich. Der Daemon verlangt explizite Moduswahl;
das ist noch kein vollständiger Identitäts- und
DDR-Sicherheitsnachweis. Die aktuelle R2-DDR-Diagnose
ist kein startbereites Eingabegeräte-System. Ein neuer
Full-Boot-Hostdienst muss nach gültigem Timing/Fit und
sicherer Guest-Identifizierung integriert werden. Keine
direkte Bridge-Programmierung anhand dieser Lernbeispiele.

### 10.4.2 Vollständige Gastregister

| Adresse | Register | Zugriff | Reset | Inhalt |
|---|---|---|---|---|
| 0x6000 | KBD | RO | 0x0000 | 16-Bit Tastencode, 0=keine Taste; Classic und Plus |
| 0x6440 | MOUSE_X | RO | 256 | 16-Bit X, Daemon begrenzt auf 0…511 |
| 0x6441 | MOUSE_Y | RO | 128 | 16-Bit Y, Daemon begrenzt auf 0…255 |
| 0x6442 | MOUSE_BTN | RO | 0x0000 | 0 links, 1 rechts, 2 Mitte, 3 Touch; 15 verbunden |
| 0x6460 | PAD_BTN | RO | 0x0000 | 16-Bit Tastenmaske, siehe unten |
| 0x6461 | PAD_LEFT | RO | 0x8080 | 7:0 X, 15:8 Y |
| 0x6462 | PAD_RIGHT | RO | 0x8080 | 7:0 X, 15:8 Y |
| 0x6463 | PAD_TRG | RO | 0x0000 | 7:0 linker, 15:8 rechter Trigger |

Es gibt **kein** separates Verbunden-Bit in PAD_TRG:
Bit 15 gehört zum rechten Trigger. Der Daemon setzt
PAD_BTN Bit 15. MOUSE_BTN Bits 14:4 sind von der
Daemon-Konvention ungenutzt; die Mailbox selbst maskiert
die Hostdaten nicht. Die Eingangswerte sind registerweise
Zustandsspeicher, keine Ereignis-FIFOs, kein atomarer
Mehrwort-Snapshot. Alle sind lesend nebenwirkungsfrei;
Gastschreiben bewirkt keine Zustandsänderung.
Quelle: [hack_ram.sv](../Hardware/hack_ram.sv),
[atlas16_top.sv](../Hardware/atlas16_top.sv),
[hps_mailbox.sv](../Hardware/hps_mailbox.sv).
Die Eingabegeräte sind **keine** der acht IRQ-Quellen;
Polling bleibt erforderlich. Weitere Treiberabstraktion
und Chunk-/Ereignisprotokolle sind Zukunftsarbeit.

### 10.4.3 Tastatur: Zeichen sind keine Scancodes

Linux KEY_A ist ein Tastensymbol, nicht der ASCII-Wert
des Buchstabens. Der Daemon ordnet es abhängig von Shift
und Capslock zu. Das aktuelle Layout verwendet US-
ASCII-Zuordnung, keine deutsche oder Unicode-Tastatur.
Bei mehreren Tasten wird die zuletzt gedrückte erkannte
Taste angezeigt; beim Loslassen die zuvor gehaltene,
wenn vorhanden. Autorepeat (evdev-Wert 2) ändert die
Reihenfolge nicht. Bei SYN_DROPPED wird der gehaltene
Zustand geleert; eine komplette evdev-Resynchronisation
und robustes Hotplug-Verhalten bleiben offen. Ein
Gastprogramm kann daher kurze Tastendrücke zwischen zwei
Polls verpassen; es braucht für Texte eine Zustandsmaschine
mit Press/Release und gegebenenfalls Software-Repeat.

| Code | Taste | Code | Taste |
|---|---|---|---|
| 9 | Tab | 135 | Ende |
| 128 | Enter | 136 | Page Up |
| 129 | Backspace | 137 | Page Down |
| 130 | Links | 138 | Insert |
| 131 | Hoch | 139 | Delete |
| 132 | Rechts | 140 | Escape |
| 133 | Runter | 141–152 | F1–F12 |
| 134 | Home | 32–126 | Druckbares ASCII |

```asm
(WAIT_KEY)
    @KBD
    D=M
    @WAIT_KEY
    D;JEQ
    @R2
    M=D
```

Dieses Fragment speichert einen Zeichenwert in R2; die
Jack-Entsprechung ist `Keyboard.keyPressed()` in der
ursprünglichen Nand2Tetris-Bibliothek oder Memory.peek(24576)
im Lehrmodell. Das ist keine neue AtlasOS-Systemcallnummer.

### 10.4.4 Maus und Gamepad: Bitfelder richtig lesen

Die Maus akkumuliert REL_X/REL_Y und begrenzt die Position.
Start 256,128; +300,-150 wird zu 511,0. Der Daemon hat
gegenwärtig kein robustes Absteck-/Wiederanschlussprotokoll;
das Verbunden-Bit ist ein Zustandsindikator, kein
garantierter Lebensnachweis. Bei Analogachsen normalisiert
er mit (value-min)*255/(max-min), bei ungültigem Bereich
auf 128. Die Rechnung setzt normal gültige Achsbereiche
voraus; durch tatsächliche Geräte erst zu validieren,
keine universelle Kalibrierung.

| Bit | PAD_BTN | Bit | PAD_BTN |
|---|---|---|---|
| 0 | A | 8 | DPad hoch |
| 1 | B | 9 | DPad runter |
| 2 | X | 10 | DPad links |
| 3 | Y | 11 | DPad rechts |
| 4 | LB | 12 | Stick links drücken |
| 5 | RB | 13 | Stick rechts drücken |
| 6 | Start | 14 | Mode/Xbox |
| 7 | Back | 15 | Verbunden |

Der Daemon verarbeitet die DPad-Achsen getrennt: eine
vertikale und eine horizontale Richtung können gleichzeitig
gesetzt sein. Für Pong kann man Bit 8 mit 256 maskieren.
Für das High-Byte der Analogachse benötigt Hack keine
Division, sofern nur ein Bereichstest gefragt ist:
Bei Y<64 gilt auch (PAD_LEFT & 0xC000)==0. Die Konstante
0xC000 erhält man als NOT 0x3FFF (Hack hat keine
Shift-Instruktion und kein 16-Bit-`@49152`). Ein ganzer
Y-Wert erfordert eine Softwareextraktion. X ist direkt
mit 0x00FF isolierbar. Der Jack-Ausdruck für Y<64
lautet `(Memory.peek(25697) & (~16383)) = 0`.
Einzelne Register können sich zwischen Lesezugriffen ändern.

**Übung:** PAD_BTN = 0x8101 bedeutet verbunden, DPad hoch
und A gedrückt. PAD_TRG = 0xFF00 bedeutet rechter Trigger
255, linker 0, unabhängig vom Verbindungszustand.
Ein negativer 16-Bit-Jack-Wert ist daher kein Fehler; der
Treiber muss das betreffende Bit maskieren.

## 10.5 Controller, Interrupt und Betriebssystem

Die acht Quellen sowie den präzisen Eintritt und Rücksprung
behandelt [Kapitel 16.4](#164-der-präzise-interrupt).
Ein Terminal braucht eine Bytewarteschlange, ein Treiber
für die RTC konsistente Snapshots, ein Timer eine
nachgewiesen verlustfreie oder tolerante Zeitbasis und
die Eingabegeräte eine zustandsbasierte Ereignisübersetzung.
Die zukünftige AtlasOS-Treiberbibliothek soll diese
Eigenschaften für Assembly, Jack, Atlas BASIC und C
einheitlich kapseln. Keine noch nicht existierenden
BASIC-/C-Systemfunktionen im Buch als ausführbare Befehle
ausgeben. Die vorhandenen Jack-Programme werden auf dem
Host zu VM übersetzt; eine vollständige native OS-Bibliothek,
Linker-/Runtime-Unterstützung und ABI-Abnahme stehen aus.

**Entwicklungstagebuch:** Beim Kompilieren der Jack-Beispiele
fiel ein Fehler im vorhandenen Host-Compiler auf. In einem
Ausdruck wie `Memory.peek(25601)` hatte Lookahead den
aktuellen Token bereits auf den Punkt verschoben. Der
Compiler verwendete ihn fälschlich als Klassennamen und
gab `call ..peek 1` aus. Ein Aufruf über eine Objektvariable
verlor zudem den impliziten Objektparameter. Die Korrektur
in [CompilationEngine.java](../Software/atlas16/src/main/java/br/com/natalnetwork/atlas16/jack/CompilationEngine.java)
reicht den **vor** dem Lookahead gespeicherten Bezeichner an
die gemeinsame Aufrufroutine. Die Regression prüft das
vollständige VM-Listing einschließlich verschachtelter,
qualifizierter, Objekt- und impliziter Methodenaufrufe.
Die 68 VM-Zeilen stimmen jetzt mit der erwarteten
Stackkonvention überein; das ist keine Ausführung der
nativen Jack-Laufzeit. Der frühere reine do-Aufruf-Test
aus Kapitel 9 läuft weiterhin.

**Reproduzierbares Labor:**
`python3 Doc/labs/check_peripheral_examples.py --jack`
prüft die Assembly-Ausgaben in einer expliziten MMIO-Fixture
und die Jack-VM-Kompilation. Physische Hardware, echte
UART-Pegel und laufendes DDR werden dabei nicht berührt.
Tatsächliche RTL-Prüfungen sind
[tb_atlas_uart.sv](../Hardware/tb_atlas_uart.sv),
[tb_atlas_uart_top.sv](../Hardware/tb_atlas_uart_top.sv),
[tb_atlas_rtc.sv](../Hardware/tb_atlas_rtc.sv),
[tb_atlas_rtc_top.sv](../Hardware/tb_atlas_rtc_top.sv),
[tb_irq_device_events.sv](../Hardware/tb_irq_device_events.sv)
und [tb_hps_keyboard.sv](../Hardware/tb_hps_keyboard.sv).
Der Host-Test [test_input_daemon.py](../Tools/test_input_daemon.py)
prüft Stage-A-ABI und Tastaturübersetzung, nicht jede
physische USB-Gerätekombination.

---

# 11 HPS-Bridge und Bootprozess

## 11.1 Zwei Rechner auf einem Chip

Frühe Mikrocomputer hatten einen Prozessor, separate Speicherchips,
einen Adress-/Datenbus und mehrere Schnittstellen-ICs. Ein System-on-Chip
vereint viele dieser Funktionen auf einem Chip. Im Cyclone V SE des
DE10-Nano sind zwei Rechnerwelten verbunden: der fest verdrahtete
ARM Cortex-A9 HPS (Hard Processor System) mit DDR-Controller und
Peripherie und die rekonfigurierbare FPGA-Fabric. Der ARM führt Linux
aus, nicht die Hack-Instruktionen. Mit dieser Wahl sparen wir separate
SD-, USB- und Ethernet-Controller in der kleinen 16-Bit-CPU, ohne
deren Architektur gegen einen ARM-Emulator auszutauschen.

Altera beschreibt drei allgemeine Brücken in
[Kapitel 9 des Cyclone-V-HPS-Handbuchs](https://docs.altera.com/r/docs/683126/21.2/cyclone-v-hard-processor-system-technical-reference-manual/hps-fpga-bridges-block-diagram-and-system-integration).
Die regulären HPS-to-FPGA-/FPGA-to-HPS-Brücken sind in der
Datenbreite konfigurierbar, die Lightweight-Brücke besitzt einen
festen 32-Bit-Anschluss für Register (siehe
[Altera AN 796](https://docs.altera.com/r/docs/683360/18.0/an-796-cyclone-v-and-arria-v-soc-device-design-guidelines/lightweight-hps-to-fpga-bridge)).
Atlas benutzt die Lightweight-Brücke für Steuerung; der breite
DDR-Datenpfad geht separat zur HPS-SDRAM-Schnittstelle
(siehe Kapitel 6). Eine Brücke ist kein unbeschränkter gemeinsamer
RAM. Adressbereiche, Richtung, Breite, Reset und Zugriffsrechte
gehören zur Schnittstellenspezifikation.

```mermaid
flowchart LR
    subgraph H["HPS (ARM)"]
      L["Linux / geprüfter Hostdienst"]
      B["Boot-ROM → SPL → U-Boot"]
      HDDR["DDR-Controller + 1 GiB DDR3"]
      SD["SD und USB / Ethernet"]
      L --> SD
    end
    subgraph F["FPGA"]
      A["32-Bit Avalon-Agent"] --> M["HPS-Mailbox"]
      M --> R["16-Bit Instruktions-ROM"]
      R --> C["Hack+-CPU / AtlasOS"]
      M <--> S["Sektor-Mailbox / 512-Byte Puffer"]
      C <--> S
      C --> G["Arbiter / 256-Bit Line-Backend / Guard"]
    end
    L -->|"LW AXI → Avalon"| A
    B -->|"FPGA-Konfiguration"| A
    G -->|"FPGA-to-SDRAM, nur reserviertes Fenster"| HDDR
```

| Adressraum | Einheit | Beispiel |
|---|---|---|
| Hack+ Gast | 16-Bit-Wörter, 15-Bit Adresse | 0x6481 = STORAGE_STATUS |
| HPS Mailbox | 32-Bit-Wörter, 5-Bit Registeroffset | Offset 0x11 = relative Byteposition 0x44 |
| DDR | physische Bytes / 32-Byte-Lines | Gast-Wortadresse wird vom Backend umgerechnet |

Die erweiterte Mailbox umfasst 32 Wörter, also 128 Bytes.
Der alte Stage-A-Loader hat ein anderes Fenster (16 Bytes).
Der Kandidat für die erweiterte Apertur liegt im Projekt bei
LW-Offset 0x9000; der [Map-Entwurf](../Spec/hps_extended_aperture.json)
ist die historische Source-Phase, kein Nachweis eines live
geladenen Bitstreams. Ein tatsächlich erzeugtes Qsys-Interface
und physische Boardprüfung sind eigene Nachweise. Keine der
folgenden Tabellen autorisiert direkte /dev/mem-Zugriffe:
Sie sind Schnittstellenreferenz für Offline-Modelle und spätere
geprüfte Dienste. Das physisch geprüfte DDR1-Diagnoseprofil
hat andere Registersemantik als ATD1/Vollsystem.

## 11.2 Von AXI zu einem einzigen Registerimpuls

Platform Designer passt AXI an Avalon-MM an. Der
[Agent](../Hardware/hps_extended/atlas_hps_avalon_agent.sv)
verarbeitet einen nicht gebursteten Befehl gleichzeitig.
Er besteht aus Adress-/Daten-/Bytemaskenregistern, einem
Zustandsregister IDLE/EXEC/RESP, Decoder, MUX und
Antwortregistern. Die Signale sind in der
[Avalon-MM-Spezifikation](https://docs.altera.com/r/docs/683091/22.3/avalon-interface-specifications/avalon-memory-mapped-interface-signal-roles)
definiert. Ein Master darf eine neue Anfrage bei
waitrequest=1 noch nicht als übernommen betrachten.
Der Agent erzeugt pro akzeptiertem Zugriff genau einen
rohen Lese- oder Schreibimpuls.

```text
Kante / Zustand      0 IDLE       1 EXEC        2 RESP     3 IDLE
avs_waitrequest      0             1             1            0
Adresse/Daten        übernehmen    gespeicherte  gespeicherte
mailbox_write                      genau 1
writeresponsevalid                               1
```

Byteenable 1111 führt einen 32-Bit-Schreibzugriff aus;
0000 wird an einem gemappten Port als erfolgreicher No-op
behandelt, jede andere Schreibmaske wird abgelehnt,
ebenso gleichzeitiges read/write. Nicht gemappte Offsets
liefern DECERR, fehlerhafte Zugriffe SLVERR, normale OKAY.
Die Identitätsregister sind lesend; Reset annulliert den
noch nicht ausgeführten Befehl, es gibt keine automatische
Wiederholung. Eine bereits ausgeführte Schreibwirkung
kann ein Reset natürlich nicht rückgängig machen.

## 11.3 Vollständige rohe HPS-Mailbox (Basisprofil)

[hps_mailbox.sv](../Hardware/hps_mailbox.sv) stellt die
folgenden Register im Core bereit. Host-Wortoffset w entspricht
relativem Byteoffset 4w. Die in Kapitel 10 beschriebenen
Gastregister sind andere Adressen. Bitfelder oberhalb der
angegebenen Breite lesen 0 und bleiben bei Schreibzugriffen
wirkungslos, soweit kein Schutzprofil das Wort interpretiert.

| Wortoffset | Byteoffset | Register | Zugriff / Reset / Inhalt |
|---|---|---|---|
| 0x00 | 0x00 | MB_CMD | RW, 0; Low Byte, Kommandopuls |
| 0x01 | 0x04 | MB_STATUS | RO; Bit0 ACK (Reset 0), Bit1 CPU-Hold (Reset laut Profil), Rest 0 |
| 0x02 | 0x08 | MB_ADDR | RW, 0; Bits14:0 ROM-Wortadresse |
| 0x03 | 0x0C | MB_DATA | RW, 0; Bits15:0 Instruktionswort |
| 0x04 | 0x10 | MB_RTC | RW, 0; Std[23:16], Min[15:8], Sek[7:0] |
| 0x05 | 0x14 | KBD_KEY | RW, 0; Tastencode[15:0] |
| 0x06 | 0x18 | MOUSE_X | RW, 256 |
| 0x07 | 0x1C | MOUSE_Y | RW, 128 |
| 0x08 | 0x20 | MOUSE_BTN | RW, 0; Kapitel 10.4 |
| 0x09 | 0x24 | PAD_BTN | RW, 0; Bit15 verbunden |
| 0x0A | 0x28 | PAD_LEFT | RW, 0x8080; Y:X |
| 0x0B | 0x2C | PAD_RIGHT | RW, 0x8080; Y:X |
| 0x0C | 0x30 | PAD_TRG | RW, 0; RT:LT (kein Verbunden-Bit) |
| 0x0D | 0x34 | MB_RTC_DATE | RW, 0x07EA0101; Jahr[31:16], Monat[15:8], Tag[7:0] |
| 0x0E–0x0F | 0x38–0x3C | reserviert | kein Zugriff im Agent |
| 0x10–0x1A | 0x40–0x68 | Sektortransport | siehe 11.5 |
| 0x1B–0x1D | 0x6C–0x74 | reserviert | DECERR |
| 0x1E | 0x78 | ABI | RO, 0x00010000 |
| 0x1F | 0x7C | ID | RO, 0x41543136 (AT16) |

MB_CMD ist nur kurz sichtbar, nicht ein dauerhafter
Kommandospeicher. ACK ist eine historische Quittung,
kein umlaufender Transaktionszähler und kein Nachweis,
dass ein ROM-Inhalt wirklich geschrieben wurde.

| Low Byte | Bedeutung |
|---|---|
| 0 | NONE |
| 1 | RESET, ein Systemtaktimpuls, löst Hold nicht |
| 2 | LOAD_ROM, ein Schreibimpuls mit gespeicherter Adresse/Daten |
| 3 | RTC_UPDATE (nur Uhrzeit) |
| 4 | HALT, persistenter Loader-Reset-Hold |
| 5 | RTC_DATETIME (Datum und Uhrzeit atomar, wenn gültig) |
| 6 | RUN, Hold freigeben |

Diese Werte sind nicht mit 32-Bit-Schutzkommandos des
DDR-Controllers zu verwechseln. Früher war HALT nur ein
kurzer Impuls; zwischen zwei ROM-Schreibzugriffen konnte
die CPU bereits anlaufen. Die Korrektur speichert den
Hold in einem Flipflop. Bei LOAD_ROM werden Adresse und
Daten an der Kommandoflanke übernommen. Nachfolgendes
Staging kann nicht den bereits ausgelösten ROM-Write ändern.

Der [C-Loader](../Software/tools/atlas_hps_loader.c) prüft
Bridge-Identität, setzt Hold, liest den Status, lädt alle
Wörter im geprüften Bereich 0…32767 und sendet RUN nur bei
explizitem Start nach vollständig erfolgreichem Transfer.
Readback der Stagingregister ist noch kein RAM/ROM-Readback.
Bei unterbrochenem Transfer bleibt die CPU gehalten; bei
unklarem RUN-Ergebnis gibt es keinen blinden Wiederholungsversuch.
Diese Routine hat einen abstrakten Bus-Callback; sie ist
kein eigenständiger physischer Zugriff.

## 11.4 Vom Einschalten bis zum AtlasOS-ROM

Das HPS-Boot-ROM ist nicht das Hack-Instruktions-ROM.
SPL (Secondary Program Loader) initialisiert unter anderem
DRAM und lädt die umfangreichere U-Boot-Stufe
(vgl. [U-Boot Bootphasen](https://docs.u-boot.org/en/v2024.10/usage/spl_boot.html)).
Beim tatsächlichen Diagnose-Boot las U-Boot die FPGA-
Konfiguration von menu.rbf und den Linux-Kernel mit
Device Tree von der getrennten Atlas16-Startkarte.
Der Cyclone-V-Konfigurationsport erwartet in der gewählten
MSEL-Einstellung komprimiertes FPP×32-Format.
Die SOF-Datei ist ein Quartus-Programmierartefakt,
die RBF-Datei der konvertierte Konfigurationsdatenstrom;
beide sind keine ELF-Programme.

Das freigegebene Diagnoseprofil verwendet ein exklusiv
reserviertes Fenster von 128 MiB im HPS-DDR (physische
Bytes 0x30000000…0x37FFFFFF). Es ist kein Linux-Heap.
Software muss für jede neue FPGA-Datei und Bootinstanz
die tatsächliche exklusive Reservierung (no-map und
korrekter Besitzer), Speicher-/Bridgezustände und
Identität nachweisen. Nur Hardwaregrenzen zu prüfen
beweist nicht, dass Linux diesen Speicher nicht belegt.

```mermaid
sequenceDiagram
    participant H as HPS Boot-ROM/SPL/U-Boot
    participant L as Linux/Hostdienst
    participant G as FPGA Guard
    participant C as Hack+ CPU
    H->>H: DDR initialisieren, komprimierte FPGA-Konfiguration laden
    H->>L: Kernel und Device Tree starten
    L->>L: Boot-Identität, RBF, Reservierung und Bridge prüfen
    L->>G: Nur lesende ATD1-Identitätsprüfung (Vollprofil)
    Note over L,G: Erst nach vollständiger Freigabe und geprüftem Timing
    L->>G: ARM für reserviertes Fenster
    G-->>L: Guard aktiv, Client weiter gehalten
    L->>G: START, Loader-Hold bleibt aktiv
    L->>C: Vollständiges festes ROM laden, Hold prüfen
    L->>C: RUN
    C->>C: AtlasOS Bootstrap
    L->>G: REVOKE, beide Pfade drain
    G-->>L: Guard quiescent und Client drained
```

Die [Schutzsteuerung](../Hardware/atlas_ddr_host_control.sv)
enthält vier Zustände: DISABLED, ARMING, ACTIVE, DRAIN.
Sie interpretiert nur exakte 32-Bit-Schutzkommandos vor
dem Legacy-Mailboxdecoder. ARM akzeptiert nur einen
ausgerichteten, vollständig innerhalb 1 GiB liegenden
128-MiB-Bereich, speichert die 32-Byte-Linebasis und fordert
Guard-Aktivierung an. START lässt nur bei aktivem Guard
und drain den Client zu; der gesonderte CPU-Loader-Hold
bleibt bestehen. REVOKE setzt Client-Hold und drain-Anforderung,
wartet auf beide unabhängigen Bestätigungen. Ein Timeout allein
gibt den Speicher nicht frei. Peer-Reset entzieht die Autorität.
In Wort 1 reserviert die Schutzsteuerung den oberen Halbraum:
[31:24]=0xD3, Bits 23…16 sind nacheinander staged byte base,
Übergang aktiv, Client-Hold, reject, verified, client-drained,
guard-quiescent und active-enabled. Das verified-Bit ist
Hardwarezustand der Fähigkeit, kein Beweis der Linux-Reservierung.
Im gehaltenen Vollprofil zeigt Wort 0 ATD1 und Wort 11 die
akzeptierte Linebasis. Nach Release ist die obere 24-Bit-Kennung
ATD erhalten, das Low Byte trägt den Legacy-Befehl. Die Diagnose
DDR1 ist ein anderes Gerät mit eigenen Statuszählwerten.

Die [Boot-/DDR-Spezifikation](HPS_DDR_BACKEND.md) dokumentiert
die gekapselten Hostprogramme, Compile-Time-RBF-Hash und ROM-
Identität. Der physische DDR-Diagnosetest schrieb und verifizierte
vier Muster über 67.108.864 Gastwörter: 268.435.456 Schreib- und
ebenso viele Lesewortvergleiche, null Fehler, erfolgreiche
Revocation bei weiterhin reserviertem Linux-Fenster.
Das ist nicht der Vollsystem-Bootnachweis. Der Full-Fitter hat zwar
das Zielgerät belegt (9.410 von 41.910 ALMs), aber der Setup-Slack
ist noch negativ. Deshalb wird diese vollständige AtlasOS-ROM
noch nicht auf dem Full-Fit-Bitstream gestartet. Siehe Kapitel 19.

## 11.5 Laufwerke, Sektoren und der Sektorcontroller

### 11.5.1 Vom Lochkartenstapel zur SD-Karte

Lochkarten und Magnetbänder sind für sequentielle Abläufe
geeignet; 1956 brachte der [IBM 305 RAMAC](https://www.ibm.com/history/ramac)
direkten Zugriff auf magnetisch gespeicherte Datensätze in
einen Geschäftscomputer. Die [IBM-Diskette](https://www.ibm.com/history/floppy-disk)
entstand als austauschbarer Datenträger und entwickelte sich
von 8 Zoll über 5¼ zu 3½ Zoll. In den Mikrocomputern der späten
1970er/1980er übernimmt ein FDC (Floppy Disk Controller) die
Abläufe zwischen CPU/DMA und Magnetkopf. Der
[NEC µPD765A/B](https://hxc2001.com/download/datasheet/floppy/thirdparty/FDC/NEC/UPD765_Datasheet_OCRed.pdf)
verarbeitet beispielsweise FM/MFM-Kodierung, Sektoren und
Statusphasen. Der IBM PC koppelte FDC, DMA und Interrupt an den
Systembus: Motor, Kopfposition, Aufzeichnung, CRC und Sektorgrenzen
waren eigene Hardware-/Treiberaufgaben. Spätere Festplatten
verlagerten die Mechanik und viele Details in den integrierten
Laufwerkscontroller (ATA, später SATA), Flash-SD/SSD wiederum
speichern ohne beweglichen Kopf. Die Betriebssystemabstraktion
eines nummerierten Blocks (LBA, Logical Block Address) bleibt nützlich.

Bei Atlas ist der HPS Eigentümer des SD-Controllers. Wir emulieren
weder µPD765 noch WD1772 noch CHS (Zylinder/Kopf/Sektor), sondern
bieten eine kleine logische Sektorschnittstelle für 512-Byte-Blöcke.
Die mechanische bzw. Flash-Physik wird vom Host verarbeitet;
die Gast-CPU bestimmt eigenständig, welcher Block angefordert
wird und wie die Daten als Dateisystem interpretiert werden.

### 11.5.2 Ein Sektor, zwei Besitzer

[atlas_sector_transport.sv](../Hardware/atlas_sector_transport.sv)
enthält ein 256×16-Bit SRAM (4096 Bit), zwei je 256-Bit-
Besuchsbitmasken und eine Zustandsmaschine. Die Bitmasken beweisen,
dass jeder Index mindestens einmal übertragen wurde, nicht nur,
dass insgesamt 256 Zugriffe erfolgt sind. Ein gemeinsamer
Adress-/Daten-MUX vor dem synchronen RAM erlaubt entweder den Host
oder die CPU, niemals gleichzeitige Zugriffe. Damit sieht der
Synthesizer einen einfachen Speicherport statt unnötiger paralleler
Registerbaugruppen. Der physische Nutzen dieser Änderung wird erst
beim neuen Fit bestimmt.

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> STAGE: PREP
    STAGE --> QUEUED: WRITE / alle 256 Wörter
    IDLE --> QUEUED: READ
    STAGE --> QUEUED: READ
    QUEUED --> CLAIMED: HPS passendes Session / ID
    CLAIMED --> DONE: SUCCESS + alle Indexe
    QUEUED --> FAIL: CANCEL
    CLAIMED --> FAIL: Fehler/CANCEL/Teiltransfer
    IDLE --> FAIL: nicht armed
    STAGE --> FAIL: unvollständiges WRITE
    DONE --> IDLE: ACK
    FAIL --> IDLE: ACK
    STAGE --> IDLE: ACK
```

Die CPU stellt LBA und Kommando bereit. READ lässt den HPS
schreiben, WRITE den HPS lesen. Der angeforderte Sektor, Richtung,
nichtnullige Session und monotoner Request-ID werden eingefroren.
Erst nach Host-CLAIM darf der HPS Daten übertragen. Ein veraltetes
Token ist nicht berechtigt. Die CPU sieht den READ-Puffer nur nach
bestätigtem vollständigem SUCCESS. Vor jedem Lesezugriff muss
INDEX geschrieben und read-valid abgewartet werden; DATA-Lesen
hat keine Nebenwirkung. Keine implizite Adressfortschaltung.
CANCEL hat Vorrang vor einem gleichzeitigen Hostabschluss.
Bei bereits beanspruchtem WRITE kann die Medienoperation
stattgefunden haben; Ergebnis „unsicher“, nicht automatisch
wiederholen. Kein Sektor-IRQ im aktuellen Acht-Quellen-Controller;
Polling/Timeout im nativen HAL (Kapitel 17).

### 11.5.3 Vollständige Gastregister

| Adresse | Register | Zugriff | Reset | Inhalt |
|---|---|---|---|---|
| 0x6480 | STORAGE_CMD | WO | 0 | 0 ACK, 1 PREP, 2 READ, 3 WRITE, 4 CANCEL, 5 Reject löschen |
| 0x6481 | STORAGE_STATUS | RO | 0 | Flags unten |
| 0x6482 | STORAGE_LBA_LO | RW | 0 | LBA Bits15:0 |
| 0x6483 | STORAGE_LBA_HI | RW | 0 | LBA Bits31:16 |
| 0x6484 | STORAGE_INDEX | RW | 0 | 7:0 Index, obere Bits müssen 0 sein |
| 0x6485 | STORAGE_DATA | RW | 0 | 16-Bit Wort; Lesen nur gültig nach INDEX/READ_VALID |
| 0x6486 | STORAGE_ERROR | RO | 0 | 7:0 Transportfehler, 15:8 Hostfehler |

| STATUS-Bit | Bedeutung |
|---:|---|
| 0 | armed (frische Host-Session eingerichtet) |
| 1 | busy (QUEUED oder CLAIMED) |
| 2 | done (terminaler Zustand, auch Fehler) |
| 3 | error |
| 4 | READ-Puffer gültig |
| 5 | alle CPU-Stagingwörter geschrieben |
| 6 | sticky rejected, ACK oder Befehl 5 löscht |
| 7 | indexiertes CPU-Lesewort gültig |
| 15:8 | 0 |

Transportfehler: 1 nicht armed, 2 unvollständiges CPU-Staging,
3 Host meldet Fehler, 4 unvollständiger Hosttransfer, 5 Abbruch,
6 ungewisser bereits beanspruchter WRITE, 7 ID-Raum erschöpft;
0 kein Fehler. ACK nach Abschluss setzt Transportzustand und
Fehler zurück. LBA/INDEX-Schreiben während busy wird abgelehnt.
READ/WRITE sind Hardwarefähigkeiten, nicht bereits schreibende
AtlasOS-Dateisystemfunktionen.

### 11.5.4 Komplementäre Hostregister

| HPS-Wort | Byteoffset | Zugriff | Inhalt |
|---|---|---|---|
| 0x10 | 0x40 | RO | STATE: 0 req_valid, 1 req_write&&busy, 2 busy, 3 done, 4 error, 5 armed, 6 buffer_valid, 7 staged |
| 0x11 | 0x44 | RO | Request-Session |
| 0x12 | 0x48 | RO | Request-ID |
| 0x13 | 0x4C | RO | Request-LBA |
| 0x14 | 0x50 | RW | Host-Session shadow (32 Bit) |
| 0x15 | 0x54 | RW | Host-ID shadow (32 Bit) |
| 0x16 | 0x58 | WO | ACTION: 0 ARM, 1 CLAIM, 2 SUCCESS, 3 ERROR + Code[15:8], 4 Reject löschen |
| 0x17 | 0x5C | RW | INDEX [7:0] |
| 0x18 | 0x60 | RW | DATA [15:0] |
| 0x19 | 0x64 | RO | STATUS: Bit0 read-valid, Bit1 rejected |
| 0x1A | 0x68 | RO | ERROR[15:0] wie Gast |

Alle Resetwerte hier 0; reservierte höhere Bits lesen 0.
Neue Index-/Action-/Token-Schreibvorgänge invalidieren den
gehaltenen Lesezustand. Der Host muss Session/ID bei jeder
Operation prüfen. Der [C-Sektordienst](../Software/tools/atlas_sector_service.c)
benutzt eine explizit geöffnete reguläre Image-Datei, keinen
beliebigen Rohdatenträger. Die
[Image-Schicht](../Software/tools/atlas_disk_image.c) prüft
Dateityp, Sektorgröße, LBA-Grenze, hält kooperative Dateisperren,
puffert kurze Reads nach und meldet Writes nur nach vollständigem
Transfer und fdatasync. Bei ungewisser Medienmutation vergiftet
sie den Handle. Raw-Geräte, Symlinks und FIFOs werden nicht als
Diskimage geöffnet. AtlasOS verwendet vorerst nur Read-only.
Keine Verbindung zu einem realen Datenträger ohne geprüfte Boot-Freigabe.

### 11.5.5 Vom Hardwaretreiber zum Aufruf

Die folgenden Schritte sind nur ein abstrakter Sektor-Trace,
kein Skript für physische MMIO:

```text
Gast:  prüfe armed && nicht busy; LBA=0; CMD READ
Host:  lies req_valid, Session, ID, LBA; CLAIM exakt dieses Tupel
Host:  INDEX=0, DATA=0x5441; ...; alle 256 Wörter; SUCCESS
Gast:  STATUS done, !error, buffer_valid
Gast:  INDEX=0; warte STATUS.read_valid; DATA=0x5441 ('A','T')
Gast:  INDEX=1; warte STATUS.read_valid; DATA=0x5346 ('F','S')
Gast:  ...; ACK
```

Der Gast-HAL in Kapitel 17 führt diesen Trace als native
Hack-Assembly tatsächlich aus. Die folgenden Labore zeigen
den serializepflichtigen Kernel-Mailbox-Vertrag:
[sector_header_request.asm](labs/sector_header_request.asm)
postet LBA0 an RAM27..30; [StorageProbe.jack](labs/StorageProbe.jack)
prüft Ergebnisstatus und liest nur das gültige erste Wort.
Sie setzen die laufende M5c+-Service-ROM voraus, sind keine
eigenständig gebooteten Programme oder freigegebenen Systemcalls.

**Abnahme.** 1.274 Avalon-Agent-Checks, 98.374 Host-Loader-Checks,
131 tatsächliche CPU/Avalon-Loader-Checks. Der C-Sektordienst ist
mit echtem RTL und temporären regulären Abbilddateien ko-simuliert:
vollständige 256-Wort-Übertragung, Bounds, Cancel, ungewisser
Write, Reset und Token. Keine dieser Prüfungen öffnet eine
physische HPS-Apparatur oder eine echte SD-Karte.
Siehe [HPS_STORAGE_PLAN.md](HPS_STORAGE_PLAN.md).

---

# 12 Der Hack+-Assembler (`hackasm.py`)

## 12.1 Einordnung: N2T Kapitel 6

Ein Assembler übersetzt keine komplexen Rechenverfahren, sondern
ersetzt Mnemoniken und Symbole durch die Bitfelder einer Instruktion.
Die Hack-CPU besitzt bewusst nur zwei Instruktionsformate. Das macht
den Weg vom geschriebenen Befehl zum ALU-Steuersignal besonders
übersichtlich. Die [Nand2Tetris-Projektaufgabe 6](https://www.nand2tetris.org/project06)
ist die Grundlage.

Die tatsächlichen Implementierungen sind
[hackasm.py](../Software/tools/hackasm.py) und
[Assembler.java](../Software/atlas16/src/main/java/br/com/natalnetwork/atlas16/assembler/Assembler.java).
Sie verwenden die aus [memory_map.json](../Spec/memory_map.json)
generierten Symboltabellen. Ein Registername ist hierbei keine
besondere CPU-Instruktion. Er ist eine bereits bekannte Adresse oder
Bitmaske.

## 12.2 Symbole und ihre Grenzen

| Symbolgruppe | Beispiele | Bedeutung |
|---|---|---|
| Original Hack | SP=0, LCL=1, ARG=2, THIS=3, THAT=4, R0–R15 | RAM-Adressen |
| Original Hack | SCREEN=0x4000, KBD=0x6000 | Bildschirm und Tastatur |
| Hack+ | VGA_MODE=0x6001, VGA_COMMIT=0x6006, VGA_STATUS=0x6007 | Registeradressen |
| Hack+ | BANK_CTRL=0x6430, IRQ_MASK=0x6471 | Registeradressen |
| Hack+ | UART_TX_READY=1, PAD_A=1 | Bitmasken, **keine Adressen** |

Die vollständige aktuelle Symbolmenge steht im erzeugten Quellcode
und in der kanonischen Karte. Die Schreibweise `0x6001` dient
im Buch der Darstellung; der Python-Assembler akzeptiert als
A-Literal nur Dezimalzahlen von 0 bis 32767, also z.B.
`@24577` oder `@VGA_MODE`, nicht `@0x6001`.
Ein 16-Bit-Datenwert größer als 32767 muss über die ALU aufgebaut
werden: `@873` und `D=!A` ergeben 64662; `@0` und `D=!A`
ergeben 65535. Für 56818 ist das Komplement von 8717 zu laden.
Diese Beschränkung gilt für die Instruktionskodierung, nicht
für den 16-Bit-Datenbus.

Unbekannte Symbole werden als Variablen ab RAM[16] vergeben.
Das ist für ein kleines eigenständiges Programm nützlich, kann
aber einen Tippfehler in einem MMIO-Namen oder einem
Funktionsziel verschleiern. Das Symbol wird dann zu einer
RAM-Adresse, nicht zu einem Gerät. Außerdem passt eine
beliebige Menge solcher Variablen nicht automatisch zur
Reservierung des nativen OS (Kapitel 17). Ein Assembler ist
kein Linker und kein Speicherallokator des Betriebssystems.

## 12.3 Zwei-Phasen-Übersetzung

```mermaid
flowchart LR
    SRC["programm.asm"] --> P1["Durchlauf 1: Labels und ROM-Adressen"]
    P1 --> P2["Durchlauf 2: Variablen, A- und C-Wörter"]
    P2 --> OUT[".hack: ein 16-Bit-Wort als Text pro Zeile"]
    MAP["kanonische Symboltabelle"] --> P1
```

`first_pass` zählt tatsächliche Instruktionen, ignoriert Kommentare
und Leerzeilen und registriert Labels. Labels verbrauchen kein
ROM-Wort. Doppelte Labels, Kollisionen mit vordefinierten
Symbolen und mehr als 32768 ROM-Wörter werden abgelehnt.
`second_pass` übersetzt die A-Operanden und zerlegt C-Instruktionen
in `dest`, `comp`, `jump`, prüft die Tabellen und kodiert:

| Instruktion | Bits 15:13 | Bit 12 | Bits 11:6 | Bits 5:3 | Bits 2:0 |
|---|---|---|---|---|---|
| A | Bit 15 = 0; Rest Wert[14:0] | Wert | Wert | Wert | Wert |
| C | 111 | a | cccccc | ddd | jjj |

Beispiel `D=M`: a=1 wählt das Datenwort am alten A, c=110000
leitet den zweiten ALU-Eingang durch, dest=010 schreibt D,
jump=000 springt nicht. Das ergibt `1111110000010000` (0xFC10).
Die ALU-Herleitung in Kapitel 5 erklärt jedes dieser Bits.

## 12.4 Durchgerechnetes Miniprogramm

```asm
    @21
    D=A
    @21
    D=D+A
    @R0
    M=D
(HALT)
    @HALT
    0;JMP
```

| ROM-Adresse | Assembler | Hexadezimal | Wirkung |
|---:|---|---|---|
| 0 | @21 | 0015 | A=21 |
| 1 | D=A | EC10 | D=21 |
| 2 | @21 | 0015 | A=21 |
| 3 | D=D+A | E090 | D=42 |
| 4 | @R0 | 0000 | A=0 |
| 5 | M=D | E308 | RAM[0]=42 |
| 6 | @HALT | 0006 | A=6 |
| 7 | 0;JMP | EA87 | PC=6 |

Der erste Durchlauf findet HALT bei Adresse 6. Im zweiten
Durchlauf werden alle acht Wörter erzeugt. Nach sechs
retirierten Instruktionen steht 42 (0x002A) in RAM[0].
Die zwei Wörter der Schleife lassen den PC zwischen 6 und 7 wechseln.

```sh
python3 Software/tools/hackasm.py beispiel.asm -o beispiel.hack
```

Optional erzeugt `--bin` zusätzlich eine rohe big-endian
Binärdatei (höherwertiges Byte zuerst). Dieses Format ist nicht mit der ASCII-Binärdatei
gleichzusetzen. Die Classic-Runtime kann das Beispiel offline
ausführen. Eine physische ROM-Übertragung hat die zusätzlichen
Sicherheits- und Abnahmeschritte aus Kapitel 11 und 19.

## 12.5 Praxis: MMIO in Assembly

Die Registerbeispiele stehen dort, wo die jeweilige Hardware
erklärt wird. Sie ersetzen die älteren, teilweise falschen
Kurzlistings zu UART (Statusbits müssen maskiert, Sendebyte
muss erhalten werden), Sound (56818 ist kein A-Literal) und
Video (gepackte Bytepixel im externen, banked Speicher):

- UART: [uart_echo_once.asm](labs/uart_echo_once.asm), Kapitel 10.
- Square Wave: [audio_register_probe.asm](labs/audio_register_probe.asm),
  Kapitel 9; konfiguriert 25.000 als Teiler, nicht eine Frequenz in Hz.
- Blitter FILL: Kapitel 8. Register, Pixelbreite, Ziel-Wortadresse,
  Start und Abschluss sind dort einschließlich Fehlerstatus erklärt.
- Sektor-HAL: [sector_header_request.asm](labs/sector_header_request.asm),
  Kapitel 11/17, ausschließlich im serialisierten HAL-Kontext.

Die Symbol- und Eingabegrenzen werden mit
[Tools/test_assembler_bounds.py](../Tools/test_assembler_bounds.py)
geprüft. Ein korrekt übersetztes Programm kann trotzdem logisch
falsch sein: Erst die unabhängige Ausführung stellt fest, ob die
gewünschten Speicherorte und Register verändert wurden.

---

# 13 Der VM-Übersetzer (`vm2asm.py`)

## 13.1 Einordnung: N2T Kapitel 7–8 (VM) und 9–12 (Jack/OS)

Ein Compiler kann die Hochsprache direkt in Maschineninstruktionen
übersetzen oder zunächst ein kleineres Zwischenformat erzeugen.
Jack nutzt die stapelbasierte VM als Zwischensprache. Die
[Nand2Tetris-Projekte 7](https://www.nand2tetris.org/project07),
[8](https://www.nand2tetris.org/project08),
[10](https://www.nand2tetris.org/project10) und
[11](https://www.nand2tetris.org/project11) trennen Übersetzung,
Syntaxanalyse und Codeerzeugung didaktisch.

```mermaid
flowchart LR
  J["Jack-Quelltext"] --> L["Lexer: Token"]
  L --> P["Parser: Grammatik + Symboltabelle"]
  P --> V["VM-Code"]
  V --> T["VM-Übersetzer: Stack/ABI"]
  T --> A["Hack-Assembly"]
  A --> M["Assembler: 16-Bit-Wörter"]
  M --> C["Hack-CPU"]
```

Die Werkzeuge im Repository sind
[vm2asm.py](../Software/tools/vm2asm.py) und
[VmTranslator.java](../Software/atlas16/src/main/java/br/com/natalnetwork/atlas16/vm/VmTranslator.java).
Der [JackCompiler.java](../Software/atlas16/src/main/java/br/com/natalnetwork/atlas16/jack/JackCompiler.java)
ist ein auf dem Host laufendes Java-Werkzeug. Sein VM-Format
ist nicht ATX1 (Kapitel 17). Die getrennten Werkzeuge sind
teilweise implementiert, aber noch nicht als vollständige
N2T-konforme, native Jack-Anwendungsumgebung freigegeben.

## 13.2 Stack und Speichersegmente

SP enthält die RAM-Adresse des nächsten freien Wortes.
`push constant 7` schreibt an RAM[SP], erhöht SP. Dasselbe mit
8 legt 8 darüber. `add` entfernt 8, addiert zu 7, hinterlässt
15 am Platz von 7. Der nächste freie Platz ist wieder um eins
niedriger.

| Segment | Bedeutung | Hack-Adressierung laut VM-Entwurf |
|---|---|---|
| constant | Literal 0–32767, nur push | @n |
| local | lokale Variable | RAM[LCL+i] |
| argument | Argument | RAM[ARG+i] |
| this / that | Daten eines Objekts bzw. indirekter Bereich | RAM[THIS+i] / RAM[THAT+i] |
| temp | acht temporäre Wörter | RAM[5+i] |
| pointer | Basisregister selbst | RAM[3+i], i=0 oder 1 |
| static | pro Quelldatei | Dateiname.i, vom Assembler aufgelöst |

Ein `call f n` speichert die Rücksprungadresse und die vier
Basisregister. Darauf folgen die lokalen Variablen des
Unterprogramms. Beispiel: der Stack hat vor dem Aufruf SP=258
und zwei Argumente in RAM[256:257].

```text
Adresse  Wert (niedrige Adressen zuerst)
256      Argument 0       <- ARG
257      Argument 1
258      Rücksprungadresse
259      altes LCL
260      altes ARG
261      altes THIS
262      altes THAT
263      local 0          <- LCL (SP beim Eintritt)
264      local 1
265      nächster frei    <- SP nach zwei lokalen Variablen
```

ARG = SP nach dem Speichern minus n minus 5, hier 263−2−5=256.
LCL = SP beim Eintritt, hier 263. `function f 2` legt zwei
Nullwörter an. Bei return wird das Ergebnis in RAM[ARG]
geschrieben, SP auf ARG+1 gesetzt, und THAT, THIS, ARG, LCL
aus den vier gespeicherten Wörtern rekonstruiert. Die vorher
gesicherte Rücksprungadresse wird in PC geladen.

## 13.3 Übersetzungsregeln auf Maschinenebene

Für `push constant n` erzeugt der Python-Übersetzer:

```asm
    @n
    D=A
    @SP
    A=M
    M=D
    @SP
    M=M+1
```

Dabei ist n im tatsächlichen Quellprogramm eine Dezimalzahl.
Für `add` erzeugt er exakt:

```asm
    @SP
    AM=M-1
    D=M
    A=A-1
    M=D+M
```

Bei AM=M−1 wird RAM[0] über die **alte** A-Adresse geschrieben;
A erhält zugleich den neuen Stackpointer. D=M lädt danach das
oberste Stackelement. A=A−1 adressiert das zweite, M=D+M
schreibt die Summe zurück. Es werden nur fünf ROM-Wörter benötigt.

| VM-Operation | notwendiges ALU-Ergebnis |
|---|---|
| add / sub | M=D+M / M=M-D |
| and / or | M=D&M / M=D\|M |
| neg / not | M=-M / M=!M |
| eq / gt / lt | boolesch 0 oder 0xFFFF |

Bei Vergleichen ist das Vorzeichen von x−y allein für gt/lt
nicht ausreichend, wenn die Subtraktion im 16-Bit-Zweierkomplement
überläuft: 32767 − (−1) ergibt 0x8000. Ein korrekter
vorzeichenbehafteter Vergleich muss die Vorzeichen der Operanden
berücksichtigen. Gleichheit ist durch Differenz null korrekt.
Die Tabellen beschreiben den VM-Vertrag, nicht die Garantie
der vorliegenden Übersetzer.

**Offene Reifegrenzen der Python-Implementierung:** Der
gegenwärtige Code für push/pop indirekter Segmente emittiert
`M+D`, das der strengere Hack-Assembler nicht als gültiges
comp-Mnemonik akzeptiert (`D+M` wäre die gültige Form).
Unary neg/not benutzt D statt des adressierten Stackwortes;
gt/lt behandeln den Überlauffall nicht. Die Return-Routine
reserviert R11/R12, obwohl sie zum temp-Segment gehören.
Der Bootstrap setzt SP=256 und ruft Sys.init; ein
zurückkehrendes Sys.init benötigt einen expliziten sicheren
Endpfad. Diese Probleme sind gesonderte Toolchain-Aufgaben.
Das gültige Beispiel in 13.5 nutzt bewusst nur einen
getesteten Teilbereich und stoppt auf dem ersten Return.

## 13.4 Atlas 16 I/O-Erweiterungen und Jack-Bibliotheken

Die ursprüngliche Python- und Java-VM-Toolchain enthält Ansätze
für Hilfsfunktionen `Atlas16.readKey`, `Atlas16.readPad`,
`Atlas16.soundTone` und `Atlas16.screenPoke`. Das sind
**Entwurfsreste**, keine gegenwärtig freigegebene Bibliothek.
Der alte screenPoke-Ansatz nimmt insbesondere eine lineare
CPU-Adresse je Pixel an, obwohl Hack+-Grafik zwei Bytepixel
pro 16-Bit-Wort im externen Speicher ablegt. Auch
Rücksprung-/Stackbehandlung dieser Hilfsfunktionen muss überprüft
werden. Nicht als native Gerätetreiber verwenden.

Jack-Beispiele, die `Memory.peek` und `Memory.poke` aus der
ursprünglichen Jack-Bibliothek verwenden, zeigen die gewünschte
Abstraktion. Kompilieren allein prüft nur, ob die VM-Aufrufe
korrekt emittiert werden; eine passende Bibliothek, die
Verknüpfung, Stack-/Heap-Verträge und MMIO-Eigentümer müssen
noch für AtlasOS vereinbart werden. Siehe die überprüften
Compiler-Fälle in Kapitel 9, 10 und 17.

## 13.5 Jack von der Grammatik bis zum Maschinenwort

Die tatsächlichen Klassen
[JackTokenizer.java](../Software/atlas16/src/main/java/br/com/natalnetwork/atlas16/jack/JackTokenizer.java),
[CompilationEngine.java](../Software/atlas16/src/main/java/br/com/natalnetwork/atlas16/jack/CompilationEngine.java)
und [SymbolTable.java](../Software/atlas16/src/main/java/br/com/natalnetwork/atlas16/jack/SymbolTable.java)
bilden drei Ebenen. Der Tokenizer erkennt Schlüsselwörter,
Bezeichner, Ganzzahlen, Strings und Symbole. Der Parser
verbraucht diese Token mit rekursivem Abstieg; die
Symboltabelle speichert Name, Typ, Art und Index einer Variable.
Statt eines eigenständigen Syntaxbaums emittiert diese
CompilationEngine während des Parsens VM-Zeilen. Das sind
verständliche Schritte, aber noch keine vollständige
Sprachkonformitäts- oder Typprüfung.

Das vollständige Offline-Labor [Sys.jack](labs/Sys.jack)
enthält keine OS-Bibliotheksaufrufe:

```jack
class Sys {
    static int result;

    function void init() {
        let result = 21 + 21;
        return;
    }
}
```

Aus dem Lexer kommen 24 Token, darunter
`KEYWORD:let IDENTIFIER:result SYMBOL:= INT_CONST:21 SYMBOL:+
INT_CONST:21 SYMBOL:;`. Vereinfachte Grammatik dieses Falls,
nicht die vollständige Jack-Grammatik:

```text
letStatement ::= "let" varName "=" expression ";"
expression   ::= term (op term)*
term         ::= integerConstant | varName | "(" expression ")"
```

`let` wählt die Zuweisungsregel; der Parser liest result,
dann "=" und beide Terme. Der Symboltabelleneintrag
result/int/STATIC/0 bestimmt `pop static 0`. Der Operator +
wird zu add. Die Funktion braucht keine lokalen Variablen.
Ein Void-return legt den Platzhalter 0 auf den Stack.

Die tatsächliche Toolausgabe:

```text
function Sys.init 0
push constant 21
push constant 21
add
pop static 0
push constant 0
return
```

Der Assembler erzeugt aus der VM-Übersetzung mit Bootstrap
134 Maschinenwörter (inklusive der eigenen Endschleife).
Der erste `push constant 21` beginnt in ROM[51]; die sieben
Wörter sind 0015 EC10 0000 FC20 E308 0000 FDC8.
Die fünf add-Wörter beginnen bei ROM[65]:
0000 FCA8 FC10 ECA0 F088. Damit lässt sich jedes
Maschinenwort mit Kapitel 5 und 12 auflösen.

| Nach retirierter Instruktion | SP | Beobachtung |
|---:|---:|---|
| 51 | 261 | Eintritt, Rahmen RAM[256:260] enthält Rücksprungadresse 51 sowie alte LCL/ARG/THIS/THAT |
| 65 | 263 | RAM[261]=21, RAM[262]=21 |
| 70 | 262 | RAM[261]=42 |
| 75 | 261 | RAM[16]=42, result ist gespeichert |
| 132 | 257 | RAM[256]=0 als Rückgabewert; vier Basisregister restauriert, PC=51 |

Im isolierten Testobjekt liegt das statische Symbol Sys.0 auf
RAM[16]. Zwei Durchläufe, mit nullinitialisierten und mit
unterschiedlichen alten Basisregistern, prüfen den Return.
Das sind keine Speicheradressen für ein laufendes natives
AtlasOS-Programm.

**Reproduzieren** (Java-JDK 17 oder neuer, Python 3, vom
Repository-Root):

```sh
python3 Doc/labs/check_jack_pipeline.py
```

Erwartet: 24 lexikalische Token, sieben VM-Zeilen, 134
Maschinenwörter, zweimal 132 retirierte Instruktionen im
unabhängigen Classic-Hack-Referenzmodell. Das Labor beendet
die Beobachtung beim ersten Rücksprung. Ohne Testgrenze
würde das zurückkehrende Sys.init in dieser konkreten
Ausgabe wieder in seinen Funktionskörper fallen; kein
allgemeines bootfähiges Jack-Image.

Übung: Verändere im Labor eine Kopie des Programms in
`let result = 20 + 22;`. Die beiden push-Wörter ändern sich,
die Summe bleibt 42. Verfolge danach, warum eine Addition
auf der CPU tatsächlich die Carry-Kette aus Kapitel 5 benutzt.

## 13.6 Nächste Schritte der Sprachwerkzeuge

Die vollständige VM- und Jack-Toolchain benötigt eine
Konformitätsprüfung einschließlich aller Segmente, Vergleiche,
verschachtelten Aufrufe, Rücksprünge, Objekt-/Arrayzugriffe
und OS-Bibliotheken. Eine native AtlasOS-Entwicklerkonsole
braucht einen eigenen, abgesicherten Link-/Ladevertrag.
Atlas BASIC und der C-Compiler (Kapitel 20) sollen denselben
didaktischen Durchstich erhalten: Lexer/Grammatik, Symbol-
und Typinformationen, Zwischenformat, ABI, Laufzeit,
konkrete Maschinenausgabe. Für beide stehen noch keine
vollständigen lauffähigen Implementierungen zur Verfügung.

---

# 14 Projektstruktur und Werkzeuge

## 14.1 Verzeichnisstruktur

```
Atlas 16/
  Doc/
    hack_plus_lehrbuch.md
    HPS_DDR_BACKEND.md
    labs/                 ausführbare Lehrbeispiele
  Spec/
    memory_map.json
    hps_extended_aperture.json
    atlasfs_v1.md
    atlas_program_v1.md
    atlas_ne2000_v1.md
    atlas_graphics_v1.md
  Hardware/
    hack_cpu.sv, hack_rom.sv, hack_ram.sv
    atlas16_top.sv
    atlas_mem_burst_arbiter.sv
    atlas_bank_window.sv
    atlas_vga_pipeline.sv
    atlas_irq_controller.sv
    atlas_sector_transport.sv
    atlas_ne2000_probe.sv, atlas_ne2000_rx_frontend.sv
    atlas_hps_ddr_backend.sv, atlas_hps_ddr_guard.sv
    hps_ddr_board/        Vollsystem-Profil
    hps_ddr_selftest/     getrennte DDR-Diagnose
    stage_a/, video_selftest/, audio_selftest/
    tb_*.sv               RTL-Testbenches
  Software/
    os/                   native ROM / AtlasOS
    simulator/            Offline-HTML und Tests
    tools/                Assembler, VM-Tools, AtlasFS, Host-Dienste
    atlas16/              Java-Toolchain (Assembler, VM, Jack, Loader)
    vscode-atlas16/       Editor-Erweiterung
  Tools/                  unabhängige Referenzen, Testtreiber, Build-Audits
  STATUS.md, ROADMAP.md, ARCHITECTURE.md, MEMORY_MAP.md
  DECISIONS.md, TEST_REPORT.md, BLOCKERS.md, CHANGELOG.md
```

Der Quellenbaum ist keine Bauabnahme. Die Fixture- und
Boardprofile besitzen unterschiedliche Verträge und dürfen
nicht beliebig vertauscht werden.

## 14.2 Entwicklungsumgebung — Kurzreferenz

Aus dem Repository-Root können die unabhängigen
CPU- und Registertests ohne Quartus reproduziert werden:

```sh
python3 Tools/test_hack_ref.py
python3 Tools/test_memory_map.py
python3 Tools/test_assembler_bounds.py
python3 Doc/labs/check_jack_pipeline.py   # benötigt JDK
python3 Doc/labs/check_book_structure.py
```

Eigene Hack-Assembly-Datei übersetzen:

```sh
python3 Software/tools/hackasm.py spiel.asm
```

Das erzeugte Programm lässt sich als Datei in der Classic-
Runtime öffnen. Die VM-Übersetzung steht in
[vm2asm.py](../Software/tools/vm2asm.py). Eine physische
Programmierung erfordert hingegen das freigegebene
Boardprofil sowie Synthese-, Fitter-, Timing- und
Bootnachweise aus Kapitel 19.

## 14.3 Meilensteine

Verbindlicher Entwicklungsstand: [STATUS.md](../STATUS.md),
[ROADMAP.md](../ROADMAP.md), [TEST_REPORT.md](../TEST_REPORT.md).
Kapitel 19 erläutert, wie sich funktionale Tests, Synthese
und reale Hardwareabnahme voneinander unterscheiden.

---

# 15 Atlas 16 und die reale Welt — Erweiterung durch Arduino

Dieses Kapitel beschreibt **Entwurfsideen** für optionale
Erweiterungen, keine elektrisch oder physisch geprüften
Bauanleitungen. Ein Mikrocontroller kann Aufgaben wie analoges
Messen, I²C/SPI und eigene zeitkritische Schnittstellen übernehmen.
Der Datenaustausch mit Hack+ erfolgt prinzipiell über den
Gast-UART (Kapitel 10), nicht über die serielle Linux-Konsole.

## 15.1 Verbindung: UART-Bridge

```text
Atlas16 FPGA/Gast-UART      Mikrocontroller (UART-Logik)
    TX ---------> RX
    RX <--------- TX
    GND --------- GND
    (separate geeignete Stromversorgung)
```

Der [Boardentwurf](../Hardware/hps_ddr_board/atlas_hps_full_fit.qsf)
setzt GPIO_1_UART_TX auf PIN_Y15 und RX auf PIN_AC24,
jeweils 3,3-V-LVTTL. Das sind FPGA-Ball- bzw. Quartus-Pinnamen,
nicht unmittelbar Nummern am Steckverbinder. Die konkrete
Steckverbinderbelegung und elektrische Grenzwerte müssen vor
einer physischen Verbindung mit dem Board-Manual und dem
gewählten Mikrocontroller abgeglichen werden. Keine 5-V- oder
RS-232-Signale direkt an FPGA-GPIO, auch keine pauschale
Stromversorgung des Mikrocontrollers über einen Signalheader.
Bei unterschiedlichen Logikpegeln geeignete Pegelanpassung
für die jeweiligen Richtungen vorsehen. Der integrierte
USB-UART der HPS-Konsole ist nicht dieser Gast-UART.

Der nominale Gast-UART arbeitet mit 115200 Baud, 8N1
(434 Systemtakte pro Bit bei 50 MHz). Die Register
0x6400/0x6401, ihre Fehlerbits und Lese-Nebenwirkungen
sind in Kapitel 10 vollständig beschrieben. Ein
funktionsfähiges Echo-Labor steht in
[uart_echo_once.asm](labs/uart_echo_once.asm): Es
testet RX_AVAILABLE (Bit 1) und TX_READY (Bit 0)
getrennt, bewahrt das empfangene Byte in R1 auf und
löscht es nicht versehentlich durch die Statusmaskierung.
Das Assembly-Labor ist offline geprüft; der Anschluss
am physischen Board bleibt offen.

## 15.2 Szenario 1 — Analog-Eingabe (empfohlen für das Buch)

**Motivation:** Die digitalen FPGA-Logikeingänge allein sind kein
Analog-Digital-Wandler. Analoge Sensoren können über einen
geeigneten externen ADC oder einen Mikrocontroller mit ADC
erfasst werden. Auch der auf dem DE10-Nano vorhandene
ADC kann später separat angebunden werden; AtlasOS hat
noch keinen dafür freigegebenen Treiber.

Historische Parallele: Der Commodore 64 verwendete den SID-Chip und spezielle
ADC-ICs für Joystick-Potentiometer. Auch der Apple II benötigte externe
One-Shot-Schaltkreise für analoge Eingabe. Der Cyclone V steht hier in guter
Gesellschaft.

**Arduino-Sketch (Potentiometer an A0):**

```cpp
void setup() {
    Serial.begin(115200);
}

void loop() {
    int wert = analogRead(A0);       // 0–1023
    int byte_wert = wert >> 2;       // auf 0–255 skalieren
    Serial.write((byte)byte_wert);   // ein Byte senden
    delay(20);                       // 50 Hz Abtastrate
}
```

**Hack+-Entwurfsfragment (Analogwert lesen und in RAM speichern, noch keine Bildschirmausgabe):**

```asm
(MAIN)
  // Warte auf UART-Byte vom Arduino
  @UART_STATUS
  D=M
  @2
  D=D&A
  @MAIN
  D;JEQ

  // Byte lesen (0–255)
  @UART_DATA
  D=M

  // Wert in Variable speichern
  @analog_val
  M=D

  @MAIN
  0;JMP
```

**Didaktischer Wert:** Dieses Szenario erklärt anschaulich, warum Homecomputer
externe Chips für analoge IO benötigten — und warum „digitaler Computer" nicht
bedeutet, dass analoge Signale tabu sind. Ein einfaches Synthesizer-Demo
(Potentiometer steuert Tonhöhe via MMIO 0x6300) ist mit ~30 Zeilen Hack+
realisierbar.

## 15.3 Szenario 2 — Seriell-Bridge für Sensoren

Der Arduino übersetzt zwischen dem UART des Atlas 16 und beliebigen
Sensor-Protokollen: I²C, SPI, 1-Wire, proprietäre Protokolle.

**Protokoll (textbasiert, einfach zu debuggen):**

```
Atlas 16 → Arduino:  "READ_TEMP\n"
Arduino  → Atlas 16: "245\n"         (24,5 °C × 10, kein Float nötig)

Atlas 16 → Arduino:  "SET_LED 3 1\n" (LED 3 einschalten)
Arduino  → Atlas 16: "OK\n"
```

Der Atlas 16 sendet und empfängt ASCII-Strings zeichenweise über 0x6400.
Der Arduino implementiert einen einfachen Kommando-Parser. Diese Architektur
ist erweiterbar — neue Sensoren erfordern nur neue Arduino-Firmware, das
Atlas-16-Programm bleibt gleich.

**Geeignete Sensoren für Buchprojekte:**
- DHT22 (Temperatur + Luftfeuchte, 1-Wire)
- HC-SR04 (Ultraschall-Entfernungsmesser)
- BMP280 (Luftdruck, I²C)

## 15.4 Szenario 3 — Gamepad/Joystick-Adapter

Klassische Gamecontroller verwenden analoge Achsen oder proprietäre
Protokolle (SNES, PlayStation), die der Atlas 16 nicht direkt versteht.
Ein Arduino übersetzt Controller-Eingaben in einfache UART-Events.

**UART-Protokoll (ein Byte pro Event):**

| Byte | Bedeutung |
|------|-----------|
| 0x01 | Button A gedrückt |
| 0x81 | Button A losgelassen |
| 0x02 | Button B gedrückt |
| 0x10 | D-Pad Links |
| 0x20 | D-Pad Rechts |
| 0x40 | D-Pad Hoch |
| 0x80 | D-Pad Runter |

Das Atlas-16-Programm muss nur UART-Bytes pollen — keine Kenntnisse des
Controller-Protokolls erforderlich. Der Arduino trägt die gesamte
Protokoll-Komplexität.

## 15.5 Szenario 4 — Echtzeit-IO mit Mikrosekundengenauigkeit

Einige Peripheriegeräte verlangen präzises Mikrosekunden-Timing:

| Gerät | Protokoll | Timing-Anforderung |
|-------|-----------|--------------------|
| WS2812B (NeoPixel) | Einzeldraht, codiert | 0,4 µs / 0,8 µs Pulse |
| DHT22 | 1-Wire | 18 ms Low-Start, dann µs-Pulse |
| Servomotor | PWM | 1–2 ms Puls, 50 Hz Wiederholung |
| IR-Fernbedienung | NEC/RC5 | 562,5 µs Grundtakt |

Ein FPGA kann dieses Timing prinzipiell selbst erzeugen — aber das kostet
Entwicklungsaufwand und Ressourcen. Ein Arduino als dediziertes IO-Board
hält das Atlas-16-RTL-Design sauber und fokussiert.

**Beispiel: WS2812B-LED-Streifen (16 LEDs)**

```
Atlas 16 → UART → Arduino → WS2812B
Befehl: "RGB 0 255 0 128\n"  (LED 0: Grün mit Helligkeit 128)
```

Der Arduino verwendet eine Standard-Library für WS2812B und setzt die
LED-Farben nach Empfang des UART-Befehls. Der Atlas 16 braucht das
Timing-Protokoll nicht zu kennen.

## 15.6 Übersichtstabelle

| Szenario | Arduino-Aufgabe | Atlas-16-Interface | Schwierigkeit |
|----------|-----------------|-------------------|---------------|
| Analog-Eingabe | ADC-Werte lesen | UART 0x6400 | ★☆☆ |
| Sensor-Bridge | I²C/SPI/1-Wire | UART 0x6400 | ★★☆ |
| Gamepad-Adapter | Controller-Protokoll | UART 0x6400 | ★★☆ |
| Echtzeit-IO | Timing-kritische Ausgabe | UART 0x6400 | ★★★ |

Alle vier Szenarien können prinzipiell denselben UART nutzen,
sofern der Gast-UART im Vollsystem abgenommen ist. Jede
Protokollvariante erfordert eine getestete Mikrocontroller-Firmware
und einen passenden Gasttreiber, insbesondere Framing,
Pufferung, Wiederanlauf und Fehlerbehandlung.

## 15.7 Auswahl eines Mikrocontrollers

Für eine spätere Laborimplementierung ist ein Board mit
kompatiblen 3,3-V-Logikpegeln naheliegend. Die genaue Auswahl
muss aber zum benötigten ADC, UART, Versorgungskonzept
und den dokumentierten Grenzwerten passen. Die hier
gezeigten Sketches und Protokolle sind noch nicht auf
einem solchen Aufbau erprobt, daher keine bestell- oder
steckfertige Komponentenempfehlung.

---

# 16 Zeit, Bus und Interrupts

## 16.1 Vom NAND-Gatter zur Instruktion

Die kleinste Erklärungsebene bleibt Nand2Tetris: Mit NAND lassen sich
NOT, AND, OR und Multiplexer aufbauen. Ein Volladdierer berechnet
aus zwei Eingangsbits und einem Übertrag die Summe und den nächsten
Übertrag. Sechzehn solcher Addierstufen bilden einen Addierer;
Multiplexer und die sechs Hack-ALU-Steuerbits wählen seine
Funktion. Die Hack-ALU liefert neben dem Ergebnis die Flags zr
(Ergebnis null) und ng (Vorzeichenbit gesetzt). A und D sind
16-Bit-Register; der PC zählt 15-Bit-Wortadressen im ROM.

```mermaid
flowchart TD
  PC["PC / ROM"] --> D["Instruktionsdecoder"]
  D --> C["ALU-Steuerbits"]
  A["A-Register"] --> M["Mux: A oder M"]
  RAM["Datenspeicher"] --> M
  B["D-Register"] --> ALU["Hack-ALU"]
  M --> ALU
  C --> ALU
  ALU --> W["A / D / M-Zielschreibsignale"]
  ALU --> F["zr / ng – Sprungentscheidung"]
  F --> PC
  ALU --> X["16-Bit-Addierer, Logik und Multiplexer"]
  X --> Y["Volladdierer und Boolesche Gatter"]
  Y --> Z["NAND als universelles Gatter"]
```

Diese Hierarchie ist eine Funktionsbeschreibung, keine Liste der
physisch platzierten NAND-Gatter. Quartus bildet die Logik effizient
auf LUTs, Register, Carry-Chains und integrierte Speicher ab.
Der Classic-Kern wurde mit 41.155 Instruktionsvektoren gegen ein
unabhängiges Modell geprüft. Eine Besonderheit der Hack-Architektur
ist der alte A-Wert: Bei einem kombinierten A/M-Schreibziel oder
Sprung bleibt die alte Adresse für denselben Befehl gültig.

## 16.2 Taktdomänen, FETCH und EXECUTE

Hardwarezeit unterscheidet sich von Simulationszeit. Der Systemtakt
ist auf 50 MHz ausgelegt, der Pixeltakt auf 25 MHz. Beide Frequenzen
müssen nach der Platzierung durch Timing-Analyse bestätigt werden.
ROM- und RAM-Daten sind im Vollsystem synchron; der CPU-Ablauf
enthält FETCH und EXECUTE. Ohne zusätzliche Wartezyklen ergibt
das theoretisch 25 Millionen Instruktionen pro Sekunde.
Externe Speicherzugriffe, Arbitrierung und Stalls reduzieren den
realen Durchsatz. Ein Browser mit 500.000 Instruktionen pro Sekunde
simuliert 500.000 *Instruktionen*, nicht 500.000 physische FPGA-Takte.

Ein Hold bedeutet: kein erneuter M-Store, kein mehrfacher Sprung
und kein doppeltes Retire derselben Instruktion. Der aktive
Speichervorgang muss bis zur zugehörigen Antwort geführt werden.
Dieses Konzept erlaubt die Verwendung synchroner M10K-Speicher,
ohne den Hack-Befehlssatz zu ändern.

## 16.3 Fünf Busmaster und ihre Eigentümer

| Master | Aufgabe | Zugriff |
|---|---|---|
| CPU-Bank | Lesen/Schreiben im Bankfenster | Einzelwort |
| Blitter | FILL, COPY, STAMP | Einzelwort-Transfers |
| Video | Zeilen des externen Framebuffers | Read-Bursts |
| PCM | Audio-Sample-Vorrat | Read |
| Sprite | Tile-/Attributdaten für Raster | Read |

Die genaue Instanz ist ein [Burst-Arbiter](../Hardware/atlas_mem_burst_arbiter.sv)
mit fünf Masterports und maximal 32 Wörtern pro Burst.
Ein Request bleibt gültig, bis das Backend ihn annimmt; die
Antwort(en) gehören ausschließlich dem gewählten Master.
Ein angefangenes Burst wird beendet oder kontrolliert gedraint,
bevor Eigentum wechselt. DMA entlastet den Core, hebt aber nicht
den Bandbreitenbedarf auf.

### 16.3.1 Bildaufbau

512×256 Pixel benötigen in Monochrom 131.072 Bits = 16 KiB,
bei RGB332 dagegen 128 KiB. Zwei vollständige Farbflächen
brauchen 256 KiB. Der Renderer verwendet bei Farbe zwei Pixel
pro 16-Bit-Wort; RGB332 verteilt die Acht-Bit-Farbe auf 3 Rot-,
3 Grün- und 2 Blau-Bits. Der Classic-Raster liest den lokalen
Framebuffer. Der externe Pfad verwendet Zeilenpuffer,
Vorabruf und Bursts; die Zeilen tragen Tags für Frame und
Position. Abgelaufene Zeilen werden übersprungen statt
blind nachgeholt. Ansonsten würde eine einzige verspätete
Zeile die folgenden Zeilen wiederum blockieren.

Die VGA-Konfiguration wird vorbereitet und zum Framewechsel
übernommen, nicht mitten im Bild. Die Register VGA_MODE
(0x6001), VGA_FB_BASE_LO/HI (0x6002/0x6003) und PALETTE_0/1
(0x6004/0x6005) bilden den Schattenzustand. Ein Schreiben
von Bit 0 in VGA_COMMIT (0x6006) beantragt die Übergabe.
VGA_STATUS (0x6007) zeigt busy, rejected, invalid in Bits 0–2.
Ein erfolgreicher Commit allein beweist jedoch noch nicht,
dass sämtliche Pixeldaten pünktlich eingetroffen sind.

In der 50/25-MHz-Simulationsfixture mit konkurrierenden Busmastern
wurden nach der Burst-Optimierung fehlerfreie Frames nachgewiesen.
Eine eigenständige DDR-Diagnose und ein vollständiger Bildaufbau
unter realer Buslast sind verschiedene Hardware-Abnahmen.

### 16.3.2 Sound und Sprites

Die Audiohardware erzeugt Töne und mischt PCM-Streams; die
Sample-Nachfüllung besitzt einen eigenen DMA-Master. Eine
Unterversorgung muss als Ereignis sichtbar werden. Ein
Sprite-Cache lädt die Bilddaten der sichtbaren Sprites,
der Compositor überlagert die Grundfläche gemäß Priorität
und Transparenz. Beide benutzen Zeilen- bzw. Sample-Vorräte,
um sich von der variablen Speicherlatenz zu entkoppeln.

Die [Audio-Mailbox](../Hardware/atlas_audio_mailbox.sv),
[PCM-Stimme](../Hardware/atlas_pcm_voice.sv) und
[Sprite-Pipeline](../Hardware/atlas_sprite_pipeline.sv)
sind logisch integriert; die endgültige physische AV-Abnahme
steht noch aus.

## 16.4 Der präzise Interrupt

### 16.4.1 Warum ein Interrupt-Controller?

Ein Timer signalisiert einen Zeitpunkt, der Blitter das Ende
eines Auftrags, die Soundhardware benötigt Samples und VBlank
kennzeichnet die vertikale Austastlücke. Ohne Interrupt müsste
die CPU alle Register ständig abfragen. Ein Interrupt erlaubt
hingegen, den normalen Ablauf nur an einer **Instruktionsgrenze**
anzuhalten.

Historisch konnte ein Gerät eine einzelne IRQ-Leitung des
Prozessors ansteuern; bei mehreren Geräten musste Priorität
und Vektorzuordnung hinzukommen. Der [Intel 8259A im
Peripheral Design Handbook (1979)](https://bitsavers.trailing-edge.com/components/intel/_dataBooks/1979_Intel_Peripheral_Design_Handbook.pdf#page=95)
konnte acht priorisierte, vektorisierte Quellen verwalten
und mehrere Controller kaskadieren. Der 8259A war eine
Weiterentwicklung des 8259; später integrierten PC-Chipsätze
und Prozessoren wesentlich umfangreichere Interruptsysteme.
Atlas hat ebenfalls acht Quellen, aber weder 8259A-
Registerkompatibilität, Kaskadierung noch einen x86-
Interrupt-Acknowledge-Bus. Im FPGA genügen acht Pending-
Flipflops, acht Maskenbits, ein Prioritätsencoder, acht
Vectorregister und eine Kontextstufe im CPU-Core.

### 16.4.2 Vom einzelnen Gatter zum IRQ

Für jede Quelle i gilt am Taktübergang:

```text
P_next[i] = (P[i] AND NOT ACK[i]) OR EVENT[i]
eligible[i] = P[i] AND MASK[i]
valid = enable AND NOT in_service AND NOT controller_write
        AND OR_reduce(eligible)
```

Der niedrigstnummerierte gesetzte eligible-Eingang
bestimmt den Vektor. Zeichne die Boolesche Funktion
für Quelle 2 (E2 AND NOT E1 AND NOT E0) als NAND-Netz.
Für alle acht wird daraus eine Prioritätskette, die in
[atlas_irq_controller.sv](../Hardware/atlas_irq_controller.sv)
durch ein explizites if/else dargestellt ist.

```mermaid
flowchart LR
    EV["8 Ereignispulse"] --> OR["OR: neues Event gewinnt"]
    P["8 Pending-FF"] --> AND["AND NOT IRQ_ACK"]
    AND --> OR --> P
    P --> EL["AND IRQ_MASK"]
    EL --> ENC["Prioritätsencoder 0…7"]
    ENC --> MUX["MUX: 8 × 15-Bit Vektoren"]
    EN["Enable / nicht in_service / kein Controller-Write"] --> VALID["irq_valid"]
    ENC --> VALID
    MUX --> CPU["CPU-Retirement"]
    VALID --> CPU
    CPU --> SAVE["A, D, nächster PC sichern"]
    CPU --> SVC["in_service + active_source"]
```

VBlank entsteht im Pixelsystem. Die Schaltung
[atlas_irq_vblank.sv](../Hardware/atlas_irq_vblank.sv)
invertiert ein Bit bei VBlank-Start (hcount=0, vcount=480);
im Systemtakt durchläuft das Bit zwei synchronisierende
FFs und wird mit dem vorherigen synchronisierten Wert
XOR-verknüpft. So entsteht ein Systemtaktimpuls auch wenn
die beiden Clocks verschiedene Phasen haben. Der Toggle
ist kein allgemeiner asynchroner FIFO: Zwei Ereignisse
vor der Erkennung könnten einander aufheben. Hier liegen
ganze Frames dazwischen; beide Resetdomänen sind
abgestimmt. Die reale CDC-/Timing-Abnahme bleibt erforderlich.

### 16.4.3 Alle Register und Quellen

| Adresse | Register | Zugriff | Reset | Bitfelder |
|---|---|---|---|---|
| 0x6470 | IRQ_CTRL | RW | 0 | Bit 0 global Enable |
| 0x6471 | IRQ_MASK | RW | 0 | Bits 7:0 einzelne Quellen freigeben (1=erlaubt) |
| 0x6472 | IRQ_PENDING | RO | 0 | Bits 7:0 latched Ereignisse |
| 0x6473 | IRQ_ACK | WO | 0 | Bits 7:0 W1C für Pending |
| 0x6474 | IRQ_STATUS | RO | 0 | Bit 0 in_service, Bit 1 irq_valid, Bits 10:8 aktive Quelle |
| 0x6475 | IRQ_RETURN | WO | 0 | Bit 0 Rückkehr aus aktivem ISR-Kontext |
| 0x6478 | IRQ_VECTOR0 | RW | 0 | Bits 14:0 Programmwortadresse |
| 0x6479 | IRQ_VECTOR1 | RW | 0 | Bits 14:0 Programmwortadresse |
| 0x647A | IRQ_VECTOR2 | RW | 0 | Bits 14:0 Programmwortadresse |
| 0x647B | IRQ_VECTOR3 | RW | 0 | Bits 14:0 Programmwortadresse |
| 0x647C | IRQ_VECTOR4 | RW | 0 | Bits 14:0 Programmwortadresse |
| 0x647D | IRQ_VECTOR5 | RW | 0 | Bits 14:0 Programmwortadresse |
| 0x647E | IRQ_VECTOR6 | RW | 0 | Bits 14:0 Programmwortadresse |
| 0x647F | IRQ_VECTOR7 | RW | 0 | Bits 14:0 Programmwortadresse |

Übrige Bits lesen 0, beim Schreiben ignoriert; 0x6476/7
sind reserviert. ACK und RETURN lesen 0. Die aktive
Quelle ist nur bei in_service=1 aussagekräftig. Maskierung
oder globales Disable verhindern die Zustellung, nicht das
Speichern neuer Ereignisse. Änderungen an den Controller-
Registern serialisieren die Zustellung: Im Schreibzyklus
ist irq_valid unterdrückt. Annahme eines IRQs löscht
Pending **nicht** automatisch. Ein Ereignis in derselben
Flanke wie ACK gewinnt. Kein Interruptzähler, mehrere
Ereignisse derselben Quelle können zusammenfallen.

| Quelle | Gerät | Ursprung des Pulses |
|---|---|---|
| 0 | Audio/HDMI-Audiofehler | Fehlerereignis, zusammengefasst |
| 1 | PCM | Nachfüll-/Blockereignis |
| 2 | Timer | aktiver Countdown bei Null |
| 3 | VBlank | Frame-Austastbeginn, über CDC |
| 4 | Blitter | Auftragsfehler |
| 5 | Blitter | erfolgreicher Abschluss |
| 6 | UART | RX-/TX-Abschluss und Fehler |
| 7 | MIDI | Empfangsereignis |

RTC, Tastatur, Maus, Gamepad und Storage haben derzeit
keine eigene IRQ-Quelle. Auch die NE2000-Erweiterung hat
noch keine reservierte Quellnummer. Die Nummern nicht
willkürlich wiederverwenden: Sie sind Teil der
Gast-Hardware-ABI.

### 16.4.4 Präziser Eintritt und Rückkehr

Im Hack+-Modus sichert der Core den *nach* der gerade vollständig
retirierten Instruktion gültigen A-/D-Zustand und den nächsten PC.
Eine bereits begonnene Speicheroperation wird nicht halb
unterbrochen. Der PC übernimmt den Vektor. Ein M-Schreibbefehl
an IRQ_RETURN stellt den gesicherten Kontext wieder her.
Es gibt einen gespeicherten Kontext (16+16+15=47 Datenbits
und Valid-FF), zunächst keine Schachtelung. Andere RAM-Werte
und Geräteänderungen werden nicht automatisch gerettet oder
zurückgesetzt. Insbesondere SP, LCL, ARG, THIS und THAT
sind RAM-Wörter; eine spätere OS-/Jack-/BASIC-/C-ISR-ABI
muss den Umgang damit definieren. Ein einfaches ISR-Programm
in Assembly kann A und D verwenden, weil beide automatisch
restauriert werden. RETURN außerhalb eines aktiven Kontexts
hat keine Rücksprungwirkung.

```mermaid
sequenceDiagram
    participant DEV as Gerät
    participant IRQ as IRQ-Controller
    participant CPU as Hack+
    DEV->>IRQ: Ereignis, Pending gesetzt
    IRQ->>CPU: Vektor bei Enable und Maske
    Note over CPU: Letzte Instruktion vollständig beenden
    CPU->>CPU: A, D, nächster PC sichern
    CPU->>DEV: Handler behandelt Gerätezustand
    CPU->>IRQ: IRQ_ACK der Quelle
    CPU->>IRQ: IRQ_RETURN anfordern
    CPU->>CPU: A,D,PC restaurieren
```

Beispiel: CPU führt bei PC=100 den Befehl D=D+1 aus,
D war 4; beim Retirement ist Vektor 500 gültig.
Gesichert wird D=5, A unverändert, PC=101. Während ISR
darf D=0 werden; nach IRQ_RETURN ist D=5 und PC=101.
Bei HOLD gibt es kein Retirement, also keinen IRQ-Eintritt.
Bei einer Sprunginstruktion muss dagegen deren tatsächliches
Sprungziel gesichert werden, nicht PC+1.
Quelle: [hack_cpu.sv](../Hardware/hack_cpu.sv).

Ein Treiber initialisiert Vektoren, Masken und die
Geräte, behandelt schon vorhandene Pending-Quellen
und aktiviert erst zuletzt global. Er quittiert gezielt
nur seine Quelle, nicht pauschal 0xFF; die Geräteflags
(bei UART durch retired status read, bei Timer durch
TMR_STATUS W1C) sind vom zentralen Pending verschieden.
Ein Ereignis zwischen Statusbehandlung und IRQ_ACK kann
mit einem älteren Pending-Bit zusammengefasst werden;
ein robustes Treiberprotokoll muss die Gerätebedingungen
erneut prüfen und die Coalescing-Grenzen berücksichtigen.
CPU-/Loader-Reset löscht Controller und Kontext, Classic
deaktiviert sie. Das ist noch kein präemptiver Scheduler,
keine Speicherprotektion und kein Hardware-Taskwechsel.

**Assembly-Labor:** Der tatsächlich im integrierten Test an
ROM-Wortadresse 128 ausgeführte Handler ist als
[timer_irq_handler.asm](labs/timer_irq_handler.asm) lesbar.

```asm
    @TMR_CTRL      // Timer stoppen, einmalige Demo
    M=0
    @TMR_STATUS
    M=1            // Geräteflag W1C
    @4             // IRQ 2 = 1 << 2
    D=A
    @IRQ_ACK
    M=D            // Controllerflag quittieren
    @32
    M=1            // Fertig-Marker in Test-RAM
    @IRQ_RETURN
    M=1            // Hardware restauriert A,D,PC
```

Der zugehörige Test installiert Vektor 2=128, Maske 4,
Reload=1000, startet Timer und IRQ, setzt D=0x1234 und
wartet in einer Schleife; der Test beobachtet den exakten
Kontext vor/nach Eintritt und Rückkehr. Das Skript aus
Kapitel 10 vergleicht die zwölf assemblierten Wörter
direkt mit den im RTL-Test geladenen Wörtern 128–139.
Kein eigenständig bootfähiges Programm: Die Initialisierung
und ROM-Platzierung übernimmt der Test.

**Übung.** Ereignisse von Timer und VBlank treten gleichzeitig auf.
Welche Quelle gewinnt? Quelle 2 (Timer). VBlank bleibt pending und
kann nach Rückkehr und Quittierung des Timers bedient werden.
Bleibt Timer pending, gewinnt er erneut; es gibt keine
Rotationspriorität. Reproduzierbar mit den realen Benches
[tb_atlas_irq_controller.sv](../Hardware/tb_atlas_irq_controller.sv),
[tb_hack_irq_cpu.sv](../Hardware/tb_hack_irq_cpu.sv),
[tb_atlas_irq_top.sv](../Hardware/tb_atlas_irq_top.sv).
Die Simulation beweist die Logik, nicht den physisch
geschlossenen 50/25-MHz-Takt.

---

# 17 AtlasOS und erste Programme

## 17.1 Ein Computer mit zwei Betriebsebenen

### 17.1.1 Betriebssysteme als Abstraktion

Ein Monitorprogramm kann einfache Geräte und Programme bedienen.
Ein Betriebssystem stellt zusätzlich eine verlässliche Schnittstelle
für die Hardware, Dateien, Benutzerprogramme und gegebenenfalls
Prozesse zur Verfügung. Beim 16-Bit-PDP-11 beschreiben Ritchie und
Thompson 1974 bereits ein hierarchisches Dateisystem und eine
Befehlssprache mit mehreren gleichzeitig laufenden Prozessen
([Originalarbeit](https://www.cs.cmu.edu/~15712/papers/ritchie74.pdf)).
CP/M trennte auf 8-Bit-Mikrorechnern die Hardwareanpassung (BIOS),
die Dateidienste (BDOS) und den Kommandointerpreter (CCP);
siehe [Digital Research CP/M 2.2 Manual](https://www.bitsavers.org/pdf/morrow/programs/Digital_Research_CPM_2.2_Manual_Morrow_1978.pdf#page=48).
Die Trennung war wesentlich, weil verschiedene Rechner dieselben
Anwendungsprogramme mit unterschiedlichen Diskettenlaufwerken oder
Terminals betreiben sollten. MS-DOS und andere Personalcomputer-
Systeme führten ähnliche Dienstschichten weiter. Bei Atlas16
trennen wir wiederum die Komponenten, aber *nicht* die Hardware
durch UNIX- oder CP/M-Kompatibilität: Die Gast-CPU hat keine
MMU, keine Privilegstufen, bisher keine Prozesse, keine native
ausführbare Datei außerhalb des Instruktions-ROMs.

Der ARM-HPS startet Linux als Host für ausgewählte technische
Dienste. Die Hack+-CPU startet ihr eigenes Programm im
Instruktions-ROM: den nativen AtlasOS-Kernel und die Shell.
Ein Gastkommando ist also nicht einfach ein Linux-Shellbefehl
hinter einem nostalgischen Bildschirm. Tatsächlicher Quellcode:
[Software/os](../Software/os/README.md).

```mermaid
flowchart TB
    A["Shell / ATX1 (native Gast-ROM)"] --> FS["AtlasFS / Datei-Leser"]
    A --> CON["Textkonsole"]
    FS --> HAL["Cooperative HAL: Sector / Keyboard / Timer"]
    CON --> VRAM["SCREEN oder Bank 0/1"]
    HAL --> MM["Hack+ MMIO und Sektor-Transport"]
    MM <--> HD["HPS reguläre Image-Datei / Eingabedienst"]
```

Die native ROM verarbeitet Tastatureingaben, führt eine
Konsolenausgabe in monochrom aus, verwaltet Timer-/IRQ-Ereignisse,
liest ein Dateisystem und führt begrenzte ATX1-Anwendungen aus.
Der verifizierte RUN-Stand umfasst 11.512 ROM-Wörter. Das
vollständige physische Booten dieser ROM ist noch nicht freigegeben.
Zunächst arbeitet der Kernel als kooperative Pollschleife:
Jeder Dienst übernimmt eine kleine Aufgabe und kehrt zurück.
Nur der Timer benutzt den tatsächlichen nicht-verschachtelten
IRQ-Mechanismus; es gibt noch keinen präemptiven Scheduler,
Speicherschutz oder allgemeinen Systemaufruf-ABI.

### 17.1.2 Kaltstart und reservierte RAM-Bereiche

[boot.asm.in](../Software/os/boot.asm.in) initialisiert
SP=256 und die unteren Kernelwörter, prüft den jeweiligen
monochromen Bildschirmbereich durch gezielte Schreib-/Readback-
Tests und zeichnet das ATLAS16-Banner. Bei Fehler läuft die
CPU in einen sicheren Idle-Zustand. RAM16 ist der letzte
Bootstatus (0 Initialisierung, 0x1601 Hack+ bereit,
0x1602 Classic bereit, 0x16FF Fehler), RAM17 ABI-Version 1,
RAM18 ein Storage-armed-Snapshot beim Start, nicht der
Beweis eines gemounteten Datenträgers. Staging und
Applikationsgrenzen hängen vom ROM-Profil ab; die Tabelle
gilt für die vollständige shell-run-Variante.

| RAM-Wörter (dezimal) | Verwendung |
|---|---|
| 0–4 | SP/LCL/ARG/THIS/THAT |
| 5–15 | Scratch / Bootstrap |
| 16–19 | Bootstatus, ABI, Storage-Snapshot, reserviert |
| 20–255 | Kernel mailbox, Dienste, Shell-/Dateisysteminterne Zustände |
| 256–3839 | Stack-Reservierung |
| 3840–4095 | 256-Wort Sektorpuffer |
| 4096–6143 | 4-KiB validierte Dateistaging-Region |
| 6144–6911 | 96 ursprüngliche 5×7-Glyphen à 8 Worte |
| 6912–9215 | Verzeichniscache: 256×9 Worte |
| 9216–9663 | ATX1-Interpreter, Stack, Locals, Output |
| 9664–9667 | RUN-Shell private Scratch |
| 9668–16383 | unreservierter interner RAM (noch kein Heap-Allocator) |
| 16384–24575 | Classic SCREEN |
| externer Gastwortbereich 0–8191 | Hack+ Monochrom-Framebuffer (Bank 0/1) |

Achtung: Die Software-Reservierung ist kein Hardware-Speicherschutz.
Das ATX1-Programmformat verhindert durch seine Interpreterregeln
beliebige Speicheradressierung; beliebige native Hack-Programme
könnten dagegen alle Gastregister und Kernel-RAM-Wörter verändern.

### 17.1.3 HAL: Tastatur, Timer, Sektorlesen

[services.asm](../Software/os/services.asm): RAM20 ist
0 uninitialisiert, 1 Classic-Tastatur oder 2 Hack+ Timer/Tastatur.
RAM21/22 zählen bearbeitete Timerereignisse (Low/High).
RAM23 enthält den aktuellen KBD-Wert, RAM24 zählt geänderte
Nichtnullsamples, RAM25 hält das letzte Nichtnullsample.
Ein High/Low/High-Snapshot mit Retry bei geändertem High-Wort
liefert einen kohärenten Zähler, solange ein vollständiger
32-Bit-Umlauf zwischen Lesezugriffen ausgeschlossen ist.
Der Handler verwendet IRQ2, erhöht Low und gegebenenfalls High,
quittiert Gerät und Controller und restauriert den Kontext über
IRQ_RETURN. Bei 50 MHz folgen nach dem ersten Countdown von
65.536 Takten 50.000 Takte je Ablauf. Pending kann zusammenfallen;
der Zähler misst bediente Ereignisse, keine garantierte Echtzeit.

[storage.asm](../Software/os/storage.asm) arbeitet mit der
Sektorsteuerung aus Kapitel 11, aber stellt dem Kernel folgende
einfachere Schnittstelle bereit. Die Adressen sind
RAM-Wortnummern, nicht Hardware-MMIO und kein fertig freigegebener
Anwendungs-Systemcall.

| Wort(e) | Vertrag im Storage-Profil |
|---|---|
| 27 | 1 = READ posten; HAL konsumiert und löscht |
| 28/29 | LBA Low/High vor dem Kommando |
| 30 | Timeout in bedienten Timerereignissen; 0=1000, 1..32767 erlaubt |
| 31 | 0 idle, 1 busy, 2 complete, 3 unsupported/unarmed, 4 Transport nicht idle, 5 device error, 6 timeout, 7 protocol, 8 invalid command/timeout |
| 32 | unveränderter Rohfehler aus STORAGE_ERROR |
| 33–41 | private Zustände und Zeit-/Indexzähler |
| 42 | Zähler verworfener überlappender Posts |
| 3840–4095 | Sektorpuffer (nur gültig wenn RAM27=0 und RAM31=2) |

Bei Classic oder nicht armed kommt keine Gast-MMIO-Anforderung
zustande. Der service-eigene READ wird eingereicht und in kleinen
Schritten bedient, sodass Vordergrund und Timer zwischen
Warte- und Kopierschritten weiterlaufen. Erst nach allen 256
Wörtern und ACK wird Status 2 veröffentlicht. Beim eigenen
Timeout wird ein busy READ abgebrochen, Fehler erfasst und
Status invalidiert. Ein unabhängiger Pollschrittzähler begrenzt
auch den Fall, dass der Timer nicht läuft. Eine andere
besitzende Operation wird niemals einfach beendet.
Ein neuer Befehl invalidiert vorherige Daten logisch; es gibt
kein Versprechen, den RAM-Puffer bei Fehler physisch zu nullen.
Alle direkten Sektor- und Dateisystemnutzer müssen serialisiert
sein. Im Shell-Profil besitzt die Shell die internen Mailboxen;
keine externen Anwendungszugriffe parallel dazu.

## 17.2 Der erste Dateisystemtreiber

### 17.2.1 Warum ein eigenes Dateisystem?

Ein Laufwerk liefert Sektoren, nicht Dateinamen. Eine
Dateizuordnungstabelle (FAT) ermöglichte auf Disketten und
Festplatten der Personalcomputer das flexible Verketten
von Datenclustern. Die [Microsoft FAT-Spezifikation v1.03 (2000)](https://www.pcjs.org/documents/papers/microsoft/MS_FAT_OVERVIEW_103-2000-12-06.pdf)
beschreibt die Entwicklung von FAT12/16/32 aus den frühen
DOS-Diskettenformaten. Die freie Zuordnung benötigt jedoch
eine sichere Aktualisierung von Tabelle, Verzeichnis und
Daten bei einem Schreibvorgang. AtlasFS v1 beginnt als
bewusst einfacheres, **unveränderliches read-only** Abbild:
sortiertes flaches Verzeichnis, zusammenhängende Extents,
keine Clusterkette, keine Unterverzeichnisse, kein Journaling.
Das Hostboot-FAT-Volume ist nicht AtlasFS. Linux mountet
den Gast nicht als FAT; es liefert nur Sektoren aus einem
explizit gewählten regulären Abbild.

Die normative Beschreibung liegt in
[Spec/atlasfs_v1.md](../Spec/atlasfs_v1.md).
Alle Sektoren haben 512 Bytes, alle Wörter Little Endian.
Das Abbild enthält 2..32767 Sektoren, maximal etwa 16 MiB;
höchstens 256 Dateien. Namen sind 1..16 ASCII-Zeichen,
erstes A-Z/0-9, danach A-Z/0-9/Punkt/Unterstrich/Bindestrich.
Keine Pfade oder Leerzeichen. Das Verzeichnis ist strikt
nach unsigned ASCII sortiert und aufgefüllt mit ausschließlich
Nullen. Die Dateiinhalte folgen lückenlos in Verzeichnisreihenfolge.
Eine Dateigröße ist 32 Bit; der gegenwärtige Gastleser
akzeptiert höchstens 4096 Byte vollständig geprüfter Daten.

```text
LBA 0              Superblock (512 Byte)
LBA 1 … N          16 Verzeichniseinträge je Sektor
LBA 1+N … Ende     Daten-Extents, exakt nullgefülltes Sektorende
```

| Superblock-Wort | Inhalt |
|---:|---|
| 0,1 | 0x5441,0x5346 (Bytes ATFS) |
| 2 | Revision 1 |
| 3 | Flags genau 1 (immutable/read-only) |
| 4 | Gesamte Sektoren 2..32767 |
| 5 | Verzeichnisstart genau 1 |
| 6 | Verzeichnissektoren max(1, ceil(Dateianzahl/16)) |
| 7 | Anzahl 0..256 |
| 8 | Datenstart 1 + Wort6 |
| 9 | sum16 aller Verzeichnissektoren |
| 10 | additives Negativ der übrigen Wörter modulo 65536 |
| 11–255 | reserviert und null |

| Eintragswort | Inhalt (16 Worte / 32 Bytes pro Eintrag) |
|---:|---|
| 0 | 1 aktiv, unbenutzter Eintrag komplett 0 |
| 1 | ASCII-Namenslänge 1..16 |
| 2–9 | zwei Namensbytes je Wort, niedriges Byte zuerst, Rest null |
| 10 | erster Daten-LBA, 0 nur bei leerer Datei |
| 11 | Sektoren: ceil(Dateibytes/512) |
| 12/13 | Bytelänge low/high |
| 14 | sum16 aller allozierten Dateiwörter einschließlich Pad |
| 15 | reserviert 0 |

sum16 addiert die Little-Endian-Wörter modulo 65536.
Diese Summen erkennen zufällige Beschädigung, sind aber
keine kryptographische Signatur oder Authentizität.
Alle Längen, Überläufe, reservierten Felder, Extents
und Reihenfolge werden separat geprüft, weil auch ein
falsches Abbild eine passende Summe besitzen kann.

### 17.2.2 Beispiel eines vollständigen Abbilds

Wir erstellen ein 2048-Byte-Abbild mit HELLO.TXT (ABC ohne
Newline) und SUM.ATX (32 Bytes, unten beschrieben).
LBA 0 Header, LBA 1 Verzeichnis, LBA 2 Text mit 509 Nullbytes,
LBA 3 Programm mit 480 Nullbytes. Das erste Wort der Textdatei
ist 0x4241 (A im niedrigen Byte, B im hohen Byte); danach
0x0043. Summe 0x4284 (0x4241+0x0043).
Das erste Verzeichniselement enthält in Wort 2 0x4548
(HE), Wort 3 0x4C4C (LL), Wort 4 0x2E4F (O.),
Wort 5 0x5854 (TX), Wort 6 0x0054 (T).
Der komplette Header in Wortdarstellung lautet:

```text
5441 5346 0001 0001 0004 0001 0001 0002 0002 B967 9F06
... 245 Nullwörter ...
```

B967 ist die Summe des vollständigen Verzeichnisses;
9F06 ergänzt die Header-Summe auf null modulo 65536.
Die zweite Datei hat sum16=0x85E3.
[check_storage_examples.py](labs/check_storage_examples.py)
vergleicht jedes Feld und die tatsächlichen gepaddeten
Datensektoren mit dem Produktions-Codec und lehnt ein
verfälschtes Datenbyte nachweislich ab.

Der Interpreter wird noch nicht durch eine formatierte
Rohkarte gestartet. Für eine eigene reguläre Image-Datei
gibt es ein Offline-Werkzeug [atlasfs.py](../Software/tools/atlasfs.py).
Es verlangt explizite NAME=Datei-Zuordnungen und ein
neues Ausgabefile, überschreibt nicht. Beispiel, wenn
die genannten lokalen Beispieldateien bereits existieren:

```sh
python3 Software/tools/atlasfs.py pack atlas-volume.img HELLO.TXT=hello.txt SUM.ATX=sum.atx
python3 Software/tools/atlasfs.py inspect atlas-volume.img
```

### 17.2.3 Native Mount-, Lookup- und File-Reader-Verträge

MOUNT beginnt in [filesystem.asm](../Software/os/filesystem.asm)
mit einer vollständigen Headerprüfung. Danach
[fs_directory.asm](../Software/os/fs_directory.asm) prüft
alle Directory-Sektoren, Extents und die abschließende Summe.
Ein gültiger Header allein ist kein Mount. Lookup liest
das vollständige Verzeichnis erneut, inklusive aller Einträge
nach dem Treffer; die Anfrage wird vorher eingefroren.
[fs_lookup.asm](../Software/os/fs_lookup.asm) und
[fs_file_read.asm](../Software/os/fs_file_read.asm)
liefern erst vollständig validierte Ergebnisse.

| Gast-RAM-Wort(e) | Vertrag |
|---|---|
| 43 | Kommando 1 Header, 2 Directory, 3 Lookup, 4 File READ |
| 44 | Status 0 idle, 1 Header active, 2 Header valid, 3 I/O/unavailable, 4 malformed, 5 invalid cmd, 6 sector busy, 7 scan active, 8 directory valid, 9 matched, 10 missing, 11 file active, 12 verified data, 13 too large |
| 45–49 | Gesamtlänge in Sektoren, Directory-Sektoren, Dateizahl, Datenstart, erwartete Directory-Summe |
| 93 | Query-Bytelänge |
| 94–101 | Query acht Wortpaare, Nullpad |
| 110–114 | Treffer-LBA, Sektoren, Bytezahl Low/High, gespeicherte Summe |
| 131 | exakt validierte Dateigröße in Bytes (max. 4096) |
| 4096–6143 | vollständig verifizierter Dateipuffer bei Status 12 |

Neue Befehle setzen den vorherigen Veröffentlichungserfolg
zurück. Verbrauch von Daten nur wenn RAM43=0 und der passende
Status erreicht ist; der Caller darf keine private
Zwischenvariable als öffentliche Information ansehen.
Ein größerer File-READ wird ohne Leseauftrag auf Datenextents
abgelehnt. Leere Datei benötigt keinen Daten-READ.
Die Prüfschritte verifizieren außerdem das letzte High-Byte
eines ungeraden Dateiende und die restlichen Pad-Wörter.
Nach Medienfehler ist eine neue Volume-Verifikation erforderlich.
Ein entdecktes Timing-Problem bei der Dispatcher-Mailbox
(ein neuer Post zwischen zwei RAM43-Abfragen) wurde durch
genau einen Snapshot des Befehls je Dispatch korrigiert.
Das ist ein typisches Embedded-Softwareproblem, unabhängig
von der Taktgenauigkeit: Ein Wert darf nicht zweimal mit
unterschiedlichen Entscheidungsfolgen abgerufen werden.

## 17.3 ATX1: ein begrenztes Programmformat

Hack verwendet Harvard-Architektur; Daten-RAM ist nicht
automatisch ausführbarer Instruktionsspeicher. Damit RUN
trotzdem bereits Programme starten kann, führt die native
Hack+-ROM eine kleine Stack-Maschine aus. ATX1 ist nicht Jack-VM-
Bytecode, keine neue physische CPU-Instruktion und kein Hostprogramm.
Der Interpreter in [atx.asm](../Software/os/atx.asm) begrenzt
die private Adressierung; keine Gast-MMIO-/Hostzugriffe möglich.
Es gibt noch keinen Compiler nach ATX1; spätere BASIC-
Übersetzung kann dieses Format als Ziel bewerten.

| Header-Byteoffset | Inhalt |
|---|---|
| 0–3 | ASCII ATX1 |
| 4 | u16 Revision 1 |
| 6 | u16 Headerlänge (16) |
| 8 | u16 Instruktionszahl 1..1020 |
| 10 | u16 Einstieg: Instruktionsindex < Anzahl |
| 12 | u16 Schrittbudget 1..4096 |
| 14 | u16 Flags 0 |

Dateilänge exakt 16 + 4×Instruktionszahl, keine Anhänge.
Jede ATX-Instruktion besteht aus zwei Little-Endian-u16
Wörtern: Opcode und Operand. Die gesamte Datei einschließlich
nicht erreichbarer Instruktionen wird vor Ausführung validiert.
Der Stack hat 64 Wörter, die Locals 64 Wörter (Null bei
jedem Start), gepufferte Ausgabe maximal 256 ASCII-Bytes.
Ein Fehler veröffentlicht weder Teiloutput noch Ergebnis.
Alle folgenden Opcodes sind tatsächlich unterstützt:

| Opcode dezimal | Mnemonic | Operand | Stackwirkung |
|---:|---|---|---|
| 0 | HALT | 0 | genau ein Ergebniswert erforderlich |
| 1 | PUSH | u16 | → Wert |
| 2 | DROP | 0 | a → |
| 3 | DUP | 0 | a → a a |
| 4 | SWAP | 0 | a b → b a |
| 5 | ADD | 0 | a b → a+b mod 65536 |
| 6 | SUB | 0 | a b → a-b mod 65536 |
| 7 | AND | 0 | a b → a AND b |
| 8 | OR | 0 | a b → a OR b |
| 9 | XOR | 0 | a b → a XOR b |
| 10 | NOT | 0 | a → bitweises NOT |
| 11 | EQ | 0 | a b → 0xFFFF bei gleich, sonst 0 |
| 12 | LT | 0 | a b → 0xFFFF bei signed a<b, sonst 0 |
| 13 | JMP | Zielindex | kein Stackeffekt |
| 14 | JZ | Zielindex | a →; Sprung wenn a=0 |
| 15 | LOAD | 0..63 | → local[index] |
| 16 | STORE | 0..63 | a → local[index]=a |
| 17 | PUTC | 0 | a → LF oder ASCII 32..126 puffern |

Die vier Wörterpaare (1,21),(1,21),(5,0),(0,0) ergeben
PUSH 21, PUSH 21, ADD, HALT. Nach dem Header folgen
exakt 16 Codebytes. Die gesamte in Abschnitt 17.2.2
verwendete SUM.ATX-Datei sieht so aus:

```text
41 54 58 31 01 00 10 00 04 00 00 00 04 00 00 00
01 00 15 00 01 00 15 00 05 00 00 00 00 00 00 00
```

| PC (ATX, nicht Hack-PC) | Instruktion | Stack danach |
|---:|---|---|
| 0 | PUSH 21 | 21 |
| 1 | PUSH 21 | 21,21 |
| 2 | ADD | 42 |
| 3 | HALT | Ergebnis 42, 4 Schritte |

Ein Interpreter-Aufruf beginnt bei ATX_RUN, benötigt
Filesystemstatus 12, RAM131 und gültige Stagingregion.
RAM9216 enthält die Rücksprungadresse des vertrauenswürdigen
Kernelcallers, die ATX nicht ändern kann. RAM9217 Status
(0 running, 1 Erfolg, 2 Format, 3 Stack, 4 PC, 5 Budget,
6 Output); 9218 Ergebnis, 9219 Ausgabeanzahl, 9220
Schrittzahl. 9221–9279 intern; 9280–9343 Operandenstack,
9344–9407 Locals, 9408–9663 Ausgabepuffer.
Ein Fehler lässt Status sichtbar, aber Ergebnis, Anzahl
und Schrittzahl werden null. Die privaten Bytes werden
nicht als gültiger Output publiziert.

Das Labor [check_storage_examples.py](labs/check_storage_examples.py)
erzeugt und prüft das Abbild, führt SUM.ATX im separaten
Python-ATX-Modell und im tatsächlichen assemblierten
Hack-Interpreter mit unabhängigem CPU-Oracle aus.
Beide ergeben 42 in vier Schritten. Die RTL-Regression
führt 196 ATX-Fälle auf der CPU aus; insgesamt
1.005.902 abgeschlossene Hack-Instruktionen.
Der vollständige Shell-RUN-Pfad wurde zusätzlich mit
87.002 echten Top-RTL-Checks verifiziert, jedoch nur
mit synthetischem HPS/DDR, nicht auf physischer Hardware.
[ATX1-Spezifikation](../Spec/atlas_program_v1.md).

### 17.3.1 Wie aus einem Ausdruck Maschinenbefehle werden

Ein Ausdruck 21+21 in einer zukünftigen höheren Sprache
wird durch Lexer/Parser zu zwei Zahlen und einer Operation.
Für Hack-Assembly kann die Folge @21; D=A; @21; D=D+A
direkt die vorhandene ALU nutzen. Für ATX1 produziert ein
Compiler stattdessen zwei PUSH-Operanden und ADD. Ein
Jack-Compiler dagegen erzeugt derzeit Jack-VM-Kommandos
(`push constant 21`, `push constant 21`, `add`), die
ein VM-Übersetzer in Hack-Assembler überführt. Eine ähnliche
Oberflächensyntax macht die Ziel-ABIs nicht kompatibel.
Eine native Freigabe erfordert definierte Speichersegmente,
Funktionsaufruf-/Rücksprungkonvention, Runtime, Bibliotheken
und getesteten OS-Link. Die ausführliche Sprachentwicklung
(Atlas BASIC, Jack und optionaler C-Compiler) bleibt
eigener zukünftiger Buchteil. Keine vorgetäuschten
BASIC-/C-Systemfunktionen. Der aktuelle Host-Jack-Compiler
kann die in Kapitel 10 und 11 angebotenen Quellbeispiele
in VM-Code übersetzen; damit ist die native Laufzeit
noch nicht abgenommen.

### 17.3.2 Konsole und Shell als native Komponenten

Die [console.asm](../Software/os/console.asm) zeichnet eine
originale 5×7-Pixelfont in ein 16-Pixel-Raster, 32 Spalten ×
28 Zeilen unterhalb des Bootbanners. Glyphen werden auf
der CPU aus RAM geladen; kein Host-Overlay. Ein Zeichen
pro Mailboxaufruf: RAM145 Zeichen, RAM146=1 Anfrage,
RAM147 Status 0 initial, 1 busy, 2 fertig, 3 invalid.
RAM142=2 bereit, 143 Spalte, 144 Zeile. CR/LF und Backspace
innerhalb der Zeile sind definiert, andere Steuerzeichen
werden ersetzt. Am unteren Rand wird der Terminalbereich
gelöscht und zur oberen Zeile zurückgekehrt, kein flüssiges
Scrolling. Bank 0 wird nach dem Rendering wiederhergestellt.
Die Shell besitzt in dieser ROM den Konsolenbereich,
verwendet 24-Zeichen-Eingabe, verwirft überlange Zeilen
vollständig, verhindert Löschen des Prompts und nimmt
Tastencode-Samples (keine Ereignisqueue) entgegen.

| Kommando | Tatsächliche Funktion im RUN-Profil |
|---|---|
| HELP | lokale Befehlshilfe |
| VERSION | ROM-Versionstext |
| MOUNT | Header und gesamtes Verzeichnis validieren |
| DIR | erste Seite validierter Namen (bis 16) |
| MORE | nächste Seite, sonst END OF DIRECTORY |
| TYPE NAME | vollständige validierte Datei bis 4 KiB als Text ausgeben |
| RUN NAME | vollständige validierte Datei als ATX1 interpretieren |

Die 256 Namen werden erst nach kompletter erfolgreicher
Verzeichnisprüfung als Cache veröffentlicht. DIR/MORE
lesen aus diesem Cache ohne neue Host-I/O; TYPE und RUN
wiederholen dagegen die Lookup-Verifikation. Eingabebefehle
sind case-insensitive, Namen werden zu kanonischem
Uppercase normalisiert. Kein Pfad, keine Shell-Escape-
Interpretation und kein direkter Hostbefehl. RUN veröffentlicht
geprüften Programmoutput mit RUN OK und vier Hexziffern,
bei Fehler nur die ATX-Fehlermeldung. Die folgenden
Konsolenkommandos betreffen die mitgelieferte Demo,
nicht automatisch das separate SUM.ATX-Laborabbild.
Der Browser-Simulator ist der derzeitige sichere Testweg.

## 17.4 Praxisübung: den Computer im Browser starten

1. Lade [Atlas-16 OS Runtime 0.3](../Software/simulator/Atlas-16-OS-Runtime-0.3.html)
   herunter und öffne die HTML-Datei lokal.
2. Wähle Hack+ und starte die ROM.
3. Gib `MOUNT`, `DIR` und bei Bedarf `MORE` ein.
4. Gib `RUN HELLO.ATX` ein; das Programm erzeugt Text und den
   Rückgabewert 0x002A (42).
5. Gib `RUN COUNT.ATX` ein; ein natives Schleifenprogramm zählt
   von fünf bis eins.
6. Starte die Runtime im Classic-Modus. Die Konsole bleibt nutzbar,
   der erweiterte Speichertransport dagegen nicht.

Erwartete Resultate sind funktional, nicht taktgenau. Keine
Farbe, Sprites, Sound oder Ethernet über den Browser versprechen:
Diese Runtime modelliert die für den ROM-Stand notwendigen
Geräte. Enthaltene Gast-ROM und Demo-Abbild sind die Grundlage
für reproduzierbare Tests.

```sh
python3 Tools/build_atlas_os_boot.py --shell-run build/atlas-run
python3 Tools/test_atlas_shell_run_oracle.py
python3 Tools/test_atlas_os_boot.py --shell-run
```

Der letzte Test benötigt Icarus Verilog; die Runtime selbst
benötigt weder Python noch Internet. Für weitere Details
siehe [Simulator-README](../Software/simulator/README.md).

## 17.5 Die native Entwicklerkonsole

Ein Monitor ist ein kleines Systemprogramm zum Untersuchen
von Maschinenbefehlen und später auch von Speicher und Registern.
Die experimentelle AtlasOS-Shell enthält mit `--monitor` bereits
einen nativen Assembler und Disassembler für **ein Maschinenwort**
sowie einen kleinen Programmpuffer.
Das ist keine Übersetzung durch den angeschlossenen PC: Die
Routinen laufen als Hack-Assemblercode auf der Gast-CPU.

~~~
ATLAS> ASM @32767
0x7FFF
ATLAS> ASM D=M+1;JGT
0xFDD1
ATLAS> DISASM FDD1
D=M+1;JGT
~~~

Beim letzten C-Befehl ist die Bitfolge
`111 | 1 | 110111 | 010 | 001`: C-Präfix, M-Operand,
ALU-Steuerbits, Ziel D und Sprungbedingung JGT.
Der Parser prüft zunächst die Trennzeichen, vergleicht
die Teilzeichenketten mit den kanonischen ISA-Tabellen und addiert
die drei disjunkten Bitfelder zum C-Präfix. Bei einem A-Befehl
wird die Dezimalzahl vor jeder Multiplikation auf Überlauf geprüft.
Der Disassembler zerlegt das Wort mit Bitmasken; er lehnt nicht
definierte Kodierungen ab, anstatt einen erfundenen Befehl anzuzeigen.

| Privater RAM-Bereich (Wortadresse) | Aufgabe |
|---|---|
| 14110–14112 | Maschinenwort, Status, Rücksprungadresse |
| 14113–14119 | Parser und Zeichenzeiger |
| 14120–14131 | Ergebnispuffer, maximal elf Zeichen plus Null |
| 14132–14139 | Kommando- und Hexadezimalumwandlung |
| 14140–14142 | Anzahl und interner Prüfzustand |
| 14200–14327 | 128 reservierte Programmwörter |

Der Monitor nutzt die vorhandene Shell-Warteschlange und führt
das betrachtete Maschinenwort niemals aus. Die vollständige
Codeerzeugung ist in [atlas_monitor_asm.py](../Tools/atlas_monitor_asm.py)
nachvollziehbar. Der unabhängige Hack-Befehlsoracle prüft alle
1.792 kanonischen C-Kombinationen in beiden Richtungen, ungültige
Kodierungen und numerische Grenzen. Beispiele selbst überprüfen:

```sh
python3 Tools/build_atlas_os_boot.py build/atlas-monitor --monitor
python3 Tools/test_atlas_monitor_guest.py
python3 Tools/test_atlas_monitor_shell.py
python3 Tools/test_atlas_monitor_buffer_rtl.py
```

Mit `PUT @42` und `PUT D=A` werden zwei übersetzte Wörter
in den Programmpuffer geschrieben. `LIST 1` zeigt `D=A`,
`MONLEN` meldet `WORDS 2`, `MONCLR` leert ihn logisch.
Der erste Eintrag hat Index 0. In der eigenständigen
[Monitor Runtime 0.6](../Software/simulator/Atlas-16-OS-Runtime-0.6-Monitor.html)
lässt sich dieselbe ROM offline im Browser ausprobieren.
Ein voller Puffer oder ungültiger
Index wird abgewiesen; nach dem Löschen sind alte Wörter
nicht mehr adressierbar. Die RTL-CPU-Prüfung mit synchronem
ROM-Lesezugriff und Test-RAM prüft 155 Kommandos, darunter
Puffergrenzen und absichtlich beschädigte Zählerwerte. Im vollständigen RTL-System mit
HPS-Testdienst wurden die Tastatur, diese Befehle und die
Textausgabe danach mit 548.391 Prüfungen bestätigt; es gab keine
Sektorübertragung und keine Änderung des Testdateisystems.

### Marken und Vorwärtsreferenzen

Bei einem klassischen Zwei-Pass-Assembler werden Marken zuerst
gesammelt und anschließend beim Erzeugen der Maschinenwörter
aufgelöst. Das interaktive Werkzeug erhält Befehle nacheinander.
Deshalb verwaltet das zusätzliche Profil `--monitor-symbols`
16 benannte Marken und je ein Korrekturkennzeichen pro
Programmwort. Eine Marke ist eine ROM-Wortadresse, keine
RAM-Adresse. Im Monitor sind Namen auf acht Zeichen beschränkt
(Großbuchstaben, Ziffern und Unterstrich, erster Buchstabe A–Z).
Die klassischen Symbole R0 bis R15, SP, LCL, ARG, THIS, THAT,
SCREEN und KBD sind vordefiniert und können nicht überschrieben
werden.

~~~
ATLAS> PUT @EXIT
FORWARD LABEL
ATLAS> LIST 0
UNRESOLVED LABEL
ATLAS> PUT 0;JMP
0xEA87
ATLAS> LABEL EXIT
LABEL DEFINED
ATLAS> LIST 0
@2
~~~

Beim ersten PUT wird ein Platzhalter mit einem Verweis auf die
noch undefinierte Marke gespeichert. Nach dem zweiten PUT hat
der Puffer zwei Wörter. LABEL EXIT speichert den Wert 2 und
korrigiert ausschließlich die auf EXIT verweisenden Wörter.
Aus der vorherigen 0 wird die A-Instruktion 0x0002.

| Private Wortadresse | Feld |
|---|---|
| 14143 | Anzahl der Marken, 0 bis 16 |
| 14464–14623 | 16 Einträge: Länge, acht Zeichen, Wert |
| 14624–14751 | 128 Korrekturkennzeichen: 0 = aufgelöst |

Die RTL-CPU-Prüfung enthält 183 Kommandos, darunter die
Korrektur sämtlicher 128 Wörter und die Prüfung jeder gültigen
Adresse und ihres Kennzeichens. In der
[Symbol Runtime 0.7](../Software/simulator/Atlas-16-OS-Runtime-0.7-Symbols.html)
kann der Benutzer die vollständig aufgelösten Wörter mit
„.hack exportieren“ als 16-stellige ASCII-Binärzahlen herunterladen.
Dabei liest der Browser nur den Programmpuffer; das ist noch
kein Schreibzugriff des AtlasOS auf das physische Dateisystem.
Nicht aufgelöste Marken oder ungültige Wörter verhindern den
Export.

Die [Exchange Runtime 0.8](../Software/simulator/Atlas-16-OS-Runtime-0.8-Exchange.html)
ergänzt in einem eigenen ROM-Profil auch die Gegenrichtung.
Die .hack-Datei muss aus 1 bis 128 gültigen 16-Bit-Binärzeilen
bestehen. Erst nach Prüfung der gesamten Datei werden ihre
Wörter einzeln als `PUTHEX`-Kommandos über die Gasttastatur
gesendet. Das gastseitige Programm prüft jedes Wort nochmals
mit der Disassembler-Routine, schreibt genau ein gültiges
Wort und bestätigt den neuen Pufferstand. Der Browser greift
nicht schreibend auf den Programmspeicher zu.

Ein vorhandenes Programm wird dabei nicht automatisch gelöscht.
Der Anwender exportiert es gegebenenfalls zuerst und gibt
`CLR` ein. Bei einem Abbruch bleibt der bereits bestätigte
Anfang des Programms erhalten. Diese Wiederverwendung der
Kommandozeile vermittelt denselben Ein- und Ausgabeweg wie
bei der manuellen Eingabe; sie ist kein Ersatz für einen
späteren nativen Dateisystemtreiber.

Die nächste Etappe ergänzt native Dateiverwaltung und
einen Texteditor.
Serielle Ausgabe sowie TCP-/SSH-Verbindungen sind geplant.
Schreiben von Dateien und das Laden echter nativer ROM-Programme
benötigen einen eigenen geprüften Vertrag. Die Einwortübersetzung
ist kein neuer Hardwareblock und keine Freigabe des echten FPGA.

---


## 17.6 Der erste ROM-Kaltstart als separates FPGA-Testprojekt

![Tatsächlicher AtlasOS-0.1-Bildschirm nach VERSION, MOUNT und RUN im funktionalen Simulator (logischer 512×256-Ausschnitt)](figures/atlasos-native-rom-screen.svg)

Der Screenshot ist nicht gezeichnet worden, sondern aus den
8.192 16-Bit-Worten des originalen AtlasOS-ROMs im Simulator
entstanden. Die native Kommandozeile hat VERSION ausgeführt,
ein virtuelles AtlasFS-Abbild eingebunden und das Beispielprogramm
HELLO.ATX gestartet. Dessen Ergebnis 0x002A (dezimal 42)
wird vom laufenden Gast ausgegeben. Ein grafischer Desktop ist
noch Gegenstand der nächsten Entwicklungsstufen.

Um einen ersten realen Kaltstart ohne Abhängigkeit von
SDRAM, Linux-Boot und HPS-Brücke zu ermöglichen, haben wir
ein separates Classic-Testprojekt für den DE10-Nano
erstellt. Es benutzt dieselbe echte Hack-CPU, ihren
Instruction-BRAM, den synchronen Arbeitsspeicher
und den Monochrom-Bildspeicher.

```mermaid
flowchart TD
    A["Quartus: rom_test.hex"] --> B["Initialisierter Instruction-BRAM"]
    B --> C["Hack-CPU startet am PC 0"]
    C --> D["Gast prüft und löscht Screen"]
    D --> E["ATLAS16 / ATLAS>"]
    F["KEY1 + SW0"] --> G["Keyboard-Ereignisse"]
    G --> C
    E --> H["Native HELP / VERSION Antwort"]
```

Der Compiler legt die 6.960 tatsächlichen Instruktionen
des einfachen Shell-Profils im Instruction-ROM ab.
Dieses Profil benötigt keinen HPS-Loader. Das sind
keine vorgerenderten Buchstaben: Der Gast initialisiert
seine eigene Schrift und schreibt die Pixel über die
CPU in den Screen-RAM. Der Taster KEY1 löst einen echten
Tastencode-Ablauf aus: SW0 wählt HELP oder VERSION.
Der Test wartet nach jedem Zeichen darauf, dass der
Gast das Ereignis quittiert. Ein gehaltenes Signal
wird nicht als Folge beliebiger Tasten interpretiert.

Die RTL-Tests haben mehr als drei Millionen Prüfungen
bestanden, darunter den Kaltstart, einen vollständigen
Bildschirm, zwei echte Gastkommandos und einen erneuten
Kaltstart. Weitere zwei Millionen Prüfungen betreffen
die Tasterentprellung und die Ansteuerung des HDMI-
Bausteins im Board-Wrapper. Es handelt sich bislang
zunächst um simulierte Schaltungen. Der anschließende
reale Quartus-Lite-Fit (Cyclone V 5CSEBA6U23I7) vom
27. Dezember 2026 bestätigte alle 40 Pinzuordnungen,
die 32.768 × 16 Bit große initialisierte ROM-Struktur
und sämtliche 40 gemeldeten Timing-Werte in vier
PVT-Modellen: kleinste Setup-Reserve +6,557 ns,
kleinste Hold-Reserve +0,166 ns. Kein illegaler oder
unbeschränkter Takt. Der Fit benötigt 351 ALMs,
389 Register und 112 M10K-Blöcke. Der externe
asynchrone Reset und die I/O-Standardtreiberwarnungen
sind keine endgültige Board-Timing-Abnahme. Beim
anschließenden isolierten temporären JTAG-Kaltstart
am 27. Dezember 2026 war auf dem echten HDMI-Monitor
ATLAS16 mit dem nativen Prompt ATLAS> zu sehen.
Anschließend bestätigte der Benutzer, dass beide
Tasterkommandos HELP und VERSION auf dem echten
Rechner funktionieren. Damit ist der erste native
Hardware-ROM-Meilenstein bestanden, jedoch noch
kein Vollsystemtest. Der Test verändert weder
die Micro-SD-Karte noch
das bisherige Hack+-Projekt.
Der [Versuchsbericht](../Spec/atlas_os_rom_selftest.md)
erklärt den sicheren Testablauf.

## 17.7 Datenaustausch mit heutigen Windows- und Linux-Computern

Eine Eigenentwicklung wird erst praktisch, wenn
wir Dateien auf und von ihr übertragen können.
Anstelle eines kompletten FAT32- oder ext4-Treibers
in Hack-Assembler nutzen wir den vorhandenen ARM-
Prozessor. Für Version 1.0 soll ein gewöhnlicher
FAT32-Austauschordner auf der Atlas16-SD-Karte
mit Windows und Linux direkt lesbar sein.
Derselbe Ordner soll auch per Netzwerk erreichbar
werden. Nur der HPS verwaltet das standardisierte
Dateisystem; AtlasOS nutzt weiterhin seine
kleine, eigene Dateischnittstelle.

```mermaid
flowchart LR
    A["Windows / Linux PC"] --> B["Normaler Ordner auf FAT32-SD"]
    A -. "später authentifiziertes Netzwerk" .-> B
    B --> C["HPS: verifizierter AtlasFS-Snapshot"]
    C --> D["Sektordienst / Mailbox"]
    D --> E["AtlasOS: MOUNT, DIR, TYPE, RUN"]
```

In der ersten Ausbaustufe nimmt das plattformübergreifende
Python-Werkzeug ganz gewöhnliche Dateien aus einem
Ordner und erzeugt daraus ein neues geprüftes
AtlasFS-Abbild. Dateinamen werden kanonisiert
(Großbuchstaben, höchstens 16 ASCII-Zeichen).
Doppelte Namen, Unterordner, Geräte und symbolische
Links werden nicht einfach ignoriert oder verfolgt,
sondern als Fehler behandelt. Auf Linux lautet
der Aufruf beispielsweise:

```text
python3 atlas_exchange.py snapshot ATLAS-EXCHANGE exchange.img
python3 atlas_exchange.py export exchange.img ATLAS-EXPORT
```

Unter Windows kann man dafür ebenfalls Python 3 verwenden
(`py -3` anstelle von `python3`). Bestehende Dateien und Ordner
werden nicht überschrieben; die Daten werden beim Import
und Export bytegenau überprüft. Die eigenständige
Windows-/Linux-Vorschau enthält ein Beispielabbild
und den funktionalen AtlasOS-Simulator. Man kann damit
eine PC-Textdatei über MOUNT und TYPE öffnen und ein
übertragenes ATX1-Programm mit RUN ausführen.

Der C-Sektordienst wurde zusätzlich mit dem tatsächlichen
Avalon-MM und den RTL-Sektorregistern gekoppelt.
Sämtliche Sektoren eines solchen Snapshots wurden
gelesen und verglichen. Ein absichtlich angeforderter
Gast-Schreibvorgang wird bei einem schreibgeschützten
Abbild abgewiesen, dessen SHA256 unverändert bleibt.
Das ist bereits eine überprüfte Austauschgrundlage.
Die automatische Live-Anbindung des gewöhnlichen
SD-Ordners und der bidirektionale Gast-Schreibzugriff
sind noch zu implementieren. Der Austauschdienst
darf weder einen aktiven Snapshot unbemerkt ersetzen
noch ungefragt Netzwerkfreigaben aktivieren.

### 17.7.1 Warum ein laufender Gast einen eigenen Medienvertrag braucht

Der HPS darf nicht einfach eine Datei öffnen und beliebige
FPGA-Register beschreiben. Unser Full-Profile besitzt zunächst
einen verifizierten Speicherbereich und hält die CPU an. Erst
ARM → START → ROM laden → RUN führt zu einem aktiven Gast.
Jeder erfolgreiche RUN nach einem ROM-Ladevorgang eröffnet
eine neue logische Laufnummer (Epoch). Der Dienst in
[atlas_ddr_exchange.c](../Software/tools/atlas_ddr_exchange.c)
bindet genau einen geöffneten, schreibgeschützten Snapshot
an diese Laufnummer. Ein zweiter Dienst darf dieselbe Sitzung
nicht übernehmen.

```mermaid
flowchart TD
  A["ARM: geprüfter Speicherbereich"] --> B["START: CPU im Loader-Hold"]
  B --> C["ROM laden und RUN bestätigen"]
  C --> D["Neue Laufnummer"]
  D --> E["Snapshot nur lesend öffnen"]
  E --> F["HPS-Sektorservice, Token und LBA"]
  F --> G["AtlasOS liest 512-Byte-Sektoren"]
  G --> F
  D --> H["Neues ROM / Halt / Linkfehler / REVOKE"]
  F --> H
  H --> I["Zugriff gesperrt; keine automatische Wiederholung"]
```

Vor und nach jedem Sektorregisterzugriff werden die
Identität, ABI, vollständige DDR-Freigabe und der RUN-Status
geprüft. Sektorregister liegen an HPS-Wortadressen 0x10–0x1A,
nicht bei den gleichnamigen CPU-Wortadressen. Der getrennte
Tastaturpfad schreibt nur einzelne erlaubte Hack-Tastencodes
an HPS-Wort 5; die CPU liest KBD bei 0x6000. Für die erste
Ausbaustufe werden druckbares ASCII, Enter, Backspace und
Loslassen unterstützt. Der Hostdienst benutzt keine
beliebigen MMIO-Adressen; er öffnet keinen physischen
Speicher. Die bisherige physische Boot-CLI bleibt unverändert.
Ein Reset, ein neuer ROM-Ladevorgang oder eine unklare
Zugriffsbestätigung sperrt den Dienst. Das Schließen der
Hostdatei ersetzt nicht den kontrollierten REVOKE des
DDR-Besitzers.

**Experiment:** Die kleine echte Hack+-Routine
[atlas_exchange_guest.asm](../Tools/atlas_exchange_guest.asm)
wartet auf das ARMED-Bit, fordert LBA 0 an und liest die ersten
beiden Wörter des AtlasFS-Headers über die CPU-Register
STORAGE_STATUS, STORAGE_INDEX und STORAGE_DATA. Sie speichert
sie in RAM[123] und RAM[124]. Ein anschließendes Tastaturzeichen
landet in RAM[125]. Der Host öffnet dabei ein normales,
vom Python-Programm erzeugtes Snapshot-Image und bedient
die echte Avalon-Sektortransport-RTL. Die RAM-Beobachtung
existiert nur im Testbench; es gibt keinen Hardware-Debugzugriff.
Die Datei bleibt unverändert. Ein absichtlicher WRITE auf
LBA 0 wird vom Hostdienst zurückgewiesen. Ein neuer ROM-Lauf
macht die alte Medienbindung ungültig.

Anschließend haben wir das vollständige native OS mit 11.512
ROM-Wörtern über denselben C-Loader und die tatsächliche
CPU-/Avalon-/Sektor-/DDR-Guard-RTL gestartet. Keine direkten
Testbench-Schreibzugriffe ersetzten die Gastbefehle. Mit
normalen PC-Dateien als Quelle hat MOUNT zwei Sektoren gelesen,
TYPE LETTER.TXT weitere zwei und RUN HELLO.ATX die letzten zwei.
Das ATX-Programm lieferte dezimal 42. Auch jedes Zeichen der
Textdatei und der Programmantwort wurde im tatsächlichen
Framebufferspeicher mit der Schrift verglichen. 619.373
Prüfungen bestanden; das Abbild blieb bytegenau unverändert.
Der DDR-Speicher in diesem Versuch ist ein kontrolliertes
Simulationsmodell, nicht die physische SD-Karte oder HPS-Bridge.

### 17.7.2 Versionen statt eines veränderlichen Laufwerks

Was geschieht, wenn auf dem PC jemand eine Textdatei ändert,
während AtlasOS gerade ihre Sektoren liest? Würde das alte
Abbild in-place überschrieben, könnten das Verzeichnis und
die gelesenen Daten unterschiedlichen Versionen entstammen.
Das Betriebssystem sähe ein scheinbar defektes Laufwerk.
Deshalb trennen wir den Arbeitsordner vom Medienkatalog.

```mermaid
flowchart LR
  A["FAT32: offene PC-Dateien"] --> B["Inventar / begrenzter Lesezugriff"]
  B --> C["AtlasFS: Verzeichnis und Sektoren prüfen"]
  C --> D["Private Linux-Stagingdatei"]
  D --> E["fsync, Modus 0444, atomarer Link"]
  E --> F["SHA256.atlasfs Version 1"]
  E --> G["SHA256.atlasfs Version 2"]
  F --> H["RUN 1: bereits geöffnetes Medium"]
  G -. "erst ausdrücklich im neuen RUN wählen" .-> I["RUN 2"]
```

Der Linux/HPS-Publisher erweitert
[atlas_exchange.py](../Software/tools/atlas_exchange.py)
um den Befehl `publish`. Der Administrator stellt zwei getrennte
Verzeichnisse bereit; der Katalog selbst ist privat (0700),
gehört dem Publisher und liegt auf einem Linux-Dateisystem mit
Hardlink- und Verzeichnis-fsync-Unterstützung (z. B. ext4).
Die Quelldateien können auf FAT32 liegen. Der Katalog ist
nicht der gemeinsam beschreibbare PC-Ordner. Elternpfade und
Mount-Konfiguration werden vom Administrator kontrolliert.
Für einen gewöhnlichen Linux-PC-Test:

```text
mkdir -m 700 atlas-katalog
python3 atlas_exchange.py publish ATLAS-EXCHANGE atlas-katalog
```

Der Publisher öffnet den Quellordner ohne symbolischen Link,
hält dessen Verzeichnisdeskriptor fest und inventarisiert
die flachen Dateinamen. Jeder regulären Datei werden Gerät,
Inode, Länge, Änderungs- und Metadatenzeit zugeordnet.
Der eigentliche Lesezugriff prüft dieselbe Identität am
geöffneten Dateideskriptor, nicht nur am Dateinamen.
Hardlinks, symbolische Links, fremde Geräte, Unterordner,
Namenskollisionen und Größenüberschreitungen werden abgelehnt.
Das Inventar wird nach dem Lesen erneut verglichen.
Bearbeitungen während des Imports sind trotzdem zu pausieren:
Das ist kein transaktionaler FAT32-Snapshot und schützt
nicht gegen einen privilegierten Administrator, der bewusst
die Medien verändert.

Das fertige Bild wird erneut geparst. Sein SHA256 bestimmt
den Dateinamen. Eine exklusive temporäre Datei wird vollständig
geschrieben und auf 0444 (nur lesbar) gesetzt;
`fsync` sichert anschließend Daten und Dateimetadaten. Erst ein atomarer
Hardlink erzeugt den endgültigen Namen auf demselben Dateisystem.
Ein bereits vorhandener Name wird nicht ersetzt; wiederholter
identischer Inhalt wird bytegenau geprüft und wiederverwendet.
Ein Fehler darf keine erfolgreiche Veröffentlichung vortäuschen.
Die temporäre Datei wird entfernt, das Katalogverzeichnis
synchronisiert. SHA256 ist hier eine Inhaltskennung,
kein kryptografischer Herkunftsnachweis.

**Experiment:** Erzeuge ein Image und notiere `filename` aus
dem JSON-Bericht. Ändere LETTER.TXT im gemeinsam genutzten Ordner,
wiederhole den Befehl und vergleiche die beiden Images.
Das erste behält seine Daten, das zweite enthält die Änderung.
Die Ausgabe `activation: explicit-new-run-only` erinnert daran,
dass der Publisher keine MMIO-Register berührt, keine CPU
startet und keine aktive Epoch neu bindet. Das folgende
Experiment kann beide Versionen im Simulator öffnen:
Der ältere Gast liest weiterhin den ursprünglichen Inhalt.

Der [Linux-Katalogtest](../Tools/test_atlas_exchange_catalog.py)
prüft unter anderem stabile Kennungen, beschädigte Bilder,
Links, parallel geänderte Quelldateien und einen simulierten
Fehler beim atomaren Veröffentlichen. Der native C/RTL-Test
([Testtreiber](../Tools/test_ddr_full_host.py),
Option `--native-catalog`) veröffentlicht die zweite Version
erst nach Bindung des ersten Mediums an den laufenden Gast.
619.374 Prüfungen bestanden: MOUNT, TYPE mit dem alten Text,
RUN mit Ergebnis 42, sechs Sektoren und sicherer REVOKE;
der alte SHA256 blieb unverändert. Diese Trennung ist die Grundlage für einen späteren
Netzwerkdienst. Automatische Aktualisierung, authentifizierter
Netzwerktransport, Linux-Startintegration und Gast-Schreibzugriff
sind noch keine freigegebenen Funktionen.

## 17.8 Ein Betriebssystem, mehrere Programmiersprachen

Die nachfolgende Darstellung dokumentiert die Entstehung der gemeinsamen ABI und frühe SDK-Stände. Den aktuellen BASIC-Sprachumfang und die konkreten eigenen Programme erläutert der eigenständige [BASIC-Band](AtlasBASIC-Handbuch.pdf).

Eine echte System-API trennt Anwendungsprogramme vom Aufbau
des Rechners. Ein C-Programm soll nicht wissen müssen, an
welcher Wortadresse der Bildschirm liegt, und ein BASIC-Programm
soll denselben Zeichendienst verwenden können. AtlasPython, Atlas C,
Atlas BASIC und Jack erhalten deshalb einen gemeinsamen, versionierten
Aufrufvertrag. Die erste Ausbaustufe benutzt unseren Interpreter:
Die CPU führt den in Hack-Assembler geschriebenen Kernel aus, und
dieser interpretiert Anwendungscode in einem abgeschlossenen Format.

```mermaid
flowchart TD
  A["AtlasPython 0.1"] --> B["ATX2 Compiler"]
  J["Atlas BASIC 0.1"] --> B
  C["Atlas C, Jack: geplant"] -.-> B
  B --> D["ATX2: PUSH / SYS / HALT"]
  D --> E["AtlasOS: nativer Assembler-Dispatcher"]
  E --> F["Konsolenpuffer"]
  E --> G["Versions- / Fähigkeitsabfrage"]
  F --> H["Erfolgreiches HALT veröffentlicht Ausgabe"]
```

Wir unterscheiden das Programmformat ATX2 von der logischen
System-API 1.0. Alte ATX1-Programme bleiben gültig; eine neue
opt-in-ROM-Version akzeptiert zusätzlich die Kombination ATX2/2.
Der zusätzliche Interpreteropcode 18 heißt SYS, sein Operand
ist die Nummer des Dienstes. Das ist **kein neuer Hardwarebefehl**.
Der Interpreter prüft auch nicht erreichbare Instruktionen vor
der Ausführung. 64 Stackwörter, 64 lokale Variablen, 256 Ausgabebytes
und das Befehlsbudget bleiben unverändert begrenzt.

| Dienst-ID | Funktion | Ergebnis |
|---:|---|---|
| 1 | ABI_VERSION | 0x0100 (API 1.0) |
| 2 | OS_VERSION | 0x0001 (AtlasOS 0.1) |
| 3 | CAPABILITIES | Bit 0: gepufferte Konsolenausgabe |
| 4 | CONSOLE_PUTC | verbraucht ASCII-Zeichen, kein Rückgabewort |

Eine Abfrage legt ihr Ergebnis auf den Stack. CONSOLE_PUTC
nimmt ein Zeichen vom Stack und stellt es in den privaten
Ausgabepuffer. Bei ungültigen Argumenten, vollem Stack oder
Puffer scheitert die Ausführung; erst ein erfolgreicher HALT
veröffentlicht die Ausgabe. So kann selbst ein fehlerhaftes
Programm keine ungeprüften Hostzugriffe vornehmen. Dateizugriff,
Grafik, Sound, Tastaturereignisse und Netzwerkdienste werden später
mit eigenen überprüften Dienstverträgen ergänzt.

### 17.8.1 AtlasPython 0.1 (erster tatsächlicher Sprach-Client)

Der Python-Dialekt ist keine Portierung von CPython. Ein kleiner
Compiler auf PC oder ARM-HPS nutzt den Python-Syntaxparser ausschließlich
als Parser. Er führt den Quelltext nicht als Python-Programm aus.
Er erlaubt nur ausdrücklich zugelassene Sprachkonstrukte und erzeugt
ATX2-Worte. Der bisherige Assembler-Kernel führt diese aus. Das
folgende echte Beispiel aus [HELLO.py](../Software/sdk/HELLO.py)
kann mit dem [AtlasPython-Compiler](../Software/sdk/atlas_python.py)
übersetzt und im AtlasOS-Simulator gestartet werden:

```python
import atlasos
print("HELLO ATLAS16")
result = 41 + atlasos.version()
exit(result)
```

`atlasos.version()` übersetzt sich in SYS 2, `41` in PUSH 41,
die Addition in ADD. Jeder Buchstabe von `print` wird als
PUSH-Zeichen und SYS 4 erzeugt. Das Beispiel umfasst 34
ATX2-Instruktionen und liefert 42. Die tatsächliche Version 0.1
unterstützt ganzzahlige 16-Bit-Ausdrücke mit Addition und Subtraktion,
lokale Zuweisungen, Zeichenkettenliterale für print und den Abschluss
exit. Noch keine Schleifen, allgemeinen Funktionen, Python-Objekte
oder fremde Module. Diese Beschränkung eröffnet den Weg für einen
späteren eigenen kleinen Compiler oder Interpreter auf dem Atlas16.

### 17.8.2 Atlas BASIC als Sprach-Client

Der erste BASIC-Crosscompiler verwendete dieselbe ATX2-ABI wie AtlasPython.
Der heutige Stand umfasst daneben einen nativen Konsoleninterpreter und
einen ATX3-App-Crosscompiler. Sprachunterricht, vollständige Grammatik,
Programmbeispiele und Compilerentwicklung werden im [Atlas BASIC – eigenständiges Lehrbuch und Programmierhandbuch](AtlasBASIC-Handbuch.pdf) erläutert.
Hier bleibt die gemeinsame AtlasOS-ABI maßgeblich.

### 17.8.3 C und Jack (Zielabbildungen)

Der [Atlas-C-Header](../Software/sdk/atlasos.h) definiert die
späteren Sprachintrinsics. Ein C-Compiler kann `atlasos_version()`
direkt in SYS 2 übersetzen; das analoge BASIC `OSVERSION()` ist
bereits implementiert, Jack `AtlasOS.version()` ist geplant.
Die Compiler-Anbindung von C und Jack ist noch nicht implementiert.
Die gemeinsame [API-Spezifikation](../Spec/atlas_os_api_v1.md)
unterscheidet die getesteten Dienste und die noch nicht zugewiesenen
künftigen Funktionen. Auch Atlas BASIC und AtlasPython sollen
noch Schleifen, Funktionen, Ein-/Ausgabe, einen Editor und eine
on-machine Übersetzung erhalten; heute sind es kleine Host-Compiler.

### 17.8.3 Ein gemeinsamer Grafikauftrag für BASIC und Python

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

Das BASIC-Gegenstück findet sich im [BASIC-Band, Markdown-Quelle](AtlasBASIC-Handbuch.md).

**Beispiel in AtlasPython**:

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

### 17.8.4 Warum ein CPU-Neustart noch kein Grafik-Neustart ist

Die CPU lebt auf einer anderen Reset-Domäne als der Bildschirm.
Beim Laden einer neuen ROM-Version hält das HPS den Hack+-Kern an;
die VGA-Konfiguration, die physische Rasterzeit und die bereits
angenommenen Speichertransfers laufen jedoch weiter. Der native
[Quellenwähler](../Hardware/experimental/atlas_720_shared_display.sv)
fordert beim CPU-Halt automatisch TEXT an, aber der Hintergrund-
Framebuffer kann weiterhin auf Fläche A oder B zeigen. Auch wenn
RAM-Wort 13722 zufällig null enthält, folgt daraus nicht, dass
Fläche A frei ist. Das ist ein Beispiel dafür, warum eine
Hardwarequittierung von einer Softwarevariable zu unterscheiden ist.

Der experimentelle [Initialisierungstreiber](../Software/os/graphics_native_init.asm)
markiert den Bildspeicher zunächst als unbekannt. Er benutzt
denselben begrenzten Wartehelfer wie PRESENT, ohne auch nur ein
Pixel zu schreiben.

```mermaid
flowchart TD
  R["CPU-ROM-Neustart"] --> Q["Front unbekannt; Quarantäne"]
  Q --> M["MODE TEXT quittiert"]
  M --> I["Alter Blitter und VGA-Commit idle"]
  I --> C["VGA RGB332 Basis 0 commit"]
  C --> V["ACK plus zwei VBlank-Ereignisse"]
  V --> T{"TEXT noch bestätigt?"}
  T -->|ja| B["Front=Reset; A/B frei"]
  T -->|nein| F["Quarantäne bleibt"]
  Q -. "Fehler / Timeout" .-> F
  C -. "Fehler / Timeout" .-> F
```

Der neue, ausdrücklich experimentelle ROM-Build mit
`--graphics-api` bindet den Treiber vor der Bereitschaftsmeldung
ein. Die Grafikfähigkeit wird nur dann angezeigt, wenn native
Hardware und sichere Eigentümerschaft vorliegen. Quarantäne lässt
die CPU im bestehenden Text-Kernel weiterarbeiten, aber Grafik-
Operationen und MODE GRAPHICS scheitern kontrolliert. Die neue
Shell-Antwort ATX GFX (Status 46) ist von einem formatfehlerhaften
Programm (Status 20) getrennt. Die gewöhnlichen Boot-Profile bleiben
byte-identisch.

**Timer und Interrupts:** Die erste isolierte PRESENT-Routine
forderte global abgeschaltete IRQs. Eine echte Betriebssystem-
Anwendung soll die Zeit nicht verlieren, während sie auf den
Blitter oder einen Bildwechsel wartet. Der experimentelle
Shell-Adapter darf deshalb genau den installierten Timer-Handler
`TIMER_ISR` (IRQ-Quelle 2, Maske 4) weiterlaufen lassen.
Sein Handler ändert nur die privaten Wörter 21 und 22 sowie
Timer-Register; die CPU muss A, D und PC präzise restaurieren.
VBlank (Maske 8) bleibt für den Polling-Treiber reserviert.
Ein anderer Vektor, eine andere aktive Maske oder laufender ISR
führt vor dem Schreiben in die Rückfläche zu einem Fehler.
Die vollständige IRQ-Abnahme erfolgt mit dem nativen RTL-Kern,
dem DDR-Modell und einem echten ATX-Dateiaufruf.

Für Studierende: Erkläre, warum das Löschen des einzelnen
Pending-Bits 8 nicht zugleich IRQ 2 quittieren darf. Lege beim
Start einen falschen Front-Wert in den RAM; prüfe mit
[dem unabhängigen Instruktionsmodell](../Tools/test_atlas_native_graphics_init.py),
dass ohne tatsächliche Quittierungen kein Besitz veröffentlicht
wird. Die 17 Initialisierungsfälle einschließlich
Zeitüberschreitungen wurden logisch geprüft. Ein separater
[echter RTL-Test](../Tools/test_atlas_native_graphics_init_rtl.py)
lud bei laufendem alten Bildspeicher A über HPS ein anderes ROM
in die angehaltene CPU. Der alte A-Reader war beim Wechsel noch
aktiv. Anschließend wurden TEXT und Basis null nach vier
VBlank-Ereignissen bestätigt; der alte Reader lieferte danach
keine weiteren A-Leseanforderungen. 9.702.665 Prüfungen,
119.340 DDR-Leseanforderungen und 1.844.640 Video-Wortantworten
bei insgesamt neun VBlanks, ohne einen externen Schreibzugriff,
bestanden. Das ist die logische Abnahme der Besitzinitialisierung,
nicht des physischen FPGA-Takts.

Der [ROM-Orakeltest](../Tools/test_atlas_native_graphics_rom.py)
prüft zusätzlich den Aufrufpfad, alte ROM-Hashes, Fehlerantworten
und verzögerte Ausgabe. Anschließend führte der vollständige
[AtlasFS-/Timer-IRQ-Co-Simulationstest](../Tools/test_ddr_full_host.py)
den echten nativen ROM-Code und C-HPS-Dienst aus. MOUNT, ein
absichtlich unvollständiger RUN (Status 46), der gültige RUN
(Rückgabe 42) und MODE TEXT waren erfolgreich. Der vollständige
Hintergrund und der rote Patch stimmten; die native Anzeige
lieferte die erwarteten Pixel. Bei aktivem Timer wurden 170
Interrupts angenommen, 754.613 C-Prüfungen und sechs gelesene
Sektoren verifiziert, ohne das Datenträgerabbild zu verändern.
Damit ist die logische Integration geprüft. Die physische
Hardwareabnahme bleibt ein eigenes Ziel.

### 17.8.5 Atlas C: von C-Syntax zu ATX2

Der erste [C-Frontend-Entwurf](../Spec/atlas_c_01.md) ist
ein funktionierender, bewusst kleiner Crosscompiler. Auf dem PC
analysiert pycparser die C-Syntax und erzeugt einen abstrakten
Syntaxbaum. Der Atlas-Compiler akzeptiert ausschließlich die
definierte Teilmenge, weist lokalen Variablen Speicherplätze
zu und ruft für den Codegenerator denselben ATX2-Emitter auf
wie die beiden anderen Sprachen. Es gibt dabei keine Ausführung
des C-Programms auf dem PC, keine beliebigen Include-Dateien
und keinen Host-Präprozessor. Die beiden bekannten Header sind
Deklarationen der AtlasOS-Aufrufe.

```c
#include "atlasos.h"
int main(void) {
    int result = 41 + atlasos_version();
    atlasos_putc('A');
    atlasos_putc(10);
    return result;
}
```

Die beiden Aufrufe geben A und einen Zeilenumbruch aus. Der
Rückgabewert ist 42. Der native Interpreter sieht keine C-Syntax,
sondern Stackmaschinenbefehle: SYS 2 fragt die Betriebssystem-
Version ab, ADD addiert 41, STORE schreibt den lokalen Slot,
SYS 4 gibt ein Zeichen aus und HALT schließt mit einem
Rückgabewort ab. Die Werte sind im Atlas-Dialekt 16 Bit breit;
Addition und Subtraktion laufen modulo 65.536 über. Das ist
eine bewusst definierte Teilmenge, kein Anspruch auf vollständige
ANSI-C-Semantik, insbesondere nicht bei vorzeichenbehaftetem
Überlauf.

Auf dem modernen PC: Installiere optional pycparser 3.00 aus
der [Anforderungsliste](../Software/sdk/requirements-c.txt) und
übersetze die [Beispieldatei](../Software/sdk/HELLO.c). Der
[Test](../Tools/test_atlas_c.py) prüft die tatsächlichen
API-Ergebnisse, identischen Code für alle drei Sprachen,
Grenzen und die Ablehnung nicht unterstützter Syntax.
Zeiger, Arrays, Funktionen, Strings und eine Standardbibliothek
sind spätere Compiler-Meilensteine. Strukturierte Schleifen und
Verzweigungen sind in Version 0.2 (folgender Abschnitt) realisiert.
Ein eigener Compiler direkt auf dem Atlas bleibt ebenfalls offen.

### 17.8.5a SDK 0.2: Kontrollfluss und Zahlenausgabe

Die vier Sprach-Frontends verwenden weiterhin denselben
ATX2-Interpreter und dieselben Systemaufrufe. Für Schleifen
und bedingte Anweisungen sind keine zusätzlichen Gatter,
CPU-Opcodes oder Betriebssystemdienste erforderlich. Der
Compiler erzeugt Sprungziele als absolute ATX-Instruktions-
indizes und setzt zunächst unbekannte Ziele nach Übersetzung
der Blöcke ein. Ein JMP springt unbedingt, ein JZ entnimmt
die Bedingung vom Stapel und springt bei Null.

```python
import atlasos
i = 1
total = 0
result = 0
while i <= 5:
    total = total+i
    atlasos.putc(48+i)
    i = i+1
if total == 15:
    result = 42
else:
    result = 0
atlasos.putc(10)
exit(result)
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

#### Der erste Jack-Client

Das [Jack-Frontend](../Software/sdk/atlas_jack.py) übersetzt
eine bewusst kleine Jack-Teilmenge direkt nach ATX2. Dieser
Client ist nicht der vollständige vorhandene Jack→VM-Compiler.
Er verwendet die üblichen Jack-Anweisungen let, do, if,
while und return mit lokalen skalaren Variablen.

```jack
class Main {
    function int main() {
        var int i;
        let i = 1;
        while (i < 6) {
            do AtlasOS.putChar(48 + i);
            let i = i + 1;
        }
        do AtlasOS.putChar(10);
        return 42;
    }
}
```

Das mitgelieferte [LOOPDEMO.jack](../Software/sdk/LOOPDEMO.jack)
berechnet zusätzlich wie die anderen Beispiele die Summe und
prüft sie. Jack kennt kein <=; stattdessen wird i < 6 verwendet.
Die Ausgabe und das Ergebnis sind identisch, die Übersetzung
benötigt 36 ATX2-Instruktionen. true ist in Jack das Wort FFFF;
false ist Null. Integerkonstanten sind gemäß der Jack-Syntax
auf 32767 beschränkt, deshalb wird -32768 in NUMDEMO als
-32767-1 geschrieben.

Die vier Crosscompiler laufen weiterhin auf dem PC; die
Prüfungen verwenden das tatsächliche native AtlasOS-ATX2-ROM.
Das [BARDEMO](../Software/sdk/BARDEMO.BAS) erzeugt durch eine
Schleife vier Rechtecke. Hier wurden im vollständigen
Grafik-RTL mit DDR-Modell 11.931.624 Prüfungen bestanden,
darunter 204.960 Löschschreibvorgänge, 64 exakte
Änderungsschreibvorgänge und die Ausgabe der erwarteten
Farbpixel. Das betrifft die logische Schaltung, nicht
die physische HDMI-/RAM-Zeitmessung.
41 getrennte Fälle durchliefen den CPU-RTL-Prüfaufbau, mit
3.547.205 ausgeführten Hack-Instruktionen und geprüften
Speichergrenzen. Der
[SDK-0.2-Sprachvertrag](../Spec/atlas_languages_02.md) enthält
weitere Grammatik-, Typ- und Fehlerdetails sowie praktische
Übungen. Der native Dateisystemtreiber, eine
On-Machine-Entwicklungsumgebung und ein vollständiger ANSI-C-
bzw. Jack-Compiler bleiben weitere Entwicklungsschritte.

### 17.8.6 Proportionale Grafikschrift und der erste Desktop

Die Text-Treiber arbeiten in festen Zellen. Ein Grafikfenster dagegen
soll einen schmalen Buchstaben i nicht genau so breit darstellen wie
ein W. Deshalb besitzt eine Grafik-Glyphe außer Breite und Höhe
einen horizontalen Versatz, einen Versatz zur Grundlinie und ein
eigenes Vorschubmaß. Die Pixelmaske ist binär: 1 bedeutet Vordergrund,
0 lässt den darunterliegenden Bildpunkt unverändert. Die native
Grafiksoftware akzeptiert hier zunächst bis zu 16×16 Pixel pro Glyphe;
größere oder antialiasierte Schriften benötigen später weitere
Darstellungsprimitive.

```mermaid
flowchart TD
  F["Lokale TTF/OTF-Schrift"] --> M["Metriken: Breite, Grundlinie, Vorschub"]
  F --> B["Bis zu 16 maskierte Zeilen"]
  M --> G["GFX_NATIVE_GLYPH: x, y, Farbe"]
  B --> G
  G --> V{"Alle Masken und Besitz gültig?"}
  V -->|nein| X["Fehler ohne neue Publikation"]
  V -->|ja| R["Zusammenhängende 1-Bits pro Zeile"]
  R --> D["FILL-Spannen / CPU-RMW an Kanten"]
  D --> A["Rückfläche A oder B"]
  A --> P["Erst nach vollständigem Bild: PRESENT"]
```

Ein Beispiel: Die Maske 0b01011 in einer fünf Pixel breiten
Zeile bezeichnet bei unserem Format mit Bit 0 links die Pixel
x=0,1,3. Daraus entstehen zwei Rechteckaufträge, Länge zwei
ab x=0 und Länge eins ab x=3. Der vorhandene FILL-Treiber
sorgt für das korrekte gepackte RGB332-Wort, auch an einer
ungeraden Kante oder einer BANK-Grenze. Die
[neue Gast-Routine](../Software/os/graphics_native_glyph.asm)
prüft zunächst alle aktiven Maskenzeilen und alle Maße. In
RAM 14000 bis 14006 liegen Koordinaten, Maße, Farbe, Rückkehradresse
und Status; die 16 Zeilen liegen fest in RAM 14032 bis 14047.
Es gibt keine frei übergebbaren Zeiger. Der
[RTL-Test](../Tools/test_atlas_native_glyph_rtl.py)
prüfte auch echte Zeichen, negative Koordinaten, Bildkanten,
benachbarte Bytes sowie die Classic-Isolation.

Für die bevorzugte GUI-Schrift FreeSans Regular verwenden wir
eine lokale Originaldatei aus dem
[GNU-FreeFont-Paket](https://packages.debian.org/bookworm/fonts-freefont-ttf)
des Debian-Projekts (Version 20120503-10); Paketprüfsumme stimmte
mit dem veröffentlichten Wert überein. Die Fontdaten selbst
bleiben getrennt von unserem Quellcode. Der
[Grafik-Fontimporter](../Tools/atlas_graphics_font.py) erzeugte
bei 14 logischen Pixeln alle 191 druckbaren ASCII-/Latin-1-Masken.
4.277 Vordergrundpixel wurden unabhängig verglichen; W hat einen
Vorschub von 13 Pixeln, i nur drei. Die tatsächlichen nativen
Glyphenprüfungen mit dem lokal erzeugten Schriftprofil umfassten
253.165 Prüfungen und 42.975 Video-Wortantworten. Die feste
Textmodus-Schrift bleibt unverändert. Siehe auch die
[Font-Herkunft und Lizenz](../Software/fonts/README.md).

Das [berechnete Referenzbild mit ESC-Hinweis](figures/atlas-desktop-reference-720p.png)
zeigt die Shell-Variante; die folgende Abbildung stammt direkt
aus der eigenständigen RTL-Demonstration.

![Tatsächlich im RTL-Simulator erfasster nativer AtlasOS-Desktop, 1280×720.](figures/atlas-desktop-rtl-720p.png)

*Abbildung: Echte Ausgabe des simulierten Hack+-Systems entlang CPU,
Blitter, geschütztem DDR, Bildgrenze und 720p-Raster. Kein Foto des
DE10-Nano. Die eigenständige Desktop-Demonstration enthält noch
keinen ESC-Hinweis der Shell-Variante.*

Im [vollständigen RTL-Test](../Tools/test_atlas_desktop_demo_rtl.py)
stimmten alle 204.960 logischen Bildwörter und 921.600 ausgegebenen
HDMI-Pixel mit dem unabhängig berechneten Bild überein. Die
28.755.325 Prüfungen umfassten 204.960 Löschschreibvorgänge,
159.882 weitere Zeichenschreibvorgänge, 254.829 geschützte DDR-
Lesezugriffe, 3.894.240 Videowörter und 19 Bildgrenzen. Der
gesamte native Bildpfad ist damit im Modell belegt; eine echte
Hardwareaufnahme und der Quartus-Fit fehlen weiterhin.

Unser erster Desktop benutzt dieselben geprüften Rechteck- und
Glyphentreiber. Die Licht- und Schattenkanten, die Menübalken und
die Fensterflächen sind bewusst einfach wie bei einem grafischen
16-Bit-System der damaligen Zeit. Die Anzeige wird vollständig auf
der Rückfläche aufgebaut, selbst wenn der aktuelle Frame noch gelesen
wird. Das [Desktop-Szenenprogramm](../Tools/atlas_desktop_demo.py)
erzeugt tatsächliche Hack+-Assembly-Aufrufe, kein Bild als
Ersatz für den Prozessor. Im unabhängigen Maschinenmodell wurden
alle 204.960 Wörter des zusammengesetzten Bildes verglichen; ein
Grafikfehler im zweiten Auftrag verhinderte die Darstellung.

Der experimentelle ROM-Build mit lokalem Font ergänzt den Shell-
Befehl DESKTOP. ESC (Hack-Tastencode 140) führt erst nach
Quittierung von MODE TEXT zurück. Andere Tasten werden in der
Grafikansicht verworfen, damit keine versehentlichen unsichtbaren
Shell-Befehle ausgeführt werden. Die Menüs und Schaltflächen sind
in diesem Stand weitgehend reine Anzeige, keine funktionsfähigen
Anwendungsstarter. Der lokale FreeSans-Build belegt 27.864
ROM-Wörter; das bestehende geprüfte Grafik-ROM bleibt
unverändert bei 11.881. Der vollständige native Desktop-Rastertest ist bestanden. Der
[integrierte Shell-Test](../Tools/test_atlas_desktop_shell_rtl.py)
prüfte 39.714.851 Ereignisse, 231 Timer-Interrupts, alle 204.960
Bildwörter, 160.064 weitere Zeichenschreibvorgänge, die Unterdrückung
gewöhnlicher Tasten und die quittierte Rückkehr in den Textmodus
mit ESC. Auch der geschützte Speicherzugriff wurde beendet.
Vor einem physischen Hardwaretest sind weiterhin der echte
Quartus-Fit, die PLL/CDC- und HDMI-Audioabnahme erforderlich.

### Mausport: eine atomare Veröffentlichung statt dreier Einzelwerte

Das klassische getrennte Schreiben von X, Y und Taste kann zu einem
Mischzustand führen, wenn der Gast mitten in einem Update liest.
Deshalb ergänzt die native, ausdrücklich aktivierte Mausvariante
die Avalon-Mailbox um ABI 1.1. Ein einziges 32-Bit-Wort enthält
Signatur A6, Verbindungsbit, vier Tastenbits, neun Y-Bits und zehn
X-Bits. Der Gast sieht weiterhin seine drei 16-Bit-Register bei
0x6440 bis 0x6442 und zusätzlich MOUSE_META bei 0x6443 mit gültigem
Zustand und 14-Bit-Sequenz. Mit Meta vor und nach den Einzelwerten erkennt er gemischte
Stichproben. Bleiben beide Metawerte gültig, wiederholt er die
Abfrage ohne einen Klick zu verlieren. Ist ein Gültigkeitsbit
verloren oder wurden mehrere Sequenzen übersprungen, wird der
bisherige Klick verworfen und neu aktiviert. Ein echter RTL-Test
legte diese wichtige Unterscheidung offen.

```mermaid
flowchart LR
 A["HPS: geschützter Host-Dienst"] --> B["Avalon ABI 1.1"]
 B --> C["Atomarer 32-Bit-Mauswert"]
 C --> D["X, Y, Buttons + Sequenz"]
 D --> E["Hack+: Meta vor/nach Daten"]
 E --> F["Gültig: konsistenter Klickzustand"]
 E --> G["Ungültig: verwerfen"]
```

Die alte ABI 1.0 weist den reservierten Mausport weiterhin ab.
Der neue Dienst prüft deshalb zuerst die ABI, dann Signatur,
Grenzen, laufende Gast-Epoche und den exakten Rücklesewert. Der
[Assembler-Mausleser](../Software/os/desktop_mouse_sample.asm)
nutzt ausschließlich Lesezugriffe und verwirft unzulässige Werte.
32.800 Mailbox-Prüfungen einschließlich Sequenzüberlauf sowie
1.274 und 1.286 Avalon-Prüfungen für beide Varianten bestanden.
Der vollständige C/RTL-Test bestätigte 88.631 Prüfungen mit der
neuen Maus, der Legacy-Test 80.269 Prüfungen ohne Mausport.
Der [eigenständige Gast-Zustandsautomat](../Software/os/desktop_pointer_state.asm)
kennt zehn semantische Bereiche mit halb offenen Rechtecken.
Er erzeugt ein Klickereignis erst beim Loslassen im selben Bereich,
löscht es bei Herausziehen, trennt nach ungültiger Stichprobe und
unterdrückt eine beim Verbinden bereits gedrückte Taste. Die
[Assembler-Orakelprüfung](../Tools/test_atlas_desktop_input_guest.py)
verglich 3.173 Stichproben und 496.876 Instruktionen gegen das
unabhängige Zustandsmodell. Die optionale Shell-Anbindung erkennt Klicks ohne Tastaturereignis.
Das Schließfeld verwendet dieselbe quittierte Textmodus-Rückkehr
wie ESC. Disk und übrige Bereiche melden lediglich ihre IDs; kein
Programmstart. Die vollständige RTL-Prüfung wurde inzwischen im kombinierten
ROM durchgeführt (siehe unten); die physische USB-Maus steht
noch aus. Siehe die
[genaue Schnittstelle](../Spec/atlas_desktop_pointer.md).

### Der Mauszeiger gehört dem Sprite-Prozessor

Ein Hardwarezeiger verändert den Fensterhintergrund nicht. Der
Bildschirm kann weiter Daten aus dem Bildspeicher lesen, während
ein anderer Busmaster die Kachel des Zeigers lädt. Dafür ist im
optionalen Cursor-Profil Sprite 0 reserviert, die höchste
Darstellungspriorität. Seine sechs Register werden erst durch
0xC016 an 0x6106 gemeinsam veröffentlicht, damit ein Bildwechsel
nicht alte X- und neue Y-Koordinaten mischt. 0x6107 liefert die
Kennung für diese zusätzliche Funktion. Alle anderen Sprites
bleiben unverändert.

```mermaid
flowchart LR
 A["Gast: X, Y und Sichtbarkeit"] --> B["Sprite 0 Schattenregister"]
 B --> C["COMMIT: atomare Übernahme"]
 C --> D["Kachel-DMA und Frame-Cache"]
 E["128 Wörter: 16×16 RGB332"] --> D
 D --> F["Pixel-Kompositor: Hintergrund oder Zeiger"]
```

Die original gezeichnete schwarze/weiße Zeigerkachel enthält
16×16 Pixel, also 128 Wörter. Magenta (0xE3) ist transparent.
Der Gast lädt die Kachel in Bank 192 bei logischer Wortadresse
0xC0000, prüft jedes Wort und stellt den vorherigen Bankwert wieder
her; ohne passende Kennung erfolgen keine Kachelschreibzugriffe.
Die [Zeiger-Routine](../Software/os/desktop_cursor.asm) und
[ihr Generator](../Tools/atlas_desktop_cursor_asm.py) belegen
zusammen mit dem FreeSans Desktop-ROM 30.077 ROM-Wörter.
Ein zusätzlicher kompakter Build fasst identische Glyph-Setup-
Routinen zusammen und benötigt nur 24.112 ROM-Wörter. Damit
werden 5.965 Wörter für künftige Programme frei. Die unabhängig
verglichene Bildausgabe bleibt in allen 204.960 Wörtern identisch.

Der tatsächliche native Sprite-Rastertest bestand 9.280.575
Prüfungen, 12.122 sichtbare Sprite-Pixel und 4.096 Kachelwort-
Antworten für alle 16 Sprites in zwei Bildern. Die atomare
Positionsänderung erfolgte während des Kachelladens, ohne ein
gemischtes Bild. Die vollständige CPU/DDR/HDMI-Zeigerprüfung
bestand 3.623.804 Prüfungen, 128 exakte Kachelschreibvorgänge
(keine Änderung des Bildspeichers), 54.775 geschützte Lesezugriffe,
144 Kachellesen und 256 Sprite-Datenwörter. Tatsächliche simulierte
Pixel bestätigten Umriss, Transparenz, Bewegung und Ausblenden.
Die vollständige Desktop-Zeiger-Shell wurde danach separat geprüft
(siehe unten); ein physischer Mauszeiger ist noch nicht nachgewiesen.

### Vom Linux-Eingabeereignis zur Gast-Maus

Eine relative USB-Maus sendet nicht die absolute Position des
Zeigers, sondern kleine X/Y-Änderungen und Tastenzustände. Der
[evdev-Decoder](../Software/tools/atlas_mouse_input.c) addiert
mit ausreichend breiter Arithmetik und begrenzt auf 0..853
und 0..479. Erst SYN_REPORT bildet daraus eine zusammengehörige
Stichprobe. SYN_DROPPED bedeutet einen verlorenen Ereignisblock:
Der Gast erhält eine Trennung, der unvollständige Block wird
verworfen und beim Wiederverbinden muss der wahre Tastenzustand
neu abgefragt werden. Das vermeidet erfundene Klicks.
Der vollständige C/RTL-Test mit diesem Decoder und dem geschützten
Mailboxtreiber bestand 88.774 Prüfungen. Der erweiterte Test mit
Klickzustandsautomat und Terminaltastatur bestand nach der endgültigen Korrektur 126.449 Prüfungen.
Die erste vollständige Shell-Simulation deckte den erwähnten
Sequenzwechsel-Fehler auf; die Korrektur ist in der realen CPU
gezielt nachgeprüft; die vollständige neue Cursor-Shell bestand
anschließend den kombinierten Test (siehe unten).
Ein optionaler Hostdienst wurde mit einem künstlichen Terminal
und Eingabestrom geprüft. Er öffnet nur einen ausdrücklich
gewählten relativen Maus-Gerätepfad, nicht alle Eingaben, und
bedient ein schreibgeschütztes AtlasFS-Austauschabbild.
Noch kein realer USB-Gerätepfad oder Live-MMIO wurde geöffnet.

Die separate [native Qsys-Quellvariante](../Tools/prepare_hps_ddr.py)
verwendet denselben geschützten Speichercontroller und ein neues
festes ABI-1.1-Endpunktmodul. Die [Prüfung](../Tools/review_pointer_qsys_files.py)
vergleicht erzeugte Verbindungsmetadaten, Wrapper, eigene HDL-Dateien
und QIP-Dateiverweise. Ein erfolgreiches Quellpaket oder eine
simulierte Schnittstelle ersetzt weder die echte PLL-Erzeugung noch
die Laufzeitanalyse in Quartus oder den realen Test des DE10-Nano.

#### Ein gemeinsames ROM statt isolierter Demonstrationsprogramme

Im kompakten optionalen Gesamtprofil teilen sich Desktop, Mauszeiger,
BEEP und der Monitor einschließlich PUTHEX und symbolischer Marken
das gleiche echte AtlasOS-ROM. Der
[Linker](../Tools/build_atlas_os_boot.py) baut die Routinen zusammen
statt mehrere sich gegenseitig ausschließende Testprogramme zu
erzeugen. Mit lokalem FreeSans-Regular-Font beträgt der Umfang
31.251 von 32.768 möglichen 16-Bit-Wörtern: 1.517 Wörter Reserve
(3.034 Bytes). Die alternative, bereits mitgelieferte Liberation-Mono-
Schrift benötigt in dieser Variante 31.262 Wörter.

Ein [zusätzlicher Test der assemblierten Maschine](../Tools/test_atlas_combined_rom.py)
hat für beide Schriftprofile die gesamte tatsächliche Gastlogik
ausgeführt. Beim FreeSans-Profil wurden 1.729.805 Instruktionen
und alle 204.960 Framebuffer-Wörter mit einer unabhängigen
Darstellungsreferenz verglichen. Ein zuvor im Monitor gespeichertes
Programmwort und eine aufgelöste Sprungmarke blieben beim Aufrufen
und Schließen des Desktops erhalten. Der Gast setzte die Cursor-Kachel,
ignorierte eine versteckte Tastatureingabe, kehrte über das quittierte
Textmodus-Protokoll zurück und erkannte eine ungültige PUTHEX-Kodierung.
BEEP verwendete in genau diesem ROM die isolierten PSG-Register und
schaltete den Ton nach 200 Gast-Timerticks auch beim Zählerüberlauf aus.
Das Zeitverhalten wurde dabei im funktionalen Modell vorgegeben;
dies ist keine physische Tonmessung. Für exakt dieselben ROM-Wörter bestand anschließend der
[zusammengesetzte CPU-/DDR-/Display-RTL-Test](../Tools/test_atlas_desktop_shell_rtl.py)
44.025.010 Prüfungen: 204.960 Hintergrund- und 160.064
Zeichenschreibvorgänge, 317.219 geschützte DDR-Lesezugriffe und
4.726.890 Videowort-Antworten. 231 Timer-IRQs liefen während des
Bildaufbaus weiter. Der Test verglich den gesamten Bildspeicher,
prüfte echte gerenderte Pixel, die 128 Zeiger-Kachelwörter und
256 Sprite-Datenwörter sowie Klick, Abbruch durch Ziehen,
Verbindungsunterbrechung und bestätigte Rückkehr zur Textkonsole.
Anschließend führte die CPU über die tatsächliche Gasttastatur
PUTHEX 002A, LIST 0 und die Ablehnung von PUTHEX 8000 aus.
Der integrierte Test endete mit geschützter Speicherfreigabe;
das verlinkte BEEP wurde in diesem langen Test nicht als
200-ms-Ton ausgeführt. Der separate native AV-Fit und reale
HDMI-Audio-/USB-Maus-Tests bleiben eigenständige Abnahmen.

## 17.9 Ein eigener Textmodus wie bei den klassischen Heimcomputern

Der bisherige monochrome Treiber belegte für ein 5×7-Pixel-Zeichen
eine 16×8-Zelle. Das ergab 32 Spalten und wenig Abstand zwischen
Zeilen. Für die logischen 854×480 Pixel wählen wir nun einen echten
Bitmapfont aus der Linux-Welt: **Atlas Text 8×14**, eine unveränderte
Glyphenform des [Terminus-Fonts](https://terminus-font.sourceforge.net/)
in einem eigens benannten ROM-Format. Die importierte Fontmatrix hat
acht Pixel feste Breite und vierzehn Pixel Höhe. Bei 96 dpi entspricht
das rechnerisch 10,5 Punkt. Die Versalien des Originals belegen meist
zehn Rasterzeilen; die Unterlängen und Akzente bleiben vollständig.
Der Import prüft jedes einzelne Glyphenraster, insbesondere feste
Schrittweite, Höhe, Bitmapbytes, Anordnung und Zeichensatzabdeckung.
Der [Originalfont und seine OFL-Lizenz](../Software/fonts/README.md)
sind separat im Projekt enthalten. Proportionale Schriften sind nur
für diesen Textmodus ausgeschlossen; für den Grafikmodus und Writer
ist FreeSans Regular eine bevorzugte Ausgangsschrift.

Bei 854×480 entstehen 106 Spalten und 34 Zeilen, also 3.604 Zellen.
In der Mitte liegen 848×476 aktive Textpixel, links und rechts je
drei sowie oben und unten je zwei Randpixel. Jede Zelle ist ein
16-Bit-Wort: acht Bit Zeichen, vier Bit Vordergrund und vier Bit
Hintergrund. Die CPC-inspirierte Voreinstellung ist gelb auf dunkelblau.
Im [Amstrad-CPC6128-Handbuch, Bildschirmabschnitt](https://www.cpcwiki.eu/manuals/AmstradCPC6128-hypertext-en-Sinewalker.pdf#page=62)
werden Vorder- und Hintergrund als PEN und PAPER beschrieben.
Der CPC selbst zeichnete den Text in sein Bitmap; unser eigener
Character-Plane erspart dagegen die externen Framebuffer-Transfers.
Die historische Farbidee wird übernommen, nicht der CPC-ROM-Font.

```mermaid
flowchart TD
  A["Native Hack+ Konsole"] --> B["RAM-Schatten 106 × 34 Wörter"]
  B --> C["TEXT-DATA / vollständige Publikation"]
  C --> D["Back-Bank: 3.604 × 16 Bit"]
  D --> E["Bankwechsel an der Bildgrenze"]
  E --> F["Front-Bank: Zeichen und Attribute"]
  G["Fixer Font-ROM 256 × 16 Bytes"] --> H["Glyphenzeile und Palette"]
  F --> H
  H --> I["854 × 480 logisch → 1280 × 720 HDMI"]
```

Die aktive Textbank wird vom Pixeltakt gelesen; die CPU schreibt
ausschließlich in die andere Bank. Erst 3.604 vollständige Wörter
erlauben einen Commit. Die beiden Taktbereiche geben ihren Besitz
über einen synchronisierten Bankwechsel ab. Zwei synchrone
RAM-Bänke und ein Font-ROM benötigen zusammen 148.096 Speicherbits
(etwa 18 KiB), ohne externen DDR-Verkehr für die Textdarstellung.
Die 16 Einträge der Palette werden als RGB332-Werte gespeichert.
Gelb ergibt 0xFC, Dunkelblau 0x02; das entspricht bei der Ausgabe
FFFF00 bzw. 0000AA, also der nächsten verfügbaren blauen RGB332-Stufe
zur historischen Farbe. Der Rand nutzt ebenfalls Dunkelblau.

### Der tatsächlich ausgeführte native Treiber

In [text854.asm](../Software/os/text854.asm) initialisiert der
Hack-Prozessor den RAM-Schatten, setzt Zeichen und verarbeitet
Zeilenumbruch, Wagenrücklauf, Rücktaste und Scrollen. Das neue
[Text-MMIO](../Hardware/experimental/atlas_854_text_mmio.sv) ist
ein experimentelles Vier-Wort-Fenster (relative Register:
Befehl, Status, Daten, Wortzahl). Der native Treiber publiziert
ein komplettes Bild erst bei freier Back-Bank und prüft die
tatsächlich akzeptierte Wortzahl. Ein beschäftigtes Gerät gibt
einen Fehlerstatus zurück, ohne einen neuen Auftrag zu schreiben.
Der neue optionale Anschluss im [Atlas16-Top](../Hardware/atlas16_top.sv)
verbindet dieses Fenster mit dem echten Hack+-Prozessor. Der
Standardparameter `TEXT854_MMIO=0` lässt die bisherige Hardwarekarte
unverändert; Classic sieht weiterhin nur Null im reservierten Bereich.
Der Anschluss führt Select, Write, Offset, Write-/Read-Daten und Reset
heraus; das eigentliche Videogerät liegt weiterhin separat. Das alte
HDMI-Signal des Hauptmoduls wird nicht verändert.

| Wortadresse (nur TEXT854_MMIO=1 und Hack+) | Aktion | Bedeutung |
|---|---|---|
| 0x6080 | W | 1 START, 2 COMMIT, 3 ABORT; andere Werte ungültig |
| 0x6081 | R | Bit 0 bereit, Bit 1 Daten bereit, Bit 2 Commit wartet, Bit 3 Fehler; sonst Null |
| 0x6082 | W | ein 16-Bit-Zeichenwort an den sequentiellen Back-Bank-Port |
| 0x6083 | R | angenommene Wortzahl 0–3.604; nach Commit/Reset Null |

Der Selektor vergleicht die vollständige 16-Bit-Adresse, nicht nur
die niedrigen Bits. Sein Write-Strobe ist zusätzlich durch den
bestehenden CPU-MMIO-Schreibimpuls qualifiziert. Der CPU-Loaderreset,
Halt, ROM-Write, Boardreset und der Classic-Modus halten das Textgerät
im Reset. Dies setzt die Bankbesitz- und Validitätsmetadaten zurück,
nicht den Inhalt der RAM-Zellen. Der Pixeltakt erhält die
Resetfreigabe getrennt über zwei Flipflops. Die Prüfung umfasst
alle 65.536 Adresswerte, auch nicht gültige hohe Adressbits.
Der Versuch verbindet noch keinen physischen 74,25-MHz-PLL oder
HDMI-Ausgang; bestehende Boardprofile bleiben unverändert.

Die tatsächliche RTL-Simulation hat zwei vollständige publizierte
720p-Bilder ohne Farbpixelfehler geprüft (10.203.505 Prüfungen),
einschließlich aller Ränder, Bankwechsel und 16-Farben-Attribute.
Vier absichtlich fehlerhafte Varianten wurden zurückgewiesen.
Ein zweiter Versuch lässt die tatsächliche Hack-CPU den nativen
Assembler-Treiber ausführen, prüft 7.208 publizierte Zellen, den
gesamten Textschatten, Busy-Verhalten und zwei Bankwechsel
(2.608.162 Prüfungen). Diese Ergebnisse sind noch keine Quartus-
Timing- oder physische HDMI-Freigabe für den neuen Textmodus.
Im vollständigen Logiksystem lief danach das 9.101-Wort-ROM
über den echten C-HPS-Lader und Sektordienst: MOUNT, TYPE,
RUN HELLO.ATX mit Ergebnis 42 sowie DIR. In 560.230 Hostprüfungen
wurden auch die publizierten Zeichen und alle 3.604 Zellattribute
geprüft; das Gastmedium blieb bytegenau unverändert.

![Native AtlasOS-Konsole: echtes Runtime-0.5-Bild nach DIR und RUN](figures/atlas-text-runtime05.svg)

Die eigenständige Runtime 0.5 führt erstmals das vollständige native
AtlasOS mit dem neuen Texttreiber aus. DIR verwendet vier 26-Zeichen-
Spalten und bis zu 112 Namen pro Seite. Eine Testabbildung mit 256
Einträgen bewies drei Seiten (112, 112 und 32 Einträge), korrekte
Spaltengrenzen und MORE. RUN API.ATX liefert weiterhin 42. Das ist
eine echte Gast-ROM-Ausführung im funktionalen CPU-/Gerätemodell,
nicht bloß ein gezeichnetes Bildschirmdesign.

## 17.10 Programmiersprachen und der Anwendungseditor

Die Apps werden im dokumentierten ATX3-Format ausgeführt; die zur
Programmiersprache gehörende Grammatik ist nicht Teil der Hardware.
Die gemeinsame Oberfläche im ROM nimmt geprüfte Widget-Daten und
Ereignisse entgegen, stellt TEXT und GUI dar und publiziert einen Frame
erst nach erfolgreichem Abschluss. AtlasEdit unterstützt dateitypabhängige
Syntaxfarben und Einrückung, siehe den technischen Editor-Nachtrag.
Die BASIC-Anwendungsprogrammierung samt Sprachreferenz, Übungen und
Editor-Bedienung befindet sich jetzt im [Atlas BASIC – eigenständiges Lehrbuch und Programmierhandbuch](AtlasBASIC-Handbuch.pdf).

## 17.11 Ein natives Anwendungsfenster: von ATX3 zum Bildschirmpixel

Bis zu diesem Schritt konnten wir den BASIC-Compiler und AtlasEdit
bereits mit einem isolierten Anwendungsinterpreter erproben. Nun wird
das Anwendungsmodell in die eigentliche AtlasOS-ROM eingebunden.
Der Unterschied ist grundlegend: Der Browser zeichnet nicht mehr
selbst anhand einer Liste von HTML-Steuerelementen. Die Gast-CPU
liest und interpretiert die Programmdatei; dieselben nativen
ROM-Routinen erzeugen das Textbild oder schreiben den grafischen
Framebuffer. Das funktionale Browser-Gerätemodell ersetzt lediglich
die Busgeräte, den Bildschirmspeicher und die Eingaberegister.

### 17.11.1 Die Eigentumsfrage: wem gehört der Speicher?

Ein Benutzerprogramm kann nicht beliebig auf physische DDR-Adressen
oder die Grafikregister schreiben. Der verifizierte ATX3-Loader legt
die maximal 2048 Programmwörter in zwei lokalen Bereichen ab.
Die Ereignisroutine arbeitet mit einer lokalen Kopie des bisherigen
Zustands. Je zwei externe 4K-Wort-Bänke (Zustand A/B, Präsentation A/B)
bilden einen kleinen transaktionalen Speicher. Auf den aktiven
Snapshot darf nur lesend zugegriffen werden. Nach einem erfolgreichen
Ereignis mit YIELD wird der bisher inaktive Snapshot vollständig
übernommen. Die beiden Selektoren wechseln gemeinsam erst nach dem
Rücklesen des ursprünglichen Bankregisters.

```mermaid
flowchart TD
  F["AtlasFS: geprüfte ATX3-Datei"] --> L["Loader: getrennte Programmkopie"]
  L --> E["Ereignis: START / KEY / ACTION / MODE"]
  A["Aktiver Zustand: schreibgeschützt"] --> E
  E --> W["Lokaler Arbeitszustand und inaktiver Frame"]
  W --> V{"YIELD erfolgreich?"}
  V -->|nein| A
  V -->|ja| C["Paar aus Zustand und Frame veröffentlichen"]
  C --> T["TEXT: 106 x 34 Zellen"]
  C --> G["GUI: gemeinsamer ROM-Renderer"]
  T --> P["Vollständiger Text-Backbuffer"]
  G --> Q["Inaktives RGB332-Bild"]
  P --> H["Bestätigter Bildwechsel"]
  Q --> H
```

| Bank | Externe Wortadresse | Zweck |
|---|---|---|
| 208/209 | 0xD0000–0xD1FFF | Zustand A/B |
| 210/211 | 0xD2000–0xD3FFF | Frame A/B |
| 212 | 0xD4000–0xD4FFF | Sicherung der 3604 Konsolenzellen |
| 213/214 | 0xD5000–0xD6FFF | Fontressource A/B |

Die lokalen Wörter 2784–2793 enthalten den Loader-Vertrag,
2800–2849 die Ereignissteuerung; 2928–2963 dienen dem Text-Renderer
und 2990–2999 der Konsolensicherung. Bank 212 sichert den Text der
Shell, bevor ein Programm das Anzeigefeld übernimmt. ESC gibt diesen
Text und die ursprüngliche Cursorposition wieder frei. Es gibt
unverändert keine beschreibbare Gast-Dateisystem-Schnittstelle.

Die vollständigen [Speicher- und Ereignisregeln](../Spec/atlas_atx3_banked_profile.md)
beschreiben die genauen Grenzen. Das [Bankmodell](../Tools/atlas_atx3_banked.py)
und der [Text-Renderer](../Software/os/atx3_text_render.asm) führen sie
als tatsächlichen Hack-Maschinencode aus. 84 Rendererfälle wurden im
unabhängigen Instruktionsmodell geprüft; auf CPU-/Bank-/720p-Text-RTL
wurden zehn vollständige Frames mit 108.120 Zellenvergleichen
(Shadow, Staging und bestätigtes Frontbild) geprüft.

### 17.11.2 Das System zeichnet die Steuerelemente

Eine Anwendung stellt mit LABEL, BUTTON und TEXTVIEW nur
typisierte Zeichen- und Geometriedaten bereit. Das ROM überprüft
die record copy: maximal 32 Datensätze, 3504 Zeichenwörter,
gültige ASCII-Bereiche, Geometrie, eindeutige Action-IDs und
Cursorposition. Ein fehlerhaftes Bild wird nicht veröffentlicht.
Der GUI-Renderer erzeugt den Hintergrund, Labels, Buttons
mit Rand und Lichtkante sowie das Textfeld mit Cursor über die
bereits vorhandenen FILL- und GLYPH-Routinen. Buttons werden in
Reihenfolge gezeichnet, das Textfeld liegt darüber. Bei Buttons
wird ein nicht vollständig in den Innenbereich passendes Zeichen
weggelassen; dies ist eine deterministische erste Clip-Regel.

```mermaid
flowchart TD
  D["Kopierter Frame mit LABEL, BUTTON, TEXTVIEW"] --> V["Alle Geometrien und Zeichen prüfen"]
  V --> R["ROM: Layout und gemeinsame Widgets"]
  F["Geprüfte AFN1-Schriftmaske"] --> R
  R --> B["FILL: Rechteck, Hintergrund, Rahmen"]
  R --> G["GLYPH: transparente Pixelmaske"]
  B --> I["Inaktiver DDR-Framebuffer A oder B"]
  G --> I
  I --> P["PRESENT: Framegrenzen abwarten"]
  P --> S["RGB332-Scanout -> 720p"]
  M["Kohärente Mausposition"] --> H["ROM: Hit-Test, Press/Drag/Release"]
  H --> A["ACTION-ID an Anwendung"]
```

Der [GUI-Renderer](../Software/os/atx3_gui_render.asm) enthält keine
anwendungsspezifische Zähler- oder Editorfunktion. Der Programmierer
gibt beispielsweise nur BUTTON 12, 30, 80, 30, 1, "+" an.
Das Betriebssystem zeichnet den Button. Für einen Maus-Klick
prüft es das halboffene Rechteck, hier 12 <= x < 92 und
30 <= y < 60. Nur Press und Release im selben gültigen Bereich
erzeugen ACTION 1; ein Ziehen aus dem Bereich, eine unterbrochene
Abfolge oder eine neue Verbindung mit gedrückter Taste wird
verworfen. Bei Überlappungen gilt der zuletzt gezeichnete Button,
das Textfeld nimmt Vorrang ein. Damit braucht BASIC keinen
Mausgeräte-Treiber und keine eigene Zeichenschleife für das Widget.

### 17.11.3 Schrift als Daten, nicht als Programmcode

Die native Festbreitenschrift des TEXT-Modus bleibt 12 x 21 Pixel.
Anders die proportionalen GUI-Labels: Die lokale TTF-Datei wird beim
PC-Build als AFN1-Ressource in 4006 Bytes übersetzt. Sie besteht aus
acht Headerwörtern und 95 Datensätzen mit je 21 Wörtern:

| Wort im Datensatz | Bedeutung |
|---|---|
| 0, 1 | Glyphenbreite und -höhe, 1..16 |
| 2, 3 | linke und obere Versetzung, -16..16 |
| 4 | Vorschub zum nächsten Zeichen, 1..32 |
| 5–20 | 16 Zeilenmasken, Bit 0 ist links |

Eine Maske 0b00000101 bedeutet zum Beispiel: Im betreffenden
Glyphen-Zeilenabschnitt leuchten die Spalten 0 und 2, nicht
Spalte 1. Die GLYPH-Routine wandelt maximal zusammenhängende
gesetzte Bits in waagerechte FILL-Abschnitte um. Der Blitter
füllt diese im inaktiven Bildspeicher. Die proportionale
Vorschubbreite bestimmt anschließend die Position des nächsten
Zeichens; das Textfeld verwendet für einen berechenbaren
Caret ein festes 16-Pixel-Raster mit dynamischer Zeilenhöhe.

FONT ATLAS.FNT prüft die komplette Datei und deren Masken:
Bits außerhalb der angegebenen Breite oder Zeilen nach der
angegebenen Höhe müssen Null sein. Erst danach wird die Ressource
in die inaktive Font-Bank geschrieben und jedes Wort rückgelesen.
Die Grafik-Routinen lesen eine geprüfte Maske aus der aktiven
Font-Bank, stellen das zuvor benutzte Bankregister wieder her
und rufen die gemeinsamen nativen Rechteck-/Zeichenroutinen auf.
Schriftmasken selbst sind also austauschbare Daten, die
Steuerelemente sind wie beabsichtigt im OS-ROM enthalten.

Die [AFN1-Spezifikation und GUI-Schnittstelle](../Spec/atlas_atx3_gui_candidate.md),
der [Fontkonverter](../Tools/atlas_atx3_gui_font.py) und der
[native Loader/Glyphenadapter](../Software/os/atx3_gui_font.asm)
erlauben die direkte Nachverfolgung jedes Feldes. 95 Glyphen aus
FreeSans Regular und Liberation Mono Bold wurden unabhängig
gegen die tatsächlichen Maschineninstruktionen geprüft.

### 17.11.4 Eigene Anwendungen im nativen AtlasOS

Das PC-Testabbild APPS04.IMG enthält die geprüfte Schriftressource,
AtlasEdit, den BASIC-Zähler, BUFFER, ARITH sowie die bisherigen
ATX2-Lernprogramme. Es wird in der funktionalen AtlasOS-Runtime
0.10 automatisch bereitgestellt. Folgende Befehle laufen durch
die echte Gast-ROM (nicht über Browser-Buttons für Programme):

```text
MOUNT
FONT ATLAS.FNT
RUNGUI COUNTER.ATX
```

Klicke + und -; der Zustand bleibt beim Wechsel mit F1 zwischen
GUI und TEXT erhalten. ESC restauriert die Konsole. Danach kann
RUN EDIT.ATX bzw. RUNGUI EDIT.ATX den nativen Editor aufrufen.
Pfeiltasten, Home, End, Delete, Backspace und Enter werden
in die portable ATX3-Ereignissprache übersetzt. Ein TEXT- oder
GUI-only-Programm ignoriert F1; BOTH erlaubt den Wechsel.

So lässt sich eine eigene BASIC-Datei in der
Programmiereditor-Vorschau schreiben und auf dem PC übersetzen:

```bash
python3 sdk/atlas_basic.py --app MEINPROG.BAS MEINPROG.ATX3
python3 sdk/atlasfs.py pack MEIN.IMG MEINPROG.ATX=MEINPROG.ATX3 ATLAS.FNT=ATLAS.FNT
```

Dann MEIN.IMG im Browser laden, Start, MOUNT, FONT ATLAS.FNT,
RUNGUI MEINPROG.ATX (für ein BOTH- oder GUI-Programm) bzw.
RUN MEINPROG.ATX. Für eine TEXT-App ist die Fontdatei nicht
erforderlich. Die 8.3-artigen Namen sind hier lediglich
praktische kurze Namen, keine DOS-Filesystem-Kompatibilitätszusage.

**Abnahme und Grenzen:** Die opt-in Gesamt-ROM mit Desktop,
Monitor, Cursor, Sound-Test, TEXT- und GUI-Anwendungen umfasst
31.468 Wörter, 1300 Wörter ROM-Reserve. 29 native GUI-Rasterfälle
vergleichen die RGB332-Backbuffer gegen eine unabhängige Referenz;
19 weitere Fälle führen FONT, GUI-Start, Mausaktionen, F1 und ESC
im verknüpften Hack-Programm aus. Die reale Offline-Browserprüfung
durchläuft das vollständige native Gastprogramm einschließlich
Dateizugriffen, Maus und Tastatur; separate RTL- und physische
Prüfungen bleiben erforderlich. Insbesondere das schnelle
inkrementelle Neuzeichnen statt eines kompletten Framebuffers,
SD-Schreibzugriff, native Syntax-/Einrückhilfe und ein auf dem Atlas
laufender BASIC-Interpreter/Compiler waren zu diesem historischen Stand noch nicht fertig. Der spätere Konsoleninterpreter ist im separaten BASIC-Band dokumentiert; ein nativer APP-Quelltextcompiler bleibt offen.
Der PC-Crosscompiler bleibt die nachgewiesene Übersetzungsmethode.

![AtlasEdit im tatsächlich verknüpften Gast-ROM (funktionales 720p-Gerätemodell, keine physische FPGA-Aufnahme). Die sichtbaren Home-/End-Buttons, das Textfeld und der Cursor werden von den gemeinsamen ROM-Routinen gezeichnet.](figures/native-atlasedit-gui-runtime.png)

**Laboraufgabe:** Starte den Editor im TEXT-Modus, gib zwei Zeilen
ein und wechsle mit F1 in GUI. Setze den Caret mit dem Home-Button
an den Anfang und wechsle zurück. Erkläre anhand der Abbildung
und des Bankmodells, warum der Inhalt nicht noch einmal eingelesen
oder zwischen zwei Anwendungen kopiert werden muss. Prüfe danach,
ob ESC den vorherigen Shell-Text unverändert wiederherstellt.
Der Bildwechsel belegt die Trennung von Anwendungszustand und
Präsentation; er ist keine Aussage über die reale DDR-Bandbreite.


## 17.12 Native Sprachlaufzeit und RAM-Besitz

Das System-ROM stellt neben der ATX3-VM einen nativen BASIC-Interpreter
bereit, den die Shell über einen eigenen geprüften Programmeintritt
aufruft. Der Gast lädt Quelltext über AtlasFS und verwendet getrennte
Ausdrucks-, Index- und Ausgabebereiche statt beliebiger RAM-Zugriffe.
Die ROM- und Speicherbankarchitektur, das gemeinsame Instruktionsfenster
und die Sicherung von OS-Zuständen bleiben Gegenstand dieses Systembuchs;
der BASIC-spezifische Parser, die Sprachgrammatik, sämtliche Übungen und
die versionsbezogenen RAM-Arbeitsbereiche sind im [Atlas BASIC – eigenständiges Lehrbuch und Programmierhandbuch](AtlasBASIC-Handbuch.pdf) dokumentiert.
Der tatsächliche native App-Crosscompiler bleibt ein eigener PC-Pfad;
die physische Abnahme ist weiterhin separat.


# 18 Ethernet im Stil der NE2000

## 18.1 Warum eine historische Netzwerkkarte?

In den 1970er Jahren war die gemeinsame Nutzung von
Druckern, Rechnern und Plattenspeichern ein Grund für
lokale Netzwerke. Metcalfe und Boggs beschreiben 1976
[das experimentelle Ethernet](https://www.cl.cam.ac.uk/teaching/0809/DigiCommI/metcalfe1976ethernet.pdf):
mehrere Stationen teilen sich ein Koaxialkabel und
erkennen konkurrierende Sendungen. Daraus entwickelten
sich unter anderem die DIX-Spezifikation (DEC, Intel, Xerox,
1980) und das IEEE-802.3-Ethernet. Der spätere Übergang
von Koax zu Twisted Pair und Switches veränderte die
physische Umgebung, nicht die grundsätzliche Aufgabe
eines Ethernet-Controllers: Frames adressieren, puffern,
prüfen, übertragen und den Host benachrichtigen.
[IEEE-802.3-Übersicht](https://www.ieee802.org/misc-docs/GlobeCom2009/IEEE_802d3_Law.pdf).

Der [National Semiconductor DP8390D](https://gramlich.net/projects/datasheets/national/dp8390d.pdf)
besitzt lokalen Paketspeicher und zwei DMA-Richtungen:
lokale Paketübertragung und Remote-DMA zu einem
Host-Datenport. National dokumentiert in
[AN-897 AT/LANTIC](https://www.bitsavers.org/components/national/_appNotes/AN-0897.pdf)
unter anderem die 8-/16-Bit-NE2000-Organisation. Die
NE2000-Architektur ist ein geeignetes Lehrbeispiel
für die PC-Ära: Ein kleiner Ringpuffer und Register
sind ausreichend, um die Datenübertragung vom
Treiber bis zum Frame zu verfolgen, ohne eine
moderne PCIe-Netzwerkkarte oder USB-Netzwerkklasse
implementieren zu müssen.

Der Atlas 16 soll die Idee eines 16-Bit-Heimcomputers
aus dieser Ära weiterführen. Wir benötigen keine
physische ISA-Steckkarte: Der FPGA bildet einen
bewusst begrenzten NE2000-Unterumfang nach; der HPS
leitet später Frames an den vorhandenen Ethernet-
Controller weiter. Ein physischer ISA-Bus oder Token
Ring werden damit nicht implementiert.
Auch keine vollständige elektrische Kompatibilität zum
Original-NIC oder zu dessen Gerätetreibern: Die
Gast-CPU hat andere Instruktionen, eine andere MMIO-
Breite und andere IRQ-Zuordnung.

```mermaid
flowchart LR
  APP["AtlasOS: Terminal / Anwendungen"] --> IP["TCP/IP, ARP, DNS (geplant)"]
  IP --> DRV["NE2000-Treiber (geplant)"]
  DRV --> NIC["NIC-Register + Remote-DMA"]
  NIC <--> SRAM["16 KiB NIC-Paket-SRAM"]
  NIC <--> HOST["Begrenzter HPS-Frame-Transport (geplant)"]
  HOST <--> ETH["eth0 / physisches Ethernet"]
```

Der ARM kann später geprüfte TLS-/SSH-Dienste bereitstellen,
ohne die Gastkonsole durch eine Linux-Anwendung zu ersetzen.
Keine automatische Netzwerkfreigabe, keine ungeprüfte
Bridge zum produktiven LAN und keine Zugangsdaten im ROM.

## 18.2 Register, Adressen und Remote-DMA

Eine historische NE2000-NIC verwendet 32 Portadressen.
Wir bilden das Prinzip auf eine mögliche Hack+-MMIO-Apertur
ab: 0x6500–0x651F (ein Atlas-Wort je Port). Dieses Intervall
ist **noch reserviert**, nicht fest zugeteilt. Die ersten
16 Portoffsets adressieren DP8390-Register in umschaltbaren
Seiten. Port 0x10 transportiert Daten per Remote-DMA, 0x1F
ist das Reset-Portmodell. Byte- vs. Worttransfers werden
durch das Busformat des lokalen NIC-Controllers festgelegt.
Der 16-KiB-NIC-Paketpuffer liegt in einem eigenen NIC-
*Byteadressraum* 0x4000–0x7FFF, nicht im Atlas-Framebuffer.

### 18.2.1 Die vollständige implementierte Port-Apertur

Alle hier beschriebenen Ports sind **relative NIC-Byteports**,
keine physisch nutzbaren Hack+-Adressen. Die Option
ENABLE_FRAME=1 und ENABLE_RX_COMMIT=1 in
[atlas_ne2000_probe.sv](../Hardware/atlas_ne2000_probe.sv)
schaltet den geprüften RX-Register-Unterumfang ein;
ohne Option gilt weiterhin nur der ursprüngliche Probe-/DMA-
Unterumfang. Nicht unterstützte Lese-/Schreibzugriffe liefern
Fehler, nicht fremde Registerwerte.

| Offset | Seite 0 lesen | Seite 0 schreiben | Seite 1 (lesen/schreiben) | Reset |
|---|---|---|---|---|
| 0x00 | CR | CR | CR | 0x21 |
| 0x01 | — | PSTART (RX nur STOP) | PAR0 | 0 |
| 0x02 | — | PSTOP (RX nur STOP) | PAR1 | 0 |
| 0x03 | BNRY (RX) | BNRY | PAR2 | 0 |
| 0x04 | — | TPSR, staged TX | PAR3 | 0 |
| 0x05 | — | TBCR0, staged TX | PAR4 | 0 |
| 0x06 | — | TBCR1, staged TX | PAR5 | 0 |
| 0x07 | ISR | W1C low 7 | CURR (RX nur STOP) | ISR=0x80 / CURR=0 |
| 0x08 | DMA-Zeiger low | RSAR0 | MAR0 | 0 |
| 0x09 | DMA-Zeiger high | RSAR1 | MAR1 | 0 |
| 0x0A | — | RBCR0 | MAR2 | 0 |
| 0x0B | — | RBCR1 | MAR3 | 0 |
| 0x0C | RSR (RX) | RCR (RX nur AB/MON) | MAR4 | 0 |
| 0x0D | — | TCR (staged) | MAR5 | 0 |
| 0x0E | — | DCR | MAR6 | 0 |
| 0x0F | — | IMR | MAR7 | 0 |
| 0x10 | Remote-DMA Daten | Remote-DMA Daten | gleich | RAM retained, kein Resetwert |
| 0x11–0x1E | — | — | — | reserviert |
| 0x1F | Registerreset, 0 lesen | ACK/no-op | gleich | 0 |

Tx-Register und MAR sind Speicherplätze, kein Nachweis einer
Sende- oder Multicastfunktion. RSR/CURR sind jetzt echte Register. Auch RXE/OVW werden
im zusammengesetzten lokalen Empfangspfad veröffentlicht.
TXP und die Anbindung an die Außenwelt stehen noch aus;
ein erster isolierter TX-Snapshotpfad ist logisch verifiziert.

| Register | Implementierte Bits |
|---|---|
| CR | Bit0 STOP, Bit1 START (genau eins), Bit2 TXP im RTL nicht unterstützt; [5:3] DMA-Befehl, [7:6] Seite 0/1 |
| ISR / IMR | Bit0 PRX; Bit1 PTX (geplant); Bit2 RXE; Bit3 TXE (geplant); Bit4 OVW; Bit5 CNT (kein Zählerereignis implementiert); Bit6 RDC; Bit7 RST nur ISR Status |
| DCR | Bit0 Wortbreite (0 Byte / 1 Wort); Bits1 und 4 nicht erlaubt (Byte-Order-Reversal, Auto-Init); andere Bits gespeichert, keine weitere Funktion versprochen |
| RCR (RX-Option) | Bit2 AB Broadcast; Bit5 MON Monitor/drop; restliche Bits abgelehnt |
| RSR | 0x01 Einzeladresse, 0x21 Broadcast nach gültigem Commit; 0 nach Reset oder RXE; OVW verändert RSR nicht |
| PAR0–5 | sechs Stationsadressbytes, in Netzwerk-Oktettreihenfolge |
| PSTART/PSTOP/BNRY/CURR | jeweils eine 256-Byte-Seitennummer |
| RSAR/RBCR | je zwei Bytes: Startadresse und verbleibende Bytezahl |

CR DMA-Code 1 startet Lesen, 2 Schreiben, Code 0/3
werden abgelehnt, Codes 4…7 beenden die DMA-Richtung;
normaler Abort-DMA-Befehl nutzt Code 4. Die ursprüngliche
Chiplogik ist umfangreicher als dieser strenge Unterumfang.
IRQ = OR(ISR AND IMR AND 0x7F). Maskierte Ereignisse
bleiben sticky; ein W1C am ISR löscht nur geschriebene
gesetzte Low-Bits. RST ist kein IRQ.
RSR lesen ist nebenwirkungsfrei. Reset-Portlesen löscht
Register, aber nicht SRAM. Das unveränderliche Test-PROM
besteht aus sechs lokal administrierten MAC-Bytes,
acht Nullbytes und zwei 0x57-Signaturbytes, je logisches
Byte zweimal in physischer Byteadressierung abgelegt.
Es ist keine zugewiesene globale Netzwerkidentität.

### 18.2.2 Remote-DMA = NIC-interner Bytezeiger

```mermaid
flowchart LR
   C["Lokaler CPU-Port 0x10"] --> Q["request capture / response"]
   Q --> P{"Zeiger / Descriptor valid?"}
   P -->|"PROM read"| ROM["16 logische PROM-Bytes"]
   P -->|"SRAM"| L["8192×8 low lane"]
   P -->|"SRAM"| H["8192×8 high lane"]
   P -->|"invalid"| E["Fehler, keine Mutation"]
   L --> R["16-Bit Antwort / stabile Antwort"]
   H --> R
   P --> ADD["ptr += 1 oder 2; remaining -= 1 oder 2"]
   ADD --> ISR["RDC wenn remaining=0"]
```

Der vollständige Descriptor wird in verbreiterter Arithmetik
geprüft, bevor ein Byte geschrieben wird: Lesetransfer
PROM 0..31 oder Zugriff SRAM 0x4000..0x7FFF, Endadresse
exklusiv und innerhalb des gewählten Bereichs.
Wort-DMA verlangt gerade Adresse und Bytezahl, Byte-
DMA erlaubt ungerade Werte. Byte 0 wird ins Low-Byte
eines Wortes übertragen, Byte 1 ins High-Byte. Ein
Datenport-Zugriff verbraucht je nach Modus ein oder zwei
Bytes; bei Null Rest setzt der Controller RDC. Falsche
Richtung, Breite, Port oder aktive Reissue werden
abgelehnt. Kein Wrap in Host-DDR. Eine abgebrochene
DMA erzeugt keinen erfundenen Abschluss.

## 18.3 Der Empfangsring und der Sendepuffer

Der RX-Ring besteht aus 256-Byte-Seiten zwischen PSTART
und PSTOP (exklusiv). CURR bezeichnet die nächste
Hardware-Schreibseite, BNRY die Grenze zum Gast. Ein
Frame enthält einen vier Byte langen Ringheader mit Status,
nächster Seite und Länge, danach die Frame-Bytes einschließlich
der vom NIC erzeugten vier FCS-Bytes. Beim Überlauf von PSTOP
wird zu PSTART gewechselt; bei Platzmangel wird der ganze
Frame atomar verworfen, ohne noch ungelesene Pakete zu
überschreiben.

Der geplante TX-Controller übernimmt eine unveränderliche Kopie der
Bytes aus dem Sendeabschnitt vor PSTART (bislang nur im Modell). Nur passender
Completion-Token kann den Auftrag abschließen; STOP
und Reset annullieren alte Aufträge. Dadurch kann ein
verspäteter Hostabschluss nicht ein neues Paket quittieren.
An der Host-Grenze werden 60–1514 Byte lange ungetaggte
Ethernet-Frames ohne FCS transportiert.

Im Offline-Referenzmodell wurden sämtliche Positionen eines
10-Seiten-Rings (CURR/BNRY) mit zehn Paketlängengrenzen
verglichen: 1.000 vollständige RAM-Vergleiche. Hinzu kommen
FCS-, Remote-DMA-, Filter-, Überlauf- und TX-Abschlusstests.
Das ist **noch kein Netzwerkbetrieb**. Die neu hinzugekommene
[Probe-/Remote-DMA-RTL](../Hardware/atlas_ne2000_probe.sv)
verwendet 8.192×16 Bit synchronen SRAM in zwei Byte-Lanes.
Ein valid/ready-Handshake akzeptiert genau einen Portzugriff;
eine registrierte Antwort bleibt bei Backpressure stabil.
Reset löscht Register und offene Antwort, nicht die SRAM-Zellen.
75.832 Testtransaktionen / 268.969 Vergleiche mit dem
unabhängigen Probe-Referenzmodell bestanden. Im Probe-Stand fehlte der RX-/TX-Ringcontroller noch. Ein optionaler
interner Frame-Port teilt sich jetzt genau dieselben SRAM-Lanes:
CPU und Remote-DMA sind während einer Frame-Operation gesperrt;
Freigabe erst nach vollständiger Antwortannahme. 172.145
Vergleiche prüfen insbesondere alle 16.384 Byte von beiden
Seiten. Der [RX-Layout-Baustein](../Hardware/atlas_ne2000_rx_plan.sv)
berechnet vor dem Schreiben Seitenbedarf, nächste Seite und
die beiden Abschnitte an der Ringgrenze. 129.944 unabhängige
Layout-Vektoren bestanden. Der neue [RX-Paketpuffer](../Hardware/atlas_ne2000_rx_stage.sv)
prüft unabhängig davon Länge, Paketende, Stationsadresse,
Broadcast und Monitor-Modus. Er enthält 1.514×8 Bit synchronen
Speicher. Jedes übernommene Byte aktualisiert die reflektierte
CRC-32 (Polynom 0xEDB88320, Startwert 0xFFFFFFFF, abschließende
Invertierung); der nachfolgende Schreiber hängt die vier Bytes
in Little-Endian-Reihenfolge an. Erst nach gültigem Paketende
lassen sich Puffer und Metadaten lesen, verworfene Pakete nicht.
Mit Python-zlib als CRC-Orakel bestanden 432 Frame-Fälle und
521.385 Prüfungen einschließlich Stall, Abbruch und Reset.
Der [RX-Ring-Schreiber](../Hardware/atlas_ne2000_rx_writer.sv)
verbindet nun Puffer, Seitenplaner und exklusive SRAM-Lease.
Er schreibt Header, Nutzbytes und CRC in Reihenfolge, wechselt
an PSTOP zu PSTART und wartet auf jede Antwort. Erst nach
allen erfolgreich bestätigten Byte-Schreibvorgängen wird
ein unveränderlicher Commit-Deskriptor ausgegeben, danach
wird die Lease freigegeben. Bei Fehler oder Reset können
bereits geschriebene freie Seiten Daten enthalten, werden
aber nicht als Paket veröffentlicht. In 37 Offline-Frames
mit 1.054.463 Prüfungen wurden nach jedem Paket alle 16 KiB
über den echten CPU-Remote-DMA-Port zurückgelesen. In dieser
ersten Fixture war der Commit-Empfänger noch kein CPU-Registerblock.
Der nächste Stand ergänzt im optionalen Probe-Modus die echte
Registerbank: CURR (Seite 1, Port 7), RSR (Seite 0, Port 12
beim Lesen) und ISR.PRX (Seite 0, Port 7, Bit 0) ändern
sich auf derselben Taktflanke. Die CPU kann ihre Register
während der exklusiven SRAM-Lease nicht verändern oder
quittieren. IMR.Bit0 maskiert das IRQ-Signal, nicht das
Pending-Bit; W1C quittiert PRX ohne RSR oder RDC zu löschen.
PSTART/PSTOP/CURR sind in diesem Modus nur bei STOP
beschreibbar, RCR unterstützt nur AB und MON. Die
Registerveröffentlichung wurde mit dem echten Stage-/Writer-/
Probe-Datenpfad in 37 Offline-Frames und 1.058.353 Prüfungen
geprüft, wiederum mit 16-KiB-Rücklesen nach jedem Frame.
85 weitere Prüfungen decken den Commit-Guard ab.
Der nächste Schritt [RX-Frontend](../Hardware/atlas_ne2000_rx_frontend.sv)
verbindet die drei echten Module in einem synthetisierbaren
Empfangspfad. Der Descriptor wird vor der Byteannahme gegen
den tatsächlichen Gerätezustand geprüft; laufende CPU-Zugriffe
und DMA haben Vorrang. Der Filter wird beim Start gespeichert
und nach Lease-Erwerb erneut verglichen. Zwei Zähler begrenzen
fehlende Quellbytes und Wartezeit auf die Lease (Standard je
4096 Systemtakte, noch keine physische Timinggarantie).
STOP vor Lease-Erwerb verwirft den angefangenen Auftrag auch bei
späterem START. Nach Lease-Erwerb erfolgt internes Schreiben/
Drain/Commit, erst dann hält das Frontend den Abschluss bis
zur Annahme. 49 Offline-Frames mit 1.350.147 Prüfungen und
vollständigem 16-KiB-Vergleich je Frame bestehen.

Der [Registerblock](../Hardware/atlas_ne2000_probe.sv) hat
nun zusätzlich einen privaten Fehlerkanal mit zwei Ereignissen:
RXE (ungültiger Empfang) setzt Bit 2 des ISR und löscht RSR;
OVW (kein Platz im Ring) setzt Bit 4 und belässt RSR unverändert.
Beide erfordern die exklusive Lease mit gültigem Ring und
vollständig geleerter Byte-Schnittstelle. OVW ist im
Monitorbetrieb gesperrt, RXE nicht. Erfolg und Fehler
teilen ein Flipflop, das jede weitere Veröffentlichung und
Byteoperation während derselben Lease sperrt. Bei gleichzeitigen
Fehler- und Erfolgsangeboten oder Byteanforderungen wird
keine angenommen; Freigabe und Reset haben Vorrang. Weder
CURR noch der Paket-SRAM werden durch RXE/OVW verändert.
W1C und IMR wirken wie bei PRX. Der
[Fehler-Guard-Test](../Hardware/tb_ne2000_rx_fault_guard.sv)
prüft diesen tatsächlichen CPU-Registerpfad einschließlich
vollständigem 16-KiB-Schreib-/Rückleseumlauf nach Fehlern/Reset.

Der [RX-Writer](../Hardware/atlas_ne2000_rx_writer.sv) kann
den Fehlerkanal nun optional nutzen. Auch abgelehnte
Stage-Ergebnisse erwerben eine Lease, sofern sie nicht
durch absichtlichen Quellabbruch oder Timeout unterdrückt
sind. Erst dann entscheidet der Writer nach dem aktuellen
Ring: ungültige Geometrie vor fehlerhafter Framelänge;
tatsächlich geänderte Filterparameter führen zum Verwerfen,
nie zur Wiederbelebung eines schon gefilterten Frames.
Überlaufprüfung kommt erst nach gültiger Eingabe und
Filter. Die Zustandsmaschine hält im FAULT-Zustand genau
ein Ereignis, bis der Registerblock es quittiert. Der
Test verbindet echte Stage, Writer und Registerblock
(51 Frames, 1.406.373 Prüfungen, vollständiger 16-KiB-
Rückleseumlauf nach jedem Frame). Absichtlicher Abbruch,
Filter-/Geometrieänderung vor Lease und Reset bei
gehaltenem Fehler sind abgedeckt.

Diese Verbindung ist jetzt auch im
[zusammengesetzten RX-Frontend](../Hardware/atlas_ne2000_rx_frontend.sv)
hergestellt. Der Quellabbruch erhält sein eigenes
Flipflop; zusammen mit dem Timeout-Latch unterscheidet es
absichtlichen Abbruch von tatsächlichem fehlerhaftem
Empfang. Die Wartefrist für den exklusiven SRAM-Zugriff
gilt jetzt auch für gefilterte oder fehlerhafte Ergebnisse.
Ein späteres STOP vor der Lease verwirft den Auftrag.
Nur ein fehlerhaftes Frame in einem gültigen Ring löst RXE
aus, nur Platzmangel nach erfolgreichem Eingabe-/Filtertest
OVW. Filterung, Abbruch, Timeout, ungültige Geometrie und
veränderte Filterparameter lösen keinen Empfangsfehler aus.
Die tatsächlichen ISR-Bits bleiben über aufeinanderfolgende
Frames bis zu ihrer jeweiligen W1C-Quittierung gesetzt;
die IMR bestimmt, ob ein lokaler IRQ entsteht.

Der Produktionspfad hat 72 Offline-Frames mit 1.921.619
Prüfungen einschließlich vollständigem 16-KiB-Rücklesen
nach jedem Frame bestanden. Bewusst enthalten sind
abgebrochene und verzögerte Frames, ungültige Ringgeometrie
nach Start, Monitor, konkurrierende Gast-DMA sowie
aufeinanderfolgende PRX/OVW/RXE-Ereignisse ohne Reset.
Die Testdateien [Python-Referenz und Vektoren](../Tools/test_ne2000_rx_frontend.py)
und [RTL-Testbench](../Hardware/tb_ne2000_rx_frontend.sv)
zeigen die reproduzierbaren Prüfbedingungen.
Die MMIO-Integration und IRQ-Zuteilung,
der HPS-Transport und native Protokolle müssen erst
implementiert und getestet werden. Die existierenden
acht IRQ-Quellen bleiben bis dahin unverändert.

### 18.3.1 TX: vom Gast-Speicher zur unveränderlichen Kopie

Der Sendebereich liegt vor dem Empfangsring im selben
NIC-Paket-SRAM. TPSR enthält die Startseite (256 Bytes je
Seite), TBCR die Frame-Bytezahl ohne FCS. Der
[TX-Planer](../Hardware/atlas_ne2000_tx_plan.sv) prüft
den vollständigen Empfangsring und anschließend exakt
`0x4000 <= TPSR*256 < TPSR*256+TBCR <= PSTART*256`,
mit TBCR=60…1514. Für PSTART=0x46, TPSR=0x45
und TBCR=256 ist das exklusive Ende 0x4600, also
genau zulässig. 257 würde ein Byte des Empfangsrings
überdecken und wird abgelehnt. Die Addition ist auf
17 Bit erweitert; ein Überlauf kann nicht in einen
scheinbar erlaubten Bereich zurückspringen.

```mermaid
flowchart LR
  D["TPSR/TBCR"] --> P["Validierung aktueller Ring unter Lease"]
  P --> Q["Read request / response: NIC-SRAM"]
  Q --> B["Privater TX-Snapshot: 1514 Bytes"]
  B --> C["Index-Leseport im Ergebniszustand"]
  Q --> R["Letzte Antwort drain / Lease freigeben"]
  R --> C
```

Der [Snapshot-Block](../Hardware/atlas_ne2000_tx_snapshot.sv)
speichert TPSR/TBCR bei der internen Auftragsannahme.
Nach exklusivem SRAM-Zugriff liest er die Framebytes
nacheinander, kopiert sie in einen privaten synchronen
1514×8-Bit-Speicher und gibt die Lease nach der letzten
Antwort frei. Nur ein vollständiger Erfolg macht
Länge und indizierte Lesedaten sichtbar. Ein fehlerhafter
Index wird mit null und Fehler quittiert, nicht auf
ein gültiges Byte umgebogen. Bei Abbruch vor der Lease,
ungültiger Geometrie, Lesefehler oder gemeinsamem Reset
bleiben unvollständige Kopien unzugänglich.

Die [Testbench](../Hardware/tb_ne2000_tx_snapshot.sv)
schreibt nach erfolgreicher Lease-Freigabe die ursprünglichen
TX-Bytes über die reale Gast-DMA um. Die private Kopie
muss trotzdem die alten Framebytes liefern. In 42
Offline-Fällen (1.350.088 Prüfungen) wird zusätzlich der
gesamte NIC-SRAM nach jedem Fall zurückgelesen; der Planer
wurde mit 512.126 unabhängigen Deskriptoren geprüft.

Die optionale [Gast-Schnittstelle](../Hardware/atlas_ne2000_probe.sv)
prüft inzwischen den exakten Byte-Befehl CR=0x26 gegen die
aktuellen Register TPSR/TBCR sowie die Ringgeometrie. Nur
im gestarteten Zustand, ohne aktive Gast-DMA und ohne
vorher ausstehendes TXP, ist diese Operation zulässig.
In derselben Taktflanke werden der Deskriptor und eine
Reservierung gespeichert. Die CPU-Antwort darf noch
fertiglaufen; neue CPU- und RX-SRAM-Zugriffe warten.

```mermaid
flowchart TD
  A["Gast schreibt CR=0x26"] --> V{"Deskriptor gültig?"}
  V -->|nein| E["Fehler, kein Zugriff"]
  V -->|ja| R["TXP setzen, TPSR/TBCR einfrieren, SRAM reservieren"]
  R --> H["CPU-Antwort quittieren"]
  H --> L["Exklusive TX-Lese-Lease"]
  L --> D["Letzte Antwort quittieren"]
  D --> F["SRAM freigeben, TXP bleibt gesetzt"]
  F --> N["CPU und RX dürfen wieder zugreifen"]
```

Wichtig ist die Trennung von Reservierung und Besitz:
Während die CPU die Antwort noch nicht abgenommen hat,
ist der SRAM bereits reserviert, aber der TX-Kopierer
noch nicht Besitzer. Nach dem Antwort-Handshake wird
seine Claim-Anforderung nicht mehr durch eine wartende
CPU-Anforderung verdrängt. Der separate TX-Port kann
nur lesen und nur in den eingefrorenen Adressgrenzen;
RX sieht weder seinen Besitz noch seine Antwort.
Die beiden Byte-Lanes des SRAM behalten ihre synchrone
Ein-Port-Struktur. Der letzte Flanken-Handshake gibt
die SRAM-Reservierung frei, **nicht** das ausstehende TXP
im Command Register. Das tatsächliche Sendeergebnis
und der Abschluss-IRQ folgen erst bei einem späteren
gültigen Abschlussticket. STOP oder Reset können TXP
für den derzeitigen Teilstand löschen.

Die [Reservierungs-Testbench](../Hardware/tb_ne2000_tx_reserve.sv)
prüft 51.282 Bedingungen einschließlich vollständigem
16-KiB-SRAM-Rücklesen, gleichzeitig wartenden CPU/RX-Zugriffen,
verzögerten Antworten, ungültigen Leseadressen und Reset.
Der [lokale TX-Verbund](../Hardware/atlas_ne2000_tx_frontend.sv)
verbindet jetzt genau diese Schnittstellen mit dem echten
Snapshot-Block. Der Gast darf TXP nur setzen, wenn dessen
privater Speicher frei ist. Im Zustand `IDLE` nimmt der
Kopierer den eingefrorenen Deskriptor einmal an. Pro Byte
benötigt die Kopie nach der Gast-Antwort drei Taktflanken
für Anfrage, RAM-Antwort und Übernahme, zuzüglich einiger
Takte für Start, Plan und Freigabe. Ein 1514-Byte-Frame
benötigt also ungefähr 4542 Takte reine Kopierarbeit.
Bei einem angenommenen 50-MHz-Takt sind das rund 91 µs;
es ist **keine gemessene Netzwerklatenz**.

```mermaid
flowchart LR
  A["Gast-Port: CR-TXP"] --> P["Probe: Reservierung"]
  P --> S["Kopierer: privater SRAM"]
  S --> D["Freigabe der NIC-Lease"]
  D --> H["Unveränderliche Kopie lesbar"]
  D --> R["Gast-DMA / RX wieder möglich"]
  A --> C["Gültiger STOP / Reset-Port"]
  C --> X["Ergebnis und Leseport verwerfen"]
  H --> X
```

Die [Verbund-Testbench](../Hardware/tb_ne2000_tx_frontend.sv)
überprüft zehn vollständige Kopierfälle (286.948 Prüfungen).
Der Gast überschreibt nach der Freigabe die ursprünglichen
Paketbytes; trotzdem liefert der private Leseport exakt
die vor dem Überschreiben erfassten Bytes. Selbst ein
mitten im Kopieren oder bei gehaltenem Ergebnis
ausgelöster gemeinsamer Reset darf keine alten Daten
freigeben. Ein korrekt angenommener STOP oder ein
Reset-Port-Lesezugriff verdrängt die gleichzeitige
Ergebnis-/Leseanforderung, ein fehlerhafter STOP dagegen nicht.

### 18.3.2 Sendeticket, Status und Interrupt

Der [optionale NIC-Registerblock](../Hardware/atlas_ne2000_probe.sv)
besitzt inzwischen einen internen, 64 Bit breiten
Auftragszähler. Jede gültige TXP-Annahme erhält eine neue
Nummer, beginnend bei 1. STOP und der Gast-Resetport
entwerten den offenen Auftrag, setzen den Zähler aber
nicht zurück. Bei maximaler Nummer wird ein weiterer
Auftrag abgelehnt, statt eine alte ID wiederzuverwenden.
Ein gemeinsam zurückgesetztes FPGA beginnt eine neue
lokale Sitzung; ein späterer HPS-Transport braucht darüber
hinaus eine Sitzungskennung, damit alte Nachrichten
nach einem Hardware-Neustart nicht verwechselt werden.

```mermaid
flowchart TD
  A["TXP: Nummer vergeben, TSR=0"] --> C["SRAM reserviert / Kopie"]
  C --> E{"Kopierergebnis passend?"}
  E -->|Fehler| F["TXP löschen, TSR.ABT, ISR.TXE"]
  E -->|Erfolg| R["Nummer scharfgeschaltet"]
  R --> M{"Späteres Abschlussticket passt?"}
  M -->|nein| R
  M -->|Erfolg| S["TXP löschen, TSR.PTX, ISR.PTX"]
  M -->|Fehler| F
  R --> X["STOP / Reset: Nummer entwertet"]
```

Die Register beziehen sich hier auf NIC-relative
Portnummern; die Atlas-MMIO-Adressen sind **noch nicht
zugeteilt**.

| Relativer Port | Richtung | Bedeutung im TX-fähigen Teilstand |
|---|---|---|
| 0x00 | Lesen | CR.Bit 2: TXP, Auftrag ausstehend |
| 0x04, Seite 0 | Schreiben | TPSR, Startseite |
| 0x04, Seite 0 | Lesen | TSR: 0x00 nach Annahme/Reset, 0x01 PTX, 0x08 ABT |
| 0x07, Seite 0 | Lesen / W1C | ISR.Bit 1 PTX, Bit 3 TXE, getrennt von RX |
| 0x0F, Seite 0 | Schreiben | IMR maskiert u. a. PTX/TXE, löscht keine Statusbits |

Beispiel: Der Gast hat Nummer 5 angenommen, die SRAM-Kopie
freigegeben und einen gültigen Kopiererfolg für Nummer 5
erhalten. Ein Abschluss für Nummer 4 wird ohne Änderung
verworfen. Ein anschließender passender Erfolg setzt
TSR=0x01 und ISR.Bit 1. Eine W1C-Schreiboperation mit 0x02
löscht nur PTX im ISR; TSR bleibt 0x01. Ein bereits
angenommener, noch nicht quittierter CR-Lesezugriff behält
seinen alten Antwortwert auch dann, wenn der neue
Sendestatus inzwischen gespeichert wurde. Der Abschluss
muss nicht auf eine Lücke zwischen allen Gastabfragen
warten. Er darf aber nie mit einer gleichzeitig angenommenen
Gast-Schreiboperation oder einem fremden SRAM-Besitz
konkurrieren.

Die [Ticket-Testbench](../Hardware/tb_ne2000_tx_ticket.sv)
prüft 49.540 Bedingungen mit dem echten Gast-Registerblock
und einem kontrollierten internen Kopier-/Abschluss-Peer;
ein absichtlich auf drei Bits verkleinerter Zähler erreicht
sämtliche sieben Tickets samt Sättigung. Falsche, zu frühe
und veraltete Abschlüsse haben keine Registerwirkung.
Der [TX-Verbund](../Hardware/atlas_ne2000_tx_frontend.sv)
verbindet diese Ports nun mit der echten privaten
Snapshot-Schaltung. Das Kopierergebnis wird zuerst intern
als Bericht zur passenden Auftragsnummer verarbeitet.
Erst nach erfolgreicher Scharfschaltung darf der lokale
Verbraucher den Frame, die Länge und das Ticket sehen.
Ein Lesefehler im Kopierer meldet stattdessen ABT/TXE;
die unvollständigen Bytes und das Ticket werden nicht
als gültige Kopie angeboten.

```mermaid
flowchart LR
  A["Gast: TXP"] --> B["Paket-SRAM reserviert"]
  B --> C["Privater Kopierer"]
  C --> D["Freigabe der SRAM-Lease"]
  D --> E["Interner Bericht mit Ticket"]
  E -->|Erfolg| F["Ticket und immutable Bytes sichtbar"]
  E -->|Fehler| X["TSR.ABT / ISR.TXE"]
  F --> G["Optional: Kopie freigeben"]
  F --> H["Späterer passender Abschluss"]
  G --> H
  H --> I["Tatsächlicher Gast-Sendestatus"]
```

Dieser Ablauf erlaubt dem Gast und RX, den gemeinsamen
Paket-SRAM nach der Freigabe wieder zu benutzen. Der
Verbraucher kann die privaten Bytes zwischenlagern und
die Kopie freigeben, bevor später das passende
Abschlussticket eintrifft. Ein zeitgleich angenommener
STOP hat Vorrang; ein ungültiges, veraltetes oder zu
frühes Abschlussticket ändert keinen Gaststatus. Beim
wirklich angenommenen Abschluss erlischt auch die
Sichtbarkeit einer noch gehaltenen Kopie.

Die [Verbundtests](../Hardware/tb_ne2000_tx_frontend.sv)
prüfen zehn vollständige Kopierfälle mit 287.409
Bedingungen. Zusätzlich erzwingt die
[Fehlerinjektion](../Tools/test_ne2000_tx_frontend.py)
einen Antwortfehler an der tatsächlichen Kopierschnittstelle:
49.277 Prüfungen, einschließlich des gesamten NIC-SRAM,
bestätigen TXE ohne freigegebene Teilkopie.

Der lokale Sende-Lebenszyklus ist damit für den
implementierten Teilumfang geschlossen.

### 18.3.3 Gemeinsamer Paket-SRAM für Empfang und Senden

Im [gemeinsamen Frontend](../Hardware/atlas_ne2000_rx_frontend.sv)
schaltet der generische Parameter `ENABLE_TX=1` den
Sendezweig zu. Standardmäßig bleibt dieser deaktiviert.
Es existiert nur **ein** NIC-Registersatz und ein
Paket-SRAM, bestehend aus zwei je 8192 Byte großen
Speicherbänken. Zwei private Pufferspeicher zu jeweils
1514 Byte erlauben Empfang und Senden, ohne für die
gesamte Dauer des Datenaustauschs den NIC-SRAM zu belegen.

```mermaid
flowchart TD
  H["Lokale Framequelle"] --> R["Privater RX-Puffer: 1514 Bytes"]
  R --> W["RX-Schreiber"]
  C["Gast: Register und Remote DMA"] --> N["NIC: Register und exklusive SRAM-Lease"]
  W --> N
  N <--> S["16 KiB Paket-SRAM: 2 × 8192 × 8"]
  N --> T["TX-Kopierer"]
  T --> P["Privater TX-Puffer: 1514 Bytes"]
  P --> V["Lokaler Verbraucher"]
  V --> E["Abschlussticket"]
  E --> N
```

Der Gast hat Vorrang, falls im selben Takt auch der
RX-Schreiber die SRAM-Lease anfordert. Ein bereits
angenommener RX-Frame kann während der TX-Kopie im
privaten RX-Speicher ankommen, aber nicht gleichzeitig in
den gemeinsamen NIC-SRAM schreiben. Nach Ende der TX-Kopie
darf der Schreiber den SRAM beanspruchen. Der Wartezeitgeber
für den Claim zählt im kombinierten Modus standardmäßig
8192 Takte: Bei 1514 Bytes braucht die TX-Kopie mehr als
4096 Takte. Bei 50 MHz entsprächen 8192 Takte 163,84 µs;
das ist eine rechnerische Wartegrenze, keine gemessene
Drahtlatenz. Hält der Gast seine TXP-Antwort zu lange fest,
kann RX mit Ergebnis 5 abbrechen, ohne einen RXE-Interrupt
zu erzeugen. Ein neuer Empfangsdeskriptor während der
exklusiven TX-Reservierung wird mit Ergebnis 9 abgelehnt.

Die TX-Kopie kann auch nach Freigabe ihrer Lease unverändert
beim Verbraucher liegen, während Empfang und Gast neue
Daten in den ursprünglichen SRAM schreiben. Ein passendes
TX-Abschlussticket wird bei aktiver RX-Lease erst nach
deren Freigabe angenommen. PRX, PTX und TXE bleiben
unabhängige Statusbits, siehe die Registertabelle oben.
Gemeinsamer Reset bricht beide privaten Transaktionen ab;
er löscht nicht den Paket-SRAM.

Der [Verbundtest](../Hardware/tb_ne2000_full_frontend.sv)
prüft 135.359 Bedingungen, einschließlich voller
SRAM-Rücklesevergleiche, eines 1514-Byte-Sendeframes,
gleichzeitiger RX-Staging/Claim-Anforderungen, eines
erzwungenen Claim-Timeouts, TX-Abschluss während RX-Lease,
Quellüberschreibung und Neustart. Dieselben 72 RX-Fälle
mit 1.921.619 Prüfungen bestehen in beiden Konfigurationen.
Der HPS-Transport, die kanonische Atlas-MMIO-/IRQ-Zuordnung
und physische Ethernet-Übertragung sind weiterhin offen.

### 18.3.4 Vom NIC zum HPS: Sitzung, Paket und Quittung

Der nächste Schritt ist kein zusätzlicher ISA-Steckplatz und
noch keine echte Ethernet-Verbindung. Der HPS soll später die
physische Schnittstelle bedienen. Zwischen ihm und dem
Atlas-NIC benötigen wir ein klar definiertes Transportprotokoll,
das Daten nicht mit Steuerbefehlen verwechselt. Der
[Host-Link-Vertrag](../Spec/atlas_ne2000_host_link_v1.md)
ist zunächst ein funktionales Offline-Modell.

Stellen wir uns vor, vor dem Neustart war ein Sendeauftrag
mit Ticket 1 offen. Nach einem gemeinsamen Hardware-Reset
beginnt der lokale Zähler wieder bei 1. Wenn eine verspätete
Antwort nur die Nummer 1 enthielte, könnte sie irrtümlich
den neuen Auftrag quittieren. Deshalb wird der vollständige
Schlüssel aus zwei 64-Bit-Feldern gebildet: Sitzung
und Ticket (beim Empfang Sitzung und eigene Folgenummer).
Die beiden Richtungen besitzen verschiedene Nachrichtentypen.

```mermaid
flowchart LR
  A["Alte Sitzung 17, TX-Ticket 1"] --> S["Vergleich beider 64-Bit-Felder"]
  B["Aktive Sitzung 18, TX-Ticket 1"] --> S
  S --> X["Keine Übereinstimmung: alte Quittung verwerfen"]
  C["Sitzung 18, TX-Ticket 1"] --> M["Passender Abschluss nach kompletter Kopie"]
  M --> D["NIC: PTX oder TXE"]
```

Die Sitzung muss ein vertrauenswürdiger Supervisor zuteilen.
Ein flüchtiger Zähler allein überlebt keinen Stromausfall.
Nach einem Verbindungsverlust wird die alte Sitzung deaktiviert;
neue Daten benötigen eine neue Sitzung. Wir dürfen aus dem
Verbindungsverlust keinen erfundenen Sendestatus ableiten.

| Empfänger / Sender | Gelieferte Daten | Verpflichtung |
|---|---|---|
| RX-Quelle | Sitzung, Folgenummer, Länge 60–1514 | FCS-freie Bytes in aufsteigender Indexfolge |
| RX-Datenport | Identität, Index, Byte, LAST | Genau ein akzeptierter Schritt; LAST nur beim letzten Byte |
| RX-Ergebnis | Identität, tatsächlicher Ergebniscode | Bis passender Quittung halten |
| TX-Kopierer | Sitzung, Ticket, Länge, private Bytes | Vollständigen unveränderlichen Frame bereitstellen |
| TX-Verbraucher | Passendes Ticket und definitive Erfolgs-/Fehlerantwort | Erst nach vollständiger Übernahme abschließen |

Ein Beispiel mit 60 Bytes: Index 0 bis 58 erhalten LAST=0,
Index 59 LAST=1. Ein zweites Byte mit Index 58 oder ein
verfrühtes LAST bricht genau diese unvollständige Übertragung ab.
Eine Nachricht einer alten Sitzung dagegen darf die aktive
Übertragung nicht abbrechen. Die Modelle begrenzen beide
Richtungen auf jeweils einen Frame; wartet ein Verbraucher,
vergrößern wir nicht unendlich den Speicherbedarf.

Eine wichtige Unterscheidung beim Senden: Die Freigabe des
privaten Puffers besagt nur, dass der Verbraucher die Kopie
vollständig übernommen hat. Erst ein definitives Ergebnis des
vertrauenswürdigen Senders darf als PTX oder TXE beim Gast
erscheinen. Wenn der Sender eine unklare Rückmeldung liefert
oder während der Übergabe ausfällt, wird nicht blind erneut
gesendet; im Modell wird die TX-Seite bis zur neuen Sitzung
gesperrt. Ein bereits extern akzeptierter Frame kann nicht
durch einen späteren Reset zurückgeholt werden.

Der [Python-Referenztest](../Tools/test_ne2000_host_endpoint.py)
prüft 17 Fälle einschließlich zehn ausgewählter Frame-Längen,
Bytegrenzen, Neuverbindung mit wiederverwendeter lokaler
Ticketnummer und beide Richtungen gleichzeitig. Er verwendet
den unabhängigen funktionalen NIC, nicht das echte
SystemVerilog-Frontend oder physische Netzwerkhardware.
Die Umsetzung der akzeptierten Taktschritte, reale Schnittstelle,
Clock-Domain-Crossing, Treiber und MMIO-Zuordnung folgen.
Die Sitzung schützt vor veralteten Nachrichten, nicht vor einem
bösartigen privilegierten HPS-Prozess; Zugriffsschutz braucht
eine eigene technische Prüfung.

### 18.3.5 Die Sitzungssperre als digitale Schaltung

Die erste reale Teilschaltung des Host-Links ist der
[SystemVerilog-Session-Guard](../Hardware/atlas_ne2000_session_guard.sv).
Er besteht funktional aus einem 64-Bit-Register für die höchste
angenommene Sitzungsnummer, zwei einzelnen Zustandsbits
(aktiv und Freigabe der nächsten Anforderung), einem
Größenvergleich und drei Gleichheitsvergleichen. Diese
Beschreibung ist das funktionale Modell, keine Behauptung über
die physische Anzahl der Cyclone-V-ALMs oder NAND-Gatter.

```mermaid
flowchart LR
  N["Angebot: neue 64-Bit-Sitzung"] --> G["Unsigned >"]
  H["Register: höchste angenommene Sitzung"] --> G
  G --> A["Freigabe nur geschlossen, leer, Peer bereit und armed"]
  A --> H
  H --> R["RX: Gleichheit 64 Bit"]
  H --> T["TX: Gleichheit 64 Bit"]
  H --> C["Completion: Gleichheit 64 Bit"]
  Q["Reset / quiesce"] --> M["Sperre aller drei Treffer"]
  R --> M
  T --> M
  C --> M
```

Drei separate Eingangsnummern können im selben Takt geprüft
werden. Sei H die gespeicherte höchste Sitzungsnummer und
a der gespeicherte Aktivzustand. Für die RX-Freigabe
gilt im funktionalen Modell:
`rx_match = a && !rst && !quiesce && (rx_session == H)`.
Die anderen beiden Pfade unterscheiden sich nur in der
verglichenen Eingangsnummer. Für die Aktivierung kommt der
unsigned-Größenvergleich hinzu: `open_session > H`.
Wir dürfen also nicht nur die unteren 32 Bits vergleichen:
0x0000000000000001 und 0x8000000000000001 sind
verschiedene Sitzungen.

Wie kann man das auf Gatterebene nachvollziehen? Für zwei
einzelne Bits A und B lautet die Gleichheit
`e = NOT(A XOR B)`. Alle 64 Ergebnisse werden mit
AND verbunden. Ein einziges unterschiedliches Bit
reicht für die Ablehnung. Beim Größenvergleich gilt,
ausgehend vom niederwertigsten Bit mit `g[-1] = 0`:

```text
e[i] = NOT(A[i] XOR B[i])
g[i] = (A[i] AND NOT B[i]) OR (e[i] AND g[i-1])
A > B genau dann, wenn g[63] = 1
```

Der höherwertige Unterschied hat Vorrang; nur wenn die
beiden Bits gleich sind, bleibt das Ergebnis der darunter
liegenden Bits bestehen. Übung: A=1000 und B=0111
ergeben für das unsigned-Ergebnis 1, obwohl die drei
unteren Bits den jeweils kleineren Wert in A haben.
Die Sitzungsnummern sind unsigned; als vorzeichenbehaftete
Zahlen wäre dieser Vergleich falsch. Der Test vergleicht diese
Lehrgleichungen separat für alle 256 Paare von 4-Bit-Werten
und 4096 zufällige 64-Bit-Paare mit den üblichen
Vergleichsoperationen. Eine FPGA-Synthese kann den Vergleich
anders strukturieren als diese lehrhafte Rekursion.

| Vor steigender Taktflanke | An dieser Flanke | Danach |
|---|---|---|
| geschlossen, gültiges Angebot fehlt (valid=0) | Freigabebit setzen | nächstes Angebot kann geprüft werden |
| frisch, Freigabe gesetzt, lokale Leerung und Peer-Nachweis | Angebot annehmen | neue Sitzungsnummer gespeichert, aktiv |
| alte oder gleiche Nummer, sonst bereit | Angebot ablehnen | höchste Nummer unverändert, erneut valid=0 erforderlich |
| quiesce=1, selbst mit passender alter Nummer | alle Treffer gesperrt | geschlossen, höchste Nummer bleibt erhalten |
| rst=1 | alle Treffer gesperrt | geschlossen, höchste Nummer 0 |

Die Abfrage der drei Treffer ist kombinatorisch; die
Zustandsregister werden in einem `always_ff @(posedge clk)`
mit nichtblockierenden Zuweisungen aktualisiert. Der alte
Sitzungsschlüssel ist bei quiesce bereits *vor* der Flanke
gesperrt. So kann der spätere Datenpfad nicht im selben
Takt noch einen neuen alten Auftrag annehmen. Die
tatsächliche Daten-/Commit-Schnittstelle muss diesen Treffer
allerdings selbst in ihre Handshake-Freigabe einbeziehen.
Diese Verbindung ist noch nicht implementiert.

Der [Test](../Tools/test_ne2000_session_guard.py) prüft
30.566 Takte und 278.770 Bedingungen, darunter hohe
64-Bit-Grenzwerte, gehaltene Angebote, fehlende Nachweise und
Reset/Kündigung im selben Takt. Vierzehn absichtlich
veränderte Schaltungen werden abgelehnt. Die generische
Yosys-Prüfung bestätigt ein 64-Bit-Register und zwei
synchron getaktete Einzelbits ohne Latch oder RAM.
Die konkrete physische Implementierung und Timingfreigabe
mit Quartus bleiben offen. Nach einem echten Stromausfall
muss der vertrauenswürdige Supervisor weiter dafür sorgen,
dass keine externe alte Sitzung wiederverwendet wird;
das flüchtige Register allein kann das nicht leisten.

### 18.3.6 Empfang: Das letzte Byte als Freigabeschranke

Der [RX-Transportbaustein](../Hardware/atlas_ne2000_host_rx_guard.sv)
ist der nächste reale RTL-Baustein. Eine naheliegende Lösung
wäre ein weiterer vollständiger 1514-Byte-Puffer, um die
Übertragung zu prüfen. Wir können aber den bereits vorhandenen
privaten RX-Speicher des NIC nutzen. Der Transport gibt
das letzte Byte erst bei einem ausdrücklich bestätigten
COMMIT weiter. Bis dahin kann der NIC noch keinen
vollständigen Frame veröffentlichen. Das spart eine weitere
Paket-RAM-Kopie.

```mermaid
flowchart TD
  A["IDLE: BEGIN mit Sitzung, Folgenummer, Länge"] --> B["STREAM: Bytes 0 bis Länge-2"]
  B --> C["HELD: letztes Byte im 8-Bit-Register"]
  C -->|COMMIT und NIC ready| D["WAIT_DONE: LAST weitergegeben"]
  B -->|Fehler / ABORT| E["WAIT_DONE: absichtlicher Abbruch"]
  C -->|Fehler / ABORT| E
  D --> F["RESULT: tatsächlichen NIC-Code halten"]
  E --> F
  F -->|passendes ACK| A
  D -->|quiesce| G["DRAIN: nur internen Abschluss annehmen"]
  G --> A
```

Der Eingangsport unterscheidet fünf Operationen: BEGIN=0,
BYTE=1, COMMIT=2, ABORT=3 und ACK=4. Das sind interne
logische Werte, **keine MMIO-Adressen**. BEGIN setzt
Sitzung, Folgenummer und Länge. Bei BYTE müssen Nummer,
Index und LAST exakt stimmen. Ein falscher Schlüssel
berührt den aktiven Auftrag nicht; ein fehlerhafter Byte-Index
des passenden Auftrags löst vor Weitergabe von LAST einen
absichtlichen Abbruch aus. Beim ACK muss dieselbe vollständige
Identität wie beim gespeicherten Ergebnis vorliegen.

Beispiel für einen 60-Byte-Frame: Die Indizes 0–58 werden
nur im gemeinsamen Takt mit `byte_valid && byte_ready`
weitergegeben. Der Index 59 mit LAST=1 wird angenommen, aber
im einzelnen 8-Bit-Register festgehalten. Ein weiterer
Byte-Versuch mit gleichem Schlüssel ist jetzt ein Fehler.
Erst das passende COMMIT bietet dieses gespeicherte Byte
mit LAST an; falls der NIC noch nicht bereit ist, bleiben
Wert und LAST beim Angebot unverändert. Damit gibt es noch
keine Aussage über erfolgreichen Empfang. Erst der NIC
selbst entscheidet über Filter, freien Ringplatz, Schreiben
und PRX oder Fehler. Die Transportursache (0 normal,
1 expliziter Abbruch, 2 fehlerhafte Bytefolge) bleibt getrennt
vom tatsächlichen NIC-Ergebniscode.

Die Zustandsmaschine hat sechs codierte Zustände: IDLE,
STREAM, HELD, WAIT_DONE, DRAIN und RESULT. Beim Entzug
der Sitzung sind neue externe Handshakes und gehaltene
Ergebnisse sofort gesperrt. Ein bereits begonnener NIC-Auftrag
muss aber intern beendet werden: vor LAST absichtlich abbrechen,
nach LAST auf den tatsächlichen Abschluss warten. Das Signal
`nic_done_ready` bleibt für diesen alten internen Auftrag
aktiv, auch wenn nach außen keine Sitzung mehr gültig ist.
Erst nach Entleerung darf die Sitzungssperre eine neue
Sitzungsnummer zulassen.

Der [RTL-Test](../Tools/test_ne2000_host_rx_guard.py)
prüft 31.258 Bedingungen, 36 angenommene Deskriptoren
und 9177 weitergeleitete Bytes, darunter 22 vollständige LAST-
Übernahmen, Abbrüche, verzögerte Handshakes, falsche Schlüssel
und alle aktuellen NIC-Ergebniscodes. Sechzehn absichtlich
veränderte Schaltungen werden abgelehnt. Generisch ergeben
sich 241 synchron getaktete Registerbits, einschließlich
der drei 64-Bit-Identitäts-/Historienregister und des einzelnen
Datenbytes; kein zusätzliches Paket-RAM und kein Latch.
Die Testbench verwendet die reale Sitzungssperre, aber einen
kontrollierten NIC-Gegenpart. Sie beweist noch nicht das
Verhalten des echten RX-Schreibers, Paket-SRAMs oder IRQs;
diese Verbindung folgt im nächsten Schritt. Auch die
physische Ethernet-Schnittstelle wird hier nicht angesprochen.

### 18.3.7 Die Empfangsschaltung als Zusammenschaltung echter RTL-Module

Die [RX-only-Zusammenschaltung](../Hardware/atlas_ne2000_host_rx_frontend.sv)
verbindet die zuvor einzeln geprüften Bausteine im selben Takt.
Der Host spricht ausschließlich mit der Transportsteuerung;
die Gast-CPU behält ihren eigenen Register-/DMA-Port.

```mermaid
flowchart LR
  H["Host: Sitzung, Sequenz, Byte, COMMIT"] --> S["Session guard"]
  S -->|active und exakter Vergleich| G["RX guard: letztes Byte halten"]
  H --> G
  G -->|start / byte / abort| N["RX-Frontend: Filter, Stage, Writer"]
  N -->|wirkliches done| G
  G -->|drained| S
  N --> R["NIC: 16 KiB Packet SRAM und Register"]
  C["Gast-CPU: Registerzugriff, Remote DMA"] --> R
  R -->|lokales IRQ| C
```

Der Schaltplan enthält die vollständige Empfangskette, aber
noch **keine** Ethernet-Buchse oder neue MMIO-Adresse. TX ist
explizit abgeschaltet, denn dessen Besitz- und Sendestatus
müssen bei einer späteren kombinierten Sitzung ebenfalls
entleert werden. Freigabe einer Host-Sitzung benötigt die
lokale Entleerung und eine vertrauenswürdige Bestätigung,
dass der externe Partner keine alten Angebote mehr liefert.
Ein CPU-DMA-Transfer darf weiterhin aktiv sein; deshalb
kann ein neuer Host-Auftrag trotz gültiger Sitzung mit
NIC-Code 9 (busy) enden.

Ein bewusst schwieriger Fall ist die Unterbrechung einer
Sitzung während des Schreibens: vor dem letzten Byte wird
der private Empfang abgebrochen, ohne PRX oder RXE zu setzen.
Nach Weitergabe des letzten Bytes ist die Arbeit bereits dem
NIC übergeben. Er kann den Ring aktualisieren und die
Gast-CPU per PRX informieren, obwohl der alte Host keine
Antwort mehr erhält. Das ist keine rückgängig gemachte
Transaktion. Die neue Sitzung muss auf den tatsächlichen
Abschluss warten.

**Rechenbeispiel am maximalen Frame:** 1514 Bytes ohne FCS,
vier Bytes Ringheader und vier Bytes CRC ergeben 1522 Bytes
Speicherbedarf. Bei 256 Bytes pro Seite werden sechs Seiten
belegt. Startet CURR bei 0x7F und sind PSTART=0x78 und
PSTOP=0x80, ergibt der Umlauf:

```text
0x7F -> 0x78 -> 0x79 -> 0x7A -> 0x7B -> 0x7C -> nächstes CURR 0x7D
Header: 21 7D EE 05
        |  |  +---- Count = 0x05EE = 1518 (Payload + FCS)
        |  +------- nächste Seite 0x7D
        +---------- Broadcast-Status 0x21
```

Der Header beginnt bei 0x7F00 im NIC-Speicher; weitere
Bytes laufen von 0x7FFF nach 0x7800. Der letzte FCS-Byte
liegt bei 0x7CF1. Diese Adressen beziehen sich auf das
interne NIC-SRAM, nicht auf den Gast-Adressraum.

Der [Integrationstest](../Tools/test_ne2000_host_rx_frontend.py)
nutzt die echte Gast-Registerschnittstelle und liest siebenmal
den kompletten 16-KiB-Speicher zurück. 199.604 Bedingungen
einschließlich der unabhängig mit zlib berechneten CRC,
Ringadressen, PRX/OVW, IRQ, Timeouts und Sitzungswechsel
wurden geprüft. Sechs absichtliche Verdrahtungsfehler
werden erkannt. Keine Aussage über Physiktiming oder ETH0.

### 18.3.8 Senden: Lesefolge, Freigabe und tatsächlicher Abschluss

Die [TX-Transportschranke](../Hardware/atlas_ne2000_host_tx_guard.sv)
nutzt den unveränderlichen privaten Sendepuffer des lokalen
NIC. Sie erzeugt keinen weiteren Paketpuffer. Im Gegensatz zum
Empfang liefert der NIC den Deskriptor; der Host übernimmt die
Bytes nacheinander. Ein separater Registersatz hält Sitzung,
Ticket, Länge, laufenden Index und ein einziges Datenbyte.

```mermaid
flowchart TD
  A["IDLE: gültiger NIC-Deskriptor"] --> B["READ: Index exakt prüfen"]
  B --> C["WAIT_BYTE: synchroner SRAM-Leseimpuls"]
  C --> D["HELD_BYTE: Byte samt Index und Identität halten"]
  D -->|Host nimmt Byte an, weitere Bytes| B
  D -->|Host nimmt letztes Byte an| E["RELEASE: privates RAM freigeben"]
  E -->|passendes RELEASE| F["COMPLETE: Ticket weiterhin pending"]
  F -->|tatsächlicher passender Abschluss| A
  C -->|Lesefehler| X["FAULT: kein erfundener Abschluss"]
  D -->|Sitzung entzogen| G["DRAIN: tatsächliche lokale Entleerung"]
  F -->|Sitzung entzogen| G
  X --> G
  G -->|Peer wirklich entleert| A
```

READ=0, RELEASE=1 und COMPLETE=2 sind interne
Transportoperationen, keine MMIO-Registeradressen.
Der 16-Bit-Index wird mit dem vollständigen erwarteten
Index verglichen. Nach dem Leseimpuls kann der Host wegen
Rückstau noch nicht bereit sein. Das 8-Bit-Register hält
dann den Wert; erst `byte_valid && byte_ready` erhöht
den Index. Bei einem 60-Byte-Paket lautet die erlaubte
Lesefolge 0 bis 59. RELEASE ist erst nach der Annahme
von Byte 59 zulässig. Selbst dann ist der Gast-Sendeauftrag
noch offen: das Freigeben eines lokalen Puffers sagt nichts
darüber aus, ob Ethernet-Daten tatsächlich gesendet wurden.

Der vertrauenswürdige Host liefert erst nach einem eindeutigen
Ergebnis COMPLETE mit dem vollständigen Schlüssel aus
64-Bit-Sitzung und 64-Bit-Ticket. Das lokale NIC muss den
Abschluss wirklich annehmen; `ready` allein genügt nicht.
Bei einem Kommunikationsverlust kann ein bereits übergebenes
Paket tatsächlich gesendet worden sein. Deshalb darf die
Schaltung weder einen Erfolg erfinden noch blind erneut senden.
Die nächste Sitzung wartet auf die tatsächliche Entleerung,
gegebenenfalls nach einer ausdrücklich veranlassten lokalen
Stornierung oder einem koordinierten Reset.

Der [Test](../Tools/test_ne2000_host_tx_guard.py) prüft
17.135 Bedingungen mit einem kontrollierten NIC-Gegenpart
und der realen Sitzungssperre. Er liest 3843 Bytes,
prüft 14 absichtliche Schaltungsfehler und bestätigt 171
synchron getaktete Registerbits ohne zusätzliches RAM.
Die echte NIC-Sendeanbindung und physische Netzwerkprüfung
sind noch offen. Ein vertrauenswürdiges lokales
Entleerungssignal muss auch die Phase vor dem fertigen
Deskriptor und das nach RELEASE weiterhin offene TX-Ticket
abdecken.

### 18.3.9 Ein lokaler Sendeabbruch ist kein Netzwerkabschluss

Im [TX-Frontend](../Hardware/atlas_ne2000_tx_frontend.sv)
und [NIC-Registerblock](../Hardware/atlas_ne2000_probe.sv)
kann die spätere Host-Sitzung die Annahme weiterer
Gast-Sendeaufträge sperren. `ENABLE_HOST_CONTROL=0`
erhält das bisherige Verhalten. Bei aktiviertem Profil
steuert `host_admit` die Annahme neuer TXP-Kommandos
und normaler Host-Abschlüsse. Das Sperren allein
ändert keinen vorhandenen Auftrag.

```mermaid
flowchart TD
  A["Gast schreibt CR.TXP"] --> B["Reservierung und gehaltene CPU-Antwort"]
  B -->|CPU-Antwort angenommen| C["SRAM-Leselease und Kopie"]
  C -->|Lease entleert| D["Privates Snapshot-Ergebnis"]
  D -->|RELEASE| E["Snapshot frei, Ticket weiterhin pending"]
  E -->|echter Host-Abschluss| F["PTX oder TXE"]
  D -->|geschlossen + passender lokaler Abbruch| G["ABT / TXE"]
  E -->|geschlossen + passender lokaler Abbruch| G
  G --> H["Stage IDLE, kein TX-Ticket oder Lease"]
  F --> H
```

Der lokale Abbruch ist ein separater vertrauenswürdiger
Handshake mit dem vollständigen Ticket, nicht einfach
ein erfundener negativer Netzwerkabschluss. Er wird
nur angenommen, wenn die Zulassung geschlossen ist,
keine CPU-Annahme gleichzeitig stattfindet und die
reservierten SRAM-Zugriffe abgearbeitet sind. Er setzt
TSR.ABT und ISR.TXE (jeweils Bit 3, Wert 0x08);
ISR.PTX (Bit 1) wird dabei nicht gesetzt. Andere
vorherige Ereignisse bleiben wie üblich bis W1C erhalten.
OB und WANN ein externes Paket tatsächlich gesendet
wurde, kann daraus nicht abgeleitet werden.

Das Ausgangssignal `host_drained` umfasst alle
TX-Besitzer, das offene Ticket und den privaten
Kopierbaustein einschließlich seiner Lesepulse.
Eine bereits abgearbeitete, aber vom Host noch
nicht bestätigte Sendung bleibt pending, selbst wenn
der private Paketpuffer schon freigegeben wurde. Auch
eine noch nicht vom Gast angenommene TXP-Antwort kann
die reservierte Kopie blockieren. In diesem Fall
muss der Gast die Antwort annehmen oder eine separate
koordinierte Wiederherstellung erfolgen.

Der [Integrationstest](../Tools/test_ne2000_tx_lifecycle.py)
prüft 50.485 Bedingungen am echten Gast-Registerport,
einschließlich vollständigem 16-KiB-SRAM-Vergleich.
Neun gezielte Verdrahtungs-/Logikfehler schlagen fehl.
Die eigentliche Host-Sitzung mit diesem Frontend
sowie die elektrische Ethernet-Anbindung fehlen noch.

### 18.3.10 Reale TX-Verbindung: Warum ein logischer Kreis kein Gatterkreis sein darf

Die [TX-only-Zusammenschaltung](../Hardware/atlas_ne2000_host_tx_frontend.sv)
verbindet die Sitzungssperre mit dem realen Host-TX-Guard und
dem tatsächlichen NIC mit seinem privaten Snapshot. Der Host
liest jedes Byte mit einem überprüften Index. Der Gast
sieht unverändert die vorhandenen NIC-Register und IRQs.

```mermaid
flowchart LR
  H["Host: Sitzung / Ticket / Index"] --> G["TX-Guard"]
  S["Sitzungssperre"] -->|active| G
  S -->|Zulassung| N["Reales TX-Frontend"]
  G -->|READ, RELEASE, COMPLETE| N
  N -->|read / accepted / pending / drain| G
  G -->|drained| S
  N --> R["16 KiB NIC-SRAM"]
  C["Gast-CPU / Remote-DMA"] <--> R
  N -->|lokales PTX/TXE IRQ| C
  A["Vertrauenswürdiger lokaler Abbruch"] --> N
```

Bei der Zusammenschaltung zeigte die allgemeine
Syntheseprüfung einen kombinatorischen Rückkopplungspfad:
Die NIC blendet ihren Snapshot im selben Moment aus,
in dem sie einen Terminalabschluss annimmt. Unabhängige
Zustände der FSM waren in einem priorisierten
`if/else if`-Ausdruck zusammengefasst. Dadurch war
die Terminal-Valid-Leitung strukturell von der Sichtbarkeit
des Snapshot abhängig, obwohl COMPLETE diesen Snapshot
gar nicht mehr benötigt. Diese beiden Logikebenen dürfen
keinen kombinatorischen Kreis bilden.

Deshalb stehen READ-, RELEASE- und COMPLETE-Angebote
jetzt als separate Boolesche Gleichungen im
[Guard](../Hardware/atlas_ne2000_host_tx_guard.sv). Die
Schaltung für COMPLETE benötigt nur Zustand, Sitzung,
Ticket und den aktuellen echten offenen Auftrag.
Die Antwort `accepted` darf die alte Snapshot-Ausgabe
sperren, aber nicht wieder das Angebot zurücknehmen.

Der [Integrationstest](../Tools/test_ne2000_host_tx_frontend.py)
prüft 227.565 Bedingungen am echten Gast-Registerport,
sechs Paketlängen einschließlich 1514 Byte und sieben
vollständige SRAM-Lesevergleiche. Er überschreibt die
ursprünglichen Paketdaten nach dem Kopieren, prüft die
unveränderten Hostbytes und die tatsächlichen IRQs.
Die abgeflachte generische Netzliste enthält danach
keine kombinatorischen Schleifen; ein absichtlich
eingebauter Rückkopplungsfehler wird abgelehnt.
Dieser Zwischenschritt war zunächst nur für TX ausgelegt.
Der nächste Abschnitt verbindet beide Richtungen mit einem
gemeinsamen NIC.

### 18.3.11 Gemeinsamer NIC, unabhängige Übertragungskanäle

Die [gemeinsame Host-Sitzung](../Hardware/atlas_ne2000_host_full_frontend.sv)
verwendet genau einen NE2000-Registersatz und ein einziges
16-KiB-Paket-SRAM, nicht zwei vollständige NICs. Empfang und
Senden können unabhängig Nachrichten austauschen, obwohl
sie sich den exklusiv vergebenen Zugriff auf das Paket-SRAM
teilen. Der [RX/TX-Frontend-Baustein](../Hardware/atlas_ne2000_rx_frontend.sv)
erhält dafür die optionalen TX-Lebenszyklusleitungen aus 18.3.9.

```mermaid
flowchart TD
  H["Host: zwei unabhängige Nachrichtenkanäle"]
  H -->|BEGIN, BYTE, COMMIT, ACK| R["RX-Guard"]
  H -->|READ, RELEASE, COMPLETE| T["TX-Guard"]
  S["Sitzungssperre"] -->|active| R
  S -->|active| T
  R -->|rx_drained| A["AND"]
  T -->|tx_drained| A
  A -->|drained| S
  R <--> W["RX-Stage und Writer"]
  T <--> C["TX-Snapshot"]
  W <--> N["Ein NIC / 16 KiB Packet SRAM"]
  C <--> N
  S -->|host_admit| N
  N <--> G["Gast-CPU / Remote DMA / IRQ"]
```

Der Boolesche Ausgang `drained = rx_drained && tx_drained`
entspricht einem einzigen UND-Gatter. Die Bedeutung der
beiden Eingänge ist wesentlich: Sie sind nicht einfach
die Negation von `result_valid`. Zum Beispiel kann der
Gast einen Sendeauftrag bereits reserviert haben, während
noch gar kein Snapshot für den Host verfügbar ist. Wird
die Sitzung in diesem Moment geschlossen, muss die reale
Reservierung erst abgearbeitet werden; der Auftragsstatus
kann danach durch einen gesonderten lokalen Abbruch mit
TXE/ABT abgeschlossen werden. Das behauptet keine
Ethernet-Übertragung.

| Empfang fertig | Senden fertig | Lokal drained |
|---:|---:|---:|
| 0 | 0 | 0 |
| 0 | 1 | 0 |
| 1 | 0 | 0 |
| 1 | 1 | 1 |

Bei einem bereits bestätigten RX-COMMIT bleibt der
veröffentlichte Ringinhalt erhalten, auch wenn der Host
seine alte Sitzung verliert. Ein noch nicht bestätigtes
letztes RX-Byte hingegen wird verworfen. Die Leitung
`peer_reset_confirmed` ist darüber hinaus ein unabhängiger,
vertrauenswürdiger Nachweis für die neue Sitzung; allein
das UND-Gatter reicht nicht für eine Wiedereröffnung.

**Praxis:** Der [Test des gemeinsamen NIC](../Tools/test_ne2000_host_full_frontend.py)
erzeugt 180.621 Prüfbedingungen und liest sechs Mal das
gesamte 16-KiB-Paket-SRAM mit Gast-Remote-DMA zurück.
Er prüft die tatsächliche Konkurrenz um den SRAM,
gleichzeitig gesetzte PRX/PTX- und PRX/TXE-Bits, selektives
W1C, alte Sitzungsschlüssel auf zwei verschiedenen
Nachrichtenkanälen und Reset mit erhaltenem SRAM. Die
abgeflachte generische Netzliste enthält zwei 8192x8
RAM-Bänke und zwei 1514x8 Zwischenspeicher, keine
kombinatorischen Gatterkreise oder Latches. Sechs
Verdrahtungsfehler werden absichtlich injiziert und vom
Test erkannt. Das ist noch eine synchrone lokale
Schnittstelle, kein auf ETH0 durchgeführter Test.
HPS-Transport, Taktübergänge, konkrete Busadressen und
physische Freigabe bleiben separat.

### 18.3.12 Warum der Host einen vollständigen Befehl zusammensetzt

Ein 32-Bit-Hostregister kann eine 64-Bit-Sitzungsnummer
nicht in einem einzigen gewöhnlichen Schreibzugriff aufnehmen.
Wenn ein Befehl aus mehreren Wörtern besteht, darf der NIC
niemals eine zufällige Mischung alter und neuer Teile
interpretieren. Die Lösung ist ein kleiner
[Wort-Assembler für Nachrichten](../Hardware/atlas_ne2000_host_word_lane.sv),
nicht der Assembler einer CPU. Er besitzt genau einen
Befehlsspeicher, eine Gültigkeitsmaske und einen separaten
Antwortspeicher. Die vollständige
[Schnittstellenspezifikation](../Spec/atlas_ne2000_host_word_lane_v1.md)
legt die Bits fest, noch ohne physische Registeradresse.

```mermaid
flowchart LR
  H["Host: 32-Bit-Wörter"]
  H -->|BEGIN, WRITE| S["Wortspeicher + Bitmap"]
  S -->|alle Bits + Padding gültig| M["SUBMIT"]
  M --> O["Unveränderliches Angebot"]
  O -->|valid| G["Lokaler Nachrichten-Guard"]
  G -->|ready + tatsächliche Entscheidung| V["Gespeicherte Entscheidung"]
  H -->|exakter ACK| V
  V -->|Slot frei| S
```

Der RX-Nachrichteninhalt benötigt 108 Bits (64 Bit
Sequenz, 16 Länge, 16 Index, 8 Daten, 1 LAST, 3 Opcode).
Er wird aus vier 32-Bit-Wörtern aufgebaut; 20 unbenutzte
obere Bits müssen Null sein. TX benötigt 83 Bits
(64 Ticket, 16 Index, 1 Erfolgsbit, 2 Opcode),
also drei Wörter mit 13 Nullbits am Ende. Die
Sitzungsnummer stammt aus der bereits geprüften Sitzung,
nicht aus dem wechselbaren Datenwort. Ein zusätzliches
64-Bit-Transportticket unterscheidet jeden Wortbefehl
innerhalb seiner Richtung, auch mehrere BYTE-Befehle
mit derselben RX-Sequenz.

**Didaktisches Beispiel:** Bei einer RX-Transaktion dürfen
die vier Wörter in beliebiger Reihenfolge eintreffen.
Nach WRITE(2), WRITE(0), WRITE(3) ist die Bitmap
`1101` (Bit 0 steht rechts). Erst WRITE(1) setzt
`1111`. Der Reduktionsoperator `&written` in
SystemVerilog verknüpft alle Bits mit UND; er liefert
genau dann 1, wenn jedes Wort vorhanden ist. Die
Reduktion entspricht drei kaskadierten UND-Gattern
in der funktionalen Vier-Bit-Darstellung, nicht zwingend
der physischen FPGA-LUT-Zuordnung. Ein doppeltes
WRITE(2) darf das zuerst gespeicherte Wort nicht
überschreiben. Der Host muss einen neuen Transportbefehl
mit frischem Schlüssel beginnen, wenn er vor SUBMIT
abbrechen und neu zusammensetzen will.

| Zustand | Wirkung |
|---|---|
| IDLE | frischer nicht wiederverwendeter Transporttoken |
| STAGE | Wörter und Bitmap, vor SUBMIT abbrechbar |
| OFFER | unveränderlicher vollständiger Befehl |
| RESULT | tatsächliche lokale Annahme oder Ablehnung, bis ACK |
| FAULT | widersprüchliche Peer-Antwort; nur Sitzungsabbruch räumt den Fehler auf |

Drei verschiedene Ereignisse dürfen nicht verwechselt
werden: (1) der Empfang eines Host-Worts oder SUBMIT,
(2) die echte Annahme des zusammengesetzten Befehls
durch den lokalen Nachrichten-Guard, (3) der tatsächliche
NE2000-Resultat- oder Sendestatus. Ein gelesener
Transportstatus ist noch kein Netzwerkerfolg. Ein
verlorenes Resultat nach Sitzungsabbruch ist mehrdeutig:
eine blinde Wiederholung könnte einen bereits ausgeführten
Auftrag doppelt auslösen.

Im [RTL-Test](../Tools/test_ne2000_host_word_lane.py)
werden drei Bitbreiten geprüft. Insgesamt 19.596
Bedingungen, 2.795 Busoperationen und 303
Peer-Handshakes; elf absichtlich fehlerhafte Varianten
werden erkannt. Die synthetische Netzliste besitzt
für RX 462 und für TX 429 Flipflopbits, jedoch keinen
weiteren Paket-RAM und keine kombinatorische Schleife.
Das ist die synchrone lokale Transportschicht mit realer
Sitzungssperre und kontrollierter Peer-Schnittstelle.
Die Verbindung zum echten NIC, die Rückübertragung
der Deskriptoren und die sichere Taktgrenze zum HPS
sind nächste Schritte, keine bereits getestete Ethernet-
Übertragung.

### 18.3.13 Zwei Wort-Eingänge, ein tatsächlicher NIC

Die [reale Zusammenschaltung](../Hardware/atlas_ne2000_host_word_frontend.sv)
verbindet je einen Wort-Assembler mit dem RX- und TX-Guard
aus Abschnitt 18.3.11. Lane 0 ist RX, Lane 1 TX; in einem
gepackten 128-Bit-Port steht die RX-Sitzungsnummer in den
unteren 64 Bits, die TX-Sitzungsnummer in den oberen.
Das ist eine interne Schnittstelle, noch kein HPS-
Registerplan.

```mermaid
flowchart TD
  H["Host: zwei Wortkanäle"]
  H --> W0["Lane 0: RX 108 Bit"]
  H --> W1["Lane 1: TX 83 Bit"]
  W0 <-->|gefrorener Befehl und Entscheidung| R["RX-Guard"]
  W1 <-->|gefrorener Befehl und Entscheidung| T["TX-Guard"]
  R --> N["Ein tatsächlicher NIC mit Packet SRAM"]
  T --> N
  W0 -->|drained| A["Vierfaches UND"]
  W1 -->|drained| A
  R -->|drained| A
  T -->|drained| A
  A --> S["Gemeinsame Sitzungssteuerung"]
  S -->|active| W0
  S -->|active| W1
```

Der lokale Systemzustand ist nun erst dann frei, wenn
vier unabhängige Besitzer ihre Arbeit beendet haben:
die beiden Wortkanäle und die beiden Richtungen des
tatsächlichen NIC. Ein UND aus vier Eingängen ist
funktional durch drei binäre UND-Gatter darstellbar,
mit zwei logischen Ebenen bei balancierter Verknüpfung.
Die zusätzliche Freigabe ist nur für diese Variante
aktiviert; der bisherige Direktanschluss bleibt zum
Vergleich erhalten.

**Beispiel:** Der Host kann einen TX-Wortbefehl
erfolgreich zusammensetzen, während ein RX-Schreibwerk
das SRAM belegt. SUBMIT wird lokal bestätigt, aber
der tatsächlich angeforderte TX-Abschluss bleibt
im OFFER-Zustand, bis der NIC seinerseits bereit ist.
Erst die echte Annahme liefert das getrennte
Wortresultat. Die Gast-CPU beobachtet dann ihre
eigenen IRQ- und Statusbits. Umgekehrt kann der
RX-Kanal einen vollständigen Frame verarbeiten,
während eine Antwort des TX-Wortkanals noch nicht
abgeholt ist. Es gibt keinen globalen Wortpuffer,
der beide Übertragungsrichtungen blockiert.

Der [Integrationstest](../Tools/test_ne2000_host_word_frontend.py)
prüft 143.759 Bedingungen, 11.700 Wortoperationen,
262 RX- und 1.641 TX-Nachrichten-Handshakes am realen
lokalen NIC sowie drei vollständige 16-KiB-SRAM-
Vergleiche. Ein 1514-Byte-TX-Frame bleibt auch nach
Überschreiben seines ursprünglichen Gast-SRAMs exakt
unverändert. Zwölf absichtlich fehlerhafte Zuordnungen,
darunter gekürzte Adressen/Identitäten und ignorierte
Freigabesignale, werden erkannt. Generische Synthese
bestätigt genau die zwei Paket-SRAM-Bänke und zwei
privaten Paketpuffer, keine zusätzliche RAM-Kopie
oder kombinatorische Schleife.

Das Lesen der RX-Resultate, TX-Deskriptoren und
gehaltenen TX-Bytes war in dieser ersten Variante noch
keine definierte Wort-Transaktion. Besonders ein TX-Byte
darf erst dann verbraucht werden, wenn der Host tatsächlich
das richtige Paket und den richtigen Byteindex gelesen hat.
Die folgenden Abschnitte ergänzen diese lokale Rückrichtung;
der sichere Taktübergang zum HPS und die erreichbare
Geschwindigkeit der HPS-Zugriffe bleiben offen.

### 18.3.14 Kohärentes Lesen eines mehrteiligen Resultats

Auch der umgekehrte Weg braucht Schutz vor vermischten
Wörtern. Wenn der Gast einen Sendebefehl abbricht,
während der Host den Deskriptor liest, darf ein altes
Ticket nicht mit dem nächsten Byte kombiniert werden.
Der [Ausgabe-Snapshot](../Hardware/atlas_ne2000_host_view_lane.sv)
speichert deshalb eine vollständige Beobachtung in einem
begrenzten Registersatz. Die
[Schnittstellenspezifikation](../Spec/atlas_ne2000_host_view_lane_v1.md)
bezeichnet diese Beobachtung als View.

```mermaid
flowchart TD
  A["ACQUIRE: vollständige aktuelle Quelle"] --> H["HELD: Schlüssel und Daten eingefroren"]
  H -->|READ: indexierte Wörter| R["Registerantwort und Lesemaske"]
  R --> H
  H -->|Quelle ändert sich| S["STALE"]
  H -->|vollständig, exakt, Quelle noch aktuell| F["RELEASE"]
  S -->|exakter DISCARD| I["IDLE"]
  H -->|DISCARD ohne Verbrauch| I
  F --> I
```

Die drei vorgesehenen Quelltypen benötigen je drei
32-Bit-Wörter: RX-Terminalresultat 70 Bit (64 Bit
Sequenz, 4 Code und 2 Grund), TX-Deskriptor 80 Bit
(64 Ticket und 16 Länge), TX-Byte 88 Bit (64 Ticket,
16 Index und 8 Daten). Die restlichen Bits des letzten
Worts erscheinen als Null. Ein zusätzlicher 64-Bit-
View-Token gehört zur Leseoperation, nicht zum Paket.

Eine konsistente, bereits registrierte Wortantwort
bleibt stabil, auch wenn ihre ursprüngliche Quelle
inzwischen verschwunden ist. Sie ist dann eine
historische Beobachtung. Die Freigabe prüft erneut,
ob Sitzung, Schlüssel **und alle eingefrorenen Daten**
noch der tatsächlichen Quelle entsprechen. Eine einmal
als veraltet erkannte View bleibt STALE, selbst wenn
die Quelle später zufällig dieselben Bits zeigt.
Nur DISCARD gibt ihren lokalen Speicher frei. Beim
echten TX-Byte darf erst eine vollständig gelesene,
noch aktuelle, exakt zugeordnete View das Byte
verbrauchen. Die zwei passiven Views können grundsätzlich
kein solches Signal erzeugen. Ihre Freigabe ist weder
ein RX-Paket-ACK noch der TX-RELEASE-Befehl.

In SystemVerilog wird der Unterschied als
`generate if(CONSUME_ON_RELEASE) ... else ...`
ausgedrückt. Der Parameter ist bei der Elaborierung
bekannt. Daher enthält die passive Variante eine
feste Null an source_consume statt eines zur Laufzeit
umschaltbaren Verbrauchspfads. Genau diese konstante
Verbindung wurde in der generischen Netzliste geprüft.

Der [RTL-Test](../Tools/test_ne2000_host_view_lane.py)
mit realer Sitzungssperre und kontrollierter Quelle
prüft alle drei Bitbreiten: 16.224 Bedingungen,
1.986 Wortoperationen und 78 zulässige Byte-Verbräuche,
aber keinen Verbrauch für die passiven Views. Vierzehn
absichtlich fehlerhafte Varianten werden abgewiesen.
Die drei Rollen benötigen generisch 432, 442 und
450 synchrone Flipflopbits, keinen zusätzlichen
Paket-RAM. Die Verbindung mit den tatsächlichen
NIC-Ausgängen und deren Abbruchkanten ist der
nächste Integrationsschritt vor der HPS-Taktgrenze.

#### 18.3.14a Die kohärente Rückrichtung am tatsächlichen NIC

Die im vorigen Abschnitt zunächst mit einer kontrollierten Quelle
geprüften Views sind inzwischen in der
[realen Zusammenschaltung](../Hardware/atlas_ne2000_host_word_frontend.sv)
optional verbunden. `ENABLE_VIEWS=1` ergänzt die zwei eingehenden
Wort-Assembler um drei ausgehende Lesefächer. Bei Parameter 0
bleibt die ältere direkte Schnittstelle erhalten. Beide Profile
verwenden denselben NIC mit demselben Paket-RAM.

```mermaid
flowchart TB
 H["Späterer Host: Wortanforderung und Antwort"]
 H --> W0["RX-Befehle: 108 Bit"]
 H --> W1["TX-Befehle: 83 Bit"]
 W0 --> R["RX-Guard"]
 W1 --> T["TX-Guard"]
 R --> N["Gemeinsamer NIC / Paket-RAM"]
 T --> N
 R --> V0["View 0: RX-Resultat 70 Bit"]
 T --> V1["View 1: Deskriptor 80 Bit"]
 T --> V2["View 2: Byte 88 Bit"]
 V0 --> H
 V1 --> H
 V2 --> H
 V2 -->|exaktes RELEASE| T
```

**Beispiel:** Der TX-Guard hält Ticket 0x00000001, Byteindex 256
(0x0100), Datenwert 0xA5. View 2 liefert folgende Wörter.
Der 64-Bit-View-Token und die Sitzung sind zusätzlich erforderlich
und nicht in diesen drei Datenwörtern enthalten.

| Index des READ | 32-Bit-Wert | Inhalt |
|---:|---|---|
| 0 | 0x00000001 | Ticket niederwertige Hälfte |
| 1 | 0x00000000 | Ticket höherwertige Hälfte |
| 2 | 0x00A50100 | Byte, vollständiger 16-Bit-Index; acht Nullbits oben |

Lese zuerst Wort 2, dann 0, dann 1. Die Lesemaske lautet
nacheinander 100, 101, 111. READ verändert den NIC-Zeiger nicht.
Erst das vollständige RELEASE mit genau dem zuvor akzeptierten
View-Token kann ein einziges Byte verbrauchen, sofern die Quelle
noch aktuell ist. Mit einem versehentlich auf acht Bit gekürzten
Index würde 256 wie 0 erscheinen; der Integrationstest erkennt
genau diesen Fehler. Ein RX-Terminalresultat oder ein TX-Deskriptor
ist dagegen ein passives Lesefach. Dessen RELEASE gibt nur
das Lesefach frei, nicht den Paketbesitz.

Die sieben Freigaben (zwei Wort-Assembler, drei Views,
RX- und TX-NIC) werden funktional mit UND verknüpft:
`drained = rx_drained & tx_drained & (&word_drained) & (&view_drained)`.
Die beiden Reduktionsoperatoren prüfen alle Bits ihres jeweiligen
Vektors; zusammen entspricht das einem UND aus sieben Eingängen.
Die FPGA-Implementierung ist nicht zwingend eine Schaltung aus
sechs diskreten UND-Gattern. Eine noch gehaltene alte Antwort
kann die Freigabe blockieren, obwohl die Paket-RAM-Richtungen
nicht mehr arbeiten. Bei Gast-STOP gewinnt die tatsächliche
Abbruchkante: RELEASE darf auch nach drei erfolgreichen READs
kein Byte verbrauchen.

Der [gemeinsame Integrationstest](../Tools/test_ne2000_host_word_frontend.py)
bestand 191.464 Prüfungen, 13.171 View-Operationen, 1.634
exakte Byte-Verbräuche und drei vollständige SRAM-Vergleiche.
Elf absichtlich fehlerhafte Verschaltungen wurden erkannt;
auch alle 143.759 Prüfungen des älteren Wortprofils blieben
erfolgreich. Die generische Netzliste beider Varianten enthält
keine kombinatorische Schleife und weiterhin genau zwei
8192×8 Bit Paket-Bänke und zwei 1514×8 Bit Paketpuffer.
Es handelt sich um tatsächlich ausgeführte synchrone RTL-Logik,
nicht um einen realen HPS- oder Ethernet-Test.

#### 18.3.14b Ein gemeinsames Transportfach

[atlas_ne2000_host_envelope_frontend.sv](../Hardware/atlas_ne2000_host_envelope_frontend.sv)
setzt ein registriertes Fach vor alle fünf Lanes. Es speichert Lane
(3 Bit), Sitzung und Token (je 64 Bit), Operation (4 Bit),
Index (16 Bit) und Daten (32 Bit). Nur die gewählte Lane bekommt
`valid`. Deren Antwort mit vollständiger Identität bleibt
bis `ready` unverändert.

```mermaid
flowchart TB
 H["Host: Anfrage / Antwort"] <-->|valid / ready| E["Ein registriertes Fach"]
 E <-->|eine Lane| L["0 RX-Befehl / 1 TX-Befehl<br/>2 RX-Resultat / 3 TX-Deskriptor<br/>4 TX-Byte"]
 E --> D["Fach frei"]
 L --> P["Sieben NIC-/Lane-Freigaben"]
 D --> U["UND: Sitzungsfreigabe"]
 P --> U
```

Auch eine abgelehnte, noch nicht abgeholte Anfrage ist der achte
Besitzer: selbst ein untätiger NIC ist dann nicht freigegeben.
Operation 8 fragt ein Wort-Befehlsresultat passiv ab (1 = angenommen,
2 = abgelehnt, 3 = Protokollfehler) und ersetzt weder ACK noch
Paketabschluss. SUBMIT bestätigt nur die Assemblierung; Resultat
1 bestätigt die Befehlsannahme, keine Übertragung auf dem Draht.
Geht die Antwort nach TX-Byte-Verbrauch verloren, darf der Host
nicht blind wiederholen. Widerruf und ein gesonderter, exakt
zugeordneter Abbruch eines noch besessenen Tickets sind erforderlich.

[RTL-Test](../Tools/test_ne2000_host_envelope_frontend.py):
126.574 Prüfungen, 24.992 Operationen, 1.585 Befehlsresultate,
1.514 TX-Bytes, ein vollständiger 16-KiB-SRAM-Vergleich inkl.
RX-Header und FCS; acht fehlerhafte Verschaltungen erkannt.
Das einzelne Fach benötigt generisch 286 Flipflop-Bits.
Taktgrenze, Adresszuordnung, Durchsatz und HPS-Dienst sind offen;
noch kein physischer Ethernet-Test oder SSH-Client.

#### 18.3.14c Zwei Takte: ein Paket darf nicht auseinanderfallen

Die NE2000-Erweiterung braucht eine Grenze zwischen dem Host,
der später Ethernet über den HPS bereitstellt, und dem Atlas-NIC,
der die Buszyklen der Hack+-CPU verarbeitet. Beide Seiten können
verschiedene Takte haben. Ein Flipflop kann in seiner Setup-/
Hold-Zone ein wechselndes Signal nicht zuverlässig als 0 oder 1
erfassen. Sein Ausgang kann vorübergehend metastabil werden.
Eine RTL-Simulation mit idealen Digitalflanken zeigt diesen
analogen Zustand nicht.

Ein zweistufiger Synchronisierer gibt einem Signal Zeit,
sich zu stabilisieren: Die erste Stufe darf ausschließlich die
zweite speisen. Aber 183 einzelne Zweiflop-Ketten stellen
nicht sicher, dass alle Bits desselben Wortes im selben Takt
übernommen werden. Ein Token aus zwei Transaktionen wäre
ebenso falsch wie eine falsche Byteadresse.

Die Lösung ist eine Mailbox mit einem Datenbündel (*bundled
data*). Nicht die Datenbits, sondern nur die Buchung des ganzen
Fachs wird synchronisiert. Die Nutzdaten liegen während des
Taktübergangs unverändert in einem Senderegister.

```mermaid
flowchart TB
 A["Host: h_launch<br/>183 Bit stabil"] -->|"Datenbündel"| C["NIC: d_capture<br/>183 Bit"]
 T["Host: req_toggle<br/>1 Bit"] --> S["NIC: request_sync<br/>2 D-FF"]
 S -->|"Übernahme freigeben"| C
 C --> F["Anfrage an NIC-Fach"]
 F --> R["Antwort: spiegelbildlich<br/>186 Bit + reply_toggle"]
```

[atlas_ne2000_cdc_mailbox.sv](../Hardware/atlas_ne2000_cdc_mailbox.sv)
kennt keine Ethernet-Befehle: nur ein belegtes oder freies
Fach, zwei Taktbereiche, zwei Datenregister pro Richtung und
je einen 1-Bit-Wechselanzeiger (Toggle).
[atlas_ne2000_host_cdc_frontend.sv](../Hardware/atlas_ne2000_host_cdc_frontend.sv)
legt die tatsächlichen Feldpositionen fest. Sie sind keine
CPU-Speicheradressen, sondern Bitnummern in zwei lokalen
Transportvektoren.

| Feld (MSB zuerst) | Anfrage h_launch | Antwort d_launch |
|---|---:|---:|
| Lane (3 Bit) | 182:180 | 185:183 |
| Sitzung (64 Bit) | 179:116 | 182:119 |
| Token (64 Bit) | 115:52 | 118:55 |
| Operation (4 Bit) | 51:48 | 54:51 |
| Index (16 Bit) | 47:32 | 50:35 |
| Angenommen (1 Bit) | — | 34 |
| Daten (32 Bit) | 31:0 | 33:2 |
| Resultat (2 Bit) | — | 1:0 |
| **Summe** | **183 Bit** | **186 Bit** |

Ein `valid && ready` auf der Host-Seite übernimmt die
vollständige Anfrage und invertiert `req_toggle`. Die Daten
bleiben stabil, bis der Host die Antwort abholt. Auf NIC-Seite
vergleicht die Zustandsmaschine die zweite Synchronisierungsstufe
mit `d_seen` (zuletzt bearbeiteter Wechsel). Bei Ungleichheit
lädt sie das lokale Empfangsregister und bietet es dem
tatsächlichen Fünf-Lane-Fach an. Erst nach dessen Antwort
wechselt `reply_toggle` auf den Wert von `d_seen`.
Die Antwort bleibt im Senderegister, bis eine spätere neu
angenommene Anfrage bearbeitet wird. Ein Host, der seine
Antwort noch nicht abholt, kann keine zweite Anfrage
überholen lassen.

**Flankenlabor.** Der folgende verkürzte RTL-Ausschnitt zeigt
das Prinzip aus der Mailbox. Reset- und Betriebsfreigaben der
vollständigen Datei sind weggelassen; es ist kein
eigenständiges Modul.

```systemverilog
// NIC-Takt: zwei D-Flipflops.
request_sync <= {request_sync[0], req_toggle};

// Im Zustand D_IDLE, an einer späteren NIC-Flanke:
if (request_sync[1] != d_seen) begin
    d_capture <= h_launch;
    d_seen <= request_sync[1];
    d_state <= D_OFFER;
end
```

Die Nichtblockierungszuweisung `<=` bedeutet: Alle rechten
Seiten benutzen die vor der Flanke vorhandenen Werte.
Nehmen wir einen Anfragewechsel 0→1, vollständig freigegebene
Takte und anfangs `request_sync=00`, `d_seen=0` an:

| NIC-Flanke | Sync vorher | Sync nachher | Aktion des Fachs |
|---|---|---|---|
| n | 00 | 01 | noch keine |
| n+1 | 01 | 11 | noch keine (alte Stufe 1 = 0) |
| n+2 | 11 | 11 | 183 Bit erfassen, d_seen=1 |
| später | 11 | 11 | angebotene Anfrage bearbeiten |

Dies ist der früheste digitale Ablauf, keine garantierte
Übertragungsdauer. Eine ungünstige Phasenlage oder ein erst
später stabiler Synchronisiererausgang verzögert die Übernahme.
Der Host wartet auf das Echo des Wechselbits und darf seinen
Puffer währenddessen nicht verändern. Die Rückrichtung
funktioniert spiegelbildlich.

#### 18.3.14d Stoppen ist ein Handshake, kein Schalter am Datenbus

Warum reicht es nicht, auf NIC-Seite ein freies Fach zu
sehen? Der Host könnte eben eine Anfrage abgeschickt haben,
deren Wechselbit noch im Synchronisierer steckt. Oder der NIC
hat die Antwort längst abgeschickt, während sie im Host-Fach
auf `ready` wartet. Atlas unterscheidet lokales Freisein vom
**nachgewiesenen Abschluss beider Seiten**.

Der gewöhnliche Host-Datenverkehr und die vertrauenswürdige
Sitzungsverwaltung sind getrennt. Letztere bleibt in diesem
Entwurf vollständig im NIC-Takt. Sie benutzt ein eigenes
Vierphasen-Protokoll mit zwei synchronisierten Einzelbits,
RUN und ACK. Dies ist nicht derselbe Handshake wie der
Anfrage-/Antwort-Toggle.

```mermaid
sequenceDiagram
 participant N as NIC-Steuerung
 participant H as Host-Fach
 N->>H: RUN = 1 (durch 2 D-FF)
 H-->>N: ACK = 1 (durch 2 D-FF)
 Note over N,H: RUNNING - Anfragen und Antworten
 N->>H: RUN = 0 (durch 2 D-FF)
 Note over H: Keine neue Anfrage, letzte Antwort abholen
 H-->>N: ACK = 0 (erst nach h_drained)
 Note over N: STOPPED plus d_drained plus nic_drained
```

| Zustand | Aufgabe | Wechselbedingung |
|---|---|---|
| STOPPED | keinen neuen Verkehr zulassen | aktive Sitzung, stop=0 |
| START | RUN=1; auf Host warten | synchronisiertes ACK=1 |
| RUNNING | normale Anforderungen | stop=1 oder Sitzung inaktiv |
| STOP_WAIT | RUN=0; letzte Antwort auslaufen lassen | synchronisiertes ACK=0 |

Wird bereits in START ein Stopp verlangt, darf die Steuerung
nicht sofort ein vermeintlich freies Fach melden. Sie muss
erst ACK=1 beobachten, bevor sie RUN zurücknimmt. Ein altes
ACK=0 kann noch aus dem vorigen Umlauf stammen. Die letzte
Anfrage, die der Host vor der Beobachtung von RUN=0
angenommen hat, darf fertig werden. Der Host bestätigt
ACK=0 erst, wenn keine neuen Anfragen mehr akzeptiert werden
und sein Fach einschließlich letzter Antwort frei ist.

Im NIC-Takt wird `stopped` erst wahr, wenn der Umlauf
abgeschlossen **und** die Ziel-Mailbox frei ist. Das
eigentliche `drained` setzt zusätzlich `nic_drained` voraus:
alle Lanes, Envelope und realer Paketbesitz sind freigegeben.
Ein angefangener mehrteiliger Befehl oder noch besessener
TX-Deskriptor kann dies blockieren. Bei stillstehendem
Host-Takt kann die Steuerung beliebig lange warten.

**Verlust ist kein normaler Stopp.** Liefert der NIC ein
TX-Byte und geht die Antwort beim Host verloren, ist der
wirkliche Byteverbrauch nicht rückgängig gemacht. Der alte
Token darf nicht automatisch erneut ausgeführt werden.
Ein koordinierter `transport_reset` sperrt die gewöhnlichen
Transportrichtungen sofort und widerruft die Sitzung mit
der NIC-Flanke. NIC und ausstehendes TX-Ticket werden
bewusst **nicht** zurückgesetzt. Ein vertrauenswürdiger,
exakt zum Ticket passender Abbruch, vollständiges Auslaufen
und danach eine größere Sitzungs-ID sind erforderlich.

Ein altes gesetztes `peer_reset_confirmed` zählt nicht als
neuer Nachweis: Die Verwaltung muss es nach dem Widerruf
zunächst zurücknehmen und anschließend für die tatsächlich
zurückgesetzte Gegenseite neu bestätigen. Auch ein
gehaltenes altes `open_valid` wird nicht wieder bewaffnet.
Die physische Reset-Steuerung und der administrative
HPS-Kanal sind noch nicht implementiert. Der
[Schnittstellenvertrag](../Spec/atlas_ne2000_host_cdc_frontend_v1.md)
dokumentiert das exakte Verhalten.

#### 18.3.14e Timing-Nachweis: von 375 Pfaden zum Fitter

Seit M6n2d5c kommt RUN aus einem eigenen NIC-Flipflop,
nicht direkt aus der kombinatorischen Zustandsdekodierung.
Das vermeidet mögliche Umschaltimpulse am Eingang der
ersten Synchronisierungsstufe. In der generischen Netzliste
sind exakt folgende registerbasierte Übergänge zu finden:

| Richtung/Pfad | Anzahl |
|---|---:|
| Anfrage-Senderegister → Empfangsregister | 183 |
| Antwort-Senderegister → Empfangsregister | 186 |
| Anfrage- und Antwort-Toggle | 2 |
| je Freigabebeweis der Mailbox-Taktbereiche | 2 |
| RUN und ACK der Stopp-Steuerung | 2 |
| **Summe** | **375** |

Dazu kommen vier lokale Reset-Freigabeketten aus je zwei
Flipflops. Reset kann asynchron wirksam werden, seine genaue
Freigabe erfolgt taktgebunden; nachfolgende Reset-Pfade
bleiben zeitlich beschränkt. Der
[Strukturtest](../Tools/test_ne2000_cdc_inventory.py)
verfolgt Registerausgänge durch kombinatorische Logik zu
Dateneingängen, Enable- und Reset-Eingängen der Register
und untersucht auch die Speicheranschlüsse. Er vergleicht
die erlaubten Übergänge Bit für Bit. Externe Eingänge und
verlegte FPGA-Leitungen sind nicht Teil dieses Nachweises.

Ein ruhiges Datenbündel braucht eine Zeitgrenze: Ein Datenbit
könnte wegen einer langen Leitung später eintreffen als das
synchronisierte Steuerbit. Das Flankenlabor zeigt im
frühesten idealen Fall ungefähr zwei Empfängerperioden zwischen
Start und Übernahme. Für die physische Abnahme lautet das
konservative Ziel: Clock-to-Q + Datenpfad-Verzögerung +
Setup-Zeit + Reserve für relative Taktlaufzeit, Unsicherheit
und Bauteilvariation < **eine Empfängerperiode**. Die Daten
bleiben stabil, bis das Protokoll die Freigabe erteilt.

Die [SDC/Tcl-Vorlage](../Hardware/ne2000_cdc_fit/atlas_ne2000_cdc_candidate.tcl)
für Quartus TimeQuest verlangt beide tatsächlich definierten
Takte sowie alle Register mit exakten Namen und korrekter
Taktzugehörigkeit. Fehlende Register oder falsche Takte
führen zum Abbruch, bevor Timing-Ausnahmen angewendet werden.

| SDC-Anweisung | Zweck im Entwurf |
|---|---|
| set_false_path | nur sechs Pfade zum ersten Einzelbit-Synchronisierer |
| set_max_delay | je Datenbündel: höchstens 0,5 × Empfängerperiode |
| set_min_delay | je Datenbündel: −1 × Empfängerperiode als Ausnahme zur willkürlichen Beziehung unabhängiger Takte |
| set_max_skew | je Datenbündel: höchstens 0,25 × Empfängerperiode Differenz |

Alle 369 Nutzdatenpfade bleiben beschränkt. Keine
`set_clock_groups`-Ausnahme schaltet die ganze Taktgrenze ab.
Skew allein genügt nicht: Wenn alle Bits gleichzeitig, aber
zu spät eintreffen, ist der Skew klein und die Daten sind
trotzdem falsch. Max-/Min-Delay enthalten außerdem
Taktlaufzeiteffekte; der wirkliche Signalpfad muss zusätzlich
anhand der Berichte geprüft werden. Negative Min-Delay-Werte
sind keine physisch negativen Leitungsverzögerungen.
Die Hold-Sicherheit beruht auf dem Halten der Senderegister.

**Rechenübung.** Nur im Beispiel nehmen wir 13 ns für den
Host-Takt und 20 ns für den NIC-Takt an. Die beiden
Max-Delay-Grenzen betragen 10 ns (H→N) und 6,5 ns (N→H),
die Skew-Grenzen 5 ns und 3,25 ns, die Min-Delay-Ausnahmen
−20 ns und −13 ns. Welche Aussage folgt, wenn auf der
H→N-Strecke alle Bits nach 21 ns eintreffen, ihre
gegenseitige Abweichung aber nur 0,1 ns ausmacht?
Der Skew ist gut, doch schon die Datenlaufzeit überschreitet
das konservative 20-ns-Ziel für die komplette Pfadzeit.
Der Pfad ist nicht abgenommen. Das Beispiel legt keine
realen Atlas16-Taktfrequenzen fest.

Die [Timing-Spezifikation](../Spec/atlas_ne2000_cdc_timing_candidate_v1.md)
enthält Signalnamen, Rechenannahmen und Abnahmeplan
einschließlich realer Setup-/Hold- und Recovery-/Removal-
Reserven. Sie stützt sich auf die Standard-Edition-
Dokumentation zu
[Max-Delay](https://resources.altera.com/quartushelp/15.1/analyze/sta/sta_db_set_max_delay.htm),
[Max-Skew](https://resources.altera.com/quartushelp/17.0/tafs/tafs/tcl_pkg_sdc_ext_ver_1.0_cmd_set_max_skew.htm)
und
[Synchronisiererkennung](https://docs.altera.com/r/docs/683323/18.1/quartus-prime-standard-edition-user-guide-design-recommendations/identifying-synchronizers-for-metastability-analysis).
Einen MTBF-Wert (mittlere Zeit zwischen Ausfällen durch
Metastabilität) darf man erst aus dem konkreten FPGA,
dessen Taktfrequenzen, Schaltaktivität, Platzierung und
verfügbarer Auflösungszeit ableiten.

**Stand 28.12.2026:** Der isolierte Zweitakt-Mailbox-Test
bestand 40.770 Vergleiche bei sechs Taktverhältnissen.
Der verbundene NE2000
[Integrationstest](../Tools/test_ne2000_host_cdc_frontend.py)
bestand 126.674 Prüfungen und 24.984 Operationen:
1.585 Befehlsresultate, 1.514 unveränderte TX-Bytes,
ein RX-Frame mit FCS und ein vollständiger 16-KiB-SRAM-Vergleich.
Ein angehaltener Host-Takt, eine nicht abgeholte Antwort,
schneller Start/Stopp und ein verlorenes TX-Resultat sind
Gegenstand der Prüfung. Zehn absichtlich fehlerhafte
Funktionsvarianten und fünf strukturelle Fehlervarianten
wurden erkannt. Die generische Synthese behält dieselben
vier synchronen Paketspeicher. Der Tcl-Test prüfte die
Auswahl und Rechnung für synthetische Taktobjekte, nicht
den Quartus-Fitter.

**Nachmachen** (im Repository-Root, mit Icarus Verilog,
Yosys und Tcl):

```sh
python3 Tools/test_ne2000_cdc_mailbox.py
python3 Tools/test_ne2000_host_cdc_frontend.py --mutations --yosys yosys
python3 Tools/test_ne2000_cdc_inventory.py --mutations
cd Hardware/ne2000_cdc_fit
tclsh tb_ne2000_constraints.tcl good atlas_ne2000_cdc_candidate.tcl
tclsh tb_ne2000_constraints.tcl wrong_clock atlas_ne2000_cdc_candidate.tcl
```

Der letzte Aufruf muss `Rejected wrong_clock` melden.
**Offen** bleiben physische Quartus-Zuordnung, verlegte
Signale, Takt- und Reset-Qualifikation, HPS-Registeradapter,
vertrauenswürdiger Supervisor und eine echte Ethernet-
Verbindung. Keine dieser Abnahmeprüfungen wird durch
einen erfolgreichen digitalen Test ersetzt.

#### 18.3.14f Eine eigene Verwaltung für den Netzwerkcontroller

Bis hierher kann ein Rechner auf der Host-Seite die
NE2000-Paketdaten austauschen. Aber wer darf eine Verbindung
öffnen, stoppen oder nach einem Fehler wieder freigeben?
Bei einem historischen PC war die Zuständigkeit für den
Netzwerkadapter eine Aufgabe des Treibers und der
Betriebssystemumgebung. Im Atlas16 kommen unabhängige
Taktbereiche und ein möglicher Ausfall des Host-Dienstes hinzu.
Deshalb trennen wir den gewöhnlichen Paketverkehr von einer
privilegierten Verwaltung. Ein Gastprogramm auf der Hack+-CPU
erhält keine neuen Verwaltungsbefehle über die NE2000-I/O-Ports.

Der [Supervisor](../Spec/atlas_ne2000_supervisor_v1.md) ist
zunächst ein Schaltwerk im NIC-Takt. In einem Register steht
die aktuelle **Epoche** (Gültigkeitsgeneration), in einem
anderen die bisher größte akzeptierte Befehlsnummer (ID).
Beide sind 64 Bit breit. Im Gegensatz zum 16-Bit-Datenwort der
CPU sind dies Identifikatoren, keine Adressen des Gast-RAM.
Ein gleicher oder kleinerer Befehlszähler ist niemals ein
neuer Befehl. Auch ein syntaktisch gültiger, aber fachlich
abgelehnter neuer Befehl verbraucht seine Nummer. Die Epoche
beginnt bei 1. Eine neu erkannte Verlustflanke sowie ein
erfolgreicher RESET oder REVOKE machen die alte Epoche
ungültig. Der ID-Zähler bleibt dabei erhalten. Ist die
Epoche bei lauter Einsen angekommen, führt die nächste
Invalidierung zur Sperre bis zum koordinierten Systemreset,
nicht zum Überlauf auf eine wiederverwendete Generation.

| Opcode / Befehl | Argument und Wirkung |
|---|---|
| 0 / STATUS | 0; Zustand abfragen |
| 1 / STOP | 0; keine neuen normalen Angebote zulassen |
| 2 / REVOKE | 0; nur gestoppt, vollständig geleert und aktiv: Sitzung widerrufen |
| 3 / RESET | 0; gewöhnlichen Transport zurücksetzen und stoppen |
| 4 / ABORT | exaktes, tatsächlich offenes Ticket; nur inaktiv, gestoppt, mit frischem externem Beweis und tatsächlicher Annahme |
| 5 / OPEN | neue, größere Sitzungsnummer; nur inaktiv, vollständig geleert, gestoppt, mit frischem Beweis und tatsächlicher Annahme |
| 6 / RUN | 0; aktiven gestoppten Transport wieder freigeben |
| 7 / frei | Reserviert; Ablehnung |

Die Antwort trägt den vollständigen Schlüssel aus Epoche, ID,
Opcode und Argument. Ergebnis 0 heißt angenommen (OK),
1 abgelehnt (REFUSED), 2 veraltet (STALE); 3 ist reserviert.
Ein veralteter Schlüssel löst keine Wirkung aus. STATUS mit
Epoche=0, ID=0, Argument=0 liefert bewusst STALE mit der
aktuellen Epoche und einem Zustandsschnappschuss. So erfährt
der Verwaltungsdienst die Epoche ohne einen unsicheren
asynchronen Mehrbitbus und ohne die höchste ID zu verändern.
Eine verlorene Befehls-ID lässt sich daraus nicht rekonstruieren.

Die acht Statusbits in der Antwort sind von MSB zu LSB:
Erschöpfung der Epoche, Verlust, gültiger Reset-Beweis,
Stop-Anforderung, Transport gestoppt, Gesamtentleerung,
Sitzung aktiv und Ticket ausstehend. Sitzung und Ticket
stehen in eigenen 64-Bit-Feldern. Alle drei beschreiben den
Zustand **vor** der Wirkung des angenommenen Befehls. Die
zusätzlich ausgegebene resultierende Epoche ist dagegen
die Epoche nach Annahme.

Beispiel: STOP liefert OK und kann zugleich im Status
Stop=0 zeigen. Das ist korrekt: Die Antwort ist ein
Protokoll der Annahmeflanke, kein laufender Messwert.
Erst eine spätere STATUS-Abfrage und der tatsächliche
Stopp-Handshake zeigen, dass die Übertragung ruht.
Ein nicht abgeholtes Paketresultat oder ein stillstehender
Host-Takt können einen normalen Stopp beliebig verzögern.

```mermaid
flowchart TD
  CMD["Anfrage: Epoche, ID, Opcode, Argument"] --> L{"Verlust aktiv?"}
  L -->|Ja| BLOCK["Sperren, keine Annahme"]
  L -->|Nein| F{"Schlüssel frisch?"}
  F -->|Nein| ST["STALE: keine Aktion"]
  F -->|Ja| ID["ID speichern"]
  ID --> P{"Argument und reale Bedingungen erfüllt?"}
  P -->|Nein| REF["REFUSED"]
  P -->|Ja| ACT["Aktion an realen NIC / Transport"]
  ACT --> OK["OK nur bei geforderter Annahme"]
  ST --> R["Unveränderliches Antwortregister"]
  REF --> R
  OK --> R
  SNAP["Zustand an Annahmeflanke"] --> R
```

STOP ist eine Zulassungssperre und kein Beweis, dass alle
Paketoperationen beendet sind. REVOKE fordert gehaltenen
Stop, Gesamtentleerung und aktive Sitzung. RESET darf den
gewöhnlichen Transport abrupt zurücksetzen und widerrufen;
er setzt jedoch weder den ganzen NIC noch das
Verwaltungsregister zurück. Beide Aktionen erzeugen einen
registrierten Ein-Takt-Impuls. Eine kombinatorische Leitung
vom Entleerungsprädikat direkt zum Reset könnte über den
NIC zurück auf dasselbe Prädikat wirken und eine Schleife
bilden. Das D-Flipflop trennt diese Rückkopplung zeitlich.
Ein OK zu RESET oder REVOKE ist noch kein Beweis abgeschlossener
Wiederherstellung.

Ein äußerer Verlust stoppt und sperrt den gewöhnlichen
Kanal sofort. Der Supervisor wartet nach dessen Ende
auf mindestens eine NIC-Flanke mit externem Reset-Beweis
=0 und anschließend eine mit Beweis=1. Ein schon vorher
gesetzter Beweis wird nicht weiterverwendet. Ein unabhängiger
Dienst muss tatsächlich bestätigen, dass der alte Partner
und seine noch offenen Aufträge stillgelegt wurden.
Die leere lokale Mailbox allein ist kein solcher Beweis.

Warum wird ein beim Ausfall möglicherweise gesendetes Paket
nicht einfach wiederholt? Der Empfänger könnte es schon
gesehen haben, obwohl uns die Antwort fehlt. ABORT darf
nur das exakt erhaltene Ticket und erst bei frischer
unabhängiger Bestätigung ausbuchen. Es behauptet nicht,
dass das alte Paket niemals angekommen ist. Ein vorübergehender
STOP kann dagegen mit RUN eine noch offene logische Operation
fortsetzen, ohne eine neue Sitzung zu erfinden.

Die RTL-Module
[`atlas_ne2000_supervisor.sv`](../Hardware/atlas_ne2000_supervisor.sv)
und
[`atlas_ne2000_supervised_frontend.sv`](../Hardware/atlas_ne2000_supervised_frontend.sv)
bilden die getrennte Verwaltung und die Verbindung mit dem
wirklichen NIC. Die eigentliche Vertrauensgrenze muss später
in Hardware und Host-Treiber festgelegt werden.

#### 18.3.14g Drei Taktbereiche, zwei unabhängige Briefkästen

Der nächste Schritt setzt für Verwaltungsdienst und
gewöhnlichen Paketdienst verschiedene Takte voraus.
`h_clk` bedient die gewöhnlichen Umschläge, `a_clk` die
Verwaltung, `clk` den NIC, seine Gast-I/O und den Supervisor.
Die [Dreitakt-Spezifikation](../Spec/atlas_ne2000_three_clock_frontend_v1.md)
beschreibt die folgende Zusammenschaltung.

```mermaid
flowchart TD
  H["Paketdienst: h_clk"] <-->|"183 / 186 Bit"| OM["Normale Mailbox"]
  A["Verwaltung: a_clk"] <-->|"195 / 397 Bit"| AM["Admin-Mailbox"]
  OM <--> N["NIC und Paket-SRAM: clk"]
  AM <--> S["Supervisor: clk"]
  S -->|"Stop / Reset / Open / Abort"| N
  N -->|"echte Annahme / Drain / Ticket"| S
  G["Hack+ Gast-I/O: clk"] <--> N
  L["Unabhängiger Verlust und Beweis: clk"] --> S
  R["Koordinierter Systemreset"] --> OM
  R --> AM
```

Die Verwaltung muss gerade dann erreichbar bleiben, wenn
der normale Datenweg verloren geht. Die zwei Mailboxen
haben deshalb eigene Senderegister, Toggle-Synchronisierer
und Rückantwortregister; nur der koordinierte Systemreset
löscht beide gemeinsam. Die Datenleitung des Paketsystems
wird nicht als privilegierter Nebenkanal missbraucht.
Der [Admin-CDC-Vertrag](../Spec/atlas_ne2000_admin_cdc_v1.md)
legt die Bitindizes exakt fest.

| Anfrage (195 Bit) | Bedeutung |
|---|---|
| 194:131 | Epoche |
| 130:67 | ID |
| 66:3 | Argument |
| 2:0 | Opcode |

| Antwort (397 Bit) | Bedeutung |
|---|---|
| 396:333 | ursprüngliche Epoche |
| 332:269 | ursprüngliche ID |
| 268:205 | ursprüngliches Argument |
| 204:141 | resultierende Epoche |
| 140:138 | Opcode |
| 137:136 | Ergebnis |
| 135:128 | Status |
| 127:64 | aktive Sitzung im Schnappschuss |
| 63:0 | Ticket im Schnappschuss |

Die SystemVerilog-Schreibweise `[194:131]` bezeichnet
einen zusammenhängenden Abschnitt des Vektors mit dem
höchstwertigen Bit zuerst: 194 − 131 + 1 = 64.
Bei 195 bzw. 397 Leitungen wäre es falsch, jede Leitung
für sich durch zwei Flipflops zu schicken und die
Ergebnisse sofort als neues Wort zu interpretieren.
Stattdessen halten die Senderegister das komplette Wort
stabil. Die Synchronisation des einzelnen Steuer-Toggles
erlaubt die gemeinsame Übernahme der Datenbank. Physisch
muss das Wort rechtzeitig und kohärent ankommen; die
Timing-Prüfung folgt im nächsten Abschnitt.

Ein subtiler Fehler tritt auf, wenn ein alter Befehl
noch im Admin-Briefkasten wartet und während eines
Verlustsignals sein Valid dauerhaft auf 1 steht. Der
Supervisor erwartet nach dem Verlust zunächst eine Flanke
mit Valid=0 (erneute Angebotsbereitschaft). Ohne diese
Flanke würden beide Seiten endlos aufeinander warten.
In
[`atlas_ne2000_admin_cdc.sv`](../Hardware/atlas_ne2000_admin_cdc.sv)
sperren wir darum Valid **und** Ready symmetrisch bis
mindestens zu einer NIC-Flanke nach Ende des Verlusts.
Der alte Auftrag bleibt im Register und wird danach dem
Supervisor vorgelegt. Er erhält ein echtes STALE, keine
lokal erfundene Empfangsbestätigung.

```text
NIC-Flanke       0  1  2  3  4  5  6  ...
Verlust          0  1  1  0  0  0  0
Anfrage wartet   1  1  1  1  1  0  0
Valid am NIC     1  0  0  0  1  0  0
                          A  B
A: Wiederbereitschaft (Valid=0), B: Annahme → STALE
```

Die erste Flanke zeigt hier nur ein früheres Angebot ohne
Annahme; die Darstellung ist eine idealisierte logische
Taktfolge, keine gemessene Laufzeit. Die Rückrichtung
wird **nicht** auf diese Weise gesperrt: Ein schon angenommener
Befehl behält seine ursprüngliche Antwort während des
Verlusts. Ein angehaltener Verwaltungstakt hält diese Antwort
stabil, während der normale Paketdienst weiterarbeiten kann.
`a_drained` bedeutet lediglich, dass der lokale
Verwaltungs-Sendeplatz leer ist. Es beweist gerade nicht,
dass NIC, Paketspeicher oder der normale Transport entleert sind.

**Labor.** Ein realer Test erzeugt anhand von Gast-I/O ein
TX-Ticket 3, liest die unveränderlichen Paketdaten, nimmt eine
Freigabe an und lässt die gewöhnliche Antwort verloren gehen.
Gleichzeitig bleibt ein älterer STATUS der Verwaltung erhalten.
Eine alte ABORT-Epoche, ein falsches Ticket und ein veralteter
Beweis werden abgelehnt. Erst der frische Beweis und das
exakte Ticket führen zum tatsächlichen ABORT. Anschließend
kann eine größere Sitzungsnummer angenommen werden.
Das ist mehr als ein Test mit künstlich gesetztem
`accepted=1`: Der wirkliche RTL-NIC und seine Paketspeicher
nehmen an der Transaktion teil.

#### 18.3.14h Was muss der Fitter für drei Takte nachweisen?

Das neue Profil
[`atlas_ne2000_three_clock_frontend.sv`](../Hardware/atlas_ne2000_three_clock_frontend.sv)
hat exakt folgende registrierte funktionale Übergänge
in der generisch synthetisierten Netzliste.

| Quelle → Ziel | Bits bzw. Einzelpfade |
|---|---:|
| h_clk → clk, normale Anfrage | 183 |
| clk → h_clk, normale Antwort | 186 |
| a_clk → clk, Verwaltungsanfrage | 195 |
| clk → a_clk, Verwaltungsantwort | 397 |
| normal: Toggle, lokale Freigaben | 4 |
| normal: RUN und ACK | 2 |
| Verwaltung: Toggle, lokale Freigaben | 4 |
| **Summe** | **971** |

961 Datenbits und zehn Einzelbit-Steuerpfade sind somit
beschrieben. Es gibt keinen funktionalen Direktpfad
zwischen h_clk und a_clk. Der Strukturtest verfolgt
auch Enable-, D- und Reset-Eingänge sowie Speicheranschlüsse.
Er prüft 51 primäre Port-Taktzuordnungen ohne Takt- und
Systemreset-Ports und sechs lokale zweistufige Reset-
Freigabeketten: je zwei für normalen Briefkasten, normale
RUN-Steuerung und Admin-Briefkasten. Eine erste
Synchronisierungsstufe treibt ausschließlich die zweite.

Zusätzlich gibt es zehn Reset-bezogene Eingangs-Einträge
im generischen Netzplan: Vom registrierten
Supervisor-Ausgang `reset_q` und vom NIC-lokalen
Verlustsignal über dasselbe normale `mailbox_reset`-Netz
zu fünf Enable-, drei D- und zwei asynchronen
Reset-Eingängen des Host-Taktbereichs. Gemeinsam genutzte
Vektor-Anschlüsse zählen hier nur einmal. Das sind keine
zehn nachgewiesenen physischen Leitungen. Elf gewöhnliche
Ausgangsgruppen werden bei Reset sofort maskiert; die
Admin-Mailbox bleibt allein vom koordinierten Systemreset
abhängig. Diese zusätzlichen Pfade dürfen nicht pauschal
als False Paths verschwinden.

Die [Timing-Spezifikation](../Spec/atlas_ne2000_three_clock_timing_candidate_v1.md)
und die
[TimeQuest-Vorlage](../Hardware/ne2000_cdc_fit/atlas_ne2000_three_clock_candidate.tcl)
prüfen vor jeder Ausnahme alle exakten Registerkollektionen,
drei verschiedene real definierte Takte, sechs lokale
Freigabeketten und das registrierte Reset-Signal.
Es werden zehn Einzelbit-False-Paths nur zur jeweils ersten
Synchronisierungsstufe und zwölf Datenbeschränkungen für
vier vollständige Bündel (Max-Delay, Min-Delay, Max-Skew)
erstellt. Keine pauschalen Taktgruppen- oder Reset-Ausnahmen.

| Bündel | Beispiel T in ns | Max ns | Min ns | Skew ns |
|---|---:|---:|---:|---:|
| normale Anfrage | 20 | 10 | −20 | 5 |
| normale Antwort | 13 | 6,5 | −13 | 3,25 |
| Admin-Anfrage | 20 | 10 | −20 | 5 |
| Admin-Antwort | 17 | 8,5 | −17 | 4,25 |

T ist die beispielhafte Empfängerperiode. Die Faktoren sind
0,5, −1 und 0,25. Diese drei Perioden sind nur Testwerte der
Tcl-Prüfung, keine festgelegten Hardwaretakte.
Tatsächliche Pfadzeit, Setup und Unsicherheit müssen
zusammen unter dem Ziel einer Empfängerperiode bleiben.
Reset-Impulsdauer, Recovery/Removal, Platzierung und MTBF
müssen am echten Baustein überprüft werden.

**Prüfstand 28.12.2026.** Der isolierte Supervisor-Test
erfüllte 344 Vergleiche und erkannte 14 absichtliche
Fehler. Der eigenständige Admin-CDC-Test bestand 4.238
Vergleiche mit 617 abgeschlossenen Antworten (618 Annahmen,
eine Antwort absichtlich durch Systemreset verworfen);
neun Mutanten wurden erkannt. Der kombinierte Zweitakt-
NIC bestand 126.783 Vergleiche. Das Dreitaktprofil bestand
126.863 funktionale Vergleiche, 24.987 normale und 41
Verwaltungsoperationen, 1.585 schlüsselgebundene
normale Resultate, 1.514 unveränderte TX-Bytes, einen
RX-Frame mit FCS und den vollständigen 16-KiB-Paketspeicher.
306.119 zusätzliche Vergleiche kontrollierten die tatsächlichen
Verbindungen zwischen Supervisor und NIC. Sechs
Verdrahtungsfehler und neun Strukturfehler wurden erkannt.
Vier synchrone Paketspeicher blieben bei generischer Synthese
erhalten. Die positive Tcl-Prüfung lieferte exakt 22
Constraint-Aufrufe; neun defekte Takt-/Endpunktfälle wurden
vor dem ersten Constraint abgelehnt.

```sh
python3 Tools/test_ne2000_supervisor.py --mutations --yosys yosys
python3 Tools/test_ne2000_admin_cdc.py --mutations --yosys yosys
python3 Tools/test_ne2000_three_clock_frontend.py --mutations --yosys yosys
python3 Tools/test_ne2000_three_clock_inventory.py --mutations --yosys yosys
```

**Noch nicht nachgewiesen:** echte unabhängige HPS-Verlust-
und Reset-Erkennung, dauerhafte Verwaltungs-ID bei
eigenständigem Dienstneustart, vertrauenswürdiger
Registeradapter, tatsächliche Takte, Quartus-Fit,
physische Signallaufzeiten und Ethernet über ETH0.
Die Prüfung ist ein digitaler RTL- und Struktur-Nachweis,
kein Netzwerk- oder Hardware-Abnahmetest.

### 18.4 Wie ein Frame in den Ring gelangt

```text
ohne FCS (Host-Schnittstelle):  Ziel-MAC 6 | Quell-MAC 6 | Type 2 | Data/Padding 46..1500
                              <---------------------- 60..1514 Bytes ------------------->
Paketpuffer im NIC:             Status 1 | Next 1 | Count 2 | obige Bytes | FCS 4
```

Das Ethernet-Feld EtherType ist in Netzwerk-Byteordnung,
der Ring-Count dagegen Little Endian. An der Host-Schnittstelle
fehlen Präambel, Startdelimiter und FCS; sie sind Sache der
physischen Schnittstelle. Atlas erzeugt im Modell die
FCS für den NIC-Paketpuffer, nicht als Ersatz für die
Prüfung einer echten Drahtübertragung.
Ein Frame ist noch kein Internetprotokoll. IPv4 auf Ethernet
ist historisch in [RFC 894 (1984)](https://www.rfc-editor.org/rfc/rfc894.html)
definiert, ARP in [RFC 826 (1982)](https://www.rfc-editor.org/rfc/rfc826.html).
ARP lernt die lokale Ziel-MAC zur IP-Adresse; IP beschreibt
die logische Zieladresse, Router verbinden Netze. Danach
können UDP/TCP, DNS und Terminalprotokolle aufbauen.
Noch keiner dieser Gast-Protokolltreiber ist implementiert.
Die HPS-Kryptohilfe für modernes SSH/TLS ist ein separater
Entwurf; die Gast-Shell bleibt native Software.

**Durchgerechneter RX-Test.** PSTART=0x46, PSTOP=0x50
(exklusiv), CURR=0x47, BNRY=0x46. Frame 60 Bytes,
Count=64; mit 4-Byte-Header also insgesamt 68 Bytes,
Seitenbedarf ceil(68/256)=1. Zwischen CURR und
BNRY sind in Vorwärtsrichtung 9 Seiten, Next=0x48:
Header [01,48,40,00]. Der Test benutzt lokalen MAC
02:41:54:16:00:01, Quelle …:02, EtherType 0x0800 und
synthetische Nutzbytes (kein gültiges IP-Paket behauptet).
Der berechnete CRC32 für exakt diese Fixture ist 0x6F39E28F,
im Puffer Bytefolge 8F E2 39 6F. Nach vollständigem Commit
ist PRX gesetzt, CURR=0x48. Die CPU liest mit Remote-DMA
68 Bytes ab NIC-Adresse 0x4700; nach DMA-Abschluss ist
auch RDC gesetzt. ACK=0x41 löscht beide Pending-Bits.

Bei CURR=0x4F und einem 600-Byte-Frame werden
608 Bytes, drei Seiten benötigt. Die ersten 256 Bytes
(Header und erste 252 Framebytes) bis 0x4FFF,
Rest 352 Bytes ab 0x4600, Next=0x48. Rücklesbare
Daten müssen exakt zusammenpassen, unberührte
TX/Neighbor-Bytes bleiben unverändert. Bei einem
einzigen freien Page-Abstand wird sogar ein
einseitiger Frame verworfen, denn der nächste Header
dürfte nicht auf BNRY liegen. Diese konservative
Schutzregel ist bewusst strenger als manche Treiber-
Interpretation. OVW wird sowohl im Python-Referenzmodell als
auch im zusammengesetzten RTL-Empfangspfad gesetzt;
kein CURR- oder RSR-Wechsel und keine Paket-SRAM-Änderung
folgen aus diesem Überlauf. Die konkreten Fixture-Bytes und Erwartungen
stehen in [test_atlas_ne2000_frames.py](../Tools/test_atlas_ne2000_frames.py).
Test nur offline; keine Ethernet-Verbindung oder echte NIC
erforderlich.

**Übung:** Ausgehend vom Repository-Root:

```sh
python3 Tools/test_atlas_ne2000.py
python3 Tools/test_atlas_ne2000_frames.py
# mit installiertem Icarus Verilog:
python3 Tools/test_ne2000_rx_writer.py --publish
python3 Tools/test_ne2000_rx_frontend.py
```

Diese Tests benutzen keine reale Netzwerkschnittstelle.
Siehe [NE2000-Entwurfsvertrag](../Spec/atlas_ne2000_v1.md)
mit den historischen Datenblattquellen.

---

# 19 Von der Simulation zum realen Board

## 19.1 Vier verschiedene Nachweise

| Stufe | Frage | Stand 27.12.2026 |
|---|---|---|
| Referenzmodell | Sind mathematische und Protokollregeln korrekt? | CPU, Bank, Grafikgrundlagen, AtlasFS, ATX1, NIC-Teilmodell getestet |
| RTL-Simulation | Stimmen Registerflanken, Zustandsmaschinen und Handshakes? | zahlreiche isolierte und Full-Top-Tests bestanden |
| Synthesis/Fitter | Passen Logik, Register, Pins und Speicher auf das FPGA? | Vollsystem passt |
| Timing + Board-Test | Erfüllt die physische Schaltung die Taktfristen und funktioniert sie unter realer Last? | DDR-Diagnose PASS; Vollsystem-Timing und OS-Boot offen |

Die Unterscheidung ist wesentlich. Eine Simulation prüft Logik
an idealisierten Signalflanken. Nach dem Fitter kommen tatsächliche
Leitungsverzögerungen hinzu. Ein erzeugtes SOF allein beweist
noch keine sichere Programmierbarkeit.

## 19.2 Bericht eines realen Cyclone-V-Fits

Im vollständigen Projekt für 5CSEBA6U23I7 ergab Quartus:

| Ressource | Benutzt / verfügbar | Anteil |
|---|---:|---:|
| ALMs | 9.410 / 41.910 | 22 % |
| Register | 13.780 | — |
| Embedded RAM-Bits | 992.512 / 5.662.720 | 18 % |
| RAM-Blöcke | 149 / 553 | 27 % |
| DSP-Blöcke | 3 / 112 | 3 % |
| Pins | 172 | — |

Die entscheidenden Setup-Reserven waren im ungünstigsten
Slow-Corner aber negativ: −4,627 ns im Systemtakt und
−1,752 ns im Pixeltakt. Das ist kein Platzproblem, sondern
ein Timingproblem. Bei 50 MHz beträgt eine Systemperiode
20 ns; der berichtete Pfad überschreitet die verfügbare
Zeit um 4,627 ns. Eine andere SDC-Frequenz ohne entsprechende
physische Taktänderung löst diesen Fehler nicht.

Ein Setup-Fehler bedeutet, dass ein Signal nicht früh genug
vor der nächsten Flanke stabil wird; Hold betrifft die
erforderliche Stabilität danach. Zur Behebung muss man
die konkreten Start-/Endregister und Routing-/Logikanteile
untersuchen, beispielsweise synchrones RAM statt großer
Register-Multiplexer einsetzen, kombinatorische Pfade
aufteilen und Taktnetz/CDC prüfen. Niemals Pfade ohne
begründeten Vertrag fälschlich aus der Analyse ausschließen.

Die Umstellung der lokalen RAM- und Screen-Pfade auf M10K
hat die Synthese bereits ermöglicht. Ein vereinfachter
synchroner Sektorpuffer ist als weiterer Korrekturschritt
logisch getestet; seine reale Wirkung ist noch nicht
durch einen neuen Fit nachgewiesen.

### 19.2.1 Die drei konkreten kritischen Pfade

Der vollständige TimeQuest-Bericht für das langsame
1100-mV-/100-°C-Modell weist 50 analysierte verletzte
Setup-Pfade je Takt auf. Der schlechteste Systempfad
(−3,643 ns) beginnt am A-Register der CPU und endet
am Sektorpuffer. Die ursprüngliche Sektor-RAM-Beschreibung
war von Quartus als großer Register-Multiplexer umgesetzt.
Der Pfad enthält 20 Logikstufen und 23,002 ns Datenlaufzeit.
Die einzelne synchrone Speicheradresse des korrigierten
Puffers ermöglicht stattdessen eine echte Block-RAM-Inferenz,
die der nächste Quartus-Fit noch bestätigen muss.

Weitere Pfade laufen von der HPS-Mailbox über die
Arbitrierung zur Speicheradresse (−3,608 ns). Die variable
Auswahlarithmetik erzeugte sogar einen DSP-Multiplizierer.
Der [neue Arbiter](../Hardware/atlas_mem_burst_arbiter.sv)
verwendet feste One-Hot-Auswahlleitungen und registriert
den Deskriptor vor der Bereichsprüfung.

```mermaid
flowchart LR
  A["Anfragen mehrerer Master"] --> B["Feste Priorität je RR-Start"]
  B --> C["Ein ausgewählter Deskriptor"]
  C --> D["Register: Adresse, Länge, Daten"]
  D --> E["CHECK: Bereich und Länge"]
  E -->|gültig| F["SEND: Speicheranforderung"]
  E -->|ungültig| G["Lokale Fehlerantwort"]
```

Dieser zusätzliche Systemtakt erfolgt je Auftrag, nicht
pro Burst-Wort; die Antwort-Pipeline bleibt elastisch.
Im Q16-Farbtest unter identisch definierter zweifacher
Buslast wurden weiterhin alle 131.072 Bildpixel korrekt
ausgegeben, ohne Miss; beide konkurrierenden Busmaster
erhielten je 39.130 Antworten.

Der Pixelpfad (−1,419 ns) führt von der im Systemtakt
gespeicherten Betriebsart direkt durch die Grafik- und
Sprite-Auswahl zum RGB-Register. Die Pixeldomäne hat beim
gewählten Phasenversatz teilweise nur 10 ns bis zur nächsten
Flanke. Daher wird die beim Board-Reset festgelegte
Betriebsart in zwei Pixelregistern synchronisiert, bevor
sie im Videodatenpfad verteilt wird. Ein zusätzlicher
Reset-Pixeltakt hält beide Renderer bis zur sicheren
Übernahme in Reset. Der 50-/25-MHz-Takt bleibt unverändert.

Diese Änderungen bestanden die RTL-Regressionen, aber
erst die nächste vollständige Platzierung, Verdrahtung
und Timingprüfung kann die physische Verbesserung bestätigen.
Die alte .sof-Datei bleibt für einen Vollsystemtest gesperrt.

## 19.3 Reproduzierbare Build- und Bootprüfung

Das aktuelle [HPS-DDR-Boardprofil](../Hardware/hps_ddr_board)
benötigt das passend generierte Platform-Designer-System
und die geprüften gerätespezifischen Pin-/Timing-Zuordnungen.
Der [Projektgenerator](../Tools/generate_hps_full_board_project.py)
und der [Fit-Audit](../Tools/audit_hps_ddr_fit.py) dokumentieren
den aktuellen Buildpfad. Vergleiche Firmware und HDL immer
aus demselben freigegebenen Entwicklungsstand.

Die standalone DDR-Diagnose wurde am Board mit null Fehlern
abgeschlossen. Nach einem geprüften Vollsystem-Fit folgen
separate Schritte: passende komprimierte FPGA-Konfiguration
für das Board (FPP×32), frisches verifiziertes Bootprofil,
read-only Identitäts-/Bridge-/Reservierungsprüfung, dann
bewusst freigegebener DDR-Guard und fest gepinnte native ROM.
Bei einem Fehler bleibt der Guard geschlossen bzw. wird
kontrolliert zurückgenommen. Erst nach dieser Abnahme kann
der Gast auf der Hardware gestartet werden.

Ein späterer Vollsystemtest prüft unabhängig: Classic-Programme,
AtlasOS-Boot, Tastatur/Datenträgerdienst, 256-Farben-Modus unter
Buslast, Grafik-/Sound-Interrupts und danach Netzwerk. Die
Ergebnisse der jeweiligen Etappe sind im [Testbericht](../TEST_REPORT.md)
dokumentiert; [BLOCKERS.md](../BLOCKERS.md) nennt die offenen
Abnahmekriterien.

---

# 20 Ausblick und Weg zur Version 1.0

Version 1.0 soll die endgültige Hack+-Hardware enthalten,
nicht nur einen ersten Simulator. Classic bleibt grundsätzlich
kompatibel mit der Hack-ISA. Vor dem Desktop sind die
physische Timing-/Bootfreigabe und die Netzwerkschnittstelle
vorrangig. Danach folgen native Grafikbibliothek, GUI,
BASIC, Texteditor / Textverarbeitung, Druck- und
Dateidienste. Ein späterer C-Compiler ist ein optionaler
Softwaremeilenstein, keine notwendige neue CPU-Generation.

## 20.1 Entwicklungstagebuch: ausgewählte nachgewiesene Etappen

| Datum (Entwicklungsstand) | Errungenschaft | Evidenz und Grenze |
|---|---|---|
| 25.–26.12.2026 | Classic-Hack-CPU, ROM/RAM, Loader, Dekoder | Referenz und RTL; 41.155 CPU-Instruktionsfälle sowie 82.259 Hold-Flanken; keine FPGA-Gesamtabnahme |
| 26.12.2026 | Bankfenster, Arbitrierung, Blitter, Q16-Video | Logische Speicher-/DMA-Tests; simulierter Farbframe 131.072 Treffer, null Miss unter genau definierter Last |
| 26.12.2026 | Vollständige SDRAM-Diagnoseversuche | Fehler; XS-D-Modul nicht freigegeben, Wechsel zum HPS-DDR-Profil |
| 26.12.2026 (Natal) / 27.12. UTC | Dedizierte HPS-DDR3-Diagnose | Physisch: 128 MiB vier Muster, 268.435.456 geschriebene und verifizierte 16-Bit-Wörter, null Fehler, Guard kontrolliert geschlossen |
| 26.–27.12.2026 | Vollsystem passt auf Cyclone V | Echte Quartus-Fitter-Ressourcen 22 % ALM; negative Setup-Reserven, daher keine Programmierfreigabe |
| 27.12.2026 | Native Shell, AtlasFS, ATX1, NIC-Empfang | Native ROM im RTL/Runtime, ATX-Interpreter ausgeführt; NIC offline vollständig getesteter bisheriger RX-Teil, noch keine Adresszuteilung/LAN-Freigabe |
| 27.12.2026 | Überarbeitetes Systembuch | Gatter-, Speicher-, Grafik-, Audio-, I/O-, Storage- und Netzreferenzen; erste durchgehende Jack-Übersetzung im Offline-Labor |

Die genaue Reihenfolge und der jeweilige Geltungsbereich
stehen im [Testbericht](../TEST_REPORT.md) und [Changelog](../CHANGELOG.md);
die Tabelle ist kein pauschales Abnahmeprotokoll der Geräte.

## 20.2 Was nach diesem Buchstand noch auszuarbeiten ist

| Handbuchbereich | Bereits bearbeitet | Nächste Vertiefung / Abnahme |
|---|---|---|
| Digitale Logik & HDL | NAND bis CPU, Wahrheitstabellen, Dialekte, Testlabor | weitere konkrete Untermodule, echte Post-Fit-Netzliste nur aus freigegebenem Build |
| Peripherie & Bus | Registerkarten, Routinen, Zeitdiagramme, Geschichte | vollständige physische Messwerte, alle Treiberzustände und Systemaufrufe je Gerät |
| AtlasOS | native ROM, Shell, HAL, AtlasFS, ATX | Prozesse, Applikations-ABI, vollständige Grafik-/Netz-/Dateidienste und Desktop |
| Jack | Compiler- und erste End-to-End-Labore | vollständige VM-Konformität, Jack-Sys/Memory/Math, Gast-Link-/Ladevertrag |
| Atlas BASIC | [Eigenständiger BASIC-Band](AtlasBASIC-Handbuch.pdf): nativer Konsoleninterpreter und PC-ATX3-Crosscompiler | Native APP-Kompilierung, Datei-I/O, Hardwareabnahme und erweiterte Sprachbibliothek |
| C | späterer Softwaremeilenstein | Sprachumfang, Typen, ABI, Front-/Backend, Linker, Bibliotheken |

Zu einer endgültigen Ausgabe gehören reproduzierbare
Programme in jeder dann verfügbaren Sprache (Assembly, Jack,
Atlas BASIC und C) und aktuelle Treiberverträge für jedes
Gerät. Bis dahin sind die Beispiele im Buch in ihrer
jeweils tatsächlich getesteten Schicht gekennzeichnet.

Die [Roadmap](../ROADMAP.md) beschreibt den jeweils aktuellen
Stand; das [Changelog](../CHANGELOG.md) verfolgt die Schritte.
Diese Aufteilung stellt sicher, dass der Computer vom
einzelnen NAND-Gatter bis zur nativen Anwendung nachvollziehbar
bleibt, ohne dass geplante Funktionen als tatsächlich
abgenommene Hardware ausgegeben werden.

---

# Literatur und Quellen

- **[N2T]** Nisan, N. & Schocken, S. (2021). *The Elements of Computing
  Systems: Building a Modern Computer from First Principles* (2. Aufl.).
  MIT Press. ISBN: 978-0-262-53980-0

- **[DE10]** Terasic Technologies. *DE10-Nano User Manual*.
  Verfügbar unter: terasic.com

- **[Quartus]** Intel Corporation. *Quartus Prime Standard Edition
  User Guide: Design Recommendations*. Version 25.1.

- **[MIDI]** MIDI Manufacturers Association. *Summary of MIDI 1.0
  Messages* (1996). midi.org

---

*Atlas 16 — Ein Computer, der aus Nand2Tetris herauswächst.*

## Technischer Nachtrag: Syntaxfarben und Einrückung im nativen AtlasEdit

Die Syntaxfarbe ist keine Eigenschaft des gespeicherten Zeichens.
Ein gemeinsamer Lexer weist jedem Zeichen des Dokuments eine Klasse
zu. Die Textausgabe verbindet das Zeichen mit dem konfigurierten
Farbindex; die grafische Darstellung nutzt denselben Index als
Vordergrundfarbe. Damit bleiben beide Ansichten eines Dokuments
konsistent. Die über AtlasFS geprüfte Setup-Datei bestimmt Schlüsselwörter,
Kommentare und Farbklassen; ohne gültiges Profil bleibt der Text
einfarbig. Der native Editor ist an die geprüfte Programmidentität
gebunden, nicht bloß an zufällig gleich aussehenden Bytecode.

Beim Drücken der Eingabetaste erhält die Anwendung aus dem ROM
einen Einrückungsplan für den Text bis zum Cursor. Der Plan legt fest,
welcher Einzug ersetzt wird und wie viele Leerzeichen die neue Zeile
erhält. Erst wenn der gesamte Vorgang in den vorhandenen Speicher
passt, verschiebt AtlasEdit den nachfolgenden Text und ändert den
Einzug zusammen mit dem Zeilenumbruch. Das verhindert halbfertige
Änderungen in einem fast vollen Puffer. Im experimentellen ABI ist
dies eine nur lesende Dienstfunktion SYS40 für den aktuellen
Enter-Vorgang. Die reguläre SDK-Version bleibt unverändert.

Der Funktionssimulator prüfte 36 Dokumentzustände in BASIC, Python,
C, Jack und Hack-Assembler einschließlich Ansichtswechseln.
Syntaxfarben wurden gegen unabhängig berechnete Zeichenklassen und
Pixelbilder verglichen. Ein separater CPU-RTL-Test der residenten
Profildienste erbrachte 91.728 Prüfungen. Die neue Kandidaten-ROM
belegt 32.676 von 32.768 Worten. Die automatische Profilauswahl bei
Dateinamen, Laden und Speichern, vollständige RTL-Integration und
die Abnahme am realen FPGA sind weiterhin offen.

### Automatische Profilauswahl bei einem neuen Dokument

Der Befehl `NEW TEST.BAS` erzeugt einen leeren, noch nicht
gespeicherten Editorpuffer. Die Shell prüft zunächst den Dateinamen
wie bei einer normalen AtlasFS-Abfrage. Danach liest sie die
Konfigurationsdatei EDITOR.ASE über denselben geprüften Dateipfad.
Der Lexer erhält nicht den Dateinamen als Programmcode, sondern nur
die daraus ermittelte Profilnummer. Für BASIC ist das Profil 1,
für Python 2, C 3, Jack 4, Hack-Assembler 5; sonst 0 (Standard).
Die Datei L1.ASP bis L5.ASP bzw. L0.ASP muss die passende
Profilnummer und gültige Setup-Daten besitzen, ehe AtlasEdit startet.
Ein falsches Profil oder eine verkürzte Manifestdatei wird abgewiesen.
So lässt sich die Zuordnung unabhängig von der Editoranwendung
ändern, ohne diese neu zu übersetzen. Die manuelle Auswahl SETUP
bleibt möglich.

Der Entwicklungsstand belegt 32.626 ROM-Wörter. Die automatische
Auswahl und Einrückung für sieben Dateinamen wurde im funktionalen
Gastmodell geprüft; zusätzlich wurden drei beschädigte oder fehlende
Setup-Ressourcen abgewiesen. Das SDK enthält die editierbare
JSON-Datei, die Werkzeuge zum Erzeugen der Setup-Pakete und eine
Testliste. Das Speichern und Laden vorhandener Dokumente im Gast
ist noch nicht implementiert.

### Sprachentwicklung und Quelltextexport

Die Entwicklung von Atlas BASIC (Division, FOR, Compiler und
Quelltextexport) ist in den separaten Sprachband überführt. Der Editor
und das System bleiben für mehrere Sprachen über dieselben
ROM- und AtlasFS-Schnittstellen zuständig. Siehe [Atlas BASIC – eigenständiges Lehrbuch und Programmierhandbuch](AtlasBASIC-Handbuch.pdf).

### Vorhandene Quelldateien im Editor (SDK 0.8)

Mit OPEN NAME.BAS wird die ausgewählte, über AtlasFS geprüfte Datei
zunächst als druckbares ASCII-Dokument in einen reservierten
temporären Speicherbereich geladen. CRLF wird als LF dargestellt.
Die Profilzuordnung erfolgt aus der Erweiterung; der eigentliche
Editor erhält beim START über SYS41 einmalig diese Anfangsdaten.
Ein Fehler beim Lesen, bei der Speicherbankauswahl oder beim
Rücklesen verhindert die Veröffentlichung des neuen Dokuments.
Auf dem PC kann es anschließend geändert und exportiert werden.
Die ursprüngliche AtlasFS-Datei ist weiterhin schreibgeschützt.
Die betroffene ROM-Variante ist einschließlich der Speicherbank-
Fehlerfälle im CPU-RTL geprüft, nicht auf dem realen FPGA.

### AtlasWriter 0.1: vom Textpuffer zur Druckseite (SDK 0.11)

Eine Textverarbeitung braucht keine zweite Tastatursteuerung.
AtlasWriter ist eine eigene native ATX3-Anwendung, verwendet aber
dieselben Begrenzungen und Ereignisse wie der Programmiereditor:
1024 ASCII-Zeichen, Cursor, Einfügen, Löschen und Zeilenvorschub.
Der Unterschied liegt in der Darstellung und im Profil: Writer
verzichtet bewusst auf automatische Einrückung und Syntaxfarben.
TEXT und GUI zeigen denselben Puffer mit 56 Spalten. Die Anwendung
wird beispielsweise mit `RUNGUI WRITER.ATX` gestartet; über
`WOPEN LETTER.TXT` lädt sie einen vorhandenen Text. F1 wechselt die
Ansicht ohne Dokumentverlust. Der vorhandene Seed-Transport
unterscheidet die Identität 1 (AtlasEdit) und 2 (Writer).

```mermaid
flowchart TD
    K["Tastatur / Ereignis"] --> E["Gemeinsamer ATX3-Textkern"]
    S["WOPEN: geprüfter Einzel-Seed"] --> E
    E --> D["Dokumentpuffer / Cursor"]
    D --> R["ROM-Renderer: TEXT oder GUI"]
    R --> F["Veröffentlichter Frame"]
    D --> V["Explizite PC-Exportprüfung"]
    F --> V
    A["Aktive native AFN1-Glyphen"] --> R
    A --> V
    V --> T["TXT oder neue AtlasFS-Kopie"]
    V --> P["A4-PDF: Glyphen als Rechtecke"]
```

Der native weiße Dokumentausschnitt ist 792 Pixel breit
(8 Randpixel plus 56 Zellen zu je 14 Pixeln Vorschub);
die Zeilenhöhe beträgt mindestens 17 Pixel. Die PDF-Abbildung
berechnet mit denselben Glyphenmasken und Zellkoordinaten den
Seitensatz; ein gesetztes Bitmap-Bit wird zum schwarzen
Vektorrechteck. Kein Ersatzfont des PCs verändert die Zeichenform.
Die Seiten sind reproduzierbar, der Text ist jedoch nicht als
PDF-Text auswählbar. Erst der ausdrückliche Export erstellt eine
Datei auf dem PC. Das Gastabbild bleibt unverändert. Damit kann
man die PDF-Datei auf dem PC drucken, ohne bereits einen nativen
USB-/Netzdruckertreiber vorauszusetzen.

Der Vergleich des Druckrasters mit dem tatsächlichen Gast-Framebuffer
(ohne Cursor) und eine unabhängige Python-PDF-Referenz prüfen diesen
Weg. Die kombinierte ROM enthält 32.728 Worte, 40 bleiben frei.
Eine echte paginierte WYSIWYG-Ansicht, Formatvorlagen und der
physische Druck sind spätere Schritte. Siehe das zweitseitige
[Writer-Handbuch](AtlasWriter-Handbuch-SDK11.md) und die
[technische Spezifikation](../Spec/atlas_writer_v1.md).

### Erweiterbarer Instruktionsspeicher: ROM-Banken als Entwicklungsversuch

Der ursprüngliche Hack besitzt einen 15-Bit-Programmzähler. Mit
16 Bit pro Instruktion sind das 32.768 Worte oder 64 KiB.
Das ist nicht mit der Adresskapazität des bereits vorhandenen
Datenbankfensters zu verwechseln: die Harvard-Architektur trennt
Instruktions- und Datenbus. SDK 0.11 nutzt 32.728 Instruktionsworte;
40 bleiben frei. Für weitere Sprachfunktionen muss entweder Code
geteilt oder zusätzlicher Instruktionsspeicher erreichbar werden.

Der Entwicklungsversuch belässt A-Register, PC und sämtliche
Instruktionscodierungen unverändert. Die unteren 24.576 Worte
(0x0000–0x5FFF) sind gemeinsamer, fest adressierter Code; die
oberen 8.192 Worte (0x6000–0x7FFF) bilden ein Fenster für eine von
vier ROM-Banken. Der Selektor erweitert nur die physische Adresse
im Instruktionsspeicher und nicht die Breite eines CPU-Registers.
Die Formel lautet für das obere Fenster
`physisch = PC + Bank × 8192`. Beispiel: PC = 0x7FFC, Bank 1
ergibt 0x9FFC; das A-Register muss keine 16-Bit-Adresse laden.
Für die unteren 24.576 Worte bleibt die physische Adresse stets
gleich dem PC. Im alten Classic-Modus ist Bank 0 fest.

```mermaid
flowchart TD
    PC["Hack PC: 15 Bit"] --> Q{"PC ab 0x6000?"}
    Q -- Nein --> C["Gemeinsame 24 K Worte"]
    Q -- Ja --> S["Addiere Bank × 8192"]
    B["Selektor: 2 Bit"] --> S
    S --> P["Bank 0 / 1 / 2 / 3"]
    C --> R["Synchroner Instruktions-Leseport"]
    P --> R
    H["Vertrauenswürdiger Host: Hold, Laden, Prüfen"] --> R
    H --> W["Separater Schreibport"]
    W --> C
    W --> P
    R --> I["Hack-ALU / Dekodierung unverändert"]
```

Der vollständige Versuchs-Speicher umfasst 57.344 Worte bzw.
917.504 Speicherbits, 393.216 Bits mehr als der ursprüngliche ROM.
Diese Rechnung ist eine logische Speichergröße, keine Aussage über
tatsächlich belegte M10K-Blöcke oder erreichbare Taktrate. Eine
generische Synthese hat genau einen Speicher mit synchronem Lese-
und Schreibport erkannt. Ein Quartus-Fit muss die reale Zuordnung,
Ressourcen und das Timing später prüfen.

**Warum ein gemeinsamer Bereich?** Ein Bankwechsel mitten in einem
Bankprogramm könnte die nächste Instruktion durch ein völlig
anderes Wort ersetzen. Deshalb dürfen nur Instruktionen im
gemeinsamen Bereich und außerhalb eines Interrupt-Kontexts die
Bank wechseln. Der Interrupt-Vektor liegt ebenfalls im festen Code.
Ein IRQ auf derselben Retirement-Flanke wie ein Bankwechsel speichert
den normalen Folge-PC; die neue Bank bleibt bis zur IRQ-Rückkehr
erhalten. Ein Takt mit Stall schreibt den Selektor nicht. Die
klassische 15-Bit-PC-Wrap-Semantik bleibt erhalten.

Beim Linken gelingt der Fernsprung über einen gemeinsamen
Trampolin-Code. Im Versuch bewahrt dieser D in einem privaten
Scratchwort, setzt die Bank, liest den Selektor zurück, springt
bei Fehler zum gemeinsamen Abbruch und stellt D wieder her. A
enthält beim anschließenden Sprung die tatsächliche logische
Zieladresse. Der alte Code darf dieses Scratchwort nicht benutzen;
der Modelltest überwacht entsprechende Zugriffe. Ein gewöhnlicher
Sprung zu einem Symbol im anderen Fenster wird vom Linker abgewiesen.
Indirekte, vom Programm berechnete Sprünge bleiben im vertrauenswürdigen
Assembler zu prüfen; der Linker ist keine Sandbox.

Der unveränderte Quellstand von SDK 0.11 wurde zunächst exakt
reproduziert und danach experimentell neu aufgeteilt:

| Bereich | belegte Worte | frei |
|---|---:|---:|
| Gemeinsamer Bereich (24.009 Originalworte, Trampolins) | 24.379 | 197 |
| Bank 0: Editor-/Setup- und Datei-Seed-Dienste | 4.876 | 3.316 |
| Bank 1: nativer BASIC-Interpreter | 3.847 | 4.345 |
| Banken 2 und 3 noch ungenutzt | 0 | 16.384 |

23 gemeinsame Trampolins verbinden 43 statische Sprungstellen.
7.661 Worte sind in den beiden genutzten Banken frei. Die
verifizierte ROM-Übertragung läuft nur bei angehaltener CPU:
jedes Wort wird in der richtigen Reihenfolge geschrieben,
zurückgelesen und verglichen. Erst nach vollständigem Erfolg
wird das gesamte Abbild für die CPU freigegeben. Ein Fehler oder
ein vorzeitiges Ende lässt den Kandidaten gesperrt.

```mermaid
flowchart TD
    HOLD["CPU anhalten"] --> START["Anzahl ROM-Banken festlegen"]
    START --> WRITE["Alle Worte der Reihe nach schreiben"]
    WRITE --> READ["Alle Worte synchron zurücklesen"]
    READ --> GOOD{"Jeder Vergleich korrekt?"}
    GOOD -- Nein --> BLOCK["Ungültig, CPU bleibt gehalten"]
    GOOD -- Ja --> COMMIT["Einmalige Freigabe"]
    COMMIT --> BOOT["Reset-PC 0, Bank 0"]
```

Die isolierte RTL-Abnahme umfasst echte Hack-CPU-Instruktionen,
Schreib-/Lesetransaktionen, Quellen- und Indexprüfungen. Mit der
tatsächlich bankweise angeordneten BASIC-Implementierung wurden
340 Programme auf der synchronen CPU mit 6.364.947 Retirement-
Ereignissen geprüft. Auch der funktionale Gesamtgast mit Editor,
Writer, BASIC und gemeinsamem GUI-Renderer besteht die bisherigen
Testabläufe. Das ist noch kein vollständiger Hardware-Fit:
Der neue Selektor und die geschützte Host-Schnittstelle sind
bewusst nicht im produktiven Board freigeschaltet. Das ausgelieferte
SDK 0.11 enthält weiterhin das bewährte flache ROM.

Weiterführend: [Instruktionsspeicher-Vertrag](../Spec/atlas_instruction_overlay_v1.md),
[SystemVerilog-Implementierung](../Hardware/atlas_instruction_overlay.sv),
[Linker](../Tools/atlas_instruction_linker.py) und
[RTL-Abnahme des BASIC-Interpreters](../Tools/test_atlas_os_overlay_basic_rtl.py).

**Quelltext und Syntaxfarben im Browser (SDK 0.11):** Die
Dateinamenprofile für BASIC, Python, C, Jack und Hack-Assembler
wurden im tatsächlichen Chromium-Browser mit Tastaturereignissen
geprüft. Ein zusätzliches C-Schlüsselwort und eine Einrückung von
zwei statt vier Zeichen lassen sich in der editierbaren JSON-Datei
ändern, in die geprüften ASE-/ASP-Datenressourcen übersetzen und
in einer neuen AtlasFS-Abbild-Kopie verwenden. Der native Editor
übernimmt diese Änderung ohne Änderung seiner ROM. Auch der
vollständige Ablauf vom selbst getippten BASIC-Programm über eine
neue IMG-Datei zur erneuten Ausführung sowie die drei mitgelieferten
C-/Python-/Jack-Crosscompiler wurden im selben Browser-Gast geprüft.
Es wurden keine Netzwerke angefragt und keine Originalabbilder
verändert. Die Sprachdialekte und die physische Abnahmegrenze bleiben
wie dokumentiert.

### Erweiterte Desktop-Oberfläche und Startkonfiguration (SDK 0.12)

Der bisherige Desktop war eine Demonstration der Anzeige und
Mausereignisse. Nun starten seine Schaltflächen drei echte Programme:
AtlasEdit, AtlasWriter und den Rechner. Der Gast verwendet dabei den
bereits geprüften RUNGUI-Pfad, anstatt eigene Funktionen im Emulator
nachzubilden. Beim normalen Schließen erscheint der Desktop wieder.
Das Terminal-Symbol führt zurück zur Kommandozeile, Files zum
Inhaltsverzeichnis. Dieser Stand ist eine funktionale PC-Vorschau
mit bankgeschaltetem Instruktionsspeicher, keine FPGA-Freigabe.

```mermaid
flowchart TD
    BOOT["Emulator: ATLAS.CONF und ausgewähltes Abbild"] --> MARK["Einmaliges Startsignal"]
    MARK --> MOUNT["Gast: MOUNT und Verzeichnisprüfung"]
    MOUNT --> FONT["Gast: FONT ATLAS.FNT"]
    FONT --> SHELL["Textkonsole und nativer Befehlsverlauf"]
    SHELL --> DESK["DESKTOP / native Mausereignisse"]
    DESK --> APPS["RUNGUI: Editor, Writer, Calc"]
    APPS --> DESK
    DESK --> SHELL
```

Der Befehlsverlauf arbeitet als Ringpuffer mit acht Speicherplätzen
von je 24 Zeichen. Zeigt der Benutzer mit der Pfeiltaste nach oben,
wird der letzte Eintrag erneut in die editierbare Eingabe gebracht.
Pfeil nach unten stellt schließlich den vorigen Entwurf wieder her.
Die Eingabezeile des Browsers liest den nativen Verlauf nur aus; sie
führt keine eigene Historie. Wie beim Schieberegister in Kapitel 3
ist die Geschichte durch begrenzte Zustände und eindeutig
fortgeschaltete Indizes nachvollziehbar.

Der Writer bietet im Grafikmodus drei Schrift-Schaltflächen. Sans
ist die beim Start geladene ATLAS.FNT aus FreeSans, Mono und Serif
sind entsprechende GNU-FreeFont-Ressourcen. Alle sind AFN1-Dateien
mit je 4.006 Byte. Der Text und die Cursorposition bleiben unverändert.
Eine spätere persönliche WRITER.CONF soll Font und Tabulatoren
speichern. Bis dahin gilt die Schriftwahl für die laufende Sitzung.

Bei der Rasterung wird ein zusammenhängender Bereich identischer
nichtleerer Glyphenzeilen in einem Rechteck an den Blitter übergeben,
statt jede Zeile einzeln zu zeichnen. Die Zeichengestalt bleibt exakt
gleich, die Anzahl der Registerzugriffe und Wartephasen sinkt.
Ein voll ausgefülltes Zeichen benötigte zuvor 16 Blits, jetzt einen.
Eine identische Writer-Eingabefolge mit 52 Messpunkten benötigte im
Funktionsmodell 38.189.985 statt 53.434.279 Gastinstruktionen, also
28,5 % weniger. Die Vergleichsprobe sagt nichts über die endgültige
FPGA-Taktfrequenz aus; dort müssen auch Buslast und Timing abgenommen
werden. Die 720p-Ausgabe des funktionalen Grafikmodus skaliert
weiterhin die logische 854 × 480-Pixel-Oberfläche.

ATLAS.CONF zeigt eine grundlegende Aufgabe eines Betriebssystems:
Eine Startkonfiguration legt fest, welche Partition eingebunden
werden soll. In dieser PC-Vorschau ist APPS12.IMG standardmäßig
eingebettet. Ein alternatives Abbild wählt der Benutzer explizit
aus. Die Konfiguration wird mit AUTO_MOUNT=0 deaktiviert; MOUNT
bleibt verfügbar. Der Gast prüft das Verzeichnis und lädt die
Standard-Schrift mit seinen eigenen vorhandenen Diensten. Ein
echter SD-Partitionsname, ein Schreibrecht oder ein Host-Pfad
entsteht dadurch noch nicht. Die physische Portierung muss weiterhin
die reservierte Partition eindeutig erkennen.

Die zusätzlichen Funktionen passen nicht mehr vollständig in das
flache Hack-ROM; der neue Linker belegt von 24.576 gemeinsamen
Instruktionsworten 24.495, also lediglich 81 frei. Die beiden
verwendeten Overlay-Bänke belegen 5.589 bzw. 3.847 Worte. Der
ursprüngliche flache SDK0.11-Build bleibt reproduzierbar.

Der vollständige Ablauf wurde im echten Chromium mit Tastatur,
Maus, drei Programmstarts, Fontwechseln und PDF-Download getestet.
Dazu kamen native Regressionen für BASIC, die App-Runtime,
Editor und Syntaxprofile. Weder das originale Abbild noch eine
physische SD-Karte wurden verändert. Der neue ROM-Bank-Stand
darf vor der Hardwarequalifikation nicht auf den DE10-Nano
programmiert werden.

### Weitere ROM-Bank und Datenstrukturen der nativen Sprache (SDK 0.13)

Der ROM-Speicher ist jetzt in der Entwicklungsvariante um eine dritte
Instruktionsbank erweitert. In ihr befindet sich der vollständige
Assembler-/Disassembler-Monitor einschließlich Symboltabelle und
Vorwärtsreferenzen. Die zusammenhängenden Routinen wurden gemeinsam
verlagert, damit indirekte Rücksprünge innerhalb derselben Bank bleiben.
Das gemeinsame Betriebssystem belegt nun 21.755 von 24.576 Worten;
2.821 sind frei statt zuvor 81. Die drei Bankbereiche sind voneinander
getrennte Adressfenster, keine Erweiterung des Datenadressraums.

```mermaid
flowchart LR
    COMMON["Gemeinsames ROM: 24K Worte"] --> GATE["Geprüfter Bankwechsel"]
    GATE --> P0["Bank 0: Editor"]
    GATE --> P1["Bank 1: BASIC"]
    GATE --> P2["Bank 2: Monitor"]
```

Auf der synchronen CPU mit Overlay-RTL wurden 340 BASIC-Fixtures
und 323 Monitor-Befehle (inklusive 128 Vorwärts-Fixups und HEX-Import)
ausgeführt. Jede dreibankige Ladeprobe prüfte 147.456 Staging-/
Readback-Ereignisse. Im nachfolgenden Schritt wurde der Interpreter um
ganzzahlige Arrays und Zeichenkettenwerte erweitert, die sich bereits
mit dem nativen Editor programmieren lassen.

Die sprachspezifischen Datenstrukturen und direkten Editor-Tests sind im
[Atlas BASIC – eigenständiges Lehrbuch und Programmierhandbuch](AtlasBASIC-Handbuch.pdf) beschrieben. Der folgende Abschnitt behandelt wieder die gemeinsame
ROM- und Hardwarearchitektur.

### Logische Integration des bankgeschalteten ROM in den Atlas-16-Top

Die bereits isoliert geprüfte Instruktionsbank wurde nun auch in
`atlas16_top.sv` als ausdrückliche Entwicklungsoption integriert.
Der Standardaufbau verwendet weiterhin das unveränderte flache
ROM und den bisherigen HPS-Lader. Die optionale Variante erhält
ihre Ladebefehle nur über separate logische Testsignale im
Systemtakt; daraus sind weder reale Avalon-Adressen noch neue
FPGA-Pins abgeleitet worden.

```mermaid
flowchart TD
    HOST["Logischer Loader: HALT, WRITE, VERIFY"] --> STORE["Instruktionsspeicher"]
    STORE --> CPU["Hack+ CPU"]
    CPU --> SEL["Geprüfter Bankselektor"]
    SEL --> STORE
    IRQ["IRQ-Controller"] --> CHECK["Vektor im gemeinsamen ROM?"]
    CHECK -->|Ja| CPU
    CHECK -->|Nein| TRAP["CPU-Halt"]
```

Der Loader hält die CPU, schreibt die vollständige Abbildung und
liest jedes Wort zur Kontrolle zurück. Erst die erfolgreiche
Verifikation erlaubt COMMIT und späteren Betriebsstart.
Ein vorzeitiges Freigeben oder ein falsches letztes Echowort
verhindert die Veröffentlichung. Ein unbeabsichtigter alter
ROM-Ladebefehl aus der flachen HPS-Schnittstelle kann den
neuen Speicher nicht überschreiben.

Der Bankselektor ist kein gewöhnliches RAM-Register: ein Wechsel
ist nur beim Abschluss einer Instruktion aus dem gemeinsamen
ROM und außerhalb einer gespeicherten Interruptbehandlung
erlaubt. Da die IRQ-Routine immer aus der gemeinsamen Bank
ausgeführt werden muss, darf ihr Vektor nicht auf das variable
Instruktionsfenster zeigen. Ein unzulässiger Zugriff oder
IRQ-Vektor führt im experimentellen Top zu einem Halt. Erst der
vertrauenswürdige Host kann die CPU erneut halten und neu starten.

Der tatsächliche logische Gesamt-Top im Simulator bestand
624.548 Prüfungen, darunter das Schreiben und Verifizieren
aller drei Bankbereiche, 33.606 Instruktionsabschlüsse, zwei
echte Timer-Interrupts mit Rückkehr in dieselbe Bank und
die Abweisung unzulässiger Zugriffe. Auch der alte
flache Boot-Halt und die ursprüngliche IRQ-Top-Prüfung liefen
weiterhin erfolgreich. Die ursprünglichen Pin- und Timing-
Definitionen bleiben unverändert. Damit ist die Verdrahtung
funktional nachgewiesen; erst die noch ausstehende HPS-
Anbindung und der reale Quartus-Fit bestimmen die tatsächliche
Implementierbarkeit des neuen Instruktionsspeichers im FPGA.

Der unveränderte dreibankige SDK0.13-Gast wurde anschließend auch
auf dem logischen Gesamt-Top gestartet. Das Testmodell enthält den
tatsächlichen nativen 720p-Renderer, den geschützten DDR-Controller
mit synthetischem Speicher und die bestehende HPS-Sektor-Mailbox
für schreibgeschützte Abbilddateien. Es prüfte 29.465.163
Bedingungen, darunter 9.333.059 tatsächlich abgeschlossene
Instruktionen, 79 Bankselektorzugriffe, 332 Timer-Interrupts,
31 Sektoren und alle 2.003 Wörter der geladenen AFN1-Schrift.
ARRAY.BAS lieferte 55, STRINGS.BAS 7, die Fehlerbeispiele
meldeten 10 und 4 ohne vorher gepufferte Ausgabe. Der Monitor
löste eine Vorwärtsreferenz korrekt auf. Damit ist der native
Text- und BASIC-Pfad auch auf dem zugehörigen vollständigen
logischen RTL-Aufbau belegt. Grafik-/Audio-Lasttests der neuen
ROM-Variante und die tatsächliche physische Abnahme stehen
weiterhin aus.

### ATO1: Wie ein ROM-Abbild zuverlässig geladen wird

Das bisherige wortweise Vergleichen beantwortet die Frage, ob der
Speicher dieselben Werte enthält, die beim Lesen erwartet wurden.
Es beantwortet noch nicht die zweite Frage: Handelt es sich um das
richtige, als zusammengehörig geprüfte Programm? Wenn auf beiden
Wegen derselbe Fehler auftritt, kann der erste Vergleich bestehen.
Deshalb erhält die experimentelle Atlas16-Ladeschnittstelle einen
zweiten, unabhängigen Prüfpfad.

Der PC beziehungsweise später der vertrauenswürdige HPS übergibt eine
vorher geprüfte Abbildung samt festgelegtem SHA-256-Prüfwert. Der
Prüfwert muss aus einer unabhängigen vertrauenswürdigen Quelle stammen;
ein manipuliertes Abbild mit seinem eigenen neu berechneten Prüfwert
ist damit nicht automatisch vertrauenswürdig. Im vorliegenden
Entwicklungsstand ist dies ein Integritätsverfahren, keine digitale
Signatur und kein zertifiziertes Secure-Boot-Verfahren.

Der Controller `atlas_overlay_transport.sv` und der
Instruktionsspeicher `atlas_instruction_overlay.sv` befinden sich
im selben Systemtakt. Die Befehlsnummern der logischen Schnittstelle
stehen noch nicht für reale Speicheradressen. Der Host hält
Befehlsdaten und `req_valid` stabil, bis an einer steigenden
Taktflanke auch `req_ready` gesetzt ist. Danach gehört dem
Controller dieser eine Auftrag. Die Antwort bleibt mit
`rsp_valid` stabil, bis der Host `rsp_ready` bestätigt; während
dieser Zeit kann kein zweiter Auftrag angenommen werden.

| Befehl | Wirkung |
|---|---|
| HALT | CPU halten, alte Veröffentlichung aufheben, neue Epoche beginnen |
| BEGIN | Seitenzahl und erwarteten SHA-256-Prüfwert erfassen |
| WRITE | Genau ein Wort in aufsteigender Adressfolge schreiben |
| CHECK | Tatsächlich gelesenes Wort vergleichen, in Prüfsumme einbeziehen |
| COMMIT | Erst nach vollständigem, gültigem Hash das Abbild veröffentlichen |
| RUN | CPU erst bei bestätigter Antwort freigeben |
| ABORT | Kandidaten verwerfen, CPU weiterhin halten |

Die **Epoche** ist die Nummer eines Ladeversuchs; die
**Sequenznummer** bezeichnet die nächste Nachricht innerhalb
dieser Epoche. Nach HALT beginnt die neue Sequenz bei null.
Eine wiederholte oder verspätete Nachricht kann dadurch nicht
irrtümlich das nächste Instruktionswort schreiben. Beide Nummern
sind 32 Bit breit. Das System lässt sie nicht umlaufen.
Allerdings sind sie flüchtig: Nach einem vollständigen Board-Reset
muss der äußere Transport alte Nachrichten verwerfen und eine
neue vertrauenswürdige Verbindung aufbauen. Sinkt das
Freigabesignal dieser Verbindung, wird der angefangene
Ladeversuch sofort widerrufen, auch wenn gerade eine
RUN-Antwort wartet.

```mermaid
flowchart TD
    HOST["Host: geprüftes Abbild + SHA-256-Pin"] --> CTRL["ATO1 hält CPU, schreibt und liest ROM"]
    CTRL --> SHA["Wortvergleich und SHA-256 über Rücklesebytes"]
    SHA --> MATCH{"Stimmt der Prüfwert?"}
    MATCH -->|Ja| COMMIT["COMMIT: veröffentlicht, CPU hält"]
    MATCH -->|Nein| ABORT["Abbruch: CPU hält, Abbild ungültig"]
    COMMIT --> RUN["Bestätigtes RUN: CPU freigeben"]
```


#### Vom 16-Bit-Wort zum 256-Bit-Prüfwert

SHA-256 verwendet 512-Bit-Blöcke und arithmetische Operationen
auf 32-Bit-Wörtern. Die Atlas-Instruktionsabbildung verwendet
Little Endian. Ein Wort `0x1234` wird in der Datei daher als
Bytepaar `34 12` abgelegt. Genau diese Reihenfolge übernimmt
der Controller beim Einfügen in den 512-Bit-Block. Würden die
Bytes vertauscht, wäre der resultierende Prüfwert trotz
richtiger 16-Bit-Werte ein anderer.

```mermaid
flowchart LR
    W["0x1234: gelesenes 16-Bit-Wort"] --> LE["Bytes 34 12"]
    LE --> B["32 Atlas-Wörter = 512-Bit-Block"]
    B --> C["SHA-256: 64 Runden"]
    H["Vorheriger 256-Bit-Zustand"] --> C
    C --> NEXT["Neuer 256-Bit-Zustand"]
```

Der Blockkern `atlas_sha256_block.sv` nutzt acht 32-Bit-
Arbeitsregister und einen rollierenden Speicher für 16 Wörter
des Nachrichtenplans. Durch Addition modulo 2³², XOR,
AND, NOT und Rotation entsteht in je einem Takt eine
Kompressionsrunde. Nach 64 Runden werden die Arbeitswerte
zu den Eingangs-Zustandswerten addiert. Das Ergebnis bildet
den Eingangszustand des nächsten Blocks. Die Algorithmen
stammen aus dem offenen Standard
[NIST FIPS 180-4](https://csrc.nist.gov/files/pubs/fips/180-4/final/docs/fips180-4.pdf),
Abschnitte 5 und 6.

Eine dreiseitige Atlas-Abbildung umfasst 49.152 Wörter
beziehungsweise 98.304 Bytes. Das sind 1.536 vollständige
64-Byte-Blöcke. Der abschließende Block enthält ein Byte
`0x80`, 55 Nullbytes und am Ende die 64-Bit-Darstellung
der Nachrichtenlänge in Bit: 786.432 beziehungsweise
`0x00000000000C0000`. Insgesamt benötigt der Blockkern
1.537 × 64 = 98.368 reine Rundentakte. Bei angenommenen
50 MHz entsprechen sie rund 1,97 ms. Latenzen für
Lesezugriffe, Handshakes, CPU-Steuerung und die Übertragung
durch den Host kommen hinzu. Ob diese Logik den Takt
im Cyclone V wirklich erreicht, muss die spätere
Quartus-Timingprüfung zeigen.

#### Prüflabor: bewusst falsche Abbildung

Die Prüfsuite erzeugt die Sollwerte unabhängig mit Python
`hashlib`. In 15 Testnachrichten (108 Blöcke, 7.145 einzelne
Vergleiche) überprüft sie die Kompression, die
Padding-Grenzen, lange Nachrichten und den Abbruch durch
Reset. In einem zweiten Experiment werden für jede der
vier zulässigen Instruktionsspeichergrößen alle Wörter
geschrieben und zurückgelesen. In einem negativen Test
wird das letzte Wort absichtlich sowohl bei WRITE als
auch bei CHECK durch denselben falschen Wert ersetzt:
der Wortvergleich besteht, aber der SHA-Prüfwert stimmt
nicht. Die CPU bleibt angehalten und die Abbildung
wird nicht veröffentlicht. Der reale RTL-Speicher bestand
3.342.943 Prüfungen bei 557.136 abgeschlossenen Antworten.

Der Python-Hostclient prüft ergänzend vor jedem Ladeversuch
die unveränderlichen Abbildungsbytes, den extern festgelegten
Prüfwert und die genaue ATO1-Nachrichtenfolge. Er vergleicht
jedes tatsächliche Echowort und berechnet aus diesen Bytes
seinen eigenen SHA-256-Wert. Bei ungültiger Antwort oder
Timeout widerruft er die Verbindung statt blind den Befehl
zu wiederholen, denn ein verlorenes RUN-Echo könnte bedeuten,
dass die CPU bereits gestartet ist. In einer
Co-Simulation mit der tatsächlichen Atlas16-RTL wurden
344.084 Nachrichten und drei solche Widerrufe geprüft. Dabei
wurde auch der Fall erkannt, in dem eine äußere Schnittstelle
den Widerruf nicht wirklich ausführte: ein angehaltener, aber
noch aktiver Ladevorgang darf nicht als sicher verworfen gelten.

Die unveränderte SDK0.13-Abbildung wurde anschließend mit
diesem Controller in den logischen Gesamt-Top geladen und
erst nach erfolgreichem Hash sowie RUN gestartet. Der
native Text-, BASIC-, Schrift- und Monitorpfad bestand
30.766.862 einzelne Prüfungen (9.506.881 abgeschlossene
Instruktionen, 79 Bankwechsel, 332 echte Timer-IRQs,
31 Sektoren, 328.509 geschützte DDR-Lesezugriffe und 10.269
Schreibzugriffe). Der alte HPS-Halt konnte die neue
ATO1-Sperre nicht umgehen. Die simulierte Speicherreservierung
wurde anschließend wieder ordnungsgemäß stillgelegt.

Die detaillierte Signal- und Befehlstabelle steht in der
[Spezifikation ATO1](../Spec/atlas_overlay_transport_v1.md).
Die Hardwaretests arbeiten ausschließlich mit einem
simulierten logischen Top, nicht mit einer HPS-Adresse,
echten GPIO-Pins, einer SD-Karte oder einer physischen
Programmierung. Für die spätere Inbetriebnahme sind die
äußere 32-Bit-Übertragung, der Reset-/CDC-Pfad, die
vertrauenswürdige Verbindung und die reale
Quartus-Ressourcen- und Timingabnahme noch zu qualifizieren.

#### Native Desktop-Bildprüfung: Schriftart ist nicht nur Geschmack

Beim unabhängigen Bildvergleich muss das Modell dieselbe
Schriftquelle verwenden wie die erzeugte ROM. In der ersten
Prüfung wurde versehentlich die feste Textmodus-Schrift
Liberation Mono Bold in das grafische Referenzbild eingesetzt.
Das SDK0.13-Desktop verwendet dagegen FreeSans.
Der Vergleich fiel erwartungsgemäß fehl, obwohl der
Grafikspeicher vollständig beschrieben worden war. Mit der
korrekten, separat geprüften FreeSans-Datei stimmen das
gesamte RGB332-Framebuffer-Abbild (204.960 16-Bit-Wörter)
und alle 921.600 aktiven HDMI-Pixel bei 1280 × 720 überein.
Der native Mauszeiger wurde als Sprite eingeblendet und
das Schließen des Fensters führte wieder in den Textmodus.

Diese Abnahme führt der tatsächliche logische Gesamt-Top
mit synchroner Hack+-CPU, ATO1-Lader, realem Video-/Sprite-
Pfad und geschütztem synthetischem DDR aus. Sie prüft
kein physisch angeschlossenes HDMI-Gerät. Der Test
verlangt jetzt den SHA-256-Prüfwert der genauen
FreeSans-Schriftdatei und weist eine versehentliche
Textmodus-Schrift schon vor der lang laufenden Simulation
zurück. Damit lässt sich die Abweichung im Modell von
einem Fehler im Grafikpfad unterscheiden.

Der gleiche unveränderte SDK0.13-Gast führte danach den
Befehl BEEP vollständig im nativen RTL aus. Der
Oszillator verwendet bei 50 MHz einen Halbperiodenteiler
von 25.000 und erzeugt damit einen Ton von 1 kHz.
Die Lautstärke 3 entspricht einem vorzeichenbehafteten
Mischerausgang von +768 und −768; beide Stereokanäle
sind gleich. Die 200-ms-Softwarezeitsteuerung wird
vom tatsächlichen Timer-IRQ getragen, nicht vom
Host simuliert. Gemessen wurden 400 Umschaltungen,
danach waren Frequenz- und Lautstärkeregister sowie
beide PCM-Ausgänge wieder null.

Der vollständig überprüfte Bild-/Ton-Lauf enthält
86.457.538 einzelne Bedingungen, 14.511.859
Instruktionsabschlüsse, 532 Timer-Interrupts,
488.641 DDR-Lesezugriffe und 373.232 DDR-Schreibzugriffe.
Das Bild ist in diesem Test der 854 × 480 große
RGB332-Grafikmodus, der im realen nativen RTL auf
1280 × 720 zum HDMI-Ausgang gerastert wird; es ist
nicht mit einem nativen 1280 × 720 großen Grafik-
Framebuffer zu verwechseln. Das Audiosignal wurde
am digitalen PCM-Ausgang des Kerns geprüft, nicht
am physischen HDMI-I²S-Pfad oder einem Lautsprecher.
Die physische FPGA-, Speicher-, HDMI- und
Timingabnahme bleibt daher separat.

### ATB1: Übertragung über eine schmale 32-Bit-Schnittstelle

Die ATO1-Schnittstelle besitzt zunächst breite logische Signale:
unter anderem 256 Bit für den SHA-256-Prüfwert. Der spätere
Host soll aber nicht 256 Datenleitungen gleichzeitig schreiben
müssen. Die neue relative 32-Bit-Brücke ATB1
(`atlas_overlay_register_bridge.sv`) legt deshalb die
einzelnen Teile eines Befehls in Zwischenregistern ab.

```mermaid
flowchart TD
    CPU["Host: 32-Bit-Registerzugriffe"] --> STAGE["12 Zwischenregister + Vollständigkeitsmaske"]
    STAGE --> GO["GO: ein atomarer ATO1-Befehl"]
    GO --> ATO["ATO1: prüfen, laden, antworten"]
    ATO --> RSP["Stabile Antwortregister"]
    RSP --> ACK["Explizites ACK mit Epoche und Sequenz"]
    ACK --> ATO
```

Der 256-Bit-Prüfwert wird beispielsweise in acht
aufeinanderfolgenden 32-Bit-Wörtern abgelegt.
Zusammen mit Befehl/Seitenzahl, Epoche,
Sequenz und Adresse/Datenwert sind es zwölf Felder.
Jedes tatsächlich beschriebene Feld setzt genau ein Bit
einer Maske. Erst wenn die Maske `0xFFF` lautet,
kann GO einen einzigen vollständigen Befehl an den
ATO1-Controller übergeben. Weder ein teilweise
beschriebenes Register noch ein zweites GO während
eines laufenden Auftrags erzeugen einen neuen Befehl.

| Relativer Byteoffset | Register |
|---:|---|
| 0x00 | ATB1-Kennung 0x41544231 |
| 0x04 | Status: Verbindung, Auftrag, Antwort, Hold, Fehler |
| 0x0C / 0x10 | Aktuelle Epoche / nächste Sequenz |
| 0x40 bis 0x6C | Zwölf Register zum Vorbereiten des Befehls |
| 0x70 | GO, vollständigen Befehl absenden |
| 0x78 bis 0x80 | Stabile Antwort: Epoche, Sequenz, Wert/Status |
| 0x84 bis 0x8C | Antwortidentität und explizites ACK |

Die Offsets gelten ausschließlich relativ zur **logischen**
ATB1-Brücke; sie sind keine tatsächlich zugewiesenen
HPS- oder Atlas-16-Speicheradressen. Die vollständige
Bit- und Registertabelle steht in
[Spec/atlas_overlay_register_bridge_v1.md](../Spec/atlas_overlay_register_bridge_v1.md).

Eine Antwort zu lesen bedeutet noch nicht, sie zu bestätigen.
Der Host muss die tatsächliche Epoche und Sequenz der
Antwort feststellen und beide in die ACK-Register
schreiben. Erst danach wird das korrekte ACK akzeptiert.
Gerade bei RUN ist diese Trennung wichtig: Ein wiederholter
Lesezugriff darf den Prozessor nicht versehentlich starten.
Fällt das vertrauenswürdige Verbindungsfreigabesignal im
selben Takt wie eine ansonsten korrekte ACK-Schreiboperation,
wird ACK unterdrückt und das Programm bleibt angehalten.

Die tatsächliche ATB1- und ATO1-RTL prüfte in zwei vollständigen
einseitigen Abbildungen mit unabhängigen SHA-256-Sollwerten
4.327.928 Bedingungen. 131.081 echte Typantworten,
1.312.959 Registerlesevorgänge und 2.097.349 Schreibvorgänge
wurden ausgeführt. Eine weitere Co-Simulation verband
den echten Python-Hostlader über die relativen Register
mit dem tatsächlichen logischen Atlas16-Aufbau.
Sie bestätigte 98.308 Antwortübernahmen, die drei
nativen Banksignaturen 101, 202 und 303 sowie einen
tatsächlichen Timer-Interrupt mit Rückkehr.
Ein absichtlich veränderter Antwort-Epochenwert
wurde vor dem ACK erkannt und die Verbindung
ordnungsgemäß widerrufen.

Der Adapter ist bereits als SystemVerilog-Logik vorhanden,
jedoch noch nicht an die physische HPS-Brücke angeschlossen.
Die tatsächliche Qsys-Adressvergabe, die Taktgrenzen,
das garantierte Verhalten bei Reset und die physische
Quartus-Fit-/Timingprüfung sind getrennte Arbeitsschritte.
Der bisherige flache Atlas16-Hardwarestand bleibt
unverändert.

### Sprachentwicklung SDK 0.14 bis 0.22

Die nativen String-, Eingabe-, Zahlen- und Kontrollflussroutinen sind
einschließlich ihrer exakten Prüfergebnisse und technischen
Implementierung in den [BASIC-Band, Markdown-Quelle](AtlasBASIC-Handbuch.md) überführt. Der anschließende
Systemnachtrag behandelt die ROM-Bankumschaltung.

### M10-ROMBANK7: Ein Registerzugriff zwischen zwei Taktbereichen

Der ARM-Teil (HPS) und die Atlas-CPU
müssen nicht vom gleichen Takt abhängen.
Ein direktes Synchronisieren von 32
einzelnen Datenleitungen wäre gefährlich:
ein Empfänger könnte ein Wort aus
verschiedenen Zeitpunkten zusammensetzen.
Für den Instruktionslader verwenden wir
daher einen geordneten Briefkasten.

```mermaid
flowchart LR
    A["Host Takt: relative Adresse, Daten, Stroben"] --> B["44-Bit Launch-Register"]
    B --> C["2-FF Anforderungs-Toggle"]
    B -. "stabiler Datenpfad" .-> D["44-Bit Capture-Register"]
    C --> D
    D --> E["ATB1 und ATO1: Atlas-Takt"]
    E --> F["32-Bit Antwort-Register"]
    F --> G["2-FF Antwort-Toggle"]
    F -. "stabiler Datenpfad" .-> H["Host Antwort-Register"]
    G --> H
```

Der Master hält einen Zugriff, bis
waitrequest im Host-Takt freigegeben
wird. Der 44-Bit Auftrag umfasst sechs
relative Adressbits, zwei Stroben,
vier Byte-Enables und 32 Datenbits.
Die Nutzdaten bleiben unverändert,
während ein einzelnes Steuerbit die
beiden Synchronisierer durchläuft.

Auf der Atlas-Seite wird ATB1 genau
einmal angesprochen, sobald dessen
Warteanforderung endet. Die eigentliche
ATO1-Lade- und Hash-Prüfung bleibt im
Atlas-Takt, mit der gleichen vertrauens-
würdigen Freigabe. Ein Schreib- oder
Leseregister ist keine Berechtigung
zur Freigabe des Prozessors.

```mermaid
flowchart TD
    R["Koordinierter Transport-Reset"] --> H["Host muss Leerlauf zeigen"]
    R --> D["Atlas wartet auf frischen Freigabewunsch"]
    H --> S["Synchronisierte Host-Bereitschaft"]
    D --> T["Freigabewunsch erst 0, dann 1"]
    S --> L["Vertrauenswürdige Session"]
    T --> L
    L --> F["Freigabe entzogen / Host-Protokollfehler"]
    F --> X["CPU halten, Ladezustand widerrufen"]
    X --> R
```

Ein Fehlerfall aus dem konkreten Labor:
Wenn der Host-Takt während des gesamten
Resets steht, kann ein nur synchron
gelöschtes Register seine alte Bereitschaft
behalten. Der erste Test entdeckte diese
falsche Wiederfreigabe. Die Korrektur
überträgt das lokal reset-qualifizierte
Signal, nicht den alten Registerwert.
Der neue Versuch prüft absichtlich auch
langsamen und schnellen Host-Takt,
Wartezyklen und den Abbruch unmittelbar
vor der RUN-Quittierung.

Die Schaltung steht in
Hardware/atlas_overlay_register_cdc.sv
und benutzt den bereits geprüften
NE2000-CDC-Briefkasten als generischen
Transport. Die relativen Indizes bleiben
unverändert, aber eine tatsächliche
Qsys-HPS-Adresse wird hier nicht vergeben.
Der derzeitige Standard-FPGA-Build
enthält diesen Versuch ausdrücklich
nicht. Elektrotechnisch sind noch die
Bündeldaten-Laufzeit und -Skew,
Reset-Recovery/Removal und die realen
TimeQuest-Berichte zu prüfen.

Zwei unabhängige RTL-Versuchsreihen
prüften die reale Registerbrücke,
den ATO1-Lader, die SHA-256-Berechnung
und den Instruktionsspeicher:
7.238.286 und 7.221.903 Prüfungen,
jeweils 131.079 typisierte Antworten.
Jede Reihe übertrug zwei vollständige
Einseiten-Abbilder und las jedes
Wort zurück. Bei der zweiten Freigabe
traf der Berechtigungsverlust genau
auf die richtige RUN-Quittierung;
der Prozessor blieb gesperrt.
Die Summe 14.460.189 bezieht sich
auf logische RTL-Prüfungen, nicht
auf elektrische Messwerte.

### SDK 0.23 bis 0.24: gemeinsame Software und ROM

Die technische Entwicklung der BASIC-Ausdrucksroutinen sowie die
App-Übersetzung im Editor werden im [Atlas BASIC – eigenständiges Lehrbuch und Programmierhandbuch](AtlasBASIC-Handbuch.pdf) erläutert. Der gemeinsame
Instruktionsspeicher und der Registerbus bleiben Gegenstand des
Systembuchs.

#### Vom relativen Registerbus zu Platform Designer (M10-ROMBANK8)

Der logische ATB1-Loader besitzt 64 Registerwörter zu je 32 Bit.
Die Zahl eines Registers bezeichnet ein **Wort**, nicht die physische
Adresse des ARM-Prozessors. Die Übersetzung zwischen Byteadresse
und Wortindex gehört zur Bus-Infrastruktur. Ein falsch deklarierter
Adressport könnte beispielsweise Register 16 mit Register 4
verwechseln, obwohl beide Schaltungen für sich korrekt arbeiten.

Im früheren Stage-A-System belegt die vorhandene Avalon-Bridge
einen relativen Bereich von 256 KiB. Für das getrennte, noch nicht
generierte Qsys-Quellprofil wird ein neues 256-Byte-Fenster unmittelbar
hinter dieser Bridge vorgeschlagen. Sein relativer Offset ist
0x40000. Es liegt bewusst nicht hinter der bisherigen gepipelineten
Bridge, die eine zusätzliche Pufferstufe in den Ablauf einführen
würde. Dies ist keine Freigabe einer physischen MMIO-Adresse.

```mermaid
flowchart TD
    A["ARM / HPS LW AXI Master"] --> B["Vendor-Interconnect (noch zu generieren)"]
    B --> C["Bestehende Bridge: Pointer-Mailbox / PIO"]
    B --> D["Separater ATB1-Offset 0x40000, 256 Byte"]
    D --> E["Avalon-Slave: 6 Wortadressbits / 32 Datenbits"]
    E --> F["CDC: 44-Bit-Anfrage / 32-Bit-Antwort"]
    F --> G["ATB1 im Atlas-Takt"]
    G --> H["ATO1: Hash, Retire und ROM-Freigabe"]
    I["Separater Supervisor: frische Lease"] --> F
    J["Externer Reset und HPS-Reset"] --> F
```

Die Schnittstellenbeschreibung des eigenen Platform-Designer-
Bausteins steht in
`Hardware/hps_extended/atlas_overlay_register_cdc_hw.tcl`.
Sie beschreibt nicht den Algorithmus des CDC, sondern die Ports,
Breiten, Rollen, Takt- und Resetzuordnung für die automatische
Verdrahtung. Die tatsächliche SystemVerilog-Implementierung stammt
aus `atlas_overlay_register_cdc.sv`.

```tcl
add_interface slave avalon end
set_interface_property slave associatedClock clock_sink
set_interface_property slave associatedReset reset_sink
set_interface_property slave addressUnits WORDS
set_interface_property slave readLatency 0
set_interface_property slave maximumPendingReadTransactions 0
add_interface_port slave h_avs_address address Input 6
add_interface_port slave h_avs_waitrequest waitrequest Output 1
```

Bei einer Avalon-MM-Übertragung mit dynamischem waitrequest
bleiben die Anfragesignale bis zur bestätigten Taktflanke stabil.
Bei diesem nicht gepipelineten Slave liegt das gelesene Wort
an der Bestätigungsflanke vor, nicht in einem nachfolgenden
readdatavalid-Zyklus. Im AXI-Netz sind die Kanäle anders aufgeteilt;
die von Platform Designer erzeugte Anpassung muss deshalb
anhand des wirklichen Interconnects und der Transfers geprüft
werden. Ein korrektes Tcl allein ist dafür kein Nachweis.
Siehe [Avalon Interface Specifications, Abschnitt 3](https://cdrdv2-public.intel.com/667068/mnl_avalon_spec-683091-667068.pdf).

Der Reset des neuen Bausteins verbindet zwei verschiedene
Quellen: den externen Reset und den HPS-Reset. Die Freigabe
synchronisiert die CDC-Schaltung in beiden Taktgebieten getrennt.
Ein Reset ist aber noch kein Nachweis, dass eine fremde
Bus-Transaktion nicht mehr zugestellt werden kann. Die äußere
vertraute Instanz muss einen neuen Lease-Lebenszyklus freigeben;
ein Wert, den die Software über den Registerbus schreibt,
darf diese Berechtigung nicht herstellen. Die Standard-
[Platform-Designer-Dokumentation über Reset-Polarität und Synchronisation](https://docs.altera.com/r/docs/683364/18.1/quartus-prime-standard-edition-user-guide-platform-designer/reset-polarity-and-synchronization-in-platform-designer)
erläutert die Zusammenführung mehrerer Resetquellen.

```mermaid
flowchart LR
    A["Externer Reset aktiv"] --> C["Resetcontroller: OR"]
    B["HPS Reset aktiv"] --> C
    C --> D["Host-Resetfreigabe"]
    C --> E["Device-Resetfreigabe"]
    D --> F["Host muss Idle beobachten"]
    E --> G["Device muss Lease low sehen"]
    F --> H["Frischer getrennter Grant"]
    G --> H
```

#### Übung: Wortindex, generierte Schaltung und Abnahme

Rechne auf Papier aus, welchem relativen Byte-Offset das
Registerwort 35 entspricht: 0x40000 + 4 · 35 = 0x4008C.
Dies ist nur eine relative Adressrechnung, kein
Befehl für einen Zugriff auf die DE10-Nano-Hardware.
Verfolge den Index weiter bis zum sechs Bit breiten
Avalon-Adressport und den vier Byte-Enables. Warum
darf man bei einem 32-Bit-Befehl nicht einfach vier
unabhängige Byte-Schreibzugriffe als gleichwertig annehmen?

Der neue Quellprofil-Generator `Tools/prepare_overlay_qsys.py`
erhält das bestehende HPS- und DDR-Profil unverändert.
`Tools/review_overlay_qsys_files.py` kontrolliert bei Vorliegen
tatsächlicher generierter Dateien unter anderem die Adressräume
beider ARM-Kerne, die Abwesenheit eines Alias über die alte
Bridge, die relativen Portbreiten, die benannten AXI- und
Avalon-Verbindungen, den Resetcontroller und die exakten
mitkopierten RTL-Quellen. Der Prüfer ist bewusst streng:
unbekannte oder mehrdeutige Generierung wird nicht freigegeben.
Die 53 negativen synthetischen Testfälle dienen als Nachweis
des Prüfprogramms, nicht als Ersatz für echte Quartus-Ausgaben. Die tatsächlichen älteren R2-Generierungsdateien
wurden erneut gelesen: 36 AXI-Signale und der Resetcontroller
entsprechen der dort verwendeten Standard-25.1-Namenskonvention.
Beispielsweise heißt der HPS-Port h2f_lw_AWADDR, während der
Interconnect seinen eigenen, längeren Portnamen benutzt. Diese
ältere Datei enthält noch keinen ATB1-Endpunkt. Die ältere QIP-Datei führt
127 Pfade auf, davon 114 verschiedene: die HPS-Sequencer-
Vorquellen sind jeweils als HPS_ISW_FILE und MISC_FILE enthalten.
Genau diese beobachtete Doppelzuordnung ist zulässig; die
Atlas-RTL-Quellen müssen dagegen eindeutig aufgeführt sein.

Die unveränderte CDC-Implementierung hat erneut 14.460.189
logische RTL-Prüfungen mit zwei unabhängigen Taktverhältnissen
bestanden. Das erzeugte Qsys-Paket ist ausschließlich Quelltext.
Eine echte Generierung, vollständige AXI-Übertragungsprüfung,
physische Reset- und Drain-Evidenz, die separate Boardbindung,
TimeQuest-Timing sowie der Test auf DE10-Nano sind weiterhin
offen. Es existiert keine neue SOF- oder RBF-Datei.

Die physische Timing-Prüfung hat andere Endpunkte als die
Funktionssimulation. In `atlas_ne2000_cdc_mailbox.sv` sind
`h_launch[43:0]` und `d_capture[43:0]` das Anfragebündel,
`d_launch[31:0]` und `h_capture[31:0]` das Antwortbündel.
Die Toggles durchlaufen `request_sync` beziehungsweise
`response_sync`; der Empfang übernimmt das stabil gehaltene
Bündel erst nach der synchronisierten Ereignisanzeige. Auch
die lokalen Resetfreigabeketten und die Rückmeldung
Host-Armed/Fault sind getrennt zu prüfen. Aus den tatsächlich
gefitteten Registern und Taktperioden sind später die zulässigen
Datenpfadverzögerungen und die Bündel-Spreizung abzuleiten.
Ein pauschaler False-Path über beide Takte würde die gerade
benötigte Bündelprüfung verdecken. Solange die wirklichen
TimeQuest-Endpunkte und Reserven nicht vorliegen, darf aus
den Simulations-Taktverhältnissen keine physische
Taktfreigabe abgeleitet werden.

Der abschließende logische Gesamtversuch verbindet die
unveränderten, aus dem neuen Quellprofil kopierten CDC-Module
mit ATB1, ATO1 und dem tatsächlichen Hack+-System. Alle 49.152
ROM-Wörter des SDK 0.24 wurden geschrieben, zurückgelesen und
mit ihrem vorgegebenen SHA-256 verglichen. 98.308 typisierte
Antworten sowie 897.073 Lese- und 1.572.928 Schreibtransfers
waren auf beiden Seiten des CDC identisch. Anschließend bootete
der Gast, lud sein Programm aus dem virtuellen Dateisystem und
führte den Zähler mit Tastatur, Maus sowie dem Wechsel TEXT/GUI
aus. Die abschließende Freigaberücknahme ließ keinen erneuten
Lease zu. 84.926.607 logische Prüfungen bestanden. Das zeigt
die durchgehende Architektur, aber noch nicht die tatsächliche
von Quartus erzeugte AXI-Verbindung oder den physischen FPGA.

#### Laufzeitdiagnose des isolierten APP-Gasts (SDK 0.26)

Bei einem nativen Laufzeitfehler meldet die Shell 68 (APP ERROR)
statt 69 (APP CLOSED). Der VM-Status 3 bis 9 benennt Stack,
Programmsprung, Budget, Speicher, Bedienelement, Modus oder Ereignis.
Runtime 0.32 zeigt den Status, beispielsweise 6 (APP_MEMORY), statt
normales Schließen zu melden. Start- und Ereignisfehler sowie normale
Rückkehr wurden im Browser geprüft. Editor, Datenträger und Gast-ROM
bleiben unverändert. Der Status ist kein Quellzeilen-Traceback.

#### Weitere Sprachentwicklung SDK 0.27 bis 0.31

Die BASIC-APP-Teilstrings, Eingabefelder, Stringvergleiche, Verkettung
und Restbildung stehen im [Atlas BASIC – eigenständiges Lehrbuch und Programmierhandbuch](AtlasBASIC-Handbuch.pdf). Die gemeinsame native App-VM
und ihre Laufzeitdiagnose sind im vorherigen Systemabschnitt beschrieben.

#### Ethernet: ein begrenzter hostseitiger Paket-Auftrag

Der NE2000-Entwurf benötigt auf der HPS-Seite eine kontrollierte
Folge aus Auftrag, Abfrage und Quittierung. Die neue portable
C-Routine (`atlas_ne2000_packet_runner.c`) führt pro Zeitschritt
höchstens 22 relative Buszugriffe aus. Ein Auftragsbudget begrenzt
die Anzahl der Schritte; die eigentliche zeitliche Absicherung
und die exklusive Berechtigung bleiben Aufgabe des späteren
HPS-Dienstes. Die Generation und die Session werden nicht aus
einem Ethernet-Paket abgeleitet.

```mermaid
flowchart TD
  A["BEGIN: leer; einmal SUBMIT"] --> B["WAIT: exakter Auftrag"]
  B --> C["ACK: exakte Antwort; einmal"]
  C -->|Sicher| D[DONE]
  C -->|Ungewiss| E["ACK_CHECK: exakte IDLE-Historie"]
  E -->|Kontinuierliche Hoheit und Historie| D
  E -->|Sonst| F["FAULT: kein Retry"]
  B -->|Verlust oder falsche Antwort| F
```

Das Entfallen einer Busantwort ist nicht gleichbedeutend mit dem
Entfallen des zugrunde liegenden Auftrags. Nach einem ungewissen
SUBMIT kann nur ein noch lebender, exakt passender Auftrag die
Fortsetzung rechtfertigen. Nach einer ungewissen Quittierung darf
nur dieselbe zurückbehaltene Historie im Zustand IDLE unter
ununterbrochener, exklusiver Hoheit die lokale Beendigung belegen.
Dies beweist **keine** Zustellung eines Netzwerkpakets an einen
externen Rechner. In 203.779 Prüfungen am tatsächlichen logischen
Drei-Takt-NE2000-System wurden RX/FCS und ein unveränderlicher
TX-Snapshot geprüft; der C-Zustandsautomat absolvierte 5.253
Schritte ohne Wiederholung der beiden ungewissen Auftragskanten.
Die physische ETH0-Anbindung bleibt offen.

#### Ethernet: vom einzelnen Wort zum vollständigen Rahmen

Der Host-Dienst setzt einen vollständigen NE2000-Auftrag aus mehreren
32-Bit-Wörtern zusammen. Die neue C-Schicht behandelt die fünf
Transportkanäle gemeinsam: RX- und TX-Kommandos (vier bzw. drei Wörter),
RX-Ergebnis, TX-Deskriptor und TX-Byte (je drei gelesene Wörter). Jeder
Kanal besitzt eine eigene streng wachsende 64-Bit-Kennung innerhalb der
freigegebenen Session; sie ist unabhängig vom eigentlichen RX-Zähler oder
TX-Ticket. Es gibt keinen Überlauf auf null und keine Wiederverwendung
nach einer ungewissen Antwort.

```mermaid
flowchart TD
  A["BEGIN: frischer Token"] --> B["WRITE: vier bzw. drei Wörter"]
  B --> C["SUBMIT: einmal"] --> D["QUERY: passive Abfrage"]
  D -->|Noch kein Ergebnis| D
  D -->|Code 1 oder 2| E["ACK: exaktes Ergebnis"] --> F["Definitives Kommandoergebnis"]
  D -->|Fehler oder Verlust| G["FAULT: kein Retry"]
```

Das Ergebnis einer Wortübertragung ist nicht das Ergebnis eines
Ethernet-Rahmens. Bei einer Ausgabeansicht liest die C-Routine zunächst
alle drei Wörter. Sie prüft die vollständige Kennung, Länge und den
Index, bevor sie die Ansicht freigibt. Nur die genaue freigegebene
TX-Byte-Ansicht konsumiert tatsächlich ein Byte. Eine falsche Kennung
bleibt somit ein Transportfehler, nicht etwa ein anderes gelesenes Byte.

#### Ethernet: Empfang, Sendesnapshot und äußere Zuständigkeit

Der Frame-Dienst besitzt einen 1514-Byte-Puffer. FCS-freie Eingaberahmen
mit 60 bis 1514 Bytes werden in diesen privaten Puffer kopiert. Der
RX-Pfad sendet den Deskriptor, genau ein BYTE-Kommando je Byte und ein
COMMIT. Das letzte Byte bleibt im vorhandenen Hardware-Guard bis zu
COMMIT zurückbehalten; bei einem früheren Hardware-Ende liest der Host
statt einer Wiederholung das tatsächlich vorliegende RX-Ergebnis. Eine
separat bestätigte RX-ACK-Nachricht lässt den Host das Ergebnis verwerfen.
Erfolg bedeutet hier den lokalen NIC-Status PRX, nicht Empfang im
entfernten Netzwerk.

```mermaid
flowchart TD
  A["RX: private Rahmenkopie"] --> B["BEGIN"] --> C["BYTE: Index und LAST"]
  C --> D["COMMIT"] --> E["Exaktes RX-Ergebnis lesen"] --> F["RX-ACK"]
  C -->|Definitive Ablehnung| E
  D -->|Definitive Ablehnung| E
  E -->|Widerspruch| G["FAULT"]
```

Im TX-Pfad wird ein unveränderlicher Sendesnapshot gelesen, bevor dessen
Hardware-Puffer freigegeben wird. Damit ist noch kein Paket ausgesandt:
Der Dienst stellt das private Abbild mit seinem Ticket nur zur Verfügung.
Ein späterer vertrauenswürdig abgeschirmter HPS-Netzdienst muss eine
außerhalb der NIC verursachte Wirkung selbst eindeutig zuordnen und
melden. Eine ungewisse Wirkung darf nicht wiederholt werden. Dies ist
besonders wichtig, wenn der Gast in der Zwischenzeit STOP ausführt.
Erst ein separat aufgezeichnetes definitives Ergebnis erlaubt die lokale
TX-COMPLETE-Nachricht. Erfolgreiches lokales TX-COMPLETE ist nicht der
Beweis, dass ein entfernter Rechner die Bytes erhalten hat.

```mermaid
flowchart TD
  A["TX-Deskriptor: Ticket/Länge"] --> B["READ und geprüfter Byte-View"]
  B --> C["Snapshot RELEASE"] --> D["HANDOFF: immutable private Bytes"]
  D -->|Definitives Ergebnis| E["TX-COMPLETE genau einmal"]
  D -->|Ungewiss oder Verlust| F["FAULT: keine Wiederholung"]
  E --> G["Lokaler PTX oder TXE"]
```

#### Offline-Netzwerkdiagnose ohne reale Netzwerkkarte

Ein erster ausdrücklich lokaler Test ist der Ein-Rahmen-Loopback. Die
C-Routine kopiert den freigegebenen TX-Snapshot in eine einzige
Warteschlange und quittiert damit lediglich die lokale Annahme. Während
TX beendet wird, darf kein zweiter Rahmen aufgenommen werden. Danach
überträgt die Routine die private Kopie an den RX-Dienst. Die Quelle
wird dabei nicht erneut gelesen und ein bereits übertragener Rahmen
wird nicht nochmals eingespeist. Erst der tatsächliche RX-Ergebniscode
und das über Guest-Remote-DMA gelesene Header-, Daten- und FCS-Feld
belegen den vollständigen lokalen Erfolg.

```mermaid
flowchart LR
  A["Gast TX-SRAM"] --> B["RTL: Snapshot"] --> C["C: kontrollierter Frame-Dienst"]
  C --> D["Offline-Einrahmen-Warteschlange"] --> E["C: RX-Frame-Dienst"]
  E --> F["RTL: RX-Ring und FCS"] --> G["Gast Remote-DMA und IRQ"]
```

Der Ein-Rahmen-Loopback überprüft den vollständigen NE2000-Pfad
unabhängig von ETH0. Das wortweise Diagnoseprotokoll ist noch kein
Nachweis der physischen Übertragungsrate; ein optimierter FIFO-/Blockpfad,
die nachweisbar abgeschirmte HPS-Verbindung und CDC-Timing bleiben offen.

Nachweis: 6.781.012 Prüfungen am tatsächlichen logischen Drei-Takt-NIC,
einschließlich maximaler 1514-Byte-Rahmen, unveränderlicher TX-Snapshots,
exakter RX-SRAM-Daten, FCS und IRQ. Alle fünf C-Produktionsmodule wurden
für ARMv7/Cortex-A9 Hard-Float übersetzt; sechs statische Testprogramme
liefen unter QEMU mit identischen Prüfzahlen wie unter x86-64.
Das ersetzt keinen HPS-Kernel- oder physischen Schnittstellentest.

Ein abgelehnter RX-Deskriptor erfindet kein RX-Ergebnis. Eine abgelehnte
TX-Abfrage hat keine Ansicht übernommen. Die Lane-, Frame- und
Offline-Loop-C-Module verwenden feste Puffer und begrenzte Zustandsfolgen.
Der Scheduler liefert die extern verwaltete Session.

#### Ethernet: getaggter Zugang zum gewöhnlichen HPS-Paketdienst

Ein HPS-Dienst kann während des Betriebs ersetzt oder zurückgesetzt
werden. Deshalb genügt es nicht, eine relative Busadresse zu kennen.
Das neue optionale Zugangsgatter prüft für **jede** gewöhnliche
Paket-Anfrage sowie unabhängig für jeden Antwortleser drei volle
64-Bit-Kennungen: Boot-Lebensdauer, Dienst-Lease und freigegebene
NIC-Session. Diese Kennungen werden vom späteren vertrauenswürdigen
HPS-Anbieter geliefert, nicht aus einem Ethernet-Paket. Er darf die
Kennungen nicht unbefugten Schreibern überlassen. Die Vergleiche
allein sind keine Authentifizierung.

```mermaid
flowchart TD
  A["Vertraute h_clk-Identität: drei 64-Bit-Felder"] --> B["Stabil, freigegeben, nicht gesperrt?"]
  C["Getaggte Anfrage"] --> D{"Alle Tags exakt?"}
  B --> D
  D -->|Ja, frei| E["Realer relativer Paketadapter"]
  D -->|Nein| F["Keine Weitergabe"]
  E --> G["Gehaltene Antwort mit Besitzer"]
  H["Separat getaggter Leser"] --> I{"Besitzer und aktuelle Tags exakt?"}
  G --> I
  I -->|Ja| J["Antwort lesen und einmal quittieren"]
  I -->|Nein| K["Antwort verborgen; nicht konsumieren"]
```

Das Gatter maskiert einen zurückgenommenen Zugang sofort. Beim nächsten
Takt wird nur die lokale Busstufe verworfen, nicht ein womöglich schon
angenommener NE2000-Auftrag. Ein beobachteter Widerruf erfordert bei
unveränderter Boot-Lebensdauer einen streng größeren Lease und keine
zurückgesetzte Session. Das Gatter ist optional; die bisherigen Profile
bleiben unverändert. Die generic Synthese meldet für das Gatter 579
Registerbits; im realen flach dargestellten NIC-Aufbau bleiben die vier
Paket-SRAMs und alle bisherigen kleinen Registerarray-Speicher exakt
erhalten. Diese Zahlen sind keine Cyclone-V-Fit- oder Timing-Freigabe.

#### Ethernet: Kontrolle jedes einzelnen Buswortes auf C-Seite

Die C-Routine `atlas_ne2000_bus_guard.c` kontrolliert die unabhängige
Berechtigungsbeobachtung vor und nach jedem einzelnen relativen
Wortzugriff. Der darunterliegende Anbieter muss beim tatsächlichen
Handshake die erwarteten Tags binden. Vor dem Zugriff entdeckter
Berechtigungsverlust bedeutet eine definitive lokale Ablehnung:
es wurde kein Buswort angeboten. Wenn nach einem möglicherweise
wirksamen Zugriff die Beobachtung wechselt, lautet das Ergebnis
ungewiss; selbst ein zurückgegebener erfolgreicher Lesewert wird nicht
freigegeben. Es folgt kein automatischer Wiederholungsversuch.

```mermaid
flowchart TD
  A["Unabhängige Beobachtung vor Wort"] --> B{"Exakte aktive Identität?"}
  B -->|Nein| C["REFUSED: kein Wort angeboten"]
  B -->|Ja| D["Anbieter bindet Tags am Handshake"] --> E["Erneute Beobachtung"]
  E -->|Identität erhalten| F["Tatsächliches Busergebnis"]
  E -->|Verlust oder ungewiss| G["UNCERTAIN; Daten verborgen"]
  G --> H["Kontext gesperrt; keine Wiederholung"]
```

Ein tatsächlich ausgeführter Test am getaggten Drei-Takt-NIC unterbricht
nach einem angenommenen SUBMIT den simulierten Dienst-Lease. Die C-Routine
liefert UNCERTAIN, und der alte Besitzer kann keine weiteren Wörter lesen.
Erst der unabhängig beobachtete neue Lease liest die **wirklich** noch
vorhandene Antwort mit vollständiger Kennung und quittiert exakt diese.
Der Auftrag wird nicht erneut eingereicht. Der Test bestand 8.295
Prüfungen mit 118 kontrollierten Transfers und 240 Beobachtungen. Die
C-Prüfungen liefen auch auf emuliertem ARMv7; der tatsächliche HPS-
Anbieter, elektrische ETH0-Verbindung und die physische Abnahme fehlen.

Der getaggte Maximalrahmentest bestand 6.781.028 Prüfungen einschließlich
der exakten 1514-Byte-RX/TX-Daten und Offline-Rückführung. Das unveränderte
Standardprofil bestand danach 2.280.163 Prüfungen.

#### SDK 0.32: Programmiersprache und gemeinsame App-Engine

Die neuen ASCII-Stringfunktionen UCASE$ und LCASE$ des App-Compilers
sind im [Atlas BASIC – eigenständiges Lehrbuch und Programmierhandbuch](AtlasBASIC-Handbuch.pdf) einschließlich der technischen Prüfergebnisse erklärt.
Die gemeinsame native App-Engine wurde unverändert regressionsgeprüft.

#### Vom Qsys-Quellprofil zur prüfbaren Generierung

Für die endgültige ROM-Bankumschaltung ist die geprüfte Quellstruktur
noch nicht mit einer tatsächlich generierten Platform-Designer-
Schaltung gleichzusetzen. Das separate M10-Quellpaket R2 enthält
deshalb einen PC-seitigen Prüflauf. Nach dem Entpacken kann
`python3 RUN-QSYS.py --generate` die Profilquellen anhand ihrer
SHA256-Werte prüfen, den installierten Qsys-Generator starten und
die erzeugten Artefakte untersuchen. Ohne diesen expliziten Schalter
findet lediglich eine Vorprüfung statt. Mit `--collect-only` werden
bereits erzeugte Ausgaben gesammelt, ohne sie zu überschreiben.

```mermaid
flowchart TD
 A["M10-Quellprofil / SHA256"] --> B["Qsys-Generierung, nur PC"]
 B --> C["Exakte Kopie von SOPCINFO + HDL + Log"]
 C --> D{"Strukturelle Prüfung bestanden?"}
 D -->|Ja| E["Review-ZIP: Quellen geprüft"]
 D -->|Nein| F["Review-ZIP mit Fehlerstatus"]
 E --> G["Spätere unabhängige Hardware-Abnahme"]
```

Das Ergebnis-ZIP enthält ausschließlich die zugehörigen
Generierungsdateien, den Prüfbericht und SHA256-Hashes. Weder ein
erfolgreicher struktureller Test noch ein synthetischer
Testgenerator erzeugen eine physische Freigabe. Die tatsächliche
Vendor-Generierung, AXI-Avalon-Abschlusssemantik, Drain-Verhalten,
Pin-/CDC-/TimeQuest-Nachweis und der vollständige DE10-Nano-Test
bleiben eigenständige Schritte. Kein FPGA muss für die reine
Quellgenerierung angeschlossen sein. Synthetische Erfolgs- und
Fehlerfälle sowie die unveränderte portable Strukturprüfung
wurden ausgeführt.

#### Ethernet: Lease-Zähler als Teil der Hardware

Ein wechselnder HPS-Prozess soll die Nummer seiner exklusiven
Paketdienst-Freigabe nicht selbst bestimmen. Der neue optionale
`atlas_ne2000_service_authority.sv` speichert daher das zuletzt
vergebene 64-Bit-Lease innerhalb einer koordinierten Boot-Lebensdauer
im FPGA. Der noch unabhängig bereitzustellende Supervisor liefert
die akzeptierte NIC-Session und die Boot-Kennung. Eine vollständig
übereinstimmende Freigabeanforderung wird nur nach einer zuvor
beobachteten Takt mit inaktiver Anforderung angenommen und erhöht
den Zähler um eins. Auch ein sofort widerrufener Lease ist verbraucht;
ein Überlauf darf niemals auf null zurückspringen.

```mermaid
flowchart TD
 A["Vertrauenswürdige Boot-/Session-Kennung"] --> B["Exakter Grant: Lease + 1"]
 B --> C["Sperrtakt, dann aktive Lease"]
 C -->|"Widerruf oder Session-Wechsel"| D["Gesperrt / Zähler behalten"]
 D --> B
```

Der Freigabeautomat besitzt drei funktionale Phasen: geschlossen,
Einschwingen und aktiv. Im geschlossenen Zustand darf ein
unerwartetes Anforderungssignal keine spätere Freigabe auslösen.
Eine Änderung oder der Entzug der Session maskiert den Paketadapter
unmittelbar; am nächsten Takt wird der lokale Besitz gelöscht.
Bereits angenommene NIC-Aufträge bleiben getrennt gespeichert. Die
Quelle der Boot- und Session-Kennungen muss später in einer
physisch geschützten HPS-Verbindung nachgewiesen werden; ein Tag
ist keine Authentifizierung.

Der gerichtete Test am tatsächlichen Paketadapter bestand 223
Prüfungen; 13 absichtlich fehlerhafte Varianten wurden erkannt.
Ein unabhängiges Zufallsmodell prüfte 24.000 Beobachtungen in
6.000 Takten. Die generische Synthese ergänzt 325 Registerbits,
ohne die vier Paket-SRAMs zu verändern. Der portable C-Dienst
beobachtete am tatsächlichen logischen Drei-Takt-NIC einen echten
Lease-Wechsel von 1 auf 2; 8.297 Prüfungen, einschließlich der
exakten übernommenen Antwort und einmaligen Quittierung, bestanden.
Der erweiterte Lasttest bestand 6.781.028 Prüfungen einschließlich
maximaler Ethernet-Rahmen und exakter Offline-Rückführung. Keine
elektrische oder physische Freigabe.

#### Ethernet: zusammenhängende Lease-Beobachtung und ihre Kosten

Eine 32-Bit-Busschnittstelle benötigt sechs Wörter, um die drei
64-Bit-Kennungen Boot, Lease und Session zu lesen. Würde der
HPS-Treiber diese Felder unmittelbar nacheinander aus veränderlichen
Registern lesen, könnte er bei einem Dienstwechsel eine scheinbare,
aber nie existierende Kombination erhalten. Der neue separate,
relative Beobachtungsport `atlas_ne2000_authority_view.sv` speichert
deshalb alle drei Kennungen bei einer einzigen akzeptierten
CAPTURE-Anweisung in einem gemeinsamen Register. Das ist keine neue
Freigabe.

```mermaid
flowchart TD
 A["CAPTURE: 3 × 64 Bit atomar"] --> B["Sechs gehaltene 32-Bit-Wörter"]
 B --> C["RELEASE liefert abschließenden Status"]
 C --> D{"Noch kohärent und autorisiert?"}
 D -->|Ja| E["Exakte Kennung an C-Guard"]
 D -->|Nein| F["Daten verwerfen"]
```

Ändert sich einer der Quellwerte oder die Autorisierung, wird der
Snapshot ungültig. Auch die Rückkehr zum alten Wert macht ihn nicht
wieder gültig. Der C-Beobachter prüft den Abschlussstatus der
RELEASE-Anweisung, bevor er irgendein Identitätswort freigibt.
Eine unklare Busantwort sperrt den betreffenden Beobachter-Kontext.
Der eigentliche Paket-Zugang prüft die Kennung weiterhin an jeder
angenommenen Anfrage und Antwort. Der neue Beobachtungsport liegt
außerhalb des gewöhnlichen Gast- und Paket-Adressraums.

Der tatsächliche logische Test deckte aber ein Zeitproblem auf:
Wird vor und nach jedem einzelnen Paketwort die gesamte Beobachtung
durchlaufen, erreicht der Quellen-Watchdog schon vor dem ersten
Byte des 60-Byte-Rahmens die bisherige Diagnosegrenze von 16.384
NIC-Takten. Resultat 10 (Quellen-Timeout) wird korrekt und genau
einmal abgeschlossen; kein RX-Rahmen und kein Empfangs-IRQ werden
erfunden. Der Test misst die logische Schnittstelle, nicht die
reale HPS- oder ETH0-Übertragungsrate. Eine spätere Block-/FIFO-
Übertragung muss die Zahl der Worttransaktionen erheblich senken,
ohne die exakte Besitzprüfung und Widerrufssperre aufzugeben.

238 Prüfungen mit dem realen Lease-Zähler, 12 erkannte RTL-Mutanten,
770 portable C-Prüfungen (auch ARMv7 unter QEMU) und der tatsächliche
Drei-Takt-NIC-Test belegen die kohärente Beobachtung. Die generische
Synthese benötigt 229 zusätzliche Registerbits und keine weiteren
Paket-SRAMs. Eine separate physische Abnahme bleibt notwendig.

#### Ethernet: ein Lease, ein gehaltenes Beobachtungsfenster

Die hohe Wortzahl hat eine einfache, aber sicherheitsrelevante
Ursache: Beide Beobachtungen je Paketwort lesen die bereits
gehaltenen sechs Identitätswörter immer wieder. Der neue portable
Lease-Monitor übernimmt die kohärente Identität einmal zu Beginn
und hält den Snapshot für genau einen Lease. Danach liest er bei
jeder angeforderten Beobachtung ein einziges tatsächliches
Statuswort. Nur solange der Snapshot weiterhin den Zustand
PRESENT und AUTHORIZED meldet, liefert er die gespeicherte Kennung.
INVALID beendet die Freigabe endgültig; die anschließende
explizite RELEASE-Anweisung darf nicht mit einem automatischen
Wiederholungsversuch verwechselt werden. Der davon unabhängige
Paketadapter prüft weiterhin beide vollständigen Tags am jeweiligen
Handshake.

Im diagnostischen Vergleich benötigte der Pfad mit stets neuen
Snapshots 98.738 NIC-Takte maximale Quellen-Inaktivität. Mit dem
gehaltenen Statusfenster sank dieser Wert auf 15.589 Takte.
Der echte 60-Byte-Rahmen bestand nun bei unveränderter Testgrenze
von 16.384 Takten; Header, Paketdaten, FCS und Empfangs-IRQ waren
exakt. Gegenüber rund 531.405 Beobachtungsworten im Rahmenpfad
des vollständigen Snapshot-Experiments genügen 59.054, also etwa
ein Neuntel. Auch ein 60-Byte-TX-Rahmen konnte über denselben
Lease-Monitor exakt aus dem unveränderlichen Snapshot übernommen
und lokal mit PTX abgeschlossen werden. Der kombinierte
RX-/TX-Test bestand 1.748.311 Prüfungen. Diese Bedingungen sind rein logisch: Der tatsächliche
Default von 4.096 Takten wurde in einer getrennten Diagnose ebenfalls
geprüft: weiterhin korrektes TIMEOUT ohne Rahmenübernahme.
Die physische HPS-/ETH0-Datenrate ist noch nicht qualifiziert. Der nächste sinnvolle Schritt bleibt eine
sicher gebundene Blockübertragung, nicht das pauschale Verlängern
des Watchdogs.

#### Ethernet: ein Rahmen als Folge von 32-Bit-Wörtern

Der neue optionale Modulbaustein
`atlas_ne2000_bulk_rx_stage.sv` erprobt die nächste
Transportstufe. Statt jedes einzelne Paketbyte über viele
Wortoperationen zu übertragen, kann ein vollständiger Rahmen
zunächst in einem lokalen FPGA-Puffer abgelegt werden. Ein
Ethernet-Rahmen von 1514 Bytes benötigt dafür 379 kleine
32-Bit-Wörter; im letzten Wort sind nur die ersten zwei Bytes
gültig. Der Upload muss lückenlos und in der richtigen Reihenfolge
erfolgen. Erst nach allen gültigen Worten macht SEAL die lokale
Kopie unveränderlich. Beim Widerruf kann dieser noch nicht
übergebene Puffer verworfen werden.

Dies ist noch keine echte NIC-Rahmenübernahme. Der davon getrennte
Eigentums- und Übergabeautomat zur tatsächlichen NIC muss danach
sicherstellen, dass ein bereits angenommener Rahmen niemals einfach
vergessen oder erneut eingereicht wird. 3.432 gerichtete Prüfungen
und elf absichtlich fehlerhafte Varianten kontrollierten die lokale
Pufferlogik. Ein unabhängiges getaktetes RAM-Leseregister führte in
der generischen Synthese zu einem 379×32-Speicher mit einem
getakteten Lese- und einem getakteten Schreibport. Tatsächlicher
Durchsatz und physischer Fit sind weiterhin offen.

#### Vom versiegelten Wortpuffer zur tatsächlichen NIC

`atlas_ne2000_bulk_rx_handoff.sv` verbindet den lokalen
32-Bit-Puffer mit dem unveränderten RX-Wächtermodul und
der tatsächlichen NE2000-Logik. Das funktioniert in einer
optionalen, vollständig synchronen RX-only-Schaltung. Der
Gast sieht weiterhin dieselben Register und denselben Ring.

```mermaid
flowchart TD
 A["Upload, SEAL und STATUS-Prüfung"] --> B["RX-Guard: BEGIN"]
 B --> C["Wort lesen und bis zu vier Bytes senden"]
 C -->|"Weitere Wörter"| C
 C -->|"Letztes Byte"| D["COMMIT an denselben Guard"]
 D --> E["NIC: Ringdaten, FCS, IRQ"]
 E --> F["Echten Terminalstatus quittieren und Puffer freigeben"]
```

Der lokale Automat akzeptiert keine konkurrierende
Pufferoperation, solange er den Rahmen abarbeitet. Die
Längenprüfung muss vor BEGIN erfolgen. Ein lokaler Fehler
wird ausdrücklich von einer echten NIC-Rückmeldung
unterschieden. Beim Verlust der Lease-Kennung wird auch
die tatsächliche Sitzung gesperrt: Vor COMMIT können
private Daten verfallen. Nach angenommener Schreiboperation
darf der lokale Puffer zwar verschwinden, nicht aber der
eigentliche Schreibauftrag. Der NIC-Wächter wartet auf
dessen Abschluss; ein neuer Besitzer darf ihn nicht
übernehmen oder erneut abspielen.

Im Test wurden 60, 61, 63 und 1514 Bytes einschließlich
unabhängig berechneter FCS und Ringumlauf geprüft.
177.375 Einzelprüfungen, sechs vollständige SRAM-Lesevergleiche
und 16 absichtlich fehlerhafte Varianten waren erfolgreich.
Bei gleichzeitigem Gast-DMA wurde der echte Claim-Timeout ohne
Empfangs-IRQ und mit unverändertem Ringinhalt beobachtet.
Der längste Abstand zwischen akzeptierten Quellbytes
betrug drei lokale Takte; der bisherige 4096-Takte-Watchdog
blieb unverändert. Die längste gemessene Verarbeitung bis
zur Terminalmeldung dauerte 9877 Takte einschließlich
des Ring-Schreibers. Bei angenommenen 50 MHz wären das
197,54 µs zusätzlich zum Upload; das ist keine gemessene
Ethernet-Datenrate. Der kombinierte TX/RX-Betrieb,
Taktübergänge und reale HPS-Anbindung stehen noch aus.

#### Empfang und Versand mit demselben Paket-SRAM

Die Option `ENABLE_TX` des Bulk-RX-Moduls schaltet auf den
bereits vorhandenen vollständigen NE2000-Hostpfad um. Sie
verwendet denselben lokalen Empfangsautomaten und dieselbe
einzige Registerbank. Zwei 8192×8-Speicher bilden gemeinsam
den 16-KiB-Paketspeicher; die beiden privaten 1514×8-Stufen
für Empfang und Versand bleiben unverändert. Neu hinzugekommen
war nur der 379×32-Wortpuffer aus dem vorherigen Abschnitt.

```mermaid
flowchart TD
 RX["Versiegelter RX-Wortpuffer"] --> RG["RX-Wächter"]
 TX["TX-Snapshot-Reader"] --> TG["TX-Wächter"]
 RG --> AR["Gemeinsamer SRAM-Arbiter"]
 TG --> AR
 AR --> RAM["16 KiB Paket-SRAM"]
 AR --> IRQ["Gast-Register: PRX / PTX"]
```

Der Arbiter verhindert gleichzeitig schreibende Besitzer.
Ein Empfangsrahmen kann aber schon privat eingelesen werden,
während ein Sendepaket aus dem gemeinsam genutzten RAM in
seinen Snapshot kopiert wird. Die abgeschlossene TX-Kopie
bleibt unverändert, auch wenn der Gast ihren ursprünglichen
Speicherbereich überschreibt. Beim Widerruf müssen beide
realen Besitzer unabhängig abgewickelt werden. Ein neuer
Leser muss Lebenszeit, Lease, Sitzung und erforderlichenfalls
Paket-Ticket exakt nachweisen. Eine alte, weiter anliegende
Ready-Leitung darf kein Byte aus der neuen Sitzung konsumieren.

Im logischen Versuch wurden 59 Empfangsbytes tatsächlich
während des TX-Kopiervorgangs angenommen. Der TX-Abschluss
musste umgekehrt 327 Takte auf den realen RX-Schreiber warten.
Sogar der RX-Terminal-ACK und der TX-Abschluss auf derselben
Taktflanke wurden geprüft. 287.202 Prüfungen und zehn
vollständige SRAM-Vergleiche bestanden; 1.634 TX-Bytes wurden
exakt gelesen. Die beiden bisherigen Claim-Budgets blieben
unverändert: 4.096 Takte für den reinen RX-Test, 8.192 für
die kombinierte Logik. Der eigentliche Quellen-Watchdog
bleibt in beiden Fällen bei 4.096 Takten. Die Wortübertragung
in TX-Richtung und der geschützte Übergang zum HPS stehen
noch aus. Es handelt sich nicht um eine Messung am Ethernet-Port.

#### Vier Sendebytes bilden ein gehaltenes Wort

Für die TX-Richtung muss nicht ein weiterer vollständiger
Paketpuffer gebaut werden. Die bestehende unveränderliche
Sendekopie reicht aus. `atlas_ne2000_bulk_tx_word.sv` liest
daraus nacheinander bis zu vier Bytes und hält sie in einem
32-Bit-Register. Das kleine Wortformat erleichtert später die
Übertragung über einen breiteren Host-Bus: Aus 1514 Bytes
werden 379 Wörter, wobei im letzten Wort zwei Bytes gültig
sind. Nicht verwendete hohe Bits werden mit Null gefüllt.

```mermaid
flowchart TD
 A["Echter TX-Snapshot mit Ticket"] --> B["Nächstes Byte mit Index lesen"]
 B --> C["Bis zu vier Bytes in Wortregister packen"]
 C -->|"Noch nicht vollständig"| B
 C --> D["Gehaltenes Wort und Byte-Maske"]
 D -->|"Leser quittiert; weitere Wörter"| B
 D -->|"Letztes Wort quittiert"| E["Explizit RELEASE, dann COMPLETE"]
```

Der Empfänger darf eine neue Wortanforderung erst nach
Quittierung der vorherigen stellen. Auch die beiden letzten
Operationen sind getrennt: RELEASE gibt die unveränderliche
Kopie frei; COMPLETE meldet das vom eigentlichen Sender
ermittelte Ergebnis. Eine fehlende oder falsche Byteantwort
erzeugt keinen erfundenen Abschluss. Beim Widerruf kann
der private Wortinhalt verschwinden, während der tatsächliche
TX-Besitzer bis zur ausdrücklich bestätigten Freigabe wartet.

Die erste gemeinsame generische Synthese fand eine
kombinatorische Rückkopplung, die in der logischen Simulation
nicht auffiel: Der Abschluss selbst blendet die Snapshot-
Anzeige aus, aus welcher die Abschlussfreigabe abgeleitet
wurde. Das korrigierte Zustandswerk nutzt registrierte
Fortschrittsinformation und die reale Wächterprüfung an der
Annahmeflanke. Die Abnahmekriterien umfassen ausdrücklich
das erneute Einschleusen dieses Fehlers.

109.060 Prüfungen mit dem tatsächlichen gemeinsamen RX/TX-
Pfad ergaben 486 exakte Wörter beziehungsweise 1.938
übergebene Bytes. Eine gesonderte fehlerhafte Byteindex-
Verdrahtung bestand 49.453 Prüfungen: kein falsches Wort,
kein erfundener Abschluss. Die generische Synthese ergab
313 zusätzliche Registerbits und keinen zusätzlichen RAM.
Der physische Bus- und Ethernet-Durchsatz ist daraus noch
nicht ableitbar.

#### Ein Wort über zwei Taktbereiche transportieren

Der Empfangspuffer besitzt zunächst nur eine lokale
Schnittstelle. Für die spätere Verbindung mit dem ARM-Teil
des FPGA muss eine Anforderung vollständig von einem Taktbereich
in den anderen gelangen. `atlas_ne2000_bulk_stage_cdc.sv`
verwendet dafür die bereits geprüfte Toggle-Mailbox.

Das Anforderungsregister mit 315 Bits enthält neben dem Wort
auch die drei vollständigen Besitzerkennungen und Rahmenfelder.
Das Rückgaberegister mit 302 Bits spiegelt diese Kennungen
und den tatsächlichen Status.

```mermaid
flowchart TD
 H["Host: 315-Bit-Launchregister"] -->|"Stabile Daten"| D["NIC-Takt: Capture und lokale Freigabe prüfen"]
 H -->|"Toggle über 2 Flipflops"| D
 D --> S["Privater RX-Wortpuffer"]
 S --> R["302-Bit-Rückgaberegister"]
 R -->|"Stabile Daten und Rückgabe-Toggle"| A["Host: Echo und Leser prüfen"]
```

Die mehrbitigen Daten werden nicht bitweise synchronisiert.
Ihre Register werden so lange gehalten, bis das Steuer-Toggle
den zweiten Taktbereich erreicht und dieser die vollständige
Nachricht übernommen hat. Beide Taktbereiche prüfen ihre
jeweils lokal bereitgestellte, zusammengehörige Kennung.
Ein zurückkehrendes Ergebnis ist historische Information
über die Annahme der Operation, keine noch gültige
Fernfreigabe. Ein verlorener Besitzer kann den alten Auftrag
nicht durch erneutes Senden einfach wiederholen.

Der Test verband die Mailbox mit dem tatsächlichen privaten
Wortpuffer. In sechs unterschiedlichen Taktverhältnissen
bestanden 19.265 Prüfungen. In jedem Lauf wurden alle
379 Wörter eines 1514-Byte-Rahmens geschrieben und gelesen.
Auch angehaltene Takte, widerrufene Besitzer, verlorene
Rückgaben und ein verfälschtes Echo wurden geprüft. Die
generische Synthese bestätigt die vollständigen Launch-
und Capture-Register, die vier Synchronisierketten sowie
keine weiteren direkten Taktbereichsübergänge. Eine echte
Quartus-Timingprüfung muss später die Laufzeit und den
Versatz der Mehrbit-Bündel gegenüber den Steuerpfaden
nachweisen; digitales RTL allein beweist weder Metastabilität
noch physische Ethernet-Geschwindigkeit.

#### Geprüfter Stopp vor dem tatsächlichen Empfang

Mit der optionalen `atlas_ne2000_bulk_stage_cdc_frontend.sv`
wurde die geschützte Wortstrecke an die echte NE2000-Logik
angeschlossen. Ein bereits im privaten Puffer versiegelter
Rahmen darf erst dann an den NIC übergeben werden, wenn
die Host-Seite keine weiteren Anforderungen mehr annimmt,
ihre letzte Rückgabe verarbeitet hat und dieser Zustand
nachweisbar im NIC-Takt angekommen ist.

```mermaid
flowchart TD
 A["RUN: Host kann Wortpuffer befüllen"] --> B["STOP anfordern"]
 B --> C["Host-Gate schließen, letzte Rückgabe quittieren"]
 C --> D["Fallendes ACK mit 193-Bit-Freigabekennung"]
 D --> E["NIC: Stopp und exakte Kennung prüfen"]
 E --> F["Lokales BEGIN / COMMIT am tatsächlichen RX-Guard"]
```

Der fallende ACK-Übergang überträgt zusätzlich einen
gehaltenen Satz aus drei 64-Bit-Kennungen und einem
Gültigkeitsbit. So ist nachweisbar, mit welchem gesunden
Besitzer die Wortstrecke abgeschlossen wurde. Ein leerer
Empfänger allein reicht nicht: Ein Auftrag kann sich noch
zwischen den beiden synchronisierten Taktflanken befinden.
Beim ersten Test der verschiedenen Taktverhältnisse zeigte
sich zudem, dass die beiden Reset-Freigaben nicht zwangsläufig
auf derselben lokalen Flanke ankommen. Ein gesondert
registriertes Idle-Signal beseitigt diese Verwechslung.

In sechs Taktverhältnissen bestanden 742.038 Prüfungen
und 24 vollständige Vergleiche des Gast-Paketspeichers.
Unter anderem wurde ein maximaler Rahmen mit korrekter
FCS und Ringumlauf aufgenommen. Ein Reset allein der
Wortstrecke ließ einen bereits angenommenen tatsächlichen
RX-Schreibauftrag und einen alten TX-Besitzer bestehen.
Erst deren reale Abwicklung ermöglichte einen neuen
Besitzer. Der RX-Quellen-Watchdog wurde nicht verlängert.

Für die drei Datenbündel (315, 302 und 193 Bit) liegt
ein Timing-Kandidat mit vollständiger Endpunktprüfung
und nur sieben Ausnahmen für erste Synchronisierstufen
vor. Er ist bisher ausschließlich mit nachgebildeten
Timing-Tool-Aufrufen geprüft; Routing, Taktgrenzen,
physische HPS-Adressen und Ethernet-Port bleiben offen.

#### Ein tatsächlicher Start ist nicht dasselbe wie seine Rückmeldung

Die Wortstrecke muss zur gesicherten Übergabe eines Rahmens
angehalten werden. Der Startbefehl und die spätere Rückgabe
benötigen deshalb eine eigene, davon unabhängige Mailbox.
`atlas_ne2000_bulk_launch_cdc.sv` überträgt den Start mit
267 Bits: drei Besitzerkennungen, Rahmen-ID und Länge.
Die 276-Bit-Rückgabe spiegelt diese Felder und ergänzt
den Status und die tatsächliche NIC-Rückmeldung.

```mermaid
flowchart TD
 A["Eigener Startauftrag"] --> B{"Lokaler Start tatsächlich angenommen?"}
 B -->|"Nein"| N["Status 2: nicht angenommen"]
 B -->|"Ja"| W["Auf tatsächlichen Terminalstatus warten"]
 W -->|"Passende Rückmeldung"| T["Status 0: echtes Ergebnis"]
 W -->|"Autorität / Beobachtung verloren"| L["Status 3: angenommen, Ergebnis unbekannt"]
```

Diese Unterscheidung ist entscheidend. Eine verlorene
Rückmeldung bedeutet nicht, dass die Operation nicht
ausgeführt wurde. Der einmal angenommene RX-Schreibauftrag
kann seinen echten Ring-Eintrag bereits abgeschlossen
haben. Deshalb wird der Auftrag niemals automatisch
wiederholt. Ein bestätigter tatsächlicher Abschluss bleibt
auch bei späterem Widerruf eine historische Aussage;
er wird nicht nachträglich in ein anderes Ergebnis
umgedeutet. Ein falsches Rahmen-Ticket darf den echten
Terminalstatus gar nicht quittieren.

Die Verbindung wurde mit der tatsächlichen NE2000-Logik
in sechs unterschiedlichen Taktverhältnissen simuliert:
1.040.733 Prüfungen und 36 vollständige SRAM-Vergleiche
bestanden. Die beiden gesonderten Fehlerläufe erkannten
ein verfälschtes tatsächliches Terminal-Ticket und ein
inkohärentes Rückgabe-Echo. Die generische Synthese
bestätigte die exakten 267/276-Bit-Datenbündel. Die
gemeinsame Zulassung und Entleerung dieser zweiten
Mailbox beim Sitzungswechsel sowie die TX-Wortstrecke
über die Taktgrenze sind weitere Integrationsschritte;
physische HPS- oder ETH0-Messungen liegen nicht vor.

#### Zwei Mailboxen, eine tatsächliche Netzwerkkarte

Der optionale `atlas_ne2000_bulk_rx_remote_frontend.sv`
verbindet nun beide geprüften RX-Teilstrecken. Die eine
Mailbox lädt im Host-Takt den privaten Empfangspuffer.
Die zweite übermittelt den Startauftrag und den tatsächlich
beobachteten Endstatus. Beide benutzen dieselbe autorisierte
Besitzerkennung, besitzen aber unabhängige Handshake-Zustände.

```mermaid
flowchart TD
 H["Host: zwei getrennte Aufträge"] --> S["Staging-Mailbox: Wortpuffer befüllen"]
 H --> C["Start-/Terminal-Mailbox"]
 S --> G["Geprüfter Stopp und tatsächlicher NE2000-Start"]
 C --> G
 G --> O["Neue Sitzung: echte Besitzer und beide Mailboxen entleert, Peer-Bestätigung"]
```

Der lokale Start kann erst nach dem Stopp der Wortstrecke
erfolgen. Die Kontrollstrecke darf dabei weiterlaufen.
Bei einem Besitzerwechsel genügt jedoch nicht der
abgeschlossene Netzwerk-Schreibauftrag: Auch die letzte
echte Rückgabe kann noch ungelesen im Host-Takt warten.
Der neue Besitzer muss warten, bis beide Strecken ihre
Freigabe quittiert haben und die tatsächlichen NIC-Besitzer
abgewickelt sind. Ferner darf eine durch die Mailbox-
Sperre verdeckte Bestätigung nicht mit einer tatsächlich
neu abgegebenen Peer-Bestätigung verwechselt werden.

Sechs unterschiedliche Taktverhältnisse ergaben
1.121.677 Prüfungen und 24 vollständige SRAM-Vergleiche.
Der Test enthielt gleichzeitig einen alten TX-Besitzer
und eine ungelesene gültige RX-Rückgabe. Nach dem
ausdrücklichen TX-Abbruch blockierte allein die
ungelesene Rückgabe weiterhin die neue Sitzung.
Auch ein angehaltener Host-Takt bei Transportreset
konnte keinen alten RX-Schreibauftrag löschen.

Der separate Timing-Kandidat fasst die fünf Datenbündel
mit insgesamt 1.353 Bits und 14 erste Synchronisierungs-
stufen zusammen. Die Prüfung mit nachgebildeten
Timing-Tool-Aufrufen lehnt falsche Endpunkte und Takte
vor jeder Ausnahme ab. Die echte FPGA- und
Ethernet-Abnahme steht aus; die 32-Bit-TX-Wortstrecke
bleibt zunächst im NIC-Taktbereich.

#### Vom tatsächlichen TX-Wort zur Host-Rückgabe

`atlas_ne2000_bulk_tx_cdc.sv` bildet die dritte optionale
Taktgrenzstrecke. Sie überträgt keinen vollständigen
zusätzlichen Paketpuffer, sondern einzelne kontrollierte
Aufträge und Antworten.

```mermaid
flowchart TD
 H["Host: Anfrage und Ticket"] --> M["268-Bit-Auftragsbündel"]
 M --> W["Lokaler Wortpacker: tatsächliches Wort"]
 W --> C["Wort nehmen, freigeben, abschließen"]
 C --> R["386-Bit-Rückgabe mit Auftrags-Echo"]
 R --> H
```

| Op | Bedeutung |
|---:|---|
| 0 | Nächstes Wort lesen: Ticket und Index prüfen |
| 1 | Tatsächlichen Snapshot freigeben |
| 2 | Tatsächlichen TX-Auftrag abschließen |
| 3 | Nur Descriptor und Bereitschaft abfragen |

Ein erfolgreich gelesenes Wort enthält bis zu vier
Little-Endian-Bytes. Bei 61 Bytes gibt es 16 Wörter; das
letzte enthält genau ein gültiges Byte (Maske 0001).
Der Packer prüft das gehaltene Ticket und den Index,
die Taktgrenzstrecke kontrolliert zusätzlich die
erwartete Restmaske und das Ende-Signal.

Status 0 ist eine tatsächlich beobachtete Antwort, Status 1
eine lokale Ablehnung, Status 2 keine Annahme. Status 3
bedeutet, dass bereits angenommene Arbeit nicht mehr
sicher beobachtet werden kann; eine neue Anfrage darf
sie nicht als automatische Wiederholung ausführen.
Vor dem Mailbox-Start verlorene Leseautorität führt zur
Maskierung des Datenworts. Ein real angenommener
Freigabe- oder Abschlussauftrag bleibt historisch wahr,
auch wenn die Autorisierung danach erlischt. Ein
Transportreset darf den eigentlichen NIC-Besitzer nicht
löschen.

Sechs Taktverhältnisse ergaben 766.608 Prüfungen,
24 vollständige SRAM-Vergleiche und 11.628 geprüfte
Nutzdatenbytes. Der simulierte tatsächliche RX-Schreiber
verzögerte den TX-Abschluss um 316–324 NIC-Takte.
Die generische Synthese ergab 2.003 Flipflop-Bits ohne
zusätzlichen RAM. Die gemeinsame Lebenszyklusprüfung
aller drei Mailboxen sowie die reale FPGA- und
ETH0-Abnahme bleiben noch offen.

#### Drei unabhängige Strecken für dieselbe Netzwerkkarte

Der optionale `atlas_ne2000_bulk_remote_frontend.sv`
verbindet die drei Mailboxen mit einem einzigen NE2000-Kern
und unveränderten Speichern. Host-Aufträge laufen parallel;
der Kern entscheidet im lokalen Takt über deren Annahme.

```mermaid
flowchart TD
 H["Host: drei Auftragstypen"] --> S["RX-Puffer"]
 H --> R["RX-Start und Ende"]
 H --> T["TX-Wort und Ende"]
 S --> N["Ein NE2000-Kern"]
 R --> N
 T --> N
 N --> P["Neue Sitzung: alle drei Strecken und Kern leer"]
```

Stopp und Entleerung sind nicht dasselbe wie ein Reset.
Ein gestoppter Host kann noch eine gültige, bisher
ungelesene TX-Abschlussantwort besitzen, obwohl die
Netzwerkkarte ihren Sendeauftrag bereits erledigt hat.
Selbst dann blockiert diese dritte Mailbox eine neue
Sitzung. Erst das Entleeren aller drei Strecken und der
tatsächlichen Besitzer sowie eine wirklich erneuerte
Peer-Bestätigung erlauben einen neuen Besitzer.

In sechs Taktverhältnissen bestanden 2.628.473
Prüfungen und 42 vollständige SRAM-Vergleiche.
TX und RX-Pufferaufträge waren gleichzeitig unterwegs;
der tatsächliche RX-Schreiber verzögerte den
Sendeabschluss, ohne ein falsches Ergebnis auszulösen.
Die generische Synthese ergab 8.133 Flipflop-Bits bei
unveränderten Speichern. Der Timing-Kandidat benennt
21 erste Synchronisierungsstufen und sieben vollständige
Datenbündel (insgesamt 2.007 Bits). Erst die echte
Platzierung und Leitungsführung im FPGA kann die
physischen Laufzeitbedingungen nachweisen.
Noch nicht freigegeben sind die produktive
Berechtigungsverwaltung, HPS-Ethernet und das Board.

#### Berechtigung vor Auftrag: Vorbereiten, bestätigen, freigeben

Eine Sitzung darf nicht allein durch einen Zahlenwert auf
einem Bus entstehen. Die optionale Schaltung
`atlas_ne2000_grant_handoff.sv` verwendet eine separate,
vertrauenswürdige Strecke für drei 64-Bit-Felder:
Boot-Lebensdauer, fortlaufende Lease und Sitzungsnummer.

```mermaid
flowchart TD
 H["Host: 192-Bit-Datensatz"] --> D["NIC: vorbereiten und Echo"]
 D --> C{"Echo gültig?"}
 C -->|Ja| Q["Commit, Ruhe, frischer Peer"]
 C -->|Nein| X["Zurückziehen"]
 Q --> A["Lokale Freigabe"]
```

Die lokale Lease-Vergabe und die Taktgrenze sind zwei
unterschiedliche Aufgaben. Die Vergabe verwaltet einen
monoton steigenden Zähler, während die Mailbox den
zusammenhängenden Datensatz überträgt. Erst nach
passendem zurückgelesenen Echo darf der Host den
Commit senden. Die NIC-Seite prüft zudem ihre eigene
Ruhe und eine wirklich erneuerte Peer-Bestätigung.
Schon ein vorbereiteter, später zurückgezogener Auftrag
verbraucht seine Lease. Ein reiner Transportreset
setzt den Zähler nicht zurück.

Ein noch berechtigter alter Leser kann eine echte
historische Antwort sehen, ohne einen neuen Auftrag
auslösen zu dürfen. Der lokale Widerruf wirkt unmittelbar
im jeweiligen Taktbereich; die Gegenseite beobachtet
ihn erst nach der Synchronisierung. Das ist keine
gleichzeitige globale Abschaltung.

Die isolierte Schaltung wurde mit der tatsächlichen
Lease-Vergabe in sechs Taktverhältnissen simuliert:
6.497 Prüfungen, 24 tatsächlich freigegebene Leases
und drei gezielt verfälschte Datensätze. 19 funktionale
und sechs strukturelle Fehler wurden erkannt.
Die generische Synthese ergab 930 Flipflop-Bits
und zwei Datenbündel zu je 192 Bits. Die Anbindung an
den tatsächlichen dreispurigen Netzwerkkern, die
physische Berechtigungsquelle und FPGA-Abnahme
bleiben gesonderte Schritte.

#### Eine freigegebene Sitzung für alle drei Transportwege

Die optionale Baugruppe `atlas_ne2000_authorized_remote_frontend.sv`
verbindet nun die echte lokale Lease-Vergabe, die eben erklärte
Grant-Mailbox und genau einen vorhandenen NE2000-Kern. Die drei
Transportwege übertragen gewöhnliche Netzwerkkarten-Aufträge,
die Grant-Mailbox dagegen nur die zusammengehörige Berechtigung.

```mermaid
flowchart TD
 A["Host: lokale Lease-Vergabe"] --> G["Grant: 192 Bit hin und zurück"]
 G --> B["NIC: lokale Freigabe"]
 G --> H["Host: neuer Auftrag erlaubt"]
 G --> L["Host: alter Leser erlaubt"]
 H --> X["RX-Puffer, RX-Steuerung, TX"]
 X --> N["Ein NE2000-Kern"]
 B --> N
 N --> L
 N --> Q["Alle Besitzer und drei Strecken entleert"]
 Q --> B
```

Ein Host-Auftrag wird übertragen, wenn am Taktwechsel
`valid` (Sender bietet Daten an) und `ready` (Empfänger
nimmt an) aktiv sind. Ohne Freigabe sperrt der Wrapper
an allen drei Strecken beide Signale. Ein noch berechtigter
alter Leser behält seine exakte Zugangskennung für
bereits entstandene Antworten, nicht für neue Aufträge.

Die NIC-Sperre wirkt lokal sofort; der Host sieht den
Widerruf nach Synchronisierung. Neue Freigaben erfordern
alle entleerten RX-/TX-Besitzer und Transportstrecken.
Zwei eigenständige Peer-Bestätigungen schützen Grant und
NIC-Sitzungsöffnung; eine Verknüpfung mit dem Freigabebit
darf keine neue Bestätigung vortäuschen.

Im Test laufen TX-Wörter und RX-Pufferdaten parallel.
Zwei bereits erzeugte Antworten bleiben beim Widerruf
zunächst lesbar, während der neue Auftrag abgewiesen
wird. Ein alter TX-Besitzer muss ausdrücklich durch
die lokale Aufsicht abgebrochen werden. Der
Transportreset löscht nicht den tatsächlichen RX-Schreiber
oder die fortlaufenden Leases, selbst wenn der Host-Takt
vorübergehend stillsteht.

Die sechs Taktverhältnisse bestanden zusammen 105.190
Prüfungen; 13 absichtlich eingebaute funktionale und drei
strukturelle Defekte wurden erkannt. Die generische
Synthese ergab 9.388 Flipflop-Bits, unveränderte
Speicher und exakt 2.391 gebündelte Datenbits sowie
28 Synchronisierungsketten. Das beweist die geprüfte
digitale Verschaltung, nicht die physische
Signalzuverlässigkeit. Die vollständige TimeQuest-
Endpunktprüfung, vertrauenswürdige Berechtigungsquelle
auf dem Board und produktive Anbindung an HPS/ETH0
sind weiterhin offen.

#### Ein gemeinsamer Timing-Plan statt zwei Teilerfolge

Bei einer Taktüberschreitung reicht es nicht aus, die
funktionale RTL-Simulation zu bestehen. Das Werkzeug,
das die physisch platzierten Leitungen nachrechnet,
muss wissen, welche Signalwege wirklich zwischen den
beiden unabhängigen Takten liegen. Eine falsche
Ausnahme könnte ein echtes Timing-Problem verdecken.

Die drei gewöhnlichen Netzwerkkarten-Strecken und ihr
Grant-Transport besitzen zusammen 28 Ein-Bit-
Synchronisierungen und neun Datenbänke mit 2.391 Bits.
Außerdem gibt es 20 zweistufige lokale Reset-Freigaben.
Der Timing-Kandidat
`atlas_ne2000_authorized_candidate.tcl` prüft nun
beide Teilpläne vollständig, bevor er auch nur eine
Ausnahme an das Timing-Werkzeug ausgibt.

```mermaid
flowchart TD
 A["Beide Pläne: Transport und Grant"] --> P{"Namen, Bits, Takte korrekt?"}
 P -->|Nein| F["Abbruch"]
 P -->|Ja| C["28 erste Stufen, neun Datenbudgets"]
```

Die zweite Stufe eines Synchronisators bleibt
normal zeitlich geprüft. Die zusammengehörigen
Datenleitungen werden nicht als pauschaler False Path
ausgenommen: Ihre maximale Laufzeit und ihre
Laufzeitunterschiede erhalten ein Budget, das vom
Empfängertakt abhängt. Der physische Beleg verlangt
zusätzlich eine Prüfung der tatsächlich gerouteten
Wege, der Taktunsicherheit und der Reset-Zeitabstände.

Der simulierte Tcl-Selektor prüfte 97 Fälle über acht
Timing-Profile; 89 fehlerhafte Auswahlfälle mussten
abgewiesen werden. Im neuen kombinierten Profil
waren 19 negative Fälle dabei. Ein erst im letzten
Grant-Bündel entdeckter fehlender Anschluss darf
beispielsweise nicht dazu führen, dass vorher schon
Timing-Ausnahmen gesetzt wurden. Genau dieser Fall
wurde mit null ausgeführten Ausnahmebefehlen geprüft.
Das ist ein reproduzierbarer Test der Kandidatenlogik,
kein Quartus-Fit. Die vollständige physische
Freigabe bleibt offen.

#### Vom C-Programm zu drei Hardwarekanälen

Unser Netzwerktreiber steht vor einer ähnlichen Aufgabe
wie ein Treiber eines historischen Rechners: Er muss
nicht nur ein Paket im Speicher ablegen, sondern auch
wissen, ob das Gerät den Auftrag wirklich angenommen
hat. Ein gelesener Status ist dafür nicht automatisch
eine Bestätigung. Beim Atlas16 benutzen wir drei
getrennte Transportkanäle: Paketaufbau, Ausführung des
Empfangsauftrags und Lesen der Sendedaten.

Ein Ethernet-Rahmen von 63 Bytes verdeutlicht die
Verpackung: 15 volle 32-Bit-Wörter und ein letztes
Wort mit drei gültigen Bytes werden übertragen. Die
Maske des letzten Worts lautet binär 0111, sein
oberstes Byte ist null. Die Netzwerkkarte besitzt
weiterhin nur ihren eigentlichen Paketspeicher.
Der C-Dienst prüft die Maske, die letzte Wortnummer,
die Paketnummer und die vollständige Berechtigung vor
der Quittierung. Ein lokal abgeschlossenes Senden
(PTX) ist kein Beweis, dass eine Nachricht ihren
Empfänger im Netz erreicht hat.

```mermaid
flowchart TD
 A["C-Dienst mit gültigem Besitzer"] --> B["Paketaufbau: BEGIN, WORD, SEAL"]
 B --> S["Aufsicht bestätigt Stage-STOP"]
 S --> C["Tatsächlicher Empfangsauftrag"]
 C --> D["NIC-Ergebnis prüfen und quittieren"]
 A --> E["Sendeauftrag: QUERY, WORD, RELEASE"]
 E --> F["Einmalige Übergabe an Besitzer"]
 F -->|Eindeutiges Ergebnis| G["COMPLETE"]
 F -->|Ungewiss| H["Sperre, kein Wiederholen"]
```

**Übung.** Wie viele 32-Bit-Wörter und welche letzte
Byte-Maske braucht ein maximaler Rahmen von 1.514
Bytes? Die Lösung lautet 379 Wörter und 0011 für
das letzte Wort. Erklären Sie außerdem, weshalb
nach einer verlorenen Bestätigung kein neuer
COMPLETE-Auftrag auf Verdacht gesendet werden darf.

<h4 id="nicht-wiederverwendbare-lebenszeitnummern" style="break-before:page">Nicht wiederverwendbare Lebenszeitnummern</h4>

Was geschieht, wenn der Steuerprozessor neu startet?
Die Karte unterscheidet den Rechnerstart (Lifetime),
den jeweiligen Besitzer (Lease) und die Sitzung.
Alle drei Nummern bestehen aus je 64 Bits. Sie sind
keine Speicheradressen. Die beim Neustart verwendete
Lebenszeitnummer darf nicht wiederverwendet werden,
weil andernfalls eine verspätete Nachricht scheinbar
zu einem neuen Besitzer gehören könnte.

Der neue Linux-Kandidat reserviert einen 64-Bit-Wert
in einer privaten Datei. Er verwendet drei Dateinamen:
eine unveränderliche Sperrdatei, die dauerhaft gültige
Zählerdatei und eine temporäre Datei für den nächsten
Datensatz. Die Sperrdatei verhindert, dass zwei
Prozesse gleichzeitig denselben Zählerwert vergeben.

| Byte-Offset | Breite | Inhalt von lifetime.state |
|---:|---:|---|
| 0 | 4 Byte | Kennung ATNL |
| 4 | 4 Byte | Version 1, drei reservierte Nullbytes |
| 8 | 8 Byte | Letzte reservierte Nummer, Little Endian |
| 16 | 8 Byte | Bitweises Komplement der Nummer |

Beispiel: Ist der letzte Wert 0000000100000004h,
wird zunächst 0000000100000005h reserviert. Sein
Komplement lautet FFFFFFFEFFFFFFFAh und dient der
Fehlererkennung, nicht als kryptografischer Schutz.
Der Wert wird erst nach Rücklesen des neuen,
dauerhaft geschriebenen Datensatzes veröffentlicht.

Zuerst wird die temporäre Datei geschrieben und
synchronisiert (fsync), dann atomar auf den Namen
der Zählerdatei umbenannt. Anschließend wird das
Verzeichnis synchronisiert. Stürzt der Prozess
vor dem Umbenennen ab, bleibt der alte Datensatz
gültig. Stürzt er danach ab, ist möglicherweise eine
Nummer bereits reserviert, ohne dass sie jemals
verwendet wurde. Eine übersprungene Nummer ist
harmlos; eine wiedergenutzte Nummer wäre gefährlich.
Bei Ungewissheit wird deshalb keine Nummer ausgegeben.

Eine wiederhergestellte Sicherung kann trotzdem alte
Nummern enthalten. Ein verlässlicher, an das Board
gebundener und nicht rücksetzbarer Zähler bleibt
Voraussetzung. Ebenso muss der echte Neustart des
Grant-Gegenübers unabhängig vom Neustart des
NIC-Gegenübers nachgewiesen werden. Ein frei gesetztes
Signal könnte diese beiden Nachweise nicht ersetzen.

**Abnahme.** Der C-Dienst und die echte
Netzwerkkartenlogik wurden im Simulator mit sechs
verschiedenen Taktverhältnissen, zwölf Empfangs-
und dreißig Sendeaufträgen geprüft. 1.788.974
RTL-Prüfungen und 167.268 C-Prüfungen liefen durch.
Die sechs Kaltstarts benutzten sechs durch den
Linux-Kandidaten reservierte Lebenszeitnummern.
Alle Daten blieben im Simulator. Die echte
HPS-Anbindung, die unabhängige physische Reset- und
Besitzerprüfung und die Ethernet-Ausgabe am Board
sind noch nicht freigegeben. Weitere Details stehen
in [der technischen Spezifikation](../Spec/atlas_ne2000_bulk_service_v1.md).

<h4 id="atlasdos-metadatenspeicher" style="break-before:page">AtlasDOS: Das Verzeichnis im geschützten Speicher</h4>

Das Dateikommando DIR benötigt nicht den Inhalt einer
Datei. Es benötigt ihren Namen, ihre Größe und
gegebenenfalls weitere Metadaten. Eine 65.537 Byte
große Datei braucht zwei 16-Bit-Wörter: das niedrige
Wort 0001h, das hohe Wort ebenfalls 0001h. Der
vorherige AtlasDOS-Kandidat DOS1b prüfte das gesamte
Verzeichnis nach jedem gefundenen Namen. Für einen
Dateimanager mit bis zu 256 Dateien ist das unnötig
aufwendig, wenn der Datenträger nachweislich
unveränderlich eingebunden bleibt.

DOS1c legt deshalb beim Mounten einen privaten
Metadatensatz pro Datei im externen Speicher ab.
Der aktuelle Kandidat benutzt sechzehn Wörter je
Eintrag. Eine Bank mit 4.096 Wörtern kann genau
256 solcher Einträge speichern. Der bisherige
neun Wörter große Namenscache bleibt unverändert.

| Wort im Satz | Inhalt |
|---:|---|
| 0–8 | Länge und gepackter Name |
| 9–10 | Erster Sektor und Sektoranzahl |
| 11–12 | Dateigröße als niedriges und hohes Wort |
| 13 | Dateiprüfsumme |
| 14–15 | CRC über den Satz, Mount-Lebenszeit und Index |

```mermaid
flowchart TD
 A["Mount: Verzeichnis prüfen, Sätze schreiben"] --> D{"Alles gültig und rückgelesen?"}
 D -->|Nein| E["Mount und Handles sperren"]
 D -->|Ja| F["Mount freigeben"]
 F --> G["Je Treffer: Satz prüfen, Metadaten liefern"]
```

Um Satz 25 zu finden, multipliziert der Rechner
25 mit 16. Das ergibt den Wortoffset 400. In der
Kandidatenbank genügt damit ein Zugriff ab
Fensteradresse 7000h + 0190h = 7190h. Der Index
stammt ausschließlich aus der geprüften Suche;
ein Anwendungsprogramm erhält keine rohe
Sektor- oder Speicheradresse.

Für 24 identische Suchtreffer sank der gemessene
Aufwand im nativen Instruktionsmodell von 3.621.409
auf 370.983 Instruktionen, einschließlich Mount
und Öffnen des Suchhandles von 3.770.231 auf
749.465. Statt fünfzig Verzeichnissektoren werden
nur zwei gelesen. Die eigentliche Datenprüfung
beim Öffnen und Lesen der Datei bleibt eine
eigene Aufgabe. Kein physischer Datenträger
wurde im Test beschrieben.

**Abnahme.** Der echte CPU-Bankadapter bestand 369
Aufrufe im RTL-Test, einschließlich fehlerhafter
Bankantworten und verlorener Mount-Lebenszeit.
Das System liefert keine teilweise Metadatenantwort.
Die Speicherbank und der vierte ROM-Bereich sind
erst geprüfte Kandidaten; die Einbindung in
AtlasOS, der öffentliche Aufruf und der echte
Datenträger werden separat abgenommen.

<h4 id="atlasdos-rom-ruecksprung" style="break-before:page">AtlasDOS: Aufruf zwischen ROM-Bänken</h4>

Die CPU besitzt einen 15-Bit-Programmzähler. Der
Instruktionsspeicher ist in einen gemeinsamen Bereich und
vier umschaltbare Seiten gegliedert. Eine Routine auf Seite 3
kann nicht einfach mit einer beliebigen Rücksprungadresse
auf eine andere Seite zurückkehren: Dieselbe logische Adresse
kann dort eine ganz andere Instruktion enthalten.

DOS1d1 hängt sechs feste Prüfpunkte in den tatsächlichen
Verzeichnisparser der bisherigen Software ein. Nur ein
Prüfstand mit gültiger Test-Lebenszeit darf den privaten
Metadatensatz in Bank 218 aufbauen. Der alte Parser behält
seine Prüfungen und öffentlichen Statuscodes.

```mermaid
flowchart LR
 A["Parser"] --> B["Aufruftor"]
 B --> C["Seite 3"]
 C --> D["Rücktor"]
```

Der gemeinsame Code liest die vorher ausgewählte ROM-Seite,
prüft ihren Wertebereich, speichert D und einen festen
Ereigniscode. Das Tor stellt beim Rückweg die alte Seite
wieder her und vergleicht den rückgelesenen Wert. Erst dann
springt es an die fest zugeordnete Fortsetzungsadresse.
Ein fehlerhafter Rückweg stoppt die Verarbeitung. Der
Timer-Interrupt liegt ebenfalls im gemeinsamen ROM, verändert
keinen der beiden Bankselektoren und bewahrt A, D und PC.

| Privater Status | Bedeutung |
|---|---|
| 0 | Kein verfügbarer Metadatenspeicher |
| 1 | Einträge werden aufgebaut und rückgelesen |
| 2 | Der letzte Verzeichniseintrag und die Prüfsumme sind bestätigt |

Das Öffnen eines neuen Headers, eine gewöhnliche Dateisuche
oder ein Parserfehler verwirft den privaten Status wieder.
Beim Kaltstart bleiben die Test-Lebenszeit und der Cache
deaktiviert. Das normale Dateisystem funktioniert unverändert.

**Abnahme.** 11 Prüfvarianten im tatsächlichen CPU-RTL mit
Instruktionsspeicher und Bankadapter ergaben 2.616.779 Prüfungen
und 11 ausgeführte Timer-Interrupts. Der gemeinsame ROM-Bereich
belegt 23.908 von 24.576 Wörtern. Die vierte Seite benötigt
549 von 8.192 Wörtern. Anwendungsaufrufe und die physische
Datenträgerintegration folgen separat; es handelt sich noch
nicht um ein freigegebenes Boot-ROM.

<h4 id="atlasdos-suchhandle" style="break-before:page">AtlasDOS: Suchhandles und gültige Ergebnisse</h4>

Ein Handle ist eine Nummer, mit der das Betriebssystem
einen privaten, laufenden Vorgang wiederfindet.
Bei einer Dateisuche ist es weder die Dateinummer noch
eine Speicheradresse. AtlasDOS stellt vier unabhängige
Suchplätze bereit, damit etwa ein Dateimanager gleichzeitig eine
zweite Liste aufbauen kann. Jeder Suchplatz besitzt einen
Eigentümer, einen Suchausdruck und die nächste zu prüfende
Position. Die Nummer wird nicht wiederverwendet, solange
dieselbe Systemlebenszeit andauert.

```mermaid
flowchart LR
 A["OPEN"] --> B["STEP"]
 B --> C["CLOSE"]
```

Der geprüfte interne Entwicklungsstand DOS1d2 verwendet
diese vier Operationen. Die öffentliche Schnittstelle
für Anwendungsprogramme ist noch nicht freigegeben.

| Operation | Aufgabe |
|---|---|
| OPEN | Eigentümer und Maske prüfen, Suchhandle erzeugen |
| STEP | Einen Eintrag prüfen, gegebenenfalls Name und Metadaten liefern |
| CLOSE | Genau dieses Suchhandle schließen |
| OWNER_END | Alle Suchhandles eines bestätigten Eigentümers aufheben |

Findet STEP keinen passenden Eintrag, bedeutet dies noch
nicht, dass das Ende erreicht wurde. Der Rückgabestatus
SCAN fordert einen weiteren Schritt an; END bezeichnet
erst das Ende des Verzeichnisses. Ein falscher Eigentümer
darf dagegen auch mit einem gültigen fremden Handle
keine Daten erhalten.

Bei einem Treffer liest der Rechner genau sechzehn Wörter
aus dem geschützten Metadatensatz. Er prüft Index, Namen,
Prüfsumme, Dateigröße und die aktuelle Mount-Lebenszeit.
Das Ergebnis enthält zuerst Daten und **zuletzt** den
Status. Solange dieser null ist, ist die Antwort noch
nicht zur Übernahme bereit. Bei einem Integritätsfehler wird das Ergebnis
gelöscht und das betreffende Mount verworfen. Die
eigentlichen Dateiinhalte sind damit noch nicht gelesen.

**Messung.** Bei 24 gleichen Namen sank die Anzahl der
Instruktionen von 1.011.936 für die bisherige Suche auf
385.642 für OPEN, STEP und END (61,89 % weniger).
Einschließlich Mount wurden 50 statt zwei
Verzeichnissektoren gelesen. Die Messung bezieht sich
auf die verknüpfte native Instruktionssimulation,
nicht auf die Zeit am FPGA. Im CPU-RTL bestanden
420 Suchaufrufe und 30.261.176 Prüfungen einschließlich
450 Timer-Interrupts. Die echte Datenträger- und
Anwendungsfreigabe folgt separat.

<h4 id="atlas-c-division" style="break-before:page">Atlas C: Division ohne zusätzliche Recheneinheit</h4>

Der eigenständige [Atlas-C-Band](AtlasC-Handbuch.pdf) erklärt die
neue Wortdivision des Crosscompilers 0.5. Die Hardware des Atlas16
und die bestehende ATX2-Schnittstelle bleiben dabei unverändert.
Statt einen eigenen Divisionsbefehl zu ergänzen, setzt der Compiler
bestehende Addition, Subtraktion, Vergleich und Sprungbefehle zusammen.

Bei der binären schriftlichen Division wird pro Runde ein Bit aus
dem Dividenden in den Zwischenrest übernommen. Wenn dieser mindestens
so groß ist wie der Divisor, subtrahiert der Rechner den Divisor und
setzt das nächste Quotientenbit. Nach sechzehn Runden steht der
Quotient fest und der Zwischenrest enthält den Rest.

```mermaid
flowchart LR
 A["16-Bit-Dividend"] --> B["Rest verdoppeln und Bit ergänzen"]
 B --> C["Vergleich mit Divisor"]
 C --> D["Subtraktion bei Treffer"]
 D --> E["Quotientenbit"]
 E -->|"16 Runden"| B
 E --> F["Quotient und Rest"]
```

Die Invariante ist wesentlich: Vor einer Runde sind höchstens 15
Eingabebits verarbeitet, daher passt der Zwischenrest samt neuem
Bit in ein 16-Bit-Wort. Die ALU des Hack+ muss nicht erweitert
werden. Vorzeichenlose Vergleiche werden durch Umkehr des obersten
Bits beider Operanden auf den vorhandenen signed Vergleich abgebildet.
Die Wortarithmetik ist auch beim Grenzfall -32768 / -1 definiert.
Ein ausgeführter Nullteiler verwirft das Ergebnis über den vorhandenen
VM-Fehlerpfad, statt eine falsche Zahl zu liefern.

Der genaue Vertrag steht in [Atlas C 0.5](../Spec/atlas_c_05.md).
Die Testanwendung [CDIV.c](../Software/sdk/CDIV.c) teilt 100 durch 7
und gibt Quotient 14 und Rest 2 aus. Das ist eine Softwareerweiterung
für den PC-Compiler und den vorhandenen nativen Emulator; eine
physische FPGA-Freigabe ist damit nicht verbunden.

<h4 id="atlasdos-dateidaten" style="break-before:page">AtlasDOS: Dateiinhalt erst nach Prüfung freigeben</h4>

Die Verzeichnissuche kennt den Namen, die Lage und die Größe einer
Datei. Sie hat damit noch nicht deren Daten gelesen. Ein Datei-Handle
ist eine zeitlich an einen Eigentümer und ein geprüftes Medium
gebundene Nummer, keine RAM-Adresse.

Im isolierten Entwicklungsstand DOS1d3a verarbeitet der native
Dateileser maximal 4096 Bytes. Liegen beispielsweise 513 Bytes vor,
müssen genau zwei Sektoren mit je 512 Bytes gelesen werden. Der zweite
Sektor enthält ein Nutzbyte und 511 Nullbytes. Das letzte Nutzbyte
liegt im niederwertigen Teil eines 16-Bit-Wortes.

```mermaid
flowchart LR
 A["Metadaten"] --> B["Sektor prüfen"]
 B -->|Weitere| B
 B --> C["Gesamtsumme"]
 C --> D["Handle"]
```

Der HAL stellt jeden Sektor in seinem 256-Wort-Puffer bereit. Der
Dateileser übernimmt die Daten in einen separaten Speicherbereich
und vergleicht jedes Wort durch Rücklesen. Erst nach vollständiger
Prüfung veröffentlicht er den Status und das Datei-Handle. Bei
ungerader Größe meldet das letzte Wort nur ein gültiges Byte.

Die 16-Bit-Summe ist keine kryptografische Signatur. Zusätzlich
brauchen wir ein unveränderliches Medium und exklusiven Speicher.
Der [Vertrag DOS1d3a](../Spec/atlas_dos_file_data_v1.md) ist isoliert
mit tatsächlichem HAL, CPU- und Sektortransport-RTL getestet,
nicht mit einer echten SD-Karte. Die Anbindung an die
Verzeichnissuche und der Nachweis der realen Zuständigkeit fehlen;
die öffentliche Schnittstelle ist noch nicht freigegeben.

| Phase beim Beispiel 513 Bytes | Noch zu verarbeitende Nutzbytes | Handle |
|---|---:|---|
| Vor dem ersten Sektor | 513 | gesperrt |
| Nach dem ersten Sektor | 1 | gesperrt |
| Nach dem zweiten Sektor, vor Gesamtprüfung | 0 | gesperrt |
| Nach erfolgreicher Gesamtprüfung | 0 | verfügbar |

**Abnahme.** 32 Fälle auf dem echten CPU- und Sektortransport-RTL
ergaben 1.438.397 Prüfungen. Dazu gehören auch ein abgebrochener
Host-Transfer, ein Zeitüberschreitungsfehler, fehlerhaftes Rücklesen
und eine während des Lesens verlorene Medien-Lebenszeit.

<h4 id="atlasdos-dateihandle-bindung" style="break-before:page">AtlasDOS: Das Suchergebnis wird zum Datei-Handle</h4>

Ein Dateiname alleine genügt nicht. Zu jedem Treffer gehören der
Eigentümer der Suche, dessen Suchhandle und der genaue Eintragsindex.
Der Entwicklungsstand DOS1d3b speichert diese drei Werte in einem
privaten Vier-Wort-Datensatz. Das vierte Wort zeigt an, ob er gültig
ist. Die nächste Suche macht diesen Nachweis wieder ungültig.

```mermaid
flowchart LR
 A["Treffer"] --> B["Ticket"]
 B --> C["CRC + Daten"]
 C --> D["Datei-Handle"]
```

Der Datei-Öffnungsdienst akzeptiert keine frei mitgeteilte
Sektoradresse. Er verbraucht den Nachweis, liest den geschützten
Verzeichniseintrag erneut und vergleicht Größe, Prüfsumme und
Sektorbereich. Erst dann darf der bestehende Speicherdienst einen
Sektor lesen. Nach vollständiger Prüfung des Inhalts erhält der
berechtigte Aufrufer eine eigene Datei-Handle-Nummer. Beim Zugriff
auf ein einzelnes Wort werden Eigentümer und Datei-Handle geprüft.

| Zustand | Verhalten |
|---|---|
| Datei wird gelesen | Der bestehende Sektor-HAL darf weiterarbeiten |
| Neuer Suchauftrag | BUSY, keine neue Verzeichnissuche |
| Alter Dateisystembefehl wartet | Erst den laufenden HAL vollständig beenden |
| Datei geprüft | Nur gültige Wortindizes freigeben |
| Datei geschlossen / Eigentümer beendet | Datei-Handle ungültig |

Der gemeinsame ROM-Bereich enthält nun 24.310 von 24.576 Wörtern.
Die vierte ROM-Seite belegt 6.314 von 8.192 Wörtern. Die vollständige
Einbindung in einen produktiven Scheduler, tatsächliche Zuständigkeit
für Speicher und Medium sowie der Start auf dem FPGA bleiben
separate Aufgaben. Der [Vertrag DOS1d3b](../Spec/atlas_dos_file_integration_v1.md)
stellt noch keine öffentliche OS-Programmierschnittstelle dar.

**Abnahme.** 134 Datei-Aufrufe auf dem tatsächlichen CPU-, ROM- und
Sektortransport-RTL bestanden. 247 Interrupts wurden vollständig
zurückgeführt; ein provozierter Fehler am Speicherbus stoppte den
Rechner vor Veröffentlichung eines Dateiergebnisses.

# M11d – Geprüfte C-Felder ohne indirekten Speicherzugriff

Atlas C 0.6 belegt für ein kleines Feld aufeinanderfolgende
ATX2-Lokalwörter. Ein Index wird einmal berechnet und mit
den zulässigen Positionen verglichen. Erst die Übereinstimmung
ermöglicht einen LOAD oder STORE auf einen festen Slot. Ein
unzulässiger Index endet als bestehender ATX_STACK-Fehler;
der Interpreter veröffentlicht keine Teilausgabe.

| Beispiel | Lokale Wörter |
|---|---|
| int a[3]={7,8,9} | Slot 0, 1, 2 |
| int i=1 | Slot 3 |
| a[i] | Vergleich des Index, LOAD Slot 1 |
| a[i]+=2 | Index behalten, LOAD, ADD, STORE Slot 1 |

Die Architektur benötigt dafür weder einen neuen Opcode noch
eine weitere Hardwarefunktion. Die begrenzte Zahl lokaler Wörter
und das ATX-Ausführungsbudget bleiben unverändert. Der neue
[Vertrag Atlas C 0.6](../Spec/atlas_c_06.md) trennt dies ausdrücklich
von zukünftigen Zeigern, Funktionsaufrufen und der GUI-API.
Das ausführbare Beispiel CARRAY.ATX und seine Quelle CARRAY.C
stehen im PC-Bausatz; die Einsteigerlektion ist im eigenen C-Band.

# GFX1a – Gleiche Bilder nicht unnötig zeichnen

Ein grafisches Programm erzeugt in AtlasOS zunächst eine Liste
von Objekten und Textdaten. Der Renderer setzt sie in Pixel um.
Er zeichnet in der Regel ein vollständiges Bild im Hintergrund
und veröffentlicht erst das fertig gezeichnete Bild.

```mermaid
flowchart LR
  A["Alter Frame"] --> C["Exakter Vergleich"]
  B["Neuer Frame"] --> C
  C --> D["Gleich?"]
  D -->|"Nein"| E["Vollständig zeichnen"]
  D -->|"Ja"| F["Besitz und Zustand prüfen"]
  F -->|"Unsicher"| E
  F -->|"Nachweis vorhanden"| G["Sichtbares Bild behalten"]
```

Ein erster isolierter ROM-Baustein vergleicht die gültigen Bereiche
zweier Frame-Banken wortweise, ohne Pixel zu ändern. Er liest
alle verwendeten Objektattribute (auch die Position des Cursors im
Textfeld) und Textzeichen. Der Vergleich ist kein Freibrief zum
Überspringen des Renderers: das bisherige Bild muss tatsächlich
noch sichtbar sein, dieselbe Schrift und dieselben Farben verwenden.
Die unveränderte Objektliste allein reicht nicht.

| Beispiel | Vergleich | Vollständiges Zeichnen |
|---|---:|---:|
| AtlasEdit: Links am Anfang | 5.957 | 704.215 |
| Counter: Taste ohne Wirkung | 2.555 | 186.542 |

Angaben in ausgeführten Hack-Instruktionen im isolierten Referenztest.
Die jeweilige Bildausgabe wurde gegen ein unabhängiges Raster geprüft.
Das ist noch keine gemessene Beschleunigung auf dem FPGA. Der
[Vertrag GFX1a](../Spec/atlas_gui_frame_compare_candidate_v1.md)
dokumentiert die Grenzen. Erst der zuverlässige Nachweis über das
zuletzt tatsächlich veröffentlichte Bild ermöglicht die Optimierung.

# GFX1b – Das sichtbare Bild behalten

Der Vergleich zweier Frame-Banken genügt nicht: Der Computer muss
wissen, welches Bild tatsächlich vom Grafikcontroller bestätigt
wurde. Der neue Versuch speichert nach einem erfolgreichen Present
einen Nachweis mit der sichtbaren Fläche, der Frame-Bank und den
Schriftinformationen. Ein Tastendruck oder eine Schaltflächenaktion
verbraucht diesen Nachweis genau einmal.

```mermaid
flowchart LR
 A["Present bestätigt"] --> B["Nachweis bereit"]
 B --> C["Ereignis"]
 C --> D["Nachweis verbraucht"]
 D --> E["Frame + Kontext prüfen"]
 E -->|"Gleich und sicher"| B
 E -->|"Sonst"| F["Neu zeichnen"]
 F --> A
```

Ein unverändertes Bild bleibt auf der bisherigen sichtbaren Fläche.
Der Renderer darf die ältere Hintergrundfläche nicht versehentlich
sichtbar machen. Die Mauslogik wird trotzdem regulär aktualisiert.
Ein Wechsel von Schrift oder Modus macht den Nachweis ungültig.

| Ereignis ohne optische Änderung | Vollständiger Render-Poll | Optimierter Render-Poll |
|---|---:|---:|
| Counter: Taste X | 183.580 | 3.197 |
| AtlasEdit: Links am Anfang | 704.802 | 6.599 |

Die Tabelle enthält ausgeführte Hack-Instruktionen des isolierten,
vollständig verlinkten älteren GUI-Profils. Die echte
Ereignisverarbeitung bleibt zusätzlich erforderlich. Die angezeigten
Pixel wurden mit einem unabhängigen Raster verglichen. Die Einbindung
in den aktuellen banked-ROM-Stand und die physische Messung stehen
noch aus. [Technische Spezifikation GFX1b](../Spec/atlas_gui_reuse_guard_candidate_v1.md).

# GFX1c – Grafikdienst im gebankten ROM

Ein 16-Bit-Computer mit mehreren ROM-Seiten muss bei einem Dienstaufruf
nicht nur die Daten, sondern auch die Herkunft seiner nächsten
Instruktion im Blick behalten. Der zuvor untersuchte Bildnachweis
wird daher auf ROM-Seite 3 ausgelagert. Der gemeinsame ROM-Bereich
speichert die alte Seitennummer und prüft sie bei der Rückkehr.

```mermaid
flowchart LR
 A["Gemeinsamer ROM: Ereignis"] --> B["Alte Seite sichern"]
 B --> C["Seite 3: Frame prüfen"]
 C --> D["Gemeinsamer ROM: Seite wiederherstellen"]
 D --> E["Normaler Shell-Ablauf"]
 C -. "Timer-IRQ" .-> T["Gemeinsamer Timer-Handler"]
 T -. "IRQ-Return" .-> C
```

Der Timer unterbricht den Dienst, ohne seinen Zustand zu verändern.
Der Handler erhöht nur die Timer-Zähler; die CPU sichert und
restauriert den unterbrochenen Befehlszähler und die Register.
Andere Interrupt-Konfigurationen führen zur konservativen Alternative.
Der Editor und Writer zeichnen zunächst vollständig neu, weil etwa
Syntaxfarben und Schriftlayout mehr Zustandsdaten als die
Bildbeschreibung benötigen.

| Ereignis ohne optische Änderung | Simulierte Gastzyklen |
|---|---:|
| Counter: identisches Bild neu zeichnen | 168.941 |
| Counter: bestätigtes Bild behalten | 32.570–32.587 |

Diese Messung umfasst das native Ereignis und dessen Renderpfad in
der funktionalen Simulation. Das Bild bleibt sichtbar, ohne den
Blitter erneut zu starten; Mausaktionen mit sichtbarer Änderung
zeichnen weiterhin neu. Der echte CPU-/Bank-RTL-Test prüft auch
Interrupts und verzögerte Speicherzugriffe. Der gemeinsame ROM-Bereich
hat mit 24.555 von 24.576 Wörtern nur noch 21 Wörter frei. Weitere
Dienste benötigen eine sorgfältige Neuaufteilung; eine FPGA-Messung
steht aus. [Vertrag GFX1c](../Spec/atlas_gui_reuse_banked_candidate_v1.md).

# M11e – Atlas C: eigene Funktionen ohne neue Hardware

Atlas C 0.7 erweitert den PC-Crosscompiler um nichtrekursive,
typisierte Hilfsfunktionen. Die Hardware und der native ATX2-Interpreter
bleiben unverändert. Eine statische Inline-Expansion ersetzt jeden
syntaktischen Aufruf durch die Berechnung seiner Argumente und den
Funktionsrumpf. Die Argumente werden links nach rechts berechnet;
STORE legt sie in umgekehrter Reihenfolge in getrennten lokalen
Wörtern ab. Das Ergebnis verbleibt auf dem Operandenstack.

```mermaid
flowchart LR
 A["Argumente auswerten"] --> B["Feste Parameterwörter"]
 B --> C["Expandierter Funktionsrumpf"]
 C --> D["Ein Ergebniswort"]
 D --> E["Aufrufer rechnet weiter"]
```

Der Programmierer kann eine Funktion einmal schreiben und mehrfach
aufrufen. Die Übersetzung reserviert getrennte Wörter pro Aufrufort;
dies ist noch keine binäre CALL/RET-Aufrufkonvention. Rekursion und
dynamische Aufrufrahmen werden deshalb bewusst abgelehnt. Die
bestehenden Stapel-, Code- und Laufzeitgrenzen sowie die transaktionale
Fehlerbehandlung gelten weiter. Das separate Atlas-C-Lehrbuch zeigt
an CFUNC.C die konkrete Übersetzung und den Einstieg für Anfänger.
[Technische Referenz](../Spec/atlas_c_07.md).

# Entwicklungsnachtrag: ARM-Bibliothek für den Ethernet-Host

Die Hack+-CPU des Atlas 16 und der ARM-Prozessor im HPS des DE10-Nano
haben unterschiedliche Befehlssätze. Während der Gast die virtuellen
NE2000-Register bedient, übernimmt der HPS später die Verbindung zum
physischen Ethernet. Die Host-Software kann man schon vor dem
Einbau in die Hardware in ihrer Zielsprache prüfen: Der Crosscompiler
erzeugt ARMv7-Maschinencode für den Cortex-A9.

```mermaid
flowchart TD
 A["Zehn C-Module"] --> B["ARMv7-Crosscompiler"]
 B --> C["Statische Host-Bibliothek"]
 C --> D["ARM-Testprogramm in QEMU"]
 C --> L["ARM-Lebensdauerzähler"]
 D <-->|Typisierte Testsignale| E["NE2000-RTL-Simulation"]
 L --> E
```

Ein Archiv mit der Endung .a enthält übersetzte Objektdateien, noch
kein selbständig startbares Programm. Beim statischen Linken werden
die Funktionen in das Testprogramm eingebunden. Das ELF-Dateiformat
verrät Befehlssatz, Datenformat und Aufrufkonvention; die Prüfung
verhindert, dass versehentlich ein x86-Programm als ARM-Test gilt.

**Abnahme:** Sechs Taktverhältnisse wurden sowohl mit direkt
übersetztem ARM-Code als auch mit dem vollständigen Archiv geprüft,
jeweils 1.788.974 RTL- und 167.268 C-Prüfungen. Der ARM-Code läuft
dabei wirklich in QEMU, aber QEMU leitet Linux-Systemaufrufe an
das Hostsystem weiter. Eine nachgewiesene Dateisynchronisation
im Test ist noch kein Stromausfalltest auf einer microSD-Karte,
und ein gesendeter simulierter Rahmen noch kein Ethernet-Signal.
Die echte HPS-Anbindung bleibt separat abzunehmen.
[Technische Referenz und reproduzierbarer Build](../Spec/atlas_ne2000_host_arm_v1.md).

# Entwicklungsnachtrag: Systemtakte als Qualitätsmaßstab

Ein kürzeres Assemblerprogramm ist nicht zwangsläufig schneller.
Die CPU muss ihre Instruktionen lesen und ausführen; bei externem
Speicher kommen Wartezyklen hinzu. Unsere Systembibliothek soll
darum nach demselben Verfahren beurteilt werden, egal ob sie später
von BASIC, C oder Python aufgerufen wird: gleicher Eingabedatensatz,
gleiches Ergebnis, gemessene Takte inklusive Aufruf und Rückkehr.

```mermaid
flowchart TD
 A["Identischer Eingangszustand"] --> B["Originalroutine"]
 A --> C["Neue Routine"]
 B --> D["Takte, Instruktionen, Speicherzugriffe"]
 C --> E["Takte, Instruktionen, Speicherzugriffe"]
 D --> F["Ergebnisgleichheit und Aufwand vergleichen"]
 E --> F
```

Beim Cursor verlagern wir nur die seltene Initialisierung in eine
ROM-Bank. Der feste Rückweg stellt den vorherigen Bankselektor und
das Arbeitsregister D wieder her. Dadurch stehen im gemeinsamen
ROM 475 zusätzliche Wörter für Systemdienste zur Verfügung.

| Routine | Takte vorher | Takte nachher |
|---|---:|---:|
| Cursor initialisieren | 8.743 | 9.003 |
| Cursor bewegen | 86 | 86 |
| Position unverändert | 54 | 54 |
| Cursor ausblenden | 54 | 54 |

Die Messung verwendet die echte synchrone RTL-CPU und einen kontrollierten
Speicherantwort-Teststand. Der Kaltstart wird etwas teurer, die häufigen
Cursor-Ereignisse nicht. Die 128 DDR-Schreib- und Lesezugriffe bleiben
identisch. Bei angenommenen 50 MHz und 60 Hz stehen pro Bild insgesamt
rund 833.333 CPU-Takte zur Verfügung. Erst die physische Abnahme kann
aus diesem logischen Vergleich eine Aussage über echte Bildlaufzeiten
machen. [Messverfahren](../Spec/atlas_rom_performance_v1.md) und
[technische Referenz](../Spec/atlas_cursor_overlay_v1.md).

# Entwicklungsnachtrag: Writer zeichnet nur bei Änderungen neu

Wenn die linke Pfeiltaste bereits am Dokumentanfang gedrückt wird,
bleibt der sichtbare Text unverändert. Die Anwendung verarbeitet das
Ereignis trotzdem; das Betriebssystem vergleicht den neuen
Darstellungsauftrag mit dem zuletzt bestätigten Bild.

```mermaid
flowchart TD
 A["Neuer Darstellungsauftrag"] --> C{"Gleiche Daten und Schrift?"}
 C -->|Ja| D["Sichtbares Bild behalten"]
 C -->|Nein| E["Neu zeichnen"]
```

Writer benutzt im Schreibmodus einen Zeichenabstand von 14 Pixeln
ohne Syntaxfärbung. Nur wenn der vorherige und aktuelle
Darstellungszustand übereinstimmen, darf der ROM-Grafikdienst die
Neuzeichnung auslassen. Andere Schrift, Text oder Cursorposition
werden korrekt neu angezeigt.

| Ereignis | Funktionale Zyklen vorher | nachher |
|---|---:|---:|
| Links am leeren Dokument | 587.026 | 104.171 |
| Links am Anfang eines geladenen Dokuments | 783.869 | 106.914 |
| 11 unveränderte Ereignisse insgesamt | 7.007.503 | 1.166.013 |
| 7 veränderte Ereignisse insgesamt | 4.483.579 | 4.496.866 |

Im funktionalen Emulator benötigt die native Routine für diese
unveränderten Ereignisse rund 83 Prozent weniger Zyklen. Die 5.447
Blitter-Aufträge entfallen vollständig. Veränderte Bilder werden noch
vollständig gezeichnet; die Prüfung kostet dort im Mittel etwas mehr.
Der Vergleich eines leeren Writer-Rahmens in der synchronen
RTL-Simulation benötigt 19.298 CPU-Takte. Das ist nur der Vergleich,
nicht das gesamte Eingabeereignis und keine gemessene FPGA-Laufzeit.
[Technische Referenz und Messdaten](../Spec/atlas_writer_reuse_v1.md).

# Entwicklungsnachtrag: Wem gehört eine geöffnete Datei?

Die Betriebssystembibliothek darf bei einem Dateizugriff nicht
einfach einer vom aufrufenden Programm angegebenen Besitzernummer
vertrauen. AtlasDOS erhält deshalb eine vom ROM vergebene
Anwendungsgeneration. Erst nach geprüfter Programmdatei und
gewähltem Startmodus wird eine neue Nummer vergeben.

```mermaid
flowchart TD
 A["Programm prüfen"] --> B["Neue Anwendungsnummer"]
 B --> C["Dateiaufruf mit geprüftem Besitzer"]
 C --> D["Anwendungsende"]
 D --> E["Dateihandles ungültig"]
```

Der Besitzer bleibt bei Tastaturereignissen und beim Wechsel
zwischen Textmodus und Grafikmodus gleich. Wird eine Anwendung
beendet, werden ihre Handles und die zugehörigen Freigaben
widerrufen. Ein Folgeprogramm erhält eine neue Nummer und kann
nicht versehentlich einen alten Dateihandle weiterverwenden.

| Routine | Systemtakte im RTL-Test |
|---|---:|
| Besitzer vergeben | 152 |
| Bei erschöpften Nummern ablehnen | 144 |
| Besitzer und Handles widerrufen | 334 |
| Suchhandle öffnen | 2.050 |

Die Nummern werden innerhalb eines Kaltstart-Lebenszyklus nicht
wiederverwendet. Eine während eines Dateizugriffs ausstehende
Hardwareanforderung darf außerdem nicht einfach gelöscht werden.
Der aktuelle Teststand stoppt in diesem Fall sicher, bis der
richtige Geräteabbruch entwickelt ist. Der Dateizugriff nutzt
noch eine Testfreigabe für unveränderliche Medien; öffentliche
Systemaufrufe und physische Freigaben folgen erst nach Prüfung.
[Technische Referenz und Taktmessungen](../Spec/atlas_dos_owner_v1.md).

# Entwicklungsnachtrag: Kontrollfluss einer C-Funktion

Der eigenständige C-Band beschreibt ab Atlas C 0.8 auch die
vorzeitige Rückgabe aus einem bedingten Block oder einer Schleife.
Die Hardware und der ATX2-Interpreter bleiben dabei unverändert.
Statt eines neuen CALL/RET-Befehls erzeugt der Compiler für jeden
statisch eingebetteten Aufruf eine eigene Fortsetzungsadresse.
Die Rückgabe legt genau ein Wort auf den Operandenstack. Ein
Sprung zu dieser Fortsetzung umgeht den restlichen Funktionsrumpf.

```mermaid
flowchart TB
 A["Aufrufer: vorhandene Operanden"] --> B["Parameter in eigene lokale Wörter"]
 B --> C{"Bedingung in Funktion"}
 C -->|wahr| D["Ergebnis auf Stack, JMP"]
 C -->|falsch| E["Normale Berechnung, Ergebnis"]
 D --> F["Gemeinsame Fortsetzung"]
 E --> F
 F --> G["Aufrufer: Ergebnis verwenden"]
```

Die Sprungliste gehört immer zum gerade übersetzten Aufrufort.
Bei verschachtelten Aufrufen werden die Listen voneinander getrennt.
Das ist entscheidend: Der Rücksprung eines inneren Helfers darf nicht
versehentlich den äußeren Helfer verlassen. Für main ist das gemeinsame
Ziel HALT; die anderen Aufrufe führen im Caller weiter.

| Merkmal | Umsetzung |
|---|---|
| Rückgabewert | Ein 16-Bit-Wort auf dem vorhandenen ATX2-Stack |
| Rücksprung | Statischer JMP, kein zusätzlicher dynamischer Stack |
| Bedingte Rückgabe | Explizite Rückgabe je möglichem Fall-through |
| Schleifen | return verlässt die Funktion; break nur die Schleife |
| Native CPU-Prüfung | Identischer ATX2-ROM; keine neuen Befehle |

Der Compiler erkennt die beiden sicher zurückgebenden if-Zweige,
behandelt eine Schleife aber konservativ als möglicherweise
übersprungen. Der [C-Band](AtlasC-Handbuch.pdf) enthält das vollständige
Einsteigerbeispiel CRETURN.C; die [technische Sprachreferenz](../Spec/atlas_c_08.md)
beschreibt die Grenzen. Eine dynamische Aufruf-ABI, Rekursion und
die gemeinsame GUI-Schnittstelle für C bleiben Entwicklungsziele.

## Gemessene Taktkosten

Als Vergleich verwenden wir zwei gleichwertige Quellformen der
Begrenzungsfunktion: eine lokale Ergebnisvariable und eine frühe
Rückgabe. Der Test zählt reale Taktflanken des CPU-RTL mit
asynchronem Test-ROM und Test-RAM ohne Bus-Wartezyklen; die
Grenzen sind die Start-Trampolinadresse und KEY_POLL. Der
ATX2-Interpreter und das Ergebnis sind in allen Paaren gleich.

| Eingabe | Ergebnis | Mit Ergebnisvariable | Frühe Rückgabe |
|---:|---:|---:|---:|
| -7 | 0 | 3983 Takte | 3134 Takte |
| 21 | 21 | 4033 Takte | 3512 Takte |
| 73 | 42 | 4266 Takte | 3544 Takte |

Der [Messdatensatz](../Spec/atlas_c_08_cycle_pairs.json) enthält getrennt
die statische ATX-Codegröße, die ausgeführten ATX-Schritte und die
CPU-Takte. In dieser einfachen CPU-Testumgebung ist die Zahl
der Takte identisch mit der Zahl ausgeführter CPU-Anweisungen.
Beim synchronen Gesamtsystem und auf dem FPGA können Speicher-
und Bus-Wartezyklen hinzukommen. Die drei Messwerte sind
kein allgemeines Versprechen über C-Programme.

# Entwicklungsnachtrag: Aufräumen ohne doppelte Arbeit

Beim Ende eines Programms muss AtlasDOS dessen registrierte Handles und
Dateiergebnisse ungültig machen. Ein Handle ist eine vom Betriebssystem
verwaltete Kennung: Die Anwendung muss nicht bei jedem Zugriff erneut
den Dateinamen suchen. Der Schutz der Kennung und des dazugehörigen
Zustands bleibt Aufgabe des Kernels. (Zur systematischen Einführung:
Eduard Glatz, *Betriebssysteme: Grundlagen, Konzepte,
Systemprogrammierung*, 4. Auflage, dpunkt.verlag, 2019, Abschnitte
3.3.2 und 3.4.4.)

Die DOS1e-Version löschte in mehreren Routinen dieselben 53
RAM-Wörter. Eine Folge von Nullzuweisungen an diese privaten
Adressen ist idempotent: Die zweite Ausführung verändert das
Ergebnis nicht mehr. Die Fehlerbehandlung als Ganzes darf aber
nicht beliebig wiederholt werden. Eine noch laufende Leseoperation
muss beispielsweise vom Gerät beendet oder kontrolliert
abgebrochen werden, bevor ihre Verwaltung verworfen wird.

```mermaid
flowchart TB
 A["Programmende"] --> B["Eigentümer widerrufen, Zustand prüfen"]
 B -->|kein laufender Zugriff| C["D = 0"]
 E["Interner Fehler, kein laufender Zugriff"] --> F["D = 1"]
 C --> G["53 private Wörter löschen"]
 F --> G
 G --> H{"Kennung in D"}
 H -->|0| I["Geprüfte Fortsetzung"]
 H -->|1| J["Sicherer Stopp"]
 B -->|laufender Zugriff| K["Stopp, Auftrag erhalten"]
```

Das D-Register unterscheidet den normalen Rückweg vom terminalen
Fehler. Die gemeinsame Löschfolge ändert ausschließlich A und die
53 RAM-Wörter. Der Timer-Interrupt erhält D beim Rücksprung.
Somit sind kein weiteres RAM-Wort und kein Umschalten einer ROM-Seite
nötig. Die geprüften Rücksprungziele bleiben unverändert.

## Gemessene Taktkosten

| Routine | Vorher | Nachher |
|---|---:|---:|
| Globaler Fehler bis IDLE | 634 Takte | 428 Takte |
| Programm verlassen | 334 Takte | 340 Takte |
| Interner Fehler, kein Zugriff offen | 244 Takte | 254 Takte |
| Abbruchversuch während eines Leseauftrags | 68 Takte | 68 Takte |

Die verkürzte globale Fehlerroutine vermeidet 53 doppelte
Speicherzuweisungen. Dafür beansprucht der gewöhnliche Programmwechsel
sechs Takte zusätzlich, weil der gemeinsame Abschnitt zwischen
zwei Fortsetzungen unterscheidet. Der ROM-Gewinn beträgt 206
16-Bit-Wörter: Der gemeinsame ROM-Bereich enthält jetzt 24.236
von 24.576 Wörtern. Die 340 freien Wörter schaffen Platz für weitere
Systemdienste. 320 paarweise geprüfte Testfälle verwenden den
synchronen logischen CPU-RTL mit gültigen ROM-Seiten, Bankadapter
und Timer-Interrupt; die komplette lokale RAM-Belegung wird verglichen.
Die [Messdaten](../Spec/atlas_dos_cleanup_cycles_v1.json)
sind keine physische FPGA-Taktmessung. Der
[technische Entwurf](../Spec/atlas_dos_cleanup_v1.md) erläutert
die Schutzbedingungen. Die reale Medienfreigabe und sichere
Beendigung ausstehender Geräteanfragen bleiben gesonderte Aufgaben.

# Entwicklungsnachtrag: ARM-Code aus portablem C messen

Der ARM-Prozessor im HPS vermittelt Daten zwischen Atlas16 und der
Außenwelt. Beim NE2000-Entwurf müssen Anfrage- und Antwortfelder
mit ihren genauen Bitbreiten in 32-Bit-Wörter verpackt werden.
Ein 64-Bit-Token kann dabei über drei Wörter verteilt sein.

Der bisherige C-Code untersuchte jedes Bit einzeln. Das war
übersichtlich und eignet sich als unabhängige Testreferenz,
verursachte aber viele Wiederholungen. Die neue Fassung berechnet
direkt die betroffenen Wortstücke. Nur wenn die Feldbreite eine
Wortgrenze überschreitet, wird das folgende Wort berührt. Die
Maske begrenzt das Ergebnis auf die tatsächliche Bitbreite.
So entstehen keine unkontrollierten Zugriffe auf Nachbarwörter.

```mermaid
flowchart TB
 A["64-Bit-Feld ab Bit 52"] --> B["Wort 1: oberste 12 Bits"]
 A --> C["Wort 2: volle 32 Bits"]
 A --> D["Wort 3: unterste 20 Bits"]
 B --> E["Schieben und ODER"]
 C --> E
 D --> E
 E --> F["Identischer 64-Bit-Wert"]
```

Ein wesentlicher Vorteil dieser Formulierung ist, dass der Compiler
die konstanten Schiebeweiten bereits bei der Übersetzung kennt.
Im tatsächlichen Cortex-A9-Code erscheinen unter anderem ORR
(logisches ODER mit verschobenem Operanden) und UBFX (Extraktion
eines Bitfelds). Handschriftlicher Assembler wäre für diese
Routine deshalb kein sinnvoller erster Schritt. Wir prüfen erst,
welche Maschinenbefehle der C-Compiler erzeugt.

Beispiel aus dem erzeugten ARM-Thumb-2-Code für die Dekodierung
der Anfragen: `UBFX r3, r3, #16, #4` liest vier Bits aus dem
zweiten Wort, beginnend bei Bit 16. Diese vier Bits entsprechen
den Anfragebits 48 bis 51, also dem Opcode. Anders als bei der
ursprünglichen Schleife wird das Feld nicht Bit für Bit kopiert.

# Entwicklungsnachtrag: Gemessener ARM-Instruktionsaufwand

Die folgende Tabelle zählt dynamische Gast-Instruktionseinheiten
in QEMU mittels Ein-Instruktion-Übersetzungsblöcken, inklusive
des abgegrenzten Aufrufwegs. Gleiche Eingaben und Ergebnisse,
kein Zugriff auf reale Geräte.

| Routine | Vorher | Optimiertes C |
|---|---:|---:|
| Paket kodieren | 3456 | 54 |
| Anfrage dekodieren | 2782 | 38 |
| Paketantwort dekodieren | 2936 | 46 |
| Administrationsschlüssel dekodieren | 3500 | 39 |
| Administrationsantwort dekodieren | 6997–6999 | 62 |

Die fünf Funktionssymbole mit den separat erzeugten Bithelfern
verkleinern sich von 2166 auf 586 Bytes. Die Messdaten unterscheiden
diesen statischen Codeumfang von den dynamisch ausgeführten Einheiten.
Sie sind ausdrücklich **keine gemessenen Cortex-A9-Takte**.
Übertragungsdauer, Cache-Effekte, Buszugriffe und MMIO-Wartezeiten
können auf der Platine anders dominieren.

Mehr als zwei Millionen unabhängige Vergleiche prüfen Werte und
Grenzfälle in beiden Fassungen. Fehlerhafte Eingaben behalten die
bisherigen Statuswerte und verändern das Ausgabefeld nicht. Der
[Messdatensatz](../Spec/atlas_hps_codec_arm_pairs_v1.json) und die
[technische Referenz](../Spec/atlas_hps_codec_performance_v1.md)
enthalten die reproduzierbare Testmethode. Für den späteren
realen HPS-Vergleich existiert ein separater Speicher-Mikrobenchmark
ohne Gerätezugriff.

Die [zugehörige Regressionstabelle](../Spec/atlas_hps_codec_arm_budget_v1.json)
hält für jede geprüfte Eingabe den gemessenen maximalen Instruktionswert
fest. Das Testprogramm lehnt Mehrarbeit oder eine geänderte
Messumgebung ab, bis eine neue Vergleichsbasis ausdrücklich geprüft
wurde. Das ist noch kein Taktlimit für den realen ARM-Prozessor;
dessen Messreihe wird später separat ergänzt.

# Entwicklungsnachtrag: Acht ROM-Bänke ohne breiteren PC

Unser Hack-Prozessor kann mit seinem 15-Bit-Programmzähler
(PC) 32768 Instruktionswörter adressieren. Diese Eigenschaft
soll auch mit zusätzlichen ROM-Bänken unverändert bleiben.
Der Trick ist, die physische Adresse erst hinter dem PC zu
berechnen: Die unteren 24576 Wörter gehören fest zum
Betriebssystem, die oberen 8192 bilden ein Fenster auf
eine von acht Seiten.

```mermaid
flowchart TB
 A["15-Bit-PC"] --> B{"PC ab 0x6000?"}
 B -->|"Nein"| C["PC: festes ROM"]
 B -->|"Ja"| D["PC + 8192 × Bank"]
 E["3-Bit-Selektor"] --> D
 C --> H["17-Bit-Adresse → 16-Bit-Instruktion"]
 D --> H
```

| Größe | Vier Bänke | Acht Bänke |
|---|---:|---:|
| Physische Kapazität | 112 KiB | 176 KiB |
| Größte physische Wortadresse | 0xDFFF | 0x15FFF |
| Schreib-/Vergleichszähler | 16 Bit | 17 Bit |
| Bankanzahl / Banknummer | 3 / 2 Bit | 4 / 3 Bit |

Der zusätzliche Platz beträgt 64 KiB. Der CPU-Adressraum
ändert sich nicht; der gemeinsame Bereich wird ebenfalls
nicht größer. Häufig aufgerufene Routinen verbleiben dort,
selten benötigte Bibliotheken und Hilfetexte eignen sich
für die zusätzlichen Seiten. Jeder Wechsel hat weiterhin
eine definierte gemeinsame Rückkehrstelle.

# Entwicklungsnachtrag: Die entscheidende siebzehnte Leitung

Ein 16-Bit-Zähler springt nach 0xFFFF wieder auf 0x0000.
Damit würde ein zu schmaler Loader nach 65536 Wörtern
bereits am Anfang schreiben oder vergleichen, anstatt
in Bank 5 fortzufahren. Ein 17-Bit-Zähler kann dagegen
bis zum exakten Ende 0x16000 zählen, obwohl die letzte
gültige Wortadresse 0x15FFF lautet.

```mermaid
flowchart LR
 A["Halten: 90112 Worte schreiben und zurücklesen"]
 A --> D{"Alles identisch?"}
 D -->|"Ja"| E["8 Seiten freigeben"]
 D -->|"Nein"| F["Sperre bleibt"]
```

Im SystemVerilog-Modul ist die Breite aus der Kapazität
abgeleitet: `$clog2(STORE_WORDS+1)` berechnet die
erforderliche Anzahl Bits einschließlich des Endzählwertes.
Der Seitenselektor muss erst als vollständiger 16-Bit-Wert
gegen die freigegebene Seitenzahl geprüft werden. Würde
man vorher auf drei Bits kürzen, könnte etwa der Wert 8
fälschlich Seite 0 auswählen.

Die Simulation prüft über eine Million Bedingungen,
einschließlich der tatsächlichen synchronen Hack-CPU,
Ausführung aller acht Bänke und Interrupt in Bank 7.
Die bisherige Vier-Bank-Version bleibt Standard.
Die generische Synthese erkennt einen Speicher mit
90112 Wörtern zu 16 Bit und je einem getakteten Schreib-
und Leseport. Die damit benötigten 1441792 Speicherbits
sind eine rechnerische Kapazität, keine Aussage über
die tatsächliche M10K-Belegung im Cyclone V. Erst die
Quartus-Synthese und der Fitter mit dem vollständigen
System können Platz und Takt nachweisen.

**Übung:** Welche physische Adresse wird mit PC 0x7FFF
und Bank 7 gelesen? Addiere siebenmal 0x2000:
Das Ergebnis ist 0x15FFF, genau das letzte Wort.
Überlege, warum ein IRQ-Vektor in der gemeinsamen Region
unabhängig von der ausgewählten Bank bleiben muss.

[RTL- und Abnahmereferenz](../Spec/atlas_instruction_overlay_v2_core.md).
Die breite Host-Übertragung und die ROM-Image-Formate
werden in separaten Integrationsschritten erweitert.

# Entwicklungsnachtrag: Eine neue ROM-Datei braucht eine neue Version

Der Prozessor sieht weiterhin das gemeinsame ROM und das
8192-Wort-Fenster. Das auf dem PC erzeugte Image muss
jedoch wissen, wie viele Seiten es enthält, in welcher
Reihenfolge sie stehen und wo sie physisch beginnen.
Dazu verwenden wir zwei ausdrücklich unterschiedene
Dateiformatprofile.

| Profil | IR1 (bisher) | IR2 (neu) |
|---|---:|---:|
| Maximale Seitenzahl | 4 | 8 |
| Physische Adress-/Zählerbreite | 16 | 17 |
| Formatversion | 1 | 2 |
| Maximale Wörter | 57344 | 90112 |

Das Image selbst enthält little-endian 16-Bit-Wörter:
das niederwertige Byte zuerst. Ein Begleitmanifest
beschreibt die Länge der einzelnen Eingaben, die
Seitenreihenfolge und die SHA-256-Prüfsummen. Eine
Prüfsumme allein ist keine Signatur. Erst ein unabhängig
bekannter Vergleichswert kann bestätigen, dass tatsächlich
die erwarteten Daten vorliegen.

```mermaid
flowchart LR
 A["Basis und Seiten → Image + SHA-256"] --> E{"Profil stimmt?"}
 E -->|"Ja"| F["Offline geprüft"]
 E -->|"Nein"| G["Abgelehnt"]
```

Das alte IR1-Programm lehnt ein IR2-Manifest auch dann ab,
wenn es nur eine Seite enthält. Sonst könnten identische
Daten irrtümlich als Freigabe für eine andere
Ladeprozedur gelten. Die Werkzeugfunktionen akzeptieren
IR2 nur mit dem Parameter `profile=8`. Auf der
physischen Platine wird damit noch nichts verändert.

# Entwicklungsnachtrag: Fernsprünge in die oberen Bänke

Ein Unterprogramm in Seite 7 beginnt aus Sicht des Hack
weiterhin mit einer Adresse ab 0x6000. Ein direkter
Sprung zu 0x6000 würde jedoch die zurzeit ausgewählte
Seite ausführen. Deshalb erzeugt unser Linker eine kleine
geprüfte Sprungsequenz im gemeinsamen ROM.

```mermaid
flowchart TB
 A["Gemeinsamer Sprungstub"] --> B["Seite 7 wählen und zurücklesen"]
 B --> C{"Ergebnis = 7?"}
 C -->|"Nein"| D["Gemeinsame Fehlerroutine"]
 C -->|"Ja"| E["D wiederherstellen, zur Seite springen"]
```

Ein gewöhnlicher naher symbolischer Sprung darf nur Ziele
in der gemeinsamen Region oder seiner eigenen Seite
adressieren. Für andere Seiten erzeugt der Linker einen
ausdrücklich deklarierten Fernsprung. Der Stub schreibt
die Seitennummer, liest sie zurück und vergleicht sie,
bevor er das Ziel betritt. Bei Bedarf sichert er das
D-Register im vereinbarten privaten Vordergrund-Scratchwort
und löscht dieses bei erfolgreichem Rücksetzen von D.

**Versuch:** Das Testimage beginnt mit D=12345.
Die tatsächlich simulierte synchrone Hack-CPU springt
zuerst in Seite 7 und besucht danach die Seiten bis 0.
Jede Seite speichert den erhaltenen D-Wert und eine
eigene Kennzahl ins RAM. Fehlt im absichtlich gekürzten
Testimage Seite 7, landet der erste Fernsprung in der
gemeinsamen Fehlerroutine. Keine falsche Seite wird
ausgeführt. 516801 RTL-Prüfungen bestätigen den Ablauf.
Die IR2-Datei bleibt ein Offline-Format; die breite
Host-Übertragung und die physische Abnahme folgen separat.

[Format und Linker mit reproduzierbaren Tests](../Spec/atlas_instruction_image_v2.md).

# Entwicklungsnachtrag: Das Ladeprotokoll ATO2

Das zusätzliche Adressbit des achtseitigen ROMs muss durch
jede Stufe der Ladeprozedur geführt werden. Andernfalls wäre
zwar der Speicher groß genug, aber ein Ladebefehl würde nur
die unteren 16 Adressbits transportieren. Dafür gibt es mit
ATO2 ein eigenes logisches Protokoll; ATO1 bleibt unverändert.

| Signal | ATO1 | ATO2 |
|---|---:|---:|
| Adresse und Wortzähler | 16 Bit | 17 Bit |
| Seitenanzahl | 3 Bit | 4 Bit |
| Wortdaten | 16 Bit | 16 Bit |
| SHA-256-Prüfsumme | 256 Bit | 256 Bit |

```mermaid
flowchart TB
 A["HALT: CPU halten"] --> B["BEGIN und jedes Wort schreiben"]
 B --> C["Tatsächlich zurückgelesene Worte prüfen + SHA-256"]
 C --> D["COMMIT: vollständig, CPU weiterhin gehalten"]
 D --> E["RUN-Antwort empfangen → CPU freigeben"]
```

Der Loader muss nicht nur dieselben Daten zurücklesen,
die der Host ihm gegeben hat. Er muss auch die unabhängig
vorgegebene Prüfsumme über das vollständige Image
bestätigen. Sonst könnten Schreiben und Lesen denselben
falschen Inhalt liefern und trotzdem übereinstimmen.
Geht die übergeordnete Berechtigung während einer
laufenden Prüfung oder ausstehenden Antwort verloren,
bleibt der Rechner gehalten. Eine alte Antwort darf
keinen neuen Ladeversuch freigeben.

# Entwicklungsnachtrag: Warum auch die SHA-Länge breiter wird

SHA-256 verarbeitet Nachrichten in Blöcken aus 512 Bits.
Unsere 16-Bit-Instruktionswörter passen zu je 32 in einen
solchen Block. Die achtseitige ROM-Variante umfasst
90112 Wörter, also 2816 vollständige Datenblöcke.
Das letzte wird durch einen zusätzlichen Paddingblock
ergänzt, in dem unter anderem die genaue Länge der
ursprünglichen Nachricht in Bits steht.

```mermaid
flowchart LR
 A["90112 Worte"] -->|"× 16"| C["Länge: 0x160000"]
 C --> D["SHA-Padding"]
```

Mit fünf Seiten liegt die Wortanzahl bereits bei
0x10000. Würde der Loader diesen Zähler auf 16 Bit
reduzieren, wäre die Länge fälschlich null. Der
unabhängige Vergleich mit Python hashlib erkennt das.
Das zusätzliche Bit muss daher auch in den SHA-Block
gelangen. An der Breite eines einzelnen Wortes ändert
sich nichts.

Im bisherigen ATO1-Test messen wir vor und nach der
Änderung exakt 3538931 gehaltene und 40 laufende
RTL-Takte. Das ist ein reproduzierbares Regressionsbudget,
keine physische Taktmessung. Das neue ATO2-Profil hat
eine umfangreichere Testfolge: über zehn Millionen
Prüfungen mit allen acht Seitenzahlen und der
tatsächlichen SHA-Schaltung. Es wäre nicht sinnvoll,
die Gesamttakte dieser unterschiedlichen Testfolgen
als Geschwindigkeitsvergleich anzugeben.

[Protokoll und Messung](../Spec/atlas_overlay_transport_v2.md).
Die Anbindung an einen explizit kompatiblen Host sowie die
FPGA-Abnahme folgen in weiteren Schritten.

# Entwicklungsnachtrag: Vom Image zur laufenden CPU

Die Datei allein startet den Rechner nicht. Ein
Hostprogramm muss das gewünschte ROM-Profil ausdrücklich
angeben: 4 für IR1/ATO1 oder 8 für IR2/ATO2. Selbst eine
kurze IR2-Datei darf nicht versehentlich als IR1 geladen
werden. Beide Protokolle haben eine eigene Kennung.

```mermaid
flowchart TB
 A["Image + unabhängiger SHA-Pin + Profil"] --> B["Host prüft Format, Umfang, Hash"]
 B --> C["ATO2: Wort schreiben und rücklesen"]
 C --> D["COMMIT: CPU gehalten"]
 D --> E["RUN nur ausdrücklich nach erfolgreicher Prüfung"]
```

Der Host prüft jede Antwort auf Epochennummer,
Sequenznummer und das erwartete Wort. Die SHA-Prüfung
der Schaltung wird durch eine unabhängige Berechnung
auf Hostseite ergänzt. Die größte zulässige physische
Wortadresse lautet 90111; der abschließende Zähler
lautet dagegen 90112. Beide benötigen 17 Bits.

Im isolierten RTL-Versuch lädt der Python-Host über
einen C++-Testadapter das verlinkte IR2-Image tatsächlich
in den achtseitigen Instruktionsspeicher. Die echte
synchrone Hack-CPU besucht danach alle acht Seiten und
schreibt die erwarteten Kennzahlen und D-Registerwerte
in das Test-RAM. Ein COMMIT ohne RUN lässt sie stillstehen.
Veraltete oder verlorene Antworten sowie unplausible
Zähler führen zum Entzug der äußeren Ladeberechtigung.
Kann deren Entzug nicht bestätigt werden, wird kein
sicherer Zustand behauptet.

[Hostprotokoll und Versuch](../Spec/atlas_overlay_host_v2.md).
Das ist noch kein HPS-Treiber und keine Freigabe für
eine Übertragung auf die Hardware.

# Entwicklungsnachtrag: Wem gehören die Sektordaten?

Beim Lesen eines Dateisystems reicht es nicht, dass die
Adresse eines Sektors gültig ist. Wir müssen auch wissen,
zu welchem Datenträger und zu welchem Einhängevorgang
der Leseauftrag gehört. Sonst könnten alte Verzeichnisdaten
versehentlich auf ein neues Medium angewandt werden.

```mermaid
flowchart TB
 A["Datei → private Kopie"] --> B["Mediengeneration"]
 B --> C["READ: Identität und LBA festhalten"]
 C --> D["Sektor nur aus derselben Generation"]
 B --> E["Mount / Reset / Wechsel entziehen alte Identität"]
```

Im funktionalen Emulator besitzt ein eigener Baustein
die unveränderliche Kopie der Abbilddatei. Ein Export
gibt eine Kopie zurück, keinen veränderbaren Zeiger auf
die geladene Datei. Der Baustein kann die Bytes mittels
einer unabhängig vorgegebenen SHA-256-Prüfsumme
überprüfen und veraltete Prüfergebnisse verwerfen.
Auch ein verspäteter Dateiauswahldialog darf kein neueres
Medium überschreiben.

**Versuch:** Der bisherige und der neue Emulator führen
dasselbe vierseitige ROM aus: MOUNT, FONT, DIR,
Programmstart, Beenden, fehlende Datei und erneutes
MOUNT. Beide erreichen exakt 8521471 Gastinstruktionen.
Alle 44 Sektoren bzw. 11264 Wörter stimmen jeweils mit
dem ursprünglichen Abbild überein. Das ist eine
funktionale Regressionsmessung, keine FPGA-Taktmessung.

Der native AtlasDOS-Dateidienst darf diese Identität noch
nicht als Berechtigung nutzen. Als Nächstes muss seine
geschützte Metadatensicht über einen kontrollierten
Lesevorgang erhalten und bei einem Wechsel zuverlässig
verworfen werden. Schreibzugriff auf echte SD-Karten
bleibt ein eigener Entwicklungsschritt.

[Medienvertrag und Versuch](../Spec/atlas_dos_media_v1.md).

# Entwicklungsnachtrag: Warum der Schreibcursor zwei Bilder kennt

Bei doppelter Pufferung schaltet der Grafikcontroller zwischen
den Flächen A und B um. Während A angezeigt wird, darf der
Zeichentreiber B bearbeiten. B enthält aber nicht automatisch
das Bild, das auf A gerade zu sehen ist. Es kann sogar zwei
Zeichenvorgänge alt sein. Erst nach bestätigter Umschaltung
und zwei Bildwechselereignissen gibt der vorhandene Treiber
den zuvor sichtbaren Puffer wieder frei.

```mermaid
flowchart TD
 A["A sichtbar / B frei: gleiche Szene?"] --> B["B: Cursor restaurieren, Untergrund sichern"]
 B --> C["Neuen Cursor zeichnen; PRESENT bestätigen"]
```

Der AtlasWriter-Cursor ist zwei Pixel breit. Ein Farbwort
besteht aus zwei RGB332-Bytes; bei ungeradem X berührt der
Cursor deshalb zwei Wörter pro Zeile. Die Nachbarbytes
müssen bei der Änderung erhalten bleiben. Auch darf man
den alten Cursor nicht einfach weiß übermalen: Er könnte
einen schwarzen Buchstaben verdecken. Stattdessen sichert
der Entwurf für jede Fläche die beim Zeichnen überdeckten
Bits, höchstens 64 Wörter, und stellt sie später wieder her.

**Versuch:** Vierzehn vollständige Bilder wurden aus dem
echten ROM im funktionalen Emulator abgegriffen. Sechs
von zwölf Rückpuffer-Kandidaten eigneten sich für den
Versuch mit Teiländerungen. In allen sechs Fällen waren
sämtliche 204960 Farbwörter mit der vollständigen
Neuzeichnung identisch. Bei zwei Fällen genügte sogar
die Bildumschaltung.

Ein isoliertes Hack-Unterprogramm führt die maskierten
Wortänderungen durch. In einem logischen RTL-Test mit
CPU und Speicherfenster benötigten 68 solcher Änderungen
23834 bis 24582 Takte. Das ist noch keine Messung der
gesamten Textverarbeitung: Die Überprüfung der beiden
Puffer, Sicherung neuer Pixel und Bildumschaltung fehlen.

[Versuch, Teilbildvertrag und Taktmessung](../Spec/atlas_writer_dirty_v1.md).
Die Optimierung bleibt bis zur Integration der sicheren
Pufferverwaltung deaktiviert.

# Entwicklungsnachtrag: Fehler müssen verständlich sein

Eine Zahl alleine erklärt noch keinen Fehler. Status 8
bedeutet bei Atlas BASIC eine Division durch null, beim
ATX3-Interpreter einen unzulässigen Präsentationsmodus und
beim Dateisystem sogar ein erfolgreich geprüftes Verzeichnis.
Deshalb braucht jede Diagnose die zugehörige Komponente
und einen eindeutig festgestellten Zustand. Der Zustand
„in Bearbeitung“ ist kein Erfolg, und ein Timeout beweist
nicht, dass ein übertragener Schreibauftrag wirkungslos war.

```mermaid
flowchart TD
 A["Komponente + Status + bestätigter Zustand"] --> B["Eindeutiger Diagnosecode"]
 B --> C["Ursache, Abhilfe, Datenzustand"]
```

**Beispiel:** Der bisherige BASIC-Interpreter meldete
`BASIC ERROR 8 LINE 3`. Im neuen ROM-Versuch zeigt er
stattdessen selbst die folgende Zeile an:

```text
BAS-008 DIVIDE BY ZERO LINE 3
ATLAS>
```

Im Programm wurde eine Division oder Restwertberechnung
mit dem Divisor null versucht. Der Programmierer prüft
den Divisor, bevor die Rechenoperation ausgeführt wird.
Beim Fehler werden weder das Ergebnis noch die gepufferten
PRINT-Ausgaben veröffentlicht. Eine zuvor angezeigte
INPUT-Aufforderung kann dagegen bereits sichtbar sein.

Der zentrale Katalog enthält zunächst 178 Statusbeschreibungen
aus 15 Bereichen. Neben Kurzcode und verständlicher Ursache
enthält jeder Eintrag eine Abhilfe sowie eine Aussage zur
Gültigkeit von Daten. Ist die genaue Ursache nicht belegt,
wird sie als unbestätigt gekennzeichnet. Die ausführliche
Beschreibung kann später über eine selten genutzte ROM-Routine
aufgerufen werden. Der neue BASIC-Kurztext ist bereits in einem
isolierten ROM-Kandidaten implementiert.

**Taktversuch:** Beim Fehler „Division durch null“, Zeile
256, sinkt der reine Formatierungsaufwand von 2144 auf 1494
logische CPU-Takte. Sechs normale Befehlsabläufe benötigen
im funktionalen Emulator dagegen exakt dieselbe Zahl von
Gastinstruktionen wie zuvor. Der längere Fehlertext selbst
benötigt zusätzliche Konsolenausgabe; neun vollständige
Fehlerabläufe zusammen kosten dadurch rund 0,09 % mehr.
Eine physische FPGA-Messung steht weiterhin aus.

[Fehlerkatalog, Zustandsvertrag und Versuche](../Spec/atlas_error_catalog_contract_v1.md).

# Entwicklungsnachtrag: Eine Prüfsumme ist noch kein Mount

Ein Dateisystem muss zwei verschiedene Fragen beantworten.
Ist die eingelesene Abbilddatei exakt diejenige, deren
SHA-256-Prüfsumme vorher unabhängig festgelegt wurde?
Und hat AtlasOS aus genau dieser Datei ein gültiges
Inhaltsverzeichnis eingelesen?

Bei einem neuen Mount bekommt der unveränderliche
Datenträger im Emulator eine neue Identität. Eine alte
Prüfquittung darf nicht wiederverwendet werden, auch wenn
die Bytes unverändert sind. Der Host kann für dieselbe
bereits geprüfte private Kopie ausdrücklich genau einen
neuen Mount vorbereiten. Anschließend muss der echte
Gastcode die Sektoren, Verzeichniseinträge und den
abgeschlossenen Mount nachweisen.

```mermaid
flowchart TD
 A["Geprüfte Abbilddatei"] --> B["MOUNT: neue Identität"]
 B --> C["Kopf, Einträge und Antwort prüfen"]
 C --> D["Host-Prüfquittung"]
```

Auch bei LOOKUP wird die Quittung während der vollständigen
Verzeichnisprüfung vorübergehend zurückgehalten. Erst wenn
alle Einträge und das Ergebnis übereinstimmen, ist sie
wieder gültig. Ein fehlender Dateiname ist dabei ein
zulässiges Ergebnis, eine fehlerhafte Zuordnung dagegen nicht.

**Versuch:** Ein leeres Verzeichnis und das maximale
AtlasFS-Verzeichnis mit 256 Einträgen wurden neben dem
SDK-Abbild geprüft. Der echte Gast verarbeitete insgesamt
868 beobachtete Verzeichniseinträge in fünf Vergleichsketten.
Pro Seite stimmten 87 Sektoren, also 22272 16-Bit-Wörter,
mit dem Original überein. Im SDK-Vergleich bleiben exakt
8521471 Gastinstruktionen auf beiden Seiten erhalten.

Eine absichtlich beschädigte Datei mit gültiger
Verzeichnismetadatenstruktur zeigt, warum noch eine weitere
Prüfung nötig ist: Der Mount gelingt, aber TYPE meldet beim
ungültigen Dateninhalt READ ERROR. Eine korrekte Prüfsumme
über ein bekanntes Abbild ersetzt also nicht die Dateiprüfung.

Die Prüfsicherheit besteht zunächst nur auf der Hostseite
im funktionalen Emulator. Der native Metadatenspeicher in
Bank 218 bleibt deaktiviert. Sein überprüftes Befüllen und
die sichere Freigabe müssen im nächsten Entwicklungsabschnitt
folgen. Schreibende Zugriffe auf echte SD-Karten sind nicht
Teil dieses Versuchs.

[Mount-Prüfvertrag und Versuche](../Spec/atlas_dos_verified_mount_v1.md).

# Entwicklungsnachtrag: Cursor-Striche statt Kopierarbeit

Zwei RGB332-Pixel passen bei gerader X-Koordinate in ein
16-Bit-Wort. Bei ungerader Koordinate werden das
niederwertige Byte des ersten und das höherwertige Byte
des zweiten Wortes verändert. Die Nachbarbytes bleiben
erhalten. Jede neue Zeile beginnt 427 Wörter später.

Statt den Bankselektor für jedes Pixelwort zweimal
umzustellen, speichert die neue Routine den Selektor einmal
und wechselt die Bank nur an einer 4096-Wort-Grenze.

```mermaid
flowchart TD
 A["Inaktives Ziel prüfen"] --> B["Alte Unterlage restaurieren, neue speichern und Cursor malen"]
 B --> C["Selektor zurückstellen und prüfen"]
```

**Messversuch:** Vier zuvor tatsächlich erfasste Writer-Bilder
benötigen pro Reparatur weiterhin 68 DDR-Lese- und 68
Schreibzugriffe. Selektor-Schreibzugriffe sinken von 136 auf
acht. Einschließlich Aufnahme der neuen Unterlage benötigt
die Reparatur 17038–17085 statt 23834–24582 logische Takte,
also rund 28–31 % weniger.

Der Vergleich verwendet denselben synchronen CPU-Kern und
das Bankfenster mit verzögerten simulierten Antworten.
Er ist weder eine FPGA-Messung noch ein vollständiger
Writer-Geschwindigkeitsvergleich.

Wenn der Bankselektor nicht korrekt zurückgelesen wird,
darf die Routine keinen Erfolg melden. Ein Speicherfehler
kann nach bereits ausgeführten Schreibzugriffen auftreten:
Der CPU-Bank-Adapter hält an, der Zustand bleibt ausstehend
und die Fläche darf nicht veröffentlicht werden.
162 isolierte Fälle prüfen auch solche Fehler.

Die Routine ist noch nicht im normalen Renderer eingebaut.
Ihre Testadressen überschneiden sich mit Textspeicher;
die Unterlagen beider Bildflächen benötigen eine geprüfte
Speicherbelegung.

[Versuchsvertrag und Taktbudget](../Spec/atlas_writer_dirty_strip_v1.md).

# Entwicklungsnachtrag: Funktionen mit gemeinsamem Code

Atlas C übersetzte bisher jeden Aufruf einer eigenen Funktion
als Kopie ihres Körpers. Das spart Rücksprungaufwand, kann
aber den verfügbaren Code- und Variablenspeicher aufbrauchen.
Atlas C 0.9 bietet deshalb einen zweiten Übersetzungsweg,
den der Programmierer ausdrücklich auswählen kann.

Der Compiler untersucht zuerst, welche Funktionen andere
Funktionen aufrufen. Der Graph darf keinen Zyklus enthalten.
Jede Funktion erhält einen festen eigenen Bereich für Parameter,
lokale Wörter und eine Nummer der Rückkehrstelle.
Sämtliche Argumente werden vollständig ausgewertet, bevor der
Aufrufer diesen Bereich verändert. Die Funktion gibt ein Wort
auf den Operandenstack zurück.

```mermaid
flowchart TD
 A["Argumente und Rücksprung-ID"] --> B["Gemeinsamer Funktionskörper"]
 B --> C["ID prüfen, festes Rücksprungziel"]
```

Der Compiler erzeugt eine Liste zulässiger Rückkehrstellen.
Es ist kein indirekter Sprung zu einer beliebigen vom Programm
übergebenen Adresse. Ein unbekannter Wert führt in den
Fehlerpfad des ATX-Interpreters. Das vorhandene ROM muss
für diese Erweiterung nicht verändert werden.

**Messversuch:** Vier Aufrufe derselben Funktion wurden mit
beiden Verfahren aus demselben Quelltext übersetzt. Bei
Eingabe 21 beträgt das Ergebnis jeweils 92.

| Verfahren | ATX-Instruktionen | Logische Takte |
|---|---:|---:|
| Inline | 92 | 16470 |
| Geteilt | 68 | 23242 |

Die geteilte Variante spart 96 Byte Programmcode, kostet aber
zusätzliche Ausführungstakte. Gemessen wurde im tatsächlichen
CPU-RTL-Test ohne Speicherwartezeiten, nicht auf dem FPGA.
Der Standard bleibt das schnellere Inline-Verfahren.

Das separate C-Lehrbuch veranschaulicht anhand eines lokalen
16-Wort-Arrays, wann die gemeinsame Funktion sinnvoll ist:
Vier Kopien des Arrays würden den 64-Wort-Rahmen des VM
überfüllen. Die gemeinsam genutzte Funktion liefert 42.

[Atlas C 0.9, Vertrag und Messdaten](../Spec/atlas_c_09.md).

# Entwicklungsnachtrag: Ein Instanzname ist auch ein Timingpfad

Ein SystemVerilog-Modul kann mehrfach instanziiert werden.
Der Modulname bezeichnet den Schaltungstyp, der Instanzname
ein konkretes Exemplar. Beide Namen sind Teil der
Hardwarebeschreibung.

Im Atlas16 verwendeten vier ältere Instanzen den Namen
`mailbox`. SystemVerilog reserviert dieses Wort für einen
Datentyp in der Simulation. Icarus akzeptierte die Deklaration,
Verilator meldete einen Syntaxfehler. Wir ändern ausschließlich
den Namen, nicht die Anschlüsse oder die Schaltung:

```systemverilog
// vorher: reserviertes Wort
atlas_audio_mailbox mailbox(/* Anschlüsse */);
// nachher: gleicher Schaltungstyp
atlas_audio_mailbox mailbox_inst(/* Anschlüsse */);
```

```mermaid
flowchart TD
 A["RTL: mailbox_inst"] --> B["Elaborierte Register-Hierarchie"]
 B --> C["Exakte Timing-Constraints und Prüfer"]
```

Die Umbenennung hat eine zweite Wirkung. Der Timing-Analyzer
findet Register über ihre Hierarchie, also über Modul- und
Instanznamen. Wäre nur das RTL geändert, würde eine alte
Constraint möglicherweise kein Register mehr auswählen. Eine
unbeabsichtigt nicht geprüfte Clock-Domain-Crossing-Verbindung
wäre die gefährliche Folge.

Darum wurden alle 180 zugehörigen Pfadreferenzen in
Timing-Kandidaten, Testhierarchien und Strukturprüfern
gemeinsam angepasst. Taktzuordnung, Datenbreite und
Ausnahmegrenzen ändern sich nicht. Die Tcl-Prüfung weist
absichtlich veraltete Namen ab, bevor sie eine einzige
Timing-Ausnahme ausgibt.

**Prüfergebnis:** Die 135 ausgewählten Design- und Testdateien
werden nun von Verilator geparst. Die bestehende
Grafik-Testhierarchie lässt sich elaborieren. Das ist noch kein
warnungsfreier Quartus-Build. Vor und nach der Umbenennung stimmen 6.622.402 RTL-Prüfungen
pro Durchlauf und sämtliche simulierten Abschlusszeitpunkte exakt überein.
Eine reale Timing-Abnahme erfordert weiter die synthetisierte
FPGA-Netzliste.

[HDL-Namenskorrektur und Prüfvertrag](../Spec/atlas_hdl_mailbox_name_v1.md).

# Entwicklungsnachtrag: Acht Bänke brauchen breitere Register

Mit acht 8-KiW-Bänken und 24 KiW gemeinsamem
Instruktionsspeicher ergeben sich 90.112 Wörter. Der 16-Bit-Lader kann
jedoch maximal 65.536 verschiedene Adressen darstellen.
Auch die Anzahl acht passt nicht mehr in drei Bits.
Die CPU selber sieht weiterhin nur 32 KiW; erweitert
wird ausschließlich die Ladeschnittstelle.

ATB2, die neue Registerbrücke, unterscheidet sich deshalb
durch eine eigene Versionskennung von ATB1. Das verhindert,
dass ein altes Hostprogramm versehentlich das neue
Registerformat verwendet.

| Feld | ATB1 | ATB2 |
|---|---:|---:|
| Ladeadresse | 16 Bit | 17 Bit |
| Seitenzahl | 3 Bit | 4 Bit |
| Geschriebene/geprüfte Wörter | je 16 Bit | je 17 Bit |
| Explizite Stagingfelder | 12 | 13 |

In der alten Brücke teilten sich Adresse und Instruktionswort
ein 32-Bit-Register. 17 Adressbits und 16 Instruktionsbits
passen nicht mehr gemeinsam hinein. Die neue Brücke
legt sie in zwei unabhängige Register. Die Zähler bekommen
ebenfalls getrennte Leseregister.

```mermaid
flowchart TD
 A["32-Bit-Registerbus: ATB2"] --> B["ATO2: 17-Bit-Adresse und 16-Bit-Wort"]
 B --> C["90.112 Wörter: Common + acht Bänke"]
```

Der vollständige Satz von 13 Stagingfeldern muss vor GO
vorliegen. Erst die Engine prüft den Upload und vergleicht den
Hash. COMMIT hält die CPU weiterhin an. Erst der ausdrückliche,
identitätsgeprüfte RUN-Acknowledge erlaubt die Ausführung.

Der kontrollierte RTL-Versuch lädt zwei vollständige Bilder
über ATB2 (12.261.711 Prüfungen). Er prüft die kritischen Zählerübergänge über
65.535, alle acht Bankselektoren und falsche oder unvollständige
Kommandos. Die bisherige ATB1-Brücke bleibt unverändert.
Die neue Brücke ist noch keine physische HPS-Schnittstelle.

[Registertabelle und Prüfvertrag ATB2](../Spec/atlas_overlay_register_bridge_v2.md).

# Entwicklungsnachtrag: Verzeichniseinträge zuerst prüfen

Beim Einbinden eines Datenträgers darf eine erfolgreich gelesene
Verzeichnistabelle noch nicht als freigegeben gelten. AtlasDOS trennt
daher das Erfassen (Staging) von der späteren Freigabe. Der
experimentelle DOS1f3-Pfad legt pro Verzeichniseintrag 16 Wörter in
der geschützten RAM-Bank 218 ab: 14 Wörter für Name, Metadaten und
Dateibereiche, zwei für die CRC32-Prüfsumme. Die Generation des
Datenträgers und der Index des Eintrags gehen ebenfalls in die
Prüfsumme ein. So wird ein gültiger, aber veralteter oder
vertauschter Datensatz nicht einfach akzeptiert.

```mermaid
flowchart TD
 A["Datenträgerbild"] --> B["Parser: Bank 218, Zustand 1 → 3"]
 B --> C["Unabhängiger Vergleich"]
 C --> D["Nachweis, kein Leserecht"]
 C --> E["Abweichung: verwerfen"]
```

Der Host vergleicht die tatsächlich geschriebenen Daten und nicht
nur die Prüfsumme, auch während der Erfassung. Er verändert die
Bank nicht. Der reine Staging-Nachweis kann niemals die
spätere Freigabe ersetzen. Der native Leser verweigert im Zustand 3
den Zugriff. Erst das nachfolgende Entwicklungsstadium prüft
eine ausdrückliche Freigabe.

| Einträge | Zusätzliche Gastinstruktionen beim Mount |
|---:|---:|
| 0 | 0 |
| 5 | 71.002 |
| 84 | 1.194.154 |
| 256 | 3.650.082 |

Der normale, nicht aktivierte Mount und gewöhnliche spätere
Dateisuche benötigen exakt die vorherige Anzahl an Instruktionen.
Der Sonderpfad misst Gastinstruktionen, keine realen FPGA-Takte.
Fünf Emulatorfälle umfassten 430 Einträge; der separate synchrone
RTL-Versuch führte 2.652.509 Prüfungen aus. Der physische SD-Treiber
und die dauerhafte Schreibfunktion bleiben getrennte Aufgaben.

[Prüfvertrag und reproduzierbare Tests](../Spec/atlas_dos_native_stage_v1.md).

# Entwicklungsnachtrag: Der Host prüft und bestätigt ROM-Daten

Die neue ATB2-Brücke besitzt getrennte 17-Bit-Adressen und Zähler.
Ein Hostprogramm darf eine mehrteilige Statusabfrage nicht blind als
ein gemeinsames Ergebnis behandeln. Es liest daher Status, Epoche
und Sequenz vor, zwischen und nach zwei vollständigen
Zähler-/Digest-Abfragen. Nur identische Werte werden angenommen.
Eine Epoche bezeichnet eine Ladeperiode; innerhalb dieser zählt die
Sequenz jeden Auftrag. Dadurch lässt sich eine alte Antwort von der
Antwort zum aktuellen Auftrag unterscheiden.

```mermaid
flowchart TD
 A["Host: 13 Felder + GO"] --> B["ATO2: Wort + Antwort"]
 B --> C["Prüfen und ACK: RUN erst danach"]
 B --> D["Fehler: Lease entziehen"]
```

Die CPU darf während des Ladens nicht aus einem nur teilweise
beschriebenen ROM laufen. COMMIT veröffentlicht das verifizierte
Bild, hält die CPU aber weiterhin an. Erst der ausdrücklich
bestätigte RUN-Auftrag erlaubt das Weiterlaufen. Auch ein
verlorener RUN-ACK ist gefährlich: Der Host kann nicht wissen,
ob die Freigabe bereits erfolgte. Statt den Auftrag zu wiederholen,
entzieht er dem Loader die Berechtigung und kontrolliert den
tatsächlichen Haltezustand.

| Messwert im logischen Versuch | Anzahl |
|---|---:|
| Wörter im ROM-Image | 90.112 |
| Aufträge und Bestätigungen | je 180.228 |
| Relative Register-Reads | 7.125.011 |
| Relative Register-Writes | 3.063.876 |
| Logische Simulatortakte | 10.189.904 |

Der vollständige Versuch prüft alle acht nativen Bank-Signaturen.
Die Messung betrifft das Laden des ROMs einschließlich Register- und
CPU-Testtakten, nicht die Ausführungszeit einer gewöhnlichen App
oder den realen ARM-/FPGA-Bus. Der bisherige ATB1-Host bleibt
unverändert. Taktübergreifender Transport und echte Hardwareabnahme
sind eigenständige nächste Schritte.

[Vertrag und Abnahmeprogramm](../Spec/atlas_overlay_register_client_v2.md).

# Entwicklungsnachtrag: Wann ist ein Fehler wirklich neu?

Ein Fehlercode ist nur zusammen mit seinem Entstehungszeitpunkt
aussagekräftig. RAM188 enthält beispielsweise 74 nach einem
BASIC-Fehler. Bei einem zweiten fehlerhaften Programm kann dort
erneut 74 stehen. Daraus allein lässt sich kein neuer Fehler ableiten.
Auch ein unveränderter Wert in RAM9990 beweist keine neue Division
durch null.

```mermaid
flowchart LR
 A["Befehl"] --> B["Status + Zähler"]
 B --> C["Leerlauf"]
 C --> D["Beleg"]
 A --> F["Halt"]
```

Der Shell-Ablauf schreibt den Status und erhöht den
Antwortzähler erst beim Verlassen der Ausgaberoutine. Der Textbildschirm
kann zu diesem Zeitpunkt noch eine ausstehende Veröffentlichung haben.
Erst nach dieser und dem tatsächlichen Rücksprung in die Eingabeschleife
darf der funktionale Simulator einen neuen Diagnosebeleg ausgeben.
Bei BASIC müssen zusätzlich alle vier neuen Ergebniswörter aus
den bekannten ROM-Schreibstellen stammen.

| Situation | Meldung |
|---|---|
| Division durch 0, neue Zeile 3 belegt | BAS-008, Zeile 3 |
| BASIC-Fehler, neue Detailwörter unklar | SH-074, ohne Zeile |
| Antwort belegt, Statusquelle unklar | SYS-000 |
| Quarantäne nach unsicherer Bankrückkehr | SYS-002, kein normaler Rücksprung |

Der Beleg ist eine unveränderliche Identität des vertrauenswürdigen
Simulator-Hosts. Ein neues Kommando, ein Reset oder ein Medienwechsel
entzieht ihm die Gültigkeit. Ein Schutzstopp der CPU darf nie als
fertiger Befehl interpretiert werden.

Im Versuch liefen 37 echte Shell-Befehle mit und ohne Beobachter:
je 31.583.286 Gastinstruktionen, bei identischen Bildinhalten und
Statuswerten. Der ROM-Inhalt blieb bytegleich. Das ist keine Messung
der zusätzlichen JavaScript-Arbeit oder des FPGA-Taktes. Ein späterer
nativer Diagnosebeleg braucht eine geschützte Speicherzuordnung
und eine eigene Abnahme.

[Vertrag, Tests und Fehlerkatalog](../Spec/atlas_error_receipt_contract_v1.md).

# Entwicklungsnachtrag: Verzeichnis prüfen ist nicht freigeben

Beim MOUNT liest AtlasDOS zuerst die Verzeichnisdaten. Der
Versuch DOS1f4a prüft sie vor einer späteren Freigabe zusätzlich
im geschützten RAM. Eine erfolgreiche Prüfung ist noch keine
Berechtigung, eine Datei zu öffnen.

```mermaid
flowchart TD
 A["MOUNT: erfassen"] --> B["2 / 3: bereitgestellt"]
 B --> C["3: Prüfauftrag"]
 C --> D["Bank 218 lesen + CRC"]
 D --> E["4 / 4: geprüft"]
 D --> F["Fehler: entziehen"]
```

| Wort | Bedeutung im Versuch |
|---|---|
| RAM3254 = 2 | Erfassen erlaubt, Lesen gesperrt |
| RAM3254 = 3 | einmaliger Prüfauftrag |
| RAM3254 = 4 | Prüfauftrag verbraucht |
| RAM3521 = 4 | geprüft, nicht freigegeben |

Die Assembler-Routine liest pro Datensatz 16 Wörter (14
Metadatenwörter und zwei Prüfsummenwörter) über Bank 218.
Sie berechnet CRC32 aus den Metadaten, der Generation des Mediums
und der Datensatznummer. Erst nach allen Datensätzen schreibt sie
RAM3254 und zuletzt RAM3521. Der Simulator vergleicht unabhängig
alle tatsächlich gelesenen Wörter und beobachtet die echten
Schreibbefehle. Ein manipulierter Rücksprung allein genügt nicht.

Bei 84 Einträgen kostet dieser kalte Prüfpfad zusätzlich 1.145.484
funktionale Gastinstruktionen, bei 256 Einträgen 3.500.572.
Ein gewöhnlicher, nicht aktivierter MOUNT oder LOOKUP benötigt
sechs zusätzliche Instruktionen am Ende der Antwort; die
Tastatur-Polling-Routine bleibt unverändert. Das ist keine
Messung auf dem DE10-Nano.

Die nächste Stufe muss den Zugriff selbst ausdrücklich freigeben
und ihn beim Medienwechsel, bei fehlerhaften Daten oder beim Ende
der Besitzberechtigung entziehen. Bis dahin bleibt die native
Dateischnittstelle gesperrt. [Vertrag und Messungen](../Spec/atlas_dos_native_check_v1.md).

# Entwicklungsnachtrag: Acht ROM-Bänke über zwei Takte laden

Der Hack+-Prozessor arbeitet mit 16 Bit. Das bedeutet nicht,
dass auch die Schnittstelle des ARM-Prozessors 16 Bit breit
sein muss: Der relative Registerbus benutzt 32 Bit. ATB2 trennt
Adress- und Datenregister für die 90.112 Wörter des ROMs.
Die bestehende Übertragung ist davon unabhängig.

```mermaid
flowchart LR
 H["Host-Takt"] -->|44 Bit| C["Mailbox"]
 C --> D["Atlas-Takt"]
 D --> R["ATB2 / ATO2"]
 C -->|32 Bit| H
```

Die 44 Bits bestehen aus sechs Adressbits, zwei Lese- und
Schreibsignalen, vier Byte-Enable-Bits und 32 Datenbits. Ein
Steuersignal wechselt, wenn die Quelle einen Auftrag in der
Mailbox ablegt. Dieses Signal wird über zwei Flipflops in den
anderen Taktbereich übernommen. Die Nutzdaten selbst bleiben
währenddessen unverändert. So benötigt der Empfänger keine
44 unabhängigen Daten-Synchronisierer.

Ein übernommener Registerzugriff ist noch kein abgeschlossenes
Ladekommando. ATO2 kontrolliert zusätzlich Epoche, Sequenz,
Adresse, Daten, SHA-256, Reihenfolge und die erwartete Antwort.
Die CPU bleibt angehalten, bis die bestätigte RUN-Antwort mit
ihrer passenden Identität quittiert wird. Verliert der Host seine
Berechtigung noch vor diesem Quittiertakt, bleibt die CPU stehen.

Der logische Versuch lädt und prüft das vollständige Acht-Bank-ROM
zweimal je Taktverhältnis. Der erste Lauf wechselt tatsächlich
alle acht Bänke und schreibt zwei unabhängige Signaturmasken.
Der zweite Lauf entzieht die Berechtigung vor der RUN-Quittierung.


| Test-Halbperioden Host / Atlas | Logische Atlas-Takte im Gesamtversuch |
|---|---:|
| 7 ns / 11 ns | 81.461.497 |
| 13 ns / 5 ns | 176.058.788 |

Beide Versuche quittieren je 360.461 typisierte Antworten.
Die unterschiedlichen logischen Taktzahlen ergeben sich aus
der jeweiligen Taktrelation, den Übergabezyklen und dem
Warten auf den Host. Sie sind keine gemessenen FPGA-Takte.
Vor dem Hardwareeinsatz müssen noch die tatsächlichen
Synchronisierer und Datenlaufzeiten in TimeQuest geprüft werden.
[Versuch, Schnittstellen und Messungen](../Spec/atlas_overlay_register_cdc_v2.md).

# Entwicklungsnachtrag: Kalte ROM-Routinen auslagern

Ein Bytecode-Befehl, der in jeder Schleife gebraucht wird, gehört
möglichst in den gemeinsamen ROM-Bereich. Ein vollständiger
Verzeichnis-Prüflauf ist dagegen selten. Er benötigt viel
Programmcode, aber nur nach einem ausdrücklich beauftragten MOUNT.

```mermaid
flowchart TD
 A["Bank 3: Verteiler"] -->|Common: zu 4| B["Bank 4: CRC"]
 B -->|Common: zu 3| C["Bank 3: Rückkehr"]
```

| ROM-Bereich | Vorher (Wörter) | Nachher (Wörter) |
|---|---:|---:|
| Common | 24.271 | 24.351 |
| Bank 3 | 8.025 | 7.530 |
| Bank 4 | – | 597 |

Der Assembler legt die Prüfung vollständig in Bank 4. Auch die
CRC-Schleife bekommt eine lokale Kopie. Sie kehrt über eine im RAM
gesicherte Befehlsadresse zurück; stünde der Rücksprung plötzlich in
einer anderen Bank, würde dieselbe Adresse anderen Code bezeichnen.

Die beiden Bankwechsel laufen über gemeinsamen Code. Dieser sichert
D, schreibt die neue Banknummer, liest sie zur Kontrolle zurück und
stellt D wieder her. Der gewöhnliche Rücksprung in Bank 3 bleibt
unverändert. Für jede erfolgreiche Prüfung kommen genau 34
Gastinstruktionen hinzu. Gewöhnlicher Boot, MOUNT, LOOKUP, Writer und
BASIC zeigen im paarweisen Versuch keine zusätzliche Gastinstruktion.

Die drei übrigen neuen Bänke haben absichtlich gesperrte Einsprünge.
Der Prüflauf ist weiterhin keine Dateifreigabe: Erst eine spätere
Routine darf aus einem aktuellen Nachweis und einem gültigen
Besitzer eine Leseberechtigung machen. Die Rechnung ausgewählter
ROM-Wörter ersetzt zudem nicht den tatsächlichen FPGA-Fitter.
[Quellen, Abnahme und Zyklusbudget](../Spec/atlas_dos_native_check8_v1.md).

# Entwicklungsnachtrag: Verzeichnisnachweis und Programmladen

Ein geladenes Verzeichnis ist nicht gleichbedeutend mit einer
Leseberechtigung. Beim alten LOOKUP wird der bisherige Nachweis
ungültig. Auch der Programmstarter benutzt LOOKUP: Er sucht zunächst
den Dateinamen, liest dann das Programm und vergibt erst später einen
Besitzer für die Anwendung.

```mermaid
flowchart TD
 A["MOUNT: geprüft"] --> B["LOOKUP: Nachweis widerrufen"]
 B --> C["Bank 4: erneut lesen und CRC prüfen"]
 C --> D["Geprüft, noch keine Berechtigung"]
```

Ein ausdrücklich beauftragter Prüflauf beobachtet jetzt die fünf
wirklichen Ergebnis-Schreibbefehle und den abschließenden Status 9.
Der Host stellt danach nur die vier aktuellen Generationswörter und
Marker 5 wieder bereit. Die CPU entnimmt die Anzahl der Verzeichniseinträge
selbst dem geprüften Kopf, liest alle 16 Wörter jedes Eintrags aus der
schreibgeschützten Datenbank und kontrolliert die CRC. Marker 4 und
Zustand 4 werden erst am Ende gesetzt. Eine zweite, unabhängige
Prüfung der gespeicherten Werte erkennt auch eine später manipulierte
CRC. Bei einem fehlenden Dateinamen gibt es keinen neuen Nachweis.

| Einträge | Zusätzliche Gastinstruktionen |
|---:|---:|
| 5 | 68.688 |
| 84 | 1.145.851 |
| 256 | 3.500.610 |

Das sind bewusst kalte Prüfungen, nicht der Preis eines einzelnen
Dateizugriffs. Ein gewöhnliches LOOKUP benötigt nur sechs zusätzliche
Instruktionen. Der reale Writer-Test verbraucht 81 von rund 42,8
Millionen Instruktionen zusätzlich; BASIC zwei von rund 25,9 Millionen.
Der achtseitige ROM-Entwurf beansprucht 24.402 gemeinsame Wörter.
Der Test hat auch einen tatsächlichen ATX3-Programmstart beobachtet:
Der alte Nachweis bleibt widerrufen, wenn die Anwendung ihren Besitzer
bekommt. Die produktive Dateifreigabe und Hardwareabnahme stehen aus.
[Register, Versuch und exakte Messung](../Spec/atlas_dos_native_lookup_recheck_v1.md).

# Entwicklungsnachtrag: Die Unterlage des Textcursors

Wenn ein Cursor über ein Schriftzeichen wandert, darf er dieses
nicht dauerhaft übermalen. Der Renderer speichert deshalb genau die
verdeckten Pixel der inaktiven Bildfläche. Bei ungeradem X erstrecken
sich zwei benachbarte Pixel über zwei 16-Bit-Wörter; eine Maske erhält
jeweils das unbeteiligte Nachbarpixel. Je Bildfläche genügen bis zu
64 Wörter für einen maximal 32 Zeilen hohen Cursorstreifen.

```mermaid
flowchart TD
 A["Inaktive Fläche: Unterlage lesen"] --> B["Vollständiges Bild präsentieren"]
 B --> C["ACK und zwei VBlank-Ereignisse"]
 C --> D["Selektor zurücklesen, gültig setzen"]
```

Der neue native Prüfkandidat erfasst diese Unterlage vor dem
ursprünglichen Malbefehl. Die Datenbank ist während der Aufnahme
schreibgeschützt. Erst wenn die unveränderte PRESENT-Routine den
Wechsel quittiert und zwei verschiedene VBlank-Ereignisse beobachtet
hat, darf der Kernel den zugeordneten Datensatz als gültig markieren.
Auch der Instruktionsbankselektor muss vorher korrekt zurückgestellt
sein. In 14 wirklichen Writer-Bildern stimmten beide Bildflächen
vollständig überein; 13 Unterlagen wurden aufgenommen und bestätigt.
Das kostet zunächst rund 3.100 bis 3.600 zusätzliche Gastinstruktionen
pro geändertem Bild, denn noch wird das gesamte Bild gezeichnet.

**Wichtig: Speicher besitzt eine Lebensdauer.** Die 224 lokalen
Wörter liegen im Bereich des BASIC-Zeilenindex. Ein Programm mit
251 Zeilen überschreibt diesen Bereich absichtlich, nachdem Writer
beendet wurde. Der Test entdeckte dabei einen älteren Fehler: Der
Index überschreibt auch DOS-Arbeitswörter. Im unveränderten DOS1f0
und im neuen Grafikkandidaten hält die nächste Dateisuche sicher an,
weil RAM3277 einen falschen Wert enthält. Bevor die Cursor-Unterlage
für eine echte Reparatur genutzt oder ein Release erstellt wird,
muss die gemeinsame Speicherbelegung vollständig getrennt werden.
[Schaltungstest, Adressen und Zeitbudget](../Spec/atlas_writer_dirty_receipt_v1.md).

# Entwicklungsnachtrag: Exklusiver BASIC-Arbeitsspeicher

Ein gemeinsam genutzter Speicherbereich braucht eine klar begrenzte
Lebensdauer. Die BASIC-Laufzeit verwendet ihren Zeilenindex von
RAM2304 bis RAM4095. DOS und der Grafikdienst benötigen einen Teil
desselben Bereichs jedoch später wieder. Das Programm mit 251 Zeilen
hat gezeigt, dass ein ungeprüft wiederverwendetes Wort einen falschen
Busy-Zustand vortäuschen konnte. Einfach das Busy-Bit zu löschen wäre
gefährlich, wenn tatsächlich noch eine Übertragung läuft.

```mermaid
flowchart TD
 A["Dienste nachweislich inaktiv"] --> B["Drei Zähler sichern, Phase setzen"]
 B --> C["BASIC: exklusiver Zeilenindex"]
 C --> D["INPUT kann pausieren, Phase bleibt"]
 D --> E["Terminal: Bereich löschen, Zähler zurück"]
```

Vor dem eigentlichen BASIC-Start prüft der Kernel deshalb die
Datei- und Gerätezustände, die Besitzer und die Busy-Wörter. Nur wenn
kein konkurrierender Auftrag läuft, sichert er die drei zuletzt
vergebenen Nummern im Bereich RAM9927 bis RAM9929. Ihre bitweisen
Komplemente dienen der Konsistenzkontrolle. RAM9926 wird zuletzt auf
1 gesetzt. Während INPUT wartet, bleibt diese exklusive Phase aktiv;
DOS- und Grafikdienste dürfen den Index nicht als eigene Daten lesen.

Nach Erfolg, Fehler oder Abbruch prüft der Kernel die Sicherung und
löscht genau 640 wiederverwendete Wörter. Die drei Zähler werden
unverändert zurückgeschrieben, damit alte Dateihandles oder Besitzer
nicht versehentlich wieder dieselbe Nummer erhalten. Erst am Ende
wird das Phasenwort gelöscht. Der echte 251-Zeilen-Test läuft jetzt
in zwei getrennten Prüfbildern durch und kann anschließend erneut
Programme starten. Im Vier-Bank-Bild kostet der Test 15.843 zusätzliche
Gastinstruktionen; bei einem vollständigen Writer-Test beträgt der
Mehrbedarf knapp ein halbes Prozent. Die physische Abnahme und die
Verknüpfung mit der späteren DOS-Lesefreigabe stehen noch aus.
[Speichervertrag, Test und Zyklusbudget](../Spec/atlas_basic_dos_phase_v1.md).

# Entwicklungsnachtrag: Direkte Rücksprungvermittlung für Atlas C

Die Prozessorhardware und die ATX2-ABI bleiben unverändert. Der
C-Crosscompiler kann schon eine nichtrekursive Funktion einmal
übersetzen und ihren statischen Rahmen von mehreren Aufrufstellen
wiederverwenden. Vor dem Rücksprung prüfte er bisher die gespeicherte
Kennzahl mit EQ, einem bedingten JZ und einem weiteren JMP. Der neue
optionale Verteiler verwendet SUB und JZ: Zwei 16-Bit-Wörter haben
genau dann die Differenz Null, wenn sie bitweise gleich sind.

```mermaid
flowchart TD
 A["Ergebnis auf Stack, feste ID aus Rahmen"] --> B["SUB mit erlaubter ID"]
 B --> C{"Null?"}
 C -->|Ja| D["Statisch bekanntes Sprungziel"]
 C -->|Nein| E["Nächste ID oder Stackfehler"]
```

Jede Prüfung verbraucht nur ihre Differenz, nicht das Rückgabeergebnis.
Die Sprungadresse ist weiterhin ein festes Ziel im erzeugten Programm.
Fehlerhafte IDs werden vor der Veröffentlichung eines Ergebnisses
abgelehnt. Weder ein neuer Hardwarebefehl noch zusätzlicher ROM-
Speicher ist nötig. Aufrufgraph und Parameterrahmen bleiben
unverändert, die bisherige gemeinsame Übersetzung und die
Inline-Variante sind weiterhin bitidentisch reproduzierbar.

Bei den drei früheren C09-Vergleichen sinkt die Zahl statischer
ATX-Instruktionen jeweils um vier und die Zahl der CPU-Takte um
1.086. Weitere Fälle ergeben zusammen eine gemessene Einsparung
von 4,67 bis 7,73 Prozent gegenüber dem älteren gemeinsamen
Verteiler. Kleine Funktionen bleiben meist schneller inline
übersetzt; die neue Option dient dem platzsparenden gemeinsamen
Rahmen. Alle Messungen sind isolierte RTL-Ausführungen ohne
Buswartezeiten, keine physische Zeitmessung. Das eigenständige
C-Lehrbuch erklärt diese Idee in Lektion 11.
[Compilervertrag und Zyklusbudget](../Spec/atlas_c_010.md).

# Entwicklungsnachtrag: Dateinachweis und BASIC-Phase

Ein geprüftes Verzeichnis ist noch keine Freigabe für eine Datei.
Beim Übergang von der Dateisuche zum laufenden BASIC-Programm muss
AtlasDOS deshalb auch einen zuvor geprüften, bereits widerrufenen
Zustand sicher von einem aktiven Dateiauftrag unterscheiden. Der
Host verwirft am nachgewiesenen Einstieg seine Prüfbelege; die
Kennung des unveränderten Datenträgers wird erneuert. Alte Belege
können nicht als neue Freigabe dienen.

```mermaid
flowchart TD
 A["Datei geladen; alter Prüfbeleg widerrufen"] --> B["Host: Belege und alte Kennung verwerfen"]
 B --> C{"Alle Aufträge beendet?"}
 C -->|Nein| D["Abbruch ohne fremden Zustand zu löschen"]
 C -->|Ja| E["BASIC-Phase exklusiv; INPUT hält sie"]
 E --> F["Ende: Index löschen, Zähler wiederherstellen"]
 F --> G["Neue Dateisuche mit frischem Nachweis"]
```

Ein inaktiver Prüfzustand 4 darf nur dann gelöscht werden, wenn
keine gültige Kennung, kein laufender Auftrag und keine offene
Besitzer- oder Dateireferenz existieren. Die frühere Zahl der
Verzeichniseinträge muss mit beiden vom alten Dateidienst
geprüften Zählern übereinstimmen und höchstens 256 betragen.
Unbekannte Zustände werden nicht einfach auf Null gesetzt. Erst
nach dieser Kontrolle erhält BASIC den exklusiven Arbeitsbereich.
Auch während einer INPUT-Pause kann der Host die gemeinsam
genutzten Indexwörter nicht für eine neue Dateifreigabe verwenden.

Die Prüfung verwendet ein 251-zeiliges BASIC-Programm, vier
verschiedene Ausgangszustände einschließlich tatsächlicher erneuter
Verzeichnisprüfung, Fehler- und INPUT-Fälle sowie nachfolgend einen
echten Programmstart. Der alte Stand blieb dort stehen; der neue
bewahrt Bildschirm, Daten und Besitzerzähler. In der isolierten
RTL-Abnahme wurden 3.801.307 Prüfungen ausgeführt. Der lange
Programmablauf kostet zusätzlich 15.871 Gastinstruktionen (0,78 %),
der vollständige Writer-Test etwa 0,47 % mehr. Das sind gemessene
Simulator- bzw. RTL-Werte, keine Messung am realen FPGA.
[Zustandsvertrag, Reproduktion und Taktbudget](../Spec/atlas_dos1f4_basic_phase_v1.md).

# Entwicklungsnachtrag: Vom Dateinachweis zum Programmstart

Der Verzeichnisnachweis beschreibt nur, welche Datei an welcher
Stelle liegen soll. Ein sicherer Programmstart muss zusätzlich
feststellen, dass der tatsächliche Ladevorgang genau diese Datei
verwendet hat. Atlas16 erhält im isolierten Simulator-Prüfstand
einen hierfür getrennten Beleg. Er verknüpft den geprüften
Datenträger, den angeforderten Dateinamen und Betriebsmodus mit
den tatsächlich beobachteten Ladeoperationen.

```mermaid
flowchart TD
 A["Dateiname, Modus und geprüfter Datenträger"] --> B["Verzeichnis und exakte Sektoren prüfen"]
 B --> C["Native Wortkopie, Prüfsumme, Status12"]
 C --> D["ATX3-Instruktionen validieren und kopieren"]
 D --> E["Neuen Besitzer vergeben; Darstellung fertig"]
 E --> F["Separater Nachweis, keine native Lesefreigabe"]
```

Der Dateidienst liest bis zu acht Sektoren in den Ladebereich
RAM4096 bis RAM6143. Er prüft die tatsächliche Dateilänge, die
Prüfsumme und die Nullbytes hinter dem Dateiende. Der ATX3-Lader
validiert jede Instruktion und kopiert anschließend ausschließlich
die echten Programmdaten. Bei einem maximal großen Programm
verteilen sich 2.048 Wörter auf die Bereiche RAM14752 bis RAM16383
und RAM2368 bis RAM2783. Erst der tatsächliche Übergang zum
laufenden Programm mit neu vergebenem Besitzer und abgeschlossener
Darstellungsroutine erlaubt den getrennten Prüfbeleg.

Eine korrekte Prüfsumme allein ist kein ausreichender Nachweis:
Wird in zwei Wörtern je eins hinzugefügt beziehungsweise
abgezogen, bleibt die Summe gleich. Der Prüfbetrieb vergleicht
deshalb die tatsächlichen Wortzugriffe mit der unveränderten
Dateikopie. Auch eine nachträglich wiederhergestellte Speicherzelle
kann eine falsch ausgeführte Schreiboperation nicht verbergen.
Die getrennte Host-Erweiterung benötigt keine neuen Gastbefehle;
alle gepaarten regulären Programmstarts haben identische
Gastinstruktionszahlen. Sie erteilt jedoch noch keine native
Dateifreigabe und ist keine physische Hardwareabnahme.
[Prüfvertrag und Reproduktion](../Spec/atlas_dos1f4_app_proof_v1.md).

# Entwicklungsnachtrag: Eine native Lesefreigabe pro Besitzer

Der getrennte Nachweis des Programmstarts erlaubt nun in einem
isolierten Prüfstand eine bewusst angeforderte native Lesefreigabe.
Die Kennung des laufenden Programms (Besitzer) und der tatsächlich
aktive Text- oder Grafikmodus werden dabei mit dem geprüften
Dateiverzeichnis verbunden. Ein früherer Besitzer erhält nicht
automatisch die Zugriffsrechte des nächsten Programms.

```mermaid
flowchart TD
 A["Geprüfter Start und ausdrücklicher Auftrag"] --> B["Native Prüfung von Besitzer und Modus"]
 B --> C["Geschützte Verzeichnisbank erneut lesen"]
 C --> D["Besitzer, Modus und Lesefreigabe speichern"]
 D --> E["READY zuletzt veröffentlichen"]
 E --> F["Private Dateisuche und Leseoperation"]
 F --> G["Besitzerende oder Moduswechsel: Freigabe widerrufen"]
```

Das Statuswort READY wird erst als letztes geschrieben. Dadurch
kann keine private Dateifunktion einen teilweise aufgebauten
Nachweis verwenden. Die geprüften Dateimetadaten liegen in Bank
218; die eigentliche Dateilesefunktion nutzt über die native
Sektorsteuerung einen getrennten geschützten Zwischenbereich in
Bank 219. Ein Besitzwechsel entzieht die Freigabe, ohne einen
bereits begonnenen Geräteauftrag einfach zu vergessen.

Im funktionalen Prüfstand wurde der tatsächliche Programmstart
mit der erneuten Prüfung von 84 Verzeichniseinträgen verbunden.
Die private Suchfunktion fand eine 36 Byte lange Datei; alle 18
Wörter ließen sich korrekt lesen. Falsche Datei-Handles und ein
Zugriff hinter dem Ende wurden abgewiesen. Der zusätzliche Aufwand
für die Freigabe entsteht einmal je Besitzer, nicht bei jedem
Wort. Der normale Programmablauf ohne Lesefreigabe benötigte im
Vergleichstest nur 14 zusätzliche Gastinstruktionen. Die native
CPU-/Speichersimulation prüfte 4.300.292 Bedingungen. Diese
Prüfstände sind keine physische Hardwareabnahme und noch kein
freigegebener öffentlicher Betriebssystemaufruf.
[Prüfvertrag und Taktbudget](../Spec/atlas_dos1f4_owner_publish_v1.md).

# Entwicklungsnachtrag: Gemeinsames ROM gezielt entlasten

Beim achtseitigen Instruktionsspeicher sieht die CPU immer
dieselben 24.576 gemeinsamen Wörter und eine ausgewählte Bank
von 8.192 Wörtern. Die gesamte Kapazität von 176 KiB ist daher
nicht dasselbe wie der Platz für gemeinsamen Programmcode. Vor
diesem Schritt waren dort noch drei Wörter frei. Ein häufig
benötigter Fenster-, Text- oder Rechendienst soll deshalb nicht
bei jedem Aufruf die Bank wechseln. Ein selten angezeigter
Fehler- oder Hilfetext verträgt dagegen eine kurze zusätzliche
Wartezeit.

```mermaid
flowchart TD
 A["Basis-ROM: Meldungsnummer, freie Schleuse und Aufruferbank prüfen"] --> B["Bank 4: feste Meldungsdaten vorbereiten"]
 B --> C["Basis-ROM: Aufruferbank prüfen, wiederherstellen und Text ausgeben"]
```

Der Assembler legt die selten benötigten Vorbereitungen für
29 Meldungen in Bank 4 ab. Ihre ursprünglichen Einsprungmarken
bleiben im gemeinsamen Speicher. Die Vergleichsfolge verzweigt
nur zu fest benannten Zielen; der Programmzähler erhält
keine Adresse aus einer beliebigen Datentabelle. RAM 3526 zeigt
durch den Wert 2 die belegte Meldungsschleuse an; bei 1 gehört
sie einem Dateisystemdienst. Erst nach geprüfter Rückkehr zur
ursprünglichen Bank werden die temporären Wörter gelöscht.
Der Timer-Interrupt kann währenddessen eintreten, ohne diese
Wörter oder die Instruktionsbank zu verändern.

| Bereich | Vorher | Nachher |
|---|---:|---:|
| Gemeinsames ROM, frei | 3 Wörter | 270 Wörter |
| Bank 4, belegt | 1.881 Wörter | 2.953 Wörter |

Die 267 frei gewordenen Wörter entsprechen 534 Bytes. Im
synchronen RTL-Vergleich (232 Paare) wurden identische
Meldungsdaten und Rückkehrzustände nachgewiesen. Die kalte
Vorbereitung benötigt 192 bis 198 zusätzliche Instruktionen.
Bei den getrennt gezählten häufigen Vordergrundpfaden von
DIR, erfolgreichem TYPE, BASIC und zwölf Writer-Ereignissen
änderte sich die Instruktionszahl nicht. RTL-Takte sind hier
keine gemessenen Takte auf dem DE10-Nano.

**Übung:** Warum genügt es nicht, nach der Meldung nur zu einem
gemeinsamen Programmabschnitt zurückzuspringen? Was geschieht,
wenn dieser später einen absoluten Rücksprung in Bank 1 ausführt?
Lösung: Ohne Wiederherstellung der ursprünglichen Bank würde
dieselbe Adresse nun Code aus Bank 4 lesen. Die Rückkehrschleuse
prüft deshalb den Bankselektor vor der Fortsetzung.
[Prüfvertrag und messbare Taktbudgets](../Spec/atlas_cold_messages_v1.md).

# Entwicklungsnachtrag: Warum eine Prüfsumme allein nicht genügt

Das Lesen einer Datei ist erst dann verlässlich, wenn die Daten
wirklich zu der ausgewählten Datei gehören. Eine additive
16-Bit-Prüfsumme kann zwei Fehler verbergen: Wird das erste Wort
um eins erhöht und das zweite um eins erniedrigt, bleibt die Summe
unverändert. Im bisherigen isolierten Dateiprüfstand gelang genau
dieser Versuch: Aus dem Wort 25.924 wurde 25.925, obwohl das
native Dateiergebnis erfolgreich war. Die Kontrolle des
Zwischenspeichers allein erkannte den Fehler nicht, weil auch der
Sektor-Zwischenspeicher bereits verändert war.

```mermaid
flowchart TD
 A["Unveränderliche Testdatei: Soll-Wörter"] --> B["Tatsächliche Sektorzugriffe und HAL-Puffer prüfen"]
 B --> C["Bank 219: jedes geschriebene und rückgelesene Wort vergleichen"]
 C --> D["Geprüfter Rücksprung: private Lesebestätigung"]
```

Der neue Prüfstand verwendet zusätzlich die unveränderte
Datenträgerkopie als unabhängige Referenz. Er verfolgt die tatsächlich
ausgeführten Lese- und Schreibinstruktionen, die Sektornummern und
den geschützten Zwischenbereich. Auch das Auslesen einzelner
Wörter über den Datei-Handle wird überprüft. Die Bestätigung
entsteht erst nach dem tatsächlichen Rücksprung der nativen
Routine; eine vorgetäuschte erfolgreiche Statusmeldung genügt nicht.

Acht gepaarte Programmläufe lasen Dateien von null bis 4.096
Bytes. Insgesamt wurden 15 Sektoren mit 3.840 Wörtern geprüft
und 2.854 Dateiwörter über den Handle abgerufen. Der normale
Gastcode benötigte keine zusätzlichen Instruktionen. 35 weitere
Prüfszenarien deckten unter anderem falsche Sektoradressen,
veränderte Daten, unterbrochene Aufträge und ungültige Handles ab.
Dies ist ein funktionaler Host-Prüfstand, keine vollständige
Hardwareabsicherung und noch keine öffentliche Datei-API.

**Übung:** Weshalb darf ein Schreibfehler nicht einfach ein
Erfolgsergebnis erzeugen? Was sollte beim Fehler mit der
bisherigen Datei geschehen? Diskutiere den Unterschied zwischen
einem vorübergehenden Lesefehler, einer schreibgeschützten Zone
und einem dauerhaft nicht nutzbaren Cluster.
[Prüfvertrag und Fehlerpolitik](../Spec/atlas_dos1f4_file_proof_v1.md).

# Entwicklungsnachtrag: Dateien sicher speichern

Viele Betriebssysteme überschreiben Daten direkt auf dem
Datenträger. Ein Schreibfehler im falschen Augenblick kann
dabei sowohl die bisherige als auch die neue Datei beschädigen.
Für die bisher unveränderlichen AtlasFS-Datenträgerabbilder
wählen wir zunächst einen anderen Weg: ein neues, vollständiges
Abbild erzeugen, prüfen und erst dann als aktuelle Generation
kennzeichnen. Das bisherige Abbild wird nicht überschrieben.

```mermaid
flowchart TD
 A["Alte Generation: unveränderlich"] --> B["Neue Datei kopieren, Sektoren schreiben und rücklesen"]
 B --> C["Neue Generation dauerhaft ablegen"]
 C --> D["CURRENT atomar umschalten und erneut prüfen"]
```

Der Umschaltpunkt ist die entscheidende Grenze. Vorher bedeutet
ein Fehler, dass der alte Zeiger erhalten bleibt. Ein Fehler
während oder nach der Umschaltung bedeutet dagegen, dass das
Ergebnis zunächst ungewiss ist. Statt blind erneut zu schreiben,
prüft der Host beim Wiederanlauf den Zeiger und das vollständige
Abbild. Auch eine bereits geöffnete alte Dateisystemgeneration
bleibt für den lesenden HPS-Dienst unverändert.

Der neue Linux-Prüfstand behandelt Schreibschutz, gesperrte
logische Sektoren, vorübergehende E/A-Fehler, Zeitüberschreitungen
und fehlenden Speicherplatz getrennt. Wenn das Verzeichnis
bereits geprüft ist, nennt die Fehlerbeschreibung auch die
betroffene Datei. Ein vorübergehender Fehler wird nicht als
dauerhaft defekter Sektor eingetragen. AtlasFS v1 kann keine
Lücken in seiner Ablage überspringen; bei gesperrten Sektoren
wird die neue Generation daher vor dem Schreiben abgelehnt.

21 Testgruppen, sechs tatsächliche Prozessabbrüche und sieben
gezielt fehlerhafte Implementierungsvarianten wurden geprüft.
Auch die maximale v1-Abbildgröße von 32.767 Sektoren wurde
geschrieben, wieder geöffnet und byteweise geprüft. Diese
Transaktion arbeitet auf regulären Dateien eines geeigneten
Linux-Dateisystems; sie ist noch kein nativer Schreibbefehl
und kein Beweis für Stromausfallsicherheit auf einer SD-Karte.
[Prüfvertrag und Fehlerpolitik](../Spec/atlasfs_generation_v1.md).

# Entwicklungsnachtrag: Hardware oder Software? Zeit als Währung

Die gleiche Berechnung kann man am Atlas16 auf mehreren Wegen
ausführen. Eine CPU ist eine relativ kleine Schaltung, die viele
unterschiedliche Programme verarbeitet. Eine spezialisierte
FPGA-Schaltung kann dagegen mehrere Gatter gleichzeitig benutzen
und mit jedem Takt eine Teilaufgabe erledigen. Der HPS auf dem
DE10-Nano stellt zusätzlich bereits fest verdrahtete Hardware
bereit, darunter die Fließkommaeinheit der ARM-CPU.

```mermaid
flowchart TD
 A["AtlasOS: identische Dienstsemantik"] --> B["Hack+ Assembler: flexibel"]
 A --> C["FPGA-Schaltung: parallele Logik"]
 A --> D["HPS: ARM-Software"]
 D --> E["Feste HPS-Hardware: VFP, DDR, SD, Ethernet"]
 B --> F["Ergebnis, Fehlerstatus und Zeit messen"]
 C --> F
 E --> F
```

Ein wichtiger Grundsatz: Die Dauer der **gesamten**
Operation zählt. Ein Coprozessor benötigt Befehle, Operanden und
einen lesbaren Ergebnisstatus. Bei kleinen Aufgaben kann die
Übertragung länger dauern als die Berechnung selbst. Bei der
Bildschirmausgabe sind außerdem regelmäßige Fristen entscheidend,
nicht nur die mittlere Geschwindigkeit.

## Ein Beispiel aus unserem eigenen Dateisystem: CRC32

Beim einmaligen Verzeichnisnachweis pro Programmbesitzer
werden in unserem geprüften Testabbild 84 Datensätze geprüft. Der CRC32-Algorithmus nimmt die Bits
eines Wortes nacheinander entgegen. Das oberste Bit des
32-Bit-Zustands wird mit dem Eingangsbit über XOR verknüpft;
anschließend verschiebt sich der Zustand um eine Stelle.
Ist das verknüpfte Bit gesetzt, wird das Polynom 0x04C11DB7
per XOR hinzugefügt. Der Initialzustand ist hier 0xFFFFFFFF.

```mermaid
flowchart LR
 A["Eingangsbit"] --> B["XOR mit Bit 31"]
 C["32-Bit-Zustandsregister"] --> B
 C --> D["Links schieben"]
 B --> E["Polynom oder Null"]
 D --> F["XOR"]
 E --> F
 F --> C
```

Ein XOR lässt sich schon mit vier NAND-Gattern aufbauen (siehe
Grundlagenkapitel). Bei der Hack-ALU müssen wir dagegen jeden
XOR-Schritt als Folge verfügbarer Operationen berechnen. Die
tatsächliche Verzeichnisprüfung enthält neben CRC weitere
Aufgaben, die nicht wegoptimiert werden dürfen. In vier
Programmläufen entfielen 1.099.390 von etwa 1.146.500
zusätzlichen Instruktionen auf den CRC-Kern: 95,89 Prozent.

Wir haben zwei zusätzliche, getrennte Schaltungsmodelle entworfen:
eine serielle CRC-Logik (ein Bit pro Takt) und eine
wortparallele Variante (16 Bits pro Takt). Der tatsächlich
simulierte Hack+ liest die Operanden und das Ergebnis über
provisorische Testregister. Die gesamte isolierte Routine
benötigte ohne modellierte Wartezeiten im Median:

| Funktion | Software-Takte | FPGA-Testmodell |
|---|---:|---:|
| CRC32 über 19 Wörter | 25.888 | 453 |
| 16-Bit-Multiplikation | 612 | 52 |
| Division und Rest (MOD) | 1.128 | 69 |

Der parallele CRC spart in genau diesem Beispiel nur einen
weiteren Takt. Während die CPU bereits das nächste Wort holt,
arbeitet die serielle Schaltung weiter. Das ist ein hervorragendes
Beispiel dafür, weshalb eine nominell sechzehnmal schnellere
Schaltung im Gesamtsystem fast keinen Gewinn bringen kann.
Den übrigen geprüften Dateisystemablauf verändern wir nicht.

Mithilfe von Yosys wurden die beiden Versuchsbausteine auf
Cyclone-V-Zelltypen abgebildet und anschließend die erzeugten
Netzlisten erneut simuliert. Die serielle CRC benötigt im
Mapping 62 ALUT- und 53 Flipflop-Zellen. Der kombinierte
Ganzzahlbaustein benötigt 257 ALUT-, 88 Flipflop-Zellen und
eine 18×18-Multiplikatorzelle. Das sind noch keine physisch
gepackten ALMs und keine gemessenen FPGA-Taktraten.
9.504 logische Testfälle und 4.800 gemappte Netzlistentestfälle
wurden geprüft, außerdem acht gezielt fehlerhafte Varianten.

## Wie viel Platz haben wir?

Das gewählte Cyclone-V-SE-A6-Modell bietet 41.910 adaptive
Logikmodule (ALMs), 557 M10K-Speicherblöcke, 112 DSP-Blöcke
und sechs FPGA-PLLs. Die oft genannten 110.000 Logic Elements
sind eine Vergleichsgröße, nicht 110.000 direkt verfügbare
LUTs. Die letzte vollständige Fitter-Runde im früheren Stand
belegte 22 Prozent der ALMs und 18 Prozent der Speicherbits,
erreichte die gewünschten Timings jedoch noch nicht.
Der aktuelle Gesamtentwurf muss erneut gefittet werden.

## Fließkomma statt ausschließlich Ganzzahl

Ein binäres IEEE-754-Wort einfacher Genauigkeit ist 32 Bit
breit. Es enthält ein Vorzeichenbit, acht Exponentenbits
und 23 gespeicherte Bruchbits. Bei normalen Zahlen ist
das führende Signifikandbit implizit eins. Auch unsere
16-Bit-CPU könnte solche Werte als zwei Wörter transportieren.
Wir müssen aber vorab definieren, wie Addition, Division,
Rundung, NaN, Unendlich und nicht normale Werte behandelt
werden. Vorhandene Ganzzahlprogramme bleiben unverändert.

Der Motorola 68881 ist ein historisches Beispiel für die Idee
eines mathematischen Coprozessors. Im Atlas16 vergleichen wir
eine mögliche eigene FPGA-FPU mit der bereits vorhandenen
ARM-Fließkommaeinheit. Herstellerangaben eines anderen
Cyclone-V-FPGAs zeigen beispielsweise 6 Kerntakte für
Single-Precision-Multiplikation, 8 für Quadratwurzel, 22
für natürlichen Logarithmus und 17 für Exponentialfunktion.
Diese Angaben beinhalten weder unsere Registertransfers noch
eine Atlas16-Synthese. Auf dem ARM sind die vier Grundrechenarten
und Quadratwurzel in Hardware möglich, Logarithmus und
Wurzeln höherer Ordnung erfordern zusammengesetzte Algorithmen.

Für positive x und positives ganzzahliges n kann eine n-te
Wurzel über exp(ln(x)/n) berechnet werden. Mit jedem gerundeten
Zwischenergebnis kann jedoch der Fehler wachsen. Wir müssen
deshalb neben der Laufzeit auch die Genauigkeit messen,
insbesondere für sehr kleine Werte, negative Radikanden,
Null, unendliche oder ungültige Eingaben.

### Rechenbeispiel: Darstellung von 1,5

Für normale binäre Single-Precision-Zahlen ist der Wert
das Produkt aus Vorzeichen, Signifikand und Zweierpotenz.
Die acht Exponentenbits enthalten den tatsächlichen Exponenten
plus 127. Für 1,5 gilt also Vorzeichen 0, Exponent 127,
Bruchbits beginnend mit einer Eins und anschließend Nullen.

```mermaid
flowchart LR
 A["Bit 31: 0"] --> B["Bit 30 bis 23: 127"]
 B --> C["Bit 22 bis 0: 0x400000"]
 C --> D["Gesamt: 0x3FC00000"]
```

Ein mögliches Übertragungsformat wäre das untere 16-Bit-Wort
0x0000 und das obere 0x3FC0. Damit wären zwei Speicherzugriffe
nötig, um den Wert zu übertragen. Welche Reihenfolge wir
verbindlich festlegen, gehört später zur API-Spezifikation.
Eine Konvertierung ist nicht dasselbe wie eine Bitkopie:
Die Ganzzahl 1 besitzt als binäres Fließkommawort den Wert
0x3F800000, nicht 0x00000001.

### Vergleich der Fließkomma-Rechenwerke

Diese historischen Herstellerdaten beziehen sich auf einen
anderen Cyclone V GX. Beim angenommenen Atlas-Takt wären
die Kernzeiten der Beispielschaltungen wie folgt:

| Funktion | ALMs (Referenz) | Kerntakte | Zeit bei 50 MHz |
|---|---:|---:|---:|
| Add/Sub | 509 | 12 | 240 ns |
| Multiplikation | 159 | 6 | 120 ns |
| Division | 466 | 20 | 400 ns |
| Quadratwurzel | 126 | 8 | 160 ns |
| Logarithmus ln | 482 | 22 | 440 ns |
| exp | 698 | 17 | 340 ns |

Für diese sechs getrennten Referenzbausteine ergeben sich
2.440 ALMs und zwölf DSP- sowie zwölf M10K-Blöcke.
Das wäre nominal ungefähr sechs Prozent unserer ALM-Kapazität.
Wir dürfen die Zahlen jedoch nicht auf unsere tatsächliche
Schaltung übertragen. Insbesondere fehlen die Buslogik,
Interruptbehandlung und der endgültige Fitter-Bericht.
Der ARM-HPS hat bereits ein schnelles Fließkommarechenwerk;
eine einzelne Rechenoperation kostet dort bei nominal
800 MHz nur wenige Nanosekunden an der FPU selbst.
Erst der Vergleich der gesamten Übertragung und Berechnung
entscheidet, welcher Weg auf dem Atlas16 besser ist.

**Übung:** Bei angenommenen 50 MHz dauert ein Takt 20 ns.
Berechne aus der Tabelle die theoretische Zeit für CRC,
Multiplikation und Division jeweils mit und ohne Coprozessor.
Warum ist die Summe der Kernzeiten kein gemessener
Programmablauf? Lösung: CRC etwa 518 auf 9,06 µs;
Multiplikation 12,24 auf 1,04 µs; Division 22,56 auf 1,38 µs.
Weitere Wartezeiten und andere Routinen kommen hinzu.

[Code, Messbedingungen, Ressourcen und Primärquellen](../Spec/atlas_codesign_review_v1.md).

# Entwicklungsnachtrag: Vom CRC-Versuch zum überprüfbaren Coprozessor

Nachdem wir die arithmetische CRC-Schaltung als isoliertes
Modell getestet haben, muss sie sich in einem Computer genauso
zuverlässig verhalten wie die vorherige Software. Das ist
ein wesentlicher Schritt des Hardware/Software-Codesigns:
Aus einer mathematisch korrekten Schaltung wird erst durch
ein durchdachtes Protokoll ein brauchbarer Baustein.

Für unseren Lerncomputer bleibt die ursprüngliche Hack-CPU
unverändert. Der zusätzliche Rechenbaustein befindet sich
in einem optionalen Profil am Datenbus. In diesem Versuch
verwenden wir die Wortadressen 0x6600 bis 0x6607. Sie sind
in der offiziellen Speicherkarte weiterhin reserviert.
Im Classic-Modus sind diese Adressen wirkungslos.

```mermaid
flowchart TD
 A["Hack+ CPU: retire"] --> B["Peripherie-Decoder"]
 B --> C["Option aktiv, kein Reset, kein IRQ"]
 C --> D["CRC32: Register, Zustand, Bitoperation"]
 D --> E["Status und Ergebnis lesen"]
 B --> F["Classic oder deaktiviert: Null"]
 E --> G["CPU: prüfen, bei Fehler Software"]
 F --> G
```

Warum prüfen wir die Bedingung erst bei einem tatsächlich
abgeschlossenen CPU-Befehl? Während des Fetch- und
Execute-Ablaufs stehen die Signale nicht in jedem Takt
für einen abgeschlossenen Datenzugriff. Würde der Decoder
jede anliegende Adresse als Befehl auswerten, könnte
eine einzige Instruktion denselben Wert mehrmals übertragen.

## Ein kleines Protokoll

Die Hardware kennt einen festen Auftrag über 19 Wörter.
Über ein Fähigkeitsregister (CAP) teilt sie ihren
Typ mit. Wenn das Profil vorhanden ist, lautet der Wert
0xC319; ohne den Baustein wird Null gelesen. Ein
Kontrollregister beginnt oder bricht einen Auftrag ab.

| Test-Wortadresse | Register | Bedeutung |
|---|---|---|
| 0x6600 | CAP | Typkennung |
| 0x6601 | CTRL | 0 = Abbruch, 1 = Start |
| 0x6602 | STATUS | Bit 0 bereit, 1 beschäftigt, 2 fertig, 3 Fehler; Anzahl in Bits 12:8 |
| 0x6603 | DATA | Nächstes Wort bei READY |
| 0x6604 | HI | Ergebnis, oberes Wort |
| 0x6605 | LO | Ergebnis, unteres Wort |

```mermaid
flowchart LR
 A["IDLE: Start"] --> B["READY: Wort schreiben"]
 B --> C["BUSY: 16 Bit-Schritte"]
 C --> B
 C --> D["DONE: 19 Wörter"]
 D --> E["Ergebnis lesen, ABORT"]
 E --> A
 B --> F["Ungültig: FAULT"]
 F --> A
```

Der serielle CRC-Schrittmotor verarbeitet ein 16-Bit-Wort
in 16 Takten. Die Software prüft nach jedem Wort den
vollständigen Status einschließlich der angenommenen
Wortanzahl. Ein Teilresultat ist nicht lesbar. Das zweite
Wort darf erst im Zustand READY geschrieben werden.
Bei BUSY wartet die Software höchstens eine festgelegte
Anzahl von Abfragen. Anschließend wird der Auftrag
abgebrochen und die unveränderte Assembler-Routine berechnet
den CRC aus dem gleichen Eingabepuffer. So verlieren wir
keine Daten, selbst wenn der Baustein nicht antwortet.

Ausnahmebedingungen sind ebenso Teil des Entwurfs wie
der normale Ablauf. Ein absichtlich während des
Rechenvorgangs ausgelöster Timer-Interrupt hat in unserem
Test versucht, das Register zu lesen und einen Abbruch
auszulösen. Der IRQ-Kontext durfte den Auftrag weder
beobachten noch verändern. Nach der präzisen Wiederaufnahme
hat die CPU den korrekten CRC erhalten.

## Messen wir den vollständigen Ablauf

Der tatsächliche logische Atlas16-Top mit synchronem ROM
und RAM führt die abgesicherte Routine im Median in 1.614
Takten aus. Das alternative Profil ohne CRC-Baustein benötigt
mit denselben acht Eingabedatensätzen 26.148 Takte. Das ist
etwa Faktor 16. Mit Timer-Interrupts im Test lagen wir beim
Hardwareprofil bei 1.702 Takten.

Anschließend haben wir in einem getrennten Prüfstand die
verknüpfte native Verzeichnisprüfung mit acht ROM-Bänken,
der CPU und dem geschützten externen Datenpfad ausgeführt.
Die Beschleunigung der CRC-Berechnung allein ist nicht
gleich der Beschleunigung eines ganzen Vorgangs. Kopieren,
Eigentümerprüfungen, ROM-Bankwechsel und Wiederherstellung
des Kontexts bleiben Bestandteil des Ablaufs.

| Geprüfte Verzeichniseinträge | Alte logische Takte | Mit CRC-Baustein |
|---|---:|---:|
| 1 | 65.935 | 15.518 |
| 5 | 140.557 | 16.617 |
| 256 | 7.038.531 | 736.882 |

Keine der 4.096 geschützten Datensatzleseoperationen des
großen Testfalls wurde eingespart. Beschleunigt wurde nur
die notwendige mathematische Teilaufgabe. Ohne Baustein
bleiben die alten Prüfroutinen vollständig erhalten.

Ein dritter, funktionaler Prüfstand startet tatsächlich
eine Anwendung und liest anschließend eine geprüfte Datei.
Dort wurde unter anderem ein Datensatz absichtlich mitsamt
seiner passenden Prüfsumme verändert. Obwohl die CRC
den formal gültigen Datensatz akzeptieren konnte, erkannte
der unabhängige Host-Nachweis die manipulierten Daten.
Das zeigt den Unterschied zwischen einer Prüfsumme und
einer Vertrauensgrenze: CRC ist keine kryptographische
Authentisierung und kein Eigentumsnachweis.

**Übung:** Berechne die Zeit für die vollständige
256-Datensätze-Prüfung bei hypothetischen 50 MHz. Vergleiche
den Faktor mit dem Faktor der isolierten CRC-Routine.
Lösung: etwa 140,77 ms statt 14,74 ms, Faktor 9,55
statt 16,20. Das sind Umrechnungen logischer Testtakte,
keine physisch gemessenen Laufzeiten. Die aktuell
getrennten Top- und ROM-Prüfstände müssen noch zu einem
vollständigen physischen Build zusammengeführt werden.

Ein späteres Anwendungsbeispiel für dieselbe Vorgehensweise
könnte die ZIP-Dekompression sein. Sie verwendet häufig
DEFLATE (LZ77 und Huffman-Codes). Allerdings muss zuerst
die Software auf dem vorhandenen HPS gemessen werden.
Die übliche ZIP-CRC32 verwendet zudem eine andere
Bitreihenfolge und abschließende XOR-Konvention als unsere
Atlas-Prüfroutine. Wir übernehmen daher keinen Beschleuniger
unbesehen für einen anderen mathematischen Vertrag.

[Code, Prüfprotokoll und Messwerte](../Spec/atlas_crc32_integration_v1.md).

# Entwicklungsnachtrag: Vom Steuerelement zum modalen Dialog

Ein Desktop ist nicht schon deshalb vollständig, weil er Fenster
zeichnen kann. Ein Dialog muss auch regeln, wer gerade Eingaben
bekommt, wann das Ergebnis gültig ist und wann die Anwendung wieder
weiterrechnen darf. In der klassischen Systemarchitektur, etwa bei
GEM, gehört diese Aufgabe zum Anwendungsdienst, nicht zur reinen
Grafikbibliothek. Wir benutzen die Idee als Vorbild, nicht die
historischen Schnittstellennummern oder Programme.

Im Atlas16 bleiben die allgemeinen Steuerelemente deshalb im ROM.
Eine Anwendung soll später mit wenigen Befehlen einen Dialog
anfordern, ohne den Blitter oder die Speicherkarte direkt anzusprechen.
Ein erster, separat geprüfter ROM-Baustein erzeugt eine Meldung mit
bis zu vier Textzeilen und einer oder zwei Schaltflächen aus dem
bereits vorhandenen ATX3-Datenformat. Das ist noch keine öffentliche
BASIC-, C- oder Python-Funktion.

```mermaid
flowchart TD
 A["Anwendung: Meldung anfordern"] --> B["OS: Eingaben prüfen, Dialog vorbereiten"]
 B --> C["Inaktiven Frame schreiben und geschützt zurücklesen"]
 C --> D["ROM: bestehende Zeichenroutine und Blitter"]
 D --> E["PRESENT: sichtbare Bestätigung abwarten"]
 E --> F["Tastatur oder bestätigter Maus-Klick"]
 F --> G["Alte Anwendungsansicht wiederherstellen"]
 G --> H["Ergebnis an die Anwendung zurückgeben"]
```

Das Testformat besitzt einen festen Eingabepuffer. Es akzeptiert
ASCII-Zeichen 32 bis 126 und prüft jede der bis zu vier Zeilen
von maximal 20 Zeichen, bevor der erste Frame-Eintrag geschrieben
wird. Dadurch kann eine zu lange Meldung weder das nachfolgende
Feld noch einen anderen Speicherbereich überschreiben. Ein
Aufruf erhält eine innerhalb eines Starts nicht wiederverwendete
Generationsnummer. Eine alte Maustastenfreigabe kann somit nicht
versehentlich einen späteren Dialog bestätigen.

![Tatsächlich von nativen Hack+-Instruktionen im funktionalen Prüfstand erzeugte 854×480-Ansicht. Die Nachfrage ist nur ein Testtext; es wird keine Datei gelöscht.](figures/atlas-alert-native-aes1a.png)

*Abbildung: Native 854×480-Testansicht. Die Nachfrage ist nur ein Testtext; es wird keine Datei gelöscht.*

## Der Zustandsautomat

Die Messagebox hat vier Zustände. Die folgende Grafik zeigt
die zulässigen Übergänge: Eingaben vor der bestätigten Anzeige
werden verworfen. Ein bestätigtes Ergebnis beendet noch nicht
sofort den Dialog. Erst die Wiederherstellung des alten Bildes
und die Kontrolle der Rückgabe erlauben der Anwendung weiterzulaufen.

```mermaid
flowchart LR
 A["Geschlossen"] --> B["Vorbereitet"]
 B -->|"Anzeige ACK"| C["Sichtbar"]
 C -->|"OK oder Cancel"| D["Ergebnis wartet"]
 D -->|"Alte Ansicht ACK"| A
 B -->|"Sicherer Abbruch"| A
```

Der Standard ist bewusst konservativ: Bei einer Meldung mit OK
bestätigt Enter die Meldung. Bei einer Bestätigung mit OK und Cancel
wählt Enter dagegen Cancel. Escape schließt entsprechend ab. Die
Anwendung darf einen Maus-Klick erst erhalten, wenn Drücken und
Loslassen in derselben Schaltfläche erkannt wurden; ein
unbemerkter Sequenzsprung oder ein Drag aus dem Bereich verwirft den
Klick. Alle Rechtecke sind halboffen: Der linke Rand gehört zur
Schaltfläche, der erste Pixel rechts neben ihrer Breite nicht.

## Kosten und Isolation

Wir verwenden die vorhandenen Text- und Schaltflächen-Deskriptoren
und die FILL-/GLYPH-Zeichendienste. Ein Baustein dieser Form spart
Code in späteren Anwendungen. Sein Preis im isolierten ROM beträgt
1.179 Wörter einschließlich Kopierlogik und Fensterrahmen. Die
Platzierung im gemeinsamen achtseitigen ROM ist noch zu überprüfen.

Die eigentliche Dialogvorbereitung ist im Verhältnis zum vollständigen
Bildaufbau sehr günstig. Der Fensterrahmen benötigt in allen drei
Versuchen genau drei zusätzliche Füllaufträge und 1.535 zusätzliche
Gastinstruktionen gegenüber derselben undekorierten Ansicht.
Das ist eine gute Grundlage für späteres Zeichnen nur der veränderten
Bereiche, ohne die Eingabe- und Prüfregeln zu ändern.

| Meldung | Vorbereiten | Installieren und Rücklesen | Zeichnen |
|---|---:|---:|---:|
| OK, eine Zeile | 966 | 2.952 | 239.613 |
| OK/Cancel, zwei Zeilen | 1.950 | 5.115 | 487.897 |
| OK/Cancel, vier volle Zeilen | 3.674 | 8.091 | 846.409 |

Die Zahlen sind gezählte Gastinstruktionen des funktionalen
Prüfstands, nicht die verstrichene Zeit des FPGA. Der synchrone
CPU-RTL-Prüfstand hat 1.111 Aufrufe einschließlich fehlerhafter
Eingaben geprüft; der Bankprüfstand hat absichtliche Schreib- und
Lesefehler eingespritzt und nie einen Erfolg für einen
unvollständigen Transfer gemeldet. Im funktionalen System wurde
eine native BASIC-Anwendung gestartet, der Dialog angezeigt, mit
der Maus beantwortet und die vorherige Ansicht pixelgenau
wiederhergestellt. Eine öffentliche Anwendungs-API und die
physische Hardwareabnahme folgen nach Integration in den Shell-
und Eigentümerablauf.

**Übung:** Weshalb genügt es nicht, den Bildschirm des Dialogs
zu zeichnen und die Anwendung sofort auf eine Eingabe warten zu
lassen? Erkläre den Unterschied zwischen einem fertigen Backbuffer
und einer bestätigten sichtbaren Anzeige. Was geschieht mit einem
Klick, der bereits vor dem Wechsel gedrückt wurde?

## Diagnose und Datenstruktur

Ein Frame beginnt mit vier 16-Bit-Wörtern: Anzahl der
Steuerelemente, benutzte Textwörter, Vorhandensein einer Textansicht
und Anzeigemodus. Ein LABEL- oder BUTTON-Eintrag hat acht Wörter.
Darin stehen Typ, X/Y, Breite, Höhe, Aktionskennung beziehungsweise
Attribut, Textoffset und Textlänge. Die Beschriftungen liegen in
einem separaten, begrenzten Textbereich. Es werden nur die
benutzten Einträge und Textwörter übertragen. Die aktuelle
Anwendung behält ihren geschützten Frame; die Messagebox wird im
anderen Frame vorbereitet. Das gelesene Abbild muss der
Vorlage Wort für Wort entsprechen, bevor das OS es benutzen darf.

| Status im internen Test | Bedeutung |
|---|---|
| 1 | Auftrag angenommen |
| 2 | Ungültige Eingabedaten |
| 3 | Operation passt nicht zum aktuellen Zustand |
| 4 | Generationsnummer veraltet |
| 5 | Eingabe hat keine Wirkung |
| 6 | Generationszähler ausgeschöpft |

Das sind interne Lebenszyklus-Statuswerte, noch keine öffentlichen
AtlasOS-Fehlernummern. Ein Dateimanager muss später die Ursache
und mögliche Abhilfe erklären. Beispiel: „Bestätigung gehörte
zu einem bereits geschlossenen Dialog. Bitte erneut auswählen.“
Ein Bank- oder Darstellungsfehler ist etwas anderes: Wenn der
letzte Speicherzugriff ungewiss ist, muss der Aufrufer den
Zustand sperren und darf nicht einfach fortfahren.

[Native Quellen, Schnittstellenentwurf und Testprotokoll](../Spec/atlas_modal_alert_candidate_v1.md).

# Entwicklungsnachtrag: Der Dialog im echten AtlasOS-Ablauf

Im vorherigen Nachtrag haben wir eine Messagebox als einzelnen
ROM-Baustein geprüft. Jetzt wird sie erstmals aus einer tatsächlich
laufenden AtlasOS-Anwendung aufgerufen. Als bewusst ungefährliches
Beispiel dient die Hilfe-Taste F2 im grafischen Counter-Programm.
Der Aufruf löscht keine Datei und ändert kein Anwendungsdatum.
Der normale Desktop und die vorhandenen Anwendungen behalten ihre
bisherigen Funktionen. Der neue Weg ist zunächst nur für generische
GUI-Apps ohne aktive private Dateisystemfreigabe vorgesehen.

![Echte Bildschirmaufnahme des nativen Hilfedialogs im Offline-Browseremulator](figures/atlas-alert-linked-aes1b.png)

*Abbildung: Browseraufnahme bei 1280×720. Die Grafik wurde vom nativen
854×480-Renderer erzeugt und auf die Ausgabeauflösung skaliert.*

## Warum wir den RAM nicht einfach doppelt belegen

Im Atlas16 liegt der gemeinsame Instruktionsraum unterhalb der
Wortadresse 24576. Der darüber sichtbare Bereich wird durch den
Instruktionsbankselektor auf eine von acht Seiten gelegt. Die
Hilferoutine liegt auf Seite 5; die gemeinsame CPU-Instruktion
ändert ihren Programmzähler nicht in einen 17-Bit-Zähler.
Ein festgelegtes Sprungtor stellt stattdessen die Bank ein, prüft
sie durch Rücklesen und kehrt nach dem Dienst zur vorherigen Bank
zurück. Auch der Timer-Interrupt behält seinen gemeinsamen, kleinen
Handler, der den Datenspeicher des Dialogs nicht verändert.

```mermaid
flowchart TD
 A["Normale Anwendung: F2"] --> B["Gemeinsamer ROM-Bereich: Zustand prüfen"]
 B -->|"Zulässig"| C["Seite 5: Dialog, sichere Datenkopie"]
 C --> D["Gemeinsamer Renderer und PRESENT"]
 D --> E["Seite 5: Eingaben exklusiv behandeln"]
 E --> F["Alte Ansicht zeichnen und bestätigen"]
 F --> G["Gemeinsames Rücksprungtor: Bank wiederherstellen"]
 G --> H["Normale Anwendungen fortsetzen"]
 B -->|"Nicht zulässig"| H
```

Die Entwicklungsvariante nutzt 224 RAM-Wörter als zeitlich
exklusiven Arbeitsraum. Derselbe Adressbereich gehört während
eines anderen Programmablaufs zum nativen BASIC-Zeilenindex.
Der Modaldienst darf ihn nicht verwenden, wenn BASIC oder eine
private Dateifreigabe aktiv ist. Nach dem BASIC-Lauf löscht der
vorhandene geprüfte Aufräumcode diesen Bereich. Auf diese Weise
wird aus einem Speicherbereich nicht durch seine Adresse allein
Eigentum: Entscheidend ist auch die Lebensdauer und der gültige
Zustand. Die private Meldung verwendet feste Längen, ein eigenes
Statuswort und einen streng begrenzten Ausgabedatensatz. Es gibt
noch keinen öffentlichen Speicherzeiger oder SYS-Aufruf dafür.

## Die Wiederherstellung ist Teil des Aufrufs

Die Messagebox wird in die inaktive Frame-Bank geschrieben und
vollständig zurückgelesen. Die ursprüngliche App behält ihren
Zustand und ihre Deskriptoren. Erst nach geprüfter Bildanzeige
registriert der Dialog einen Tastatur- oder Mausvorgang. Ein
bereits gedrücktes F2, ein Ziehen aus dem Button oder ein
übersprungener Eingangssnapshot darf ihn nicht versehentlich
bestätigen. Beim Schließen wird der ursprüngliche Frame erneut
gezeichnet und die Anzeige bestätigt. Danach werden Maus und
Tastatur neu scharfgeschaltet. Das ist der Unterschied zwischen
„Fenster ist nicht mehr sichtbar“ und „Anwendung darf fortfahren“.

| Prüffall | Verhalten |
|---|---|
| Fehler beim Installieren oder ersten Zeichnen | Abbruch, alte Ansicht bleibt |
| Ungewisse Anzeigebestätigung | Sperrzustand statt blinder Fortsetzung |
| Fehler beim Wiederherstellen | Sperrzustand, alte App-Daten unverändert |
| Aktive private Dateifreigabe | F2 wird ohne Bankwechsel abgewiesen |

## Messen und nachvollziehen

Der synchrone RTL-Prüfstand hat das native Sprungtor, die
Selektion einer von acht geladenen Instruktionsseiten, den
Banktransfer und den sicheren Abbruch unter 16 Timer-Interrupts
geprüft. 23 Fälle und 681.634 Prüfungen waren erfolgreich,
einschließlich absichtlich fehlerhafter Speicherantworten.
Die tatsächliche Browseroberfläche wurde zusätzlich mit F2,
Enter und Maus bedient: Der Counter kam pixelgenau zurück und
seine Plus-/Minus-Tasten funktionierten anschließend erneut.
Der Entwicklungsstand belegt 24.555 der 24.576 gemeinsamen
ROM-Wörter; nur 21 bleiben frei. Weitere gemeinsame Dienste
müssen daher bewusst in kalte ROM-Seiten verlagert werden.

| Messung | Ergebnis |
|---|---:|
| Größter geprüfter Stage-/Abbruchpfad | 15.516 logische CPU-Takte |
| Hilfedialog öffnen | 315.833 funktionale Gastinstruktionen |
| Hilfedialog per Enter schließen | 140.333 funktionale Gastinstruktionen |
| Normale VERSION-, MOUNT-, FONT-, DIR-Befehle | unveränderte Gastinstruktionszahl |

Bei angenommenen 50 MHz entsprächen 15.516 logische Takte rund
310 Mikrosekunden. Der erste Wert umfasst noch nicht das Zeichnen
und Anzeigen des Dialogs; die beiden funktionalen Zahlen dürfen
wir ohne physische Bus- und Video-Messung nicht in tatsächliche
Bildschirmreaktionszeiten umrechnen.

Ein kleines Beispiel aus dem gemeinsamen Rücksprungtor zeigt,
wie der ursprüngliche Seitenselektor kontrolliert zurückgeschrieben
wird. Die Adressen gelten nur im geprüften Kandidaten:

```asm
@3831             // gespeicherte Instruktionsseite
D=M
@25760            // logischer Test-Selektor
M=D
D=M               // Rücklesen statt blind weiterlaufen
@3831
D=D-M
@AES_MODAL_TRAP
D;JNE             // Fehler niemals als Erfolg behandeln
```

Die letzte Instruktion setzt den Programmzähler nur dann auf den
Fehlerpfad, wenn die Differenz ungleich null ist. Ein Rücksprung
wird erst zugelassen, wenn der Daten- und Instruktionskontext
wieder zusammenpassen. Aus wenigen Maschinenbefehlen und eindeutig
abgegrenzten Zuständen entsteht so eine Betriebssystemfunktion.

**Übung:** Weshalb wäre es fehlerhaft, den modalen Frame direkt
über den aktiven App-Frame zu schreiben? Erkläre, warum unsere
Rückleseprüfung noch keine Garantie für eine physisch sichtbare
Anzeige ist und wie die zusätzliche Bestätigung das Problem löst.

[Quellen, Messwerte und vollständige Abnahme](../Spec/atlas_modal_alert_shell_candidate_v1.md).

# Entwicklungsnachtrag: Fehlende Programme im grafischen Desktop

Ein Desktop muss eine verständliche Antwort geben, selbst wenn eine Anwendung
nicht installiert ist. Beim ersten AtlasOS-Prototyp führte tatsächlich ein Klick
auf das Terminal-Symbol zurück in den Textmodus. Das war kein Fehler der
Grafikkarte: Der Launcher hatte es so vorgesehen. Nun verändert der Gastcode
diesen Pfad. Der Benutzer sieht eine native Messagebox mit dem Anwendungsnamen
und dem Hinweis, dass das Terminal noch nicht verfügbar ist.

![Echte Bildschirmaufnahme des nativen Desktop-Fehlerdialogs](figures/atlas-alert-desktop-aes1c.png)

*Abbildung: Beim Klick auf Terminal bleibt der 854×480-Desktop mit seinen
Fenstern sichtbar. Der Browser zeigt ihn in 1280×720 an.*

## Ein Programm nicht finden ist etwas anderes als ein Lesefehler

Bei Editor, Writer und Calculator prüft AtlasOS das echte AtlasFS-Verzeichnis
und liest die Datei mit dem vorhandenen Prüfsummenverfahren. Das alles geschieht
noch im Grafikmodus. Ist die Datei vorhanden und lesbar, verwendet der Loader
die bereits geprüften Bytes nach dem bestätigten Wechsel des Anzeigemodus.
Es wäre unnötig langsam, dieselbe Datei zweimal zu suchen und zu lesen.
Ist das Programm nicht vorhanden, bleibt der Desktop geöffnet und zeigt
seinen Namen mit „Application not found.“. Ein defekter Datenträger, eine
falsche Prüfsumme oder ein ungültiger Programmheader dagegen führen zu
„Could not read or load.“. Damit wird kein Lesefehler als fehlende Installation
ausgegeben. Die vollständige ATX3-Formatprüfung erfolgt weiterhin im eigentlichen
Loader; dessen weitere Fehlerpfade werden als Nächstes vereinheitlicht.

```mermaid
flowchart TD
 A["Icon angeklickt"] --> B["ROM: Anwendung und Ressourcen prüfen"]
 B -->|"Fehler / Platzhalter"| D["Native Messagebox"]
 B -->|"Geprüfte Dateibytes"| C["Bestätigter Moduswechsel, ATX3 laden"]
 D --> E["Hinteres Bild zeichnen und kennzeichnen"]
 E --> F["Bestätigte Sichtbarkeit, OK oder Escape"]
 F --> G["Alten Desktop zeichnen und bestätigen"]
 G --> H["Desktop: Eingabe neu scharfschalten"]
```

## Mehr Platz im ROM ohne langsameren Normalbetrieb

Der gemeinsame Instruktionsraum war nach der vorherigen Erweiterung fast voll:
24.555 von 24.576 Wörtern waren belegt. Ein ungewöhnlich großer Block enthielt
keinen Algorithmus, sondern vorbereitete Koordinaten und Bitmasken für den
statischen Desktop. Wir verlagern nur diese Initialisierung in die ROM-Seite 6.
Die oft ausgeführten Grafikfunktionen bleiben im gemeinsamen Instruktionsraum.
Vor dem Bankwechsel beweist ein Sprungtor, dass kein anderer Dienst den
Arbeitsbereich benutzt. Anschließend wird die ursprüngliche Bank wiederhergestellt
und rückgelesen. In Seite 7 liegen die festen nativen Zeichenfolgen des neuen
Dialogs. Der Zeiger auf die Bilddaten und der Zeiger auf Instruktionen sind
verschiedene Dinge: Die Daten liegen weiterhin im RAM.

| Gemeinsames ROM | Belegt | Frei |
|---|---:|---:|
| Vor der Verlagerung | 24.555 | 21 |
| Statik in Seite 6 | 21.960 | 2.616 |
| Mit Desktop-Fehlerdialog | 22.736 | 1.840 |

Die ursprünglichen 2.483 Schreibvorgänge (Löschen und feste Bilddaten) wurden
mit einem unabhängigen Modell des alten Maschinenprogramms aufgezeichnet.
Der synchrone RTL-Test verglich sie Wort für Wort mit dem neuen Programm,
einschließlich der Rückkehr zur vorherigen Bank und Timer-Interrupts.
585.312 Prüfaussagen waren erfolgreich. Der einmalige Schritt benötigt
195 zusätzliche Gastinstruktionen ohne Interrupt, gewinnt aber 2.595 Wörter
im gemeinsamen ROM zurück. Die häufigen Glyphen- und Rechteckroutinen ändern
wir dafür nicht.

## Ein modales Fenster besitzt vorübergehend die Eingabe

Das Schließen eines Fensters ist eine Zustandsänderung, nicht bloß eine
Zeichnung. Erst nachdem der komplette hintere Bildspeicher gezeichnet und
seine Anzeige bestätigt ist, darf das Fenster Eingaben auswerten. Ein
bereits gedrücktes Enter, ein Ziehen aus dem OK-Knopf oder ein übersprungener
Maus-Snapshot bestätigt die Meldung nicht. Der ursprüngliche Desktop wird
in das hintere Bild zurückgezeichnet, kontrolliert angezeigt und die Eingabe
wird neu scharfgeschaltet. Noch wird dabei vollständig neu gezeichnet; eine
spätere Optimierung kann beschädigte Regionen oder erhaltene Bildflächen
benutzen. Sie darf jedoch die Bestätigung nicht ersatzlos streichen.

| Ereignis | Geprüftes Verhalten |
|---|---|
| Terminal-Symbol oder Menü | Meldung, Grafikmodus bleibt aktiv |
| Fehlender Editor, Writer oder Calculator | Name, Datei nicht gefunden |
| Beschädigte Programmdatei | Lesefehler statt falscher Installationsmeldung |
| OK per Maus, Enter oder Escape | Alter Desktop pixelidentisch |
| Fehler beim Zeichnen, Anzeige-ACK oder Wiederherstellen | Sicherer Sperrzustand |

Ein erster Entwurf durchsuchte das Verzeichnis zweimal: vor der Umschaltung
und noch einmal im eigentlichen Ladeprogramm. Das kostete pro Start rund
587.000 zusätzliche Gastinstruktionen. Die jetzige Variante bewahrt die
bereits geprüften Dateidaten bis zum erfolgreichen Moduswechsel.

| Normaler Anwendungsstart | Vorher | Nachher |
|---|---:|---:|
| Editor | 4.079.654 | 4.079.651 |
| Writer | 1.912.357 | 1.912.343 |
| Calculator | 1.430.536 | 1.431.044 |

Das sind weniger als 0,04 Prozent Abweichung. Bei den seltenen Fehlerdialogen
spielt zusätzlich der Bildaufbau eine Rolle: Die Wiederherstellung benötigt
hier rund 1,26 Millionen Gastinstruktionen. Wir werden dieses Verhältnis bei
weiteren GUI-Diensten wieder prüfen.

Die Messungen sind funktionale Gastinstruktionen und simulierte CPU-Takte,
keine gemessenen DE10-Nano-Reaktionszeiten. Die physische Abnahme steht aus.

**Übung:** Weshalb wäre eine Abfrage nur nach dem Dateinamen unzureichend,
bevor wir den Bildschirmmodus wechseln? Vergleiche die Rolle der Prüfsumme
mit der Rolle des Anzeigebestätigungssignals. Berechne auch, wie viele Byte
2.595 freigewordene 16-Bit-ROM-Wörter darstellen (Lösung: 5.190 Byte).

[Native Quellen, Messwerte und vollständige Abnahme](../Spec/atlas_desktop_missing_app_candidate_v1.md).

# Entwicklungsnachtrag: Der Desktop als eigenständige Arbeitsumgebung

Ein Desktop ist nicht einfach ein umgeschalteter Bildschirm. Wenn wir ein
symbolisches Programm anklicken, erwarten wir, dass die nächste Ansicht
zur bisherigen grafischen Umgebung gehört. Ein unnötiger Wechsel über
die Kommandozeile fällt sofort auf. Im AtlasOS-Prototyp war genau dieser
Umweg im nativen Launcher enthalten, obwohl die Anwendungen selbst bereits
in der Grafikansicht laufen konnten.

![Echte Bildschirmaufnahme mit eigenem Menüpunkt Text mode](figures/atlas-desktop-direct-aes1d.png)

*Abbildung: Der Desktop hat jetzt einen eigenen Menüpunkt „Text mode“.
Nur diese bewusst gewählte Aktion kehrt zur Kommandozeile zurück. Die
Anwendungen und Dialoge werden im Grafikmodus geschlossen.*

## Programm laden ist nicht Bildschirm umschalten

Die bisherige Lösung hatte das Laden von ATX3-Programmen mit dem Textmodus
verknüpft. Tatsächlich braucht das Ladeprogramm einen geprüften Dateipuffer,
RAM-Arbeitsbereiche und eine sichere Besitzzuweisung. All dies ist unabhängig
von der gegenwärtig sichtbaren Bildquelle. Deshalb kann der neue Launcher die
verifizierte Datei laden, während das alte Desktop-Bild sichtbar bleibt.

Einen wichtigen Unterschied müssen wir beachten: AtlasOS sichert den Inhalt
des Textkonsolenspeichers, weil eine Anwendung später bewusst in ihre eigene
Textansicht wechseln kann. Diese **Sicherung des Speichers** ist aber kein
Befehl, die Bildquelle auf Text umzuschalten. Der neue Pfad trennt beides.
Nach der Prüfung übernimmt die eigentliche Anwendung pixelgenau die neue
Bildfläche und der bestätigte Grafikmodus bleibt erhalten. Bei der Rückkehr
wird der gespeicherte Konsolenzustand im Hintergrund wiederhergestellt,
bevor der Desktop erneut gezeichnet wird.

```mermaid
flowchart TD
 A["Desktop: geprüfte Datei"] --> B["Besitz prüfen und Konsole sichern"]
 B --> C["ATX3 laden und GUI zeichnen"]
 C --> D["Grafik-PRESENT bestätigt"]
 D --> E["Anwendung: Escape"]
 E --> F["Besitz freigeben, Konsolenspeicher restaurieren"]
 F --> G["Desktop zeichnen, Grafik-PRESENT bestätigt"]
 H["Desktop-Menü: Text mode"] --> I["TEXT-Anforderung und ACK"]
 I --> J["Kommandozeile"]
```

Das MMIO-Register für die Bildquelle liegt bei der Testvariante an der
Wortadresse `0x6084` (dezimal 24708). Die Anforderung 0 bedeutet Text,
1 bedeutet Grafik. Eine Anforderung ist noch keine Bestätigung: Der
Bildquellenwechsel und die Bildfreigabe sind eigene vollständig geprüfte
Schritte. Die Spur des wirklichen Gastprozessors lässt sich daher benutzen,
um einen unbeabsichtigten Wechsel zu erkennen.

| Vorgang | Alte Anforderungsspur | Neue Spur |
|---|---|---|
| GUI starten und schließen | 0, 1, 0, 1 | 1, 1 |
| Files-Symbol (noch Platzhalter) | 0 | 1, 1 |
| Escape im Desktop | 0 | keine |
| Text mode im Menü | nicht vorhanden | 0 |

## Wie ein grafisches Bedienelement zu einem Ereignis wird

Die 14-Pixel-Schrift und die Klickbereiche werden im logischen
854×480-Raster definiert. Der neue Menüpunkt beginnt grafisch bei x=356;
seine native Hitregion umfasst x von 344 einschließlich bis 454
(ausschließlich) und y von 0 bis 26 (ausschließlich). Beim Übergang
zwischen Drücken und Loslassen liefert der Zeigereingabecode die Ereignis-ID
11. Der Launcher unterscheidet diese von den übrigen auswählbaren Einträgen.
Der Browser skaliert auf 1280×720 und liefert lediglich Koordinaten und
Tastaturzustand; er öffnet keinen Ersatzdialog und entscheidet nicht, welche
Anwendung geladen wird.

Wir verschieben die neue Menüschrift in die vorhandene statische Szene auf
ROM-Seite 6, statt den Desktop zweimal zu zeichnen. Der neue Tabellenbereich
endet an Wortadresse 4666, die zugehörigen Glyphendaten an 5423. Der
nativen Tabellenleser behält seine Schleifen. Ein unabhängiges Modell erstellt
alle 2.460 erwarteten Wortzugriffe der Initialisierung. 582.488 Prüfaussagen
im synchronen CPU-/ROM-Prüfstand waren erfolgreich. Die gemeinsame ROM-Belegung
liegt bei 23.005 von 24.576 Wörtern. Wir haben damit noch 1.571 Wörter Platz.

## Beobachtbare Bedienung und weitere Aufgaben

24 native Tests decken die zwölf Aktionen jeweils mit und ohne bereits
geladene Systemressourcen ab. Die echte Browserprüfung zeigt, dass auch
bei der Betätigung des Menüpunktes anschließend tatsächlich die native
Kommandozeile funktioniert. Editor-, Writer- und Calc-Starts benötigen im
Vergleich zum letzten Stand bei vorbereiteten Ressourcen praktisch dieselbe
Anzahl Gastinstruktionen. Ein Wechsel zu Text und zurück kostet in einer
realen Anzeige zusätzlich Zeit; die zwei nicht mehr benötigten
Bildquellen-Operationen und deren Bestätigungen entfallen.

| Start mit geladenen Ressourcen | Vorher | Nachher |
|---|---:|---:|
| Editor (Schaltfläche) | 2.044.963 | 2.044.448 |
| Writer | 1.912.001 | 1.911.990 |
| Calculator | 1.430.714 | 1.430.693 |

Die Zahlen sind Gastinstruktionen aus dem funktionalen Emulator. Sie messen
keine reale Bildwiederholrate und keine physische Bildschirm-Umschaltzeit.
Der Vorteil liegt zunächst in einem widerspruchsfreien Bedienablauf, nicht
in einem groß behaupteten CPU-Geschwindigkeitsgewinn.

Files und Terminal sind Platzhalter und melden das klar in einem Dialog.
Ein grafischer Dateimanager und die vollständige Menü-/Dialogbibliothek
bleiben eigene Entwicklungsaufgaben. Welche Ansicht der Computer beim
Start zeigt, soll künftig in ATLAS.CONF stehen; der grafische Dialog für
Systemeinstellungen folgt am Ende des Projekts. Das ist eine Entscheidung
des Entwurfs, noch keine Zusage über eine abgeschlossene physische Abnahme.

**Übung:** Erläutere den Unterschied zwischen dem Sichern der Konsolen-RAM-Wörter
und dem Schreiben des MMIO-Wertes 0. Warum verwendet der Menü-Hit-Test
halb offene Intervalle? Erkläre, weshalb ein Klick auf x=454 nicht mehr
zum neuen Menüpunkt gehört.

[Native Quellen, Testmatrix und Messungen](../Spec/atlas_desktop_direct_launch_candidate_v1.md).

# Entwicklungsnachtrag: Die Startkonfiguration ATLAS.CONF

Ein 16-Bit-Computer sollte uns beim Einschalten die gewünschte Arbeitsumgebung
anbieten. Manche Anwender beginnen lieber an der Kommandozeile, andere im
Grafikdesktop. AtlasOS bekommt dafür eine überprüfbare Startkonfiguration.
Das spätere grafische Fenster für Systemeinstellungen wird erst gegen Ende
entwickelt; zunächst ist eine kleine Textdatei einfacher nachzuvollziehen.

```ini
BOOT_MODE=DESKTOP
```

Mit `BOOT_MODE=TEXT` startet die Textkonsole. In der Browser-Testversion
kann eine externe ATLAS.CONF-Datei geladen werden. Die Auswahl der
Partition und das bisherige Automount bleiben möglich. Der Adapter übergibt
lediglich eine Startvorgabe an das Boot-ROM, nicht den Grafikmodus. Das
native AtlasOS liest außerdem eine echte Datei ATLAS.CONF auf dem gewählten
und geprüften AtlasFS-Abbild. Diese native Einstellung hat Vorrang.
Fehlt die Datei, gilt die Startvorgabe (standardmäßig TEXT). Ein ungültiger
oder beschädigter Dateiinhalt führt sicher zur Textkonsole mit verständlicher
Meldung. Die native Datei besteht in diesem Entwicklungsstand aus genau
einer ASCII-Zeile, wahlweise ohne Zeilenende, mit LF oder CRLF.

## Wie der native Rechner die Einstellung verarbeitet

```mermaid
flowchart TD
 A["Reset und optionale Startvorgabe"] --> B["AtlasFS mounten und prüfen"]
 B --> C["ATLAS.CONF suchen und verifiziert lesen"]
 C -->|"Gültiger Wert"| D["Native Einstellung übernehmen"]
 C -->|"Datei fehlt"| E["Startvorgabe übernehmen"]
 C -->|"Ungültig oder Lesefehler"| F["TEXT mit Meldung"]
 D --> G["TEXT oder DESKTOP auswählen"]
 E --> G
 F --> G
 G --> H["Gewünschte Bildquelle bestätigen"]
```

Das Dateisystem hilft uns dabei, aus einem Dateinamen tatsächlich geprüfte
Daten zu erhalten. Der Parser darf erst beginnen, wenn die vorhandene native
Leseoperation den Erfolgsstatus 12 geliefert hat. Anschließend prüft er die
Länge vor dem Zugriff auf die Datenwörter im RAM. Weil die Zeichen in
16-Bit-Wörter gepackt sind, stehen die ersten beiden Zeichen B und O des
Schlüssels in einem Wort als `0x4F42`. Bei einem zu langen oder zu kurzen
Eintrag dürfen wir nicht einfach weitere Speicherwörter lesen. Die
Schlüsselzeichen, der Wert und der Abschluss der Zeile werden exakt
verglichen. In der Testvariante verwenden wir einen kleinen, bewusst streng
begrenzten Parser, statt versteckte Regeln in einer großen Bibliothek zu
verbergen.

| Fall | Nativer Start |
|---|---|
| Datei mit BOOT_MODE=TEXT | Kommandozeile |
| Datei mit BOOT_MODE=DESKTOP | Desktop ohne Befehlseingabe |
| Datei fehlt | Explizite Vorgabe, andernfalls Text |
| Ungültige Zeile | Text, verständliche Fehlermeldung |
| Beschädigte Dateidaten | Text, Lesefehler |
| Kein Automount, explizit Desktop | Statischer Desktop ohne Partition |

22 vollständige Gastprogramm-Bootfälle wurden geprüft. Im synchronen
CPU-/ROM-Prüfstand liefen 58 Parserfälle mit 275.639 Prüfaussagen,
einschließlich falschem Aufrufzustand, begrenzten Dateizugriffen und
Timer-Interrupts. Die echte Browserprüfung bestätigte sowohl die native
Datei im Abbild als auch die externe Vorgabe. Bei der Auswahl DESKTOP muss
der Nutzer keinen DESKTOP-Befehl mehr eingeben. Die anfängliche Bildquelle
des physischen Hardware-Resets bleibt eine eigene Abnahmeaufgabe.

Die Konfigurationsdatei wird in diesem Prüfbild gelesen, nicht ungeprüft
auf eine echte SD-Karte geschrieben. Für die spätere Einstellungsanwendung
brauchen wir die abgesicherten, persistenten Dateischreibdienste. Der neue
Boot-Pfad benötigt 725 gemeinsame ROM-Wörter; noch 846 sind frei. Die
Startlogik ist kalt und eignet sich für eine spätere Bankverlagerung,
sofern das geprüfte Boot-Verhalten erhalten bleibt.

**Übung:** Schreibe zwei Konfigurationsdateien, eine für TEXT und eine für
DESKTOP. Begründe, weshalb eine unlesbare native Konfigurationsdatei nicht
wie eine fehlende Datei behandelt werden sollte. Welche Einstellung soll
bei einem widersprüchlichen externen Bootwunsch und einer gültigen nativen
Datei gelten?

[Native Quellen, Konfigurationsformat und Testprotokoll](../Spec/atlas_native_boot_mode_candidate_v1.md).

# Entwicklungsnachtrag: ROM-Platz für die Fensterverwaltung

Die Entscheidung über den Startmodus wird nur beim Start getroffen. Die
Fensterverwaltung dagegen verarbeitet später ständig Mausereignisse und
Zeichenaufträge. Es wäre ungeschickt, den jederzeit sichtbaren Teil des
ROM mit selten benötigtem Startcode zu füllen. Deshalb verschieben wir den
geprüften Aufbau der Konfigurationssuche, den Parser und die festen
Fehlermeldungen in Bank 6. Die gemeinsame ROM-Routine überprüft die
Aufrufbedingungen, merkt sich die zuvor gewählte Bank und schaltet kontrolliert
um. Die Routinen kehren nicht über eine frei berechenbare Sprungadresse zurück,
sondern zu genau drei definierten Fortsetzungen.

```mermaid
flowchart TD
 A["Gemeinsamer Boot-Einstieg"] --> B["Phase und freie Gate-Daten prüfen"]
 B --> C["Alte Bank sichern, Bank 6 wählen"]
 C --> D["Dateiname, Parser oder Fehlermeldung"]
 D --> E["Bank und Eigentümerschaft bestätigen"]
 E --> F["Alte Bank wiederherstellen und prüfen"]
 F --> G["Fest definierte gemeinsame Fortsetzung"]
 B -->|"Ungültig"| X["Sicher anhalten"]
 E -->|"Ungültig"| X
```

Der gemeinsame Bereich sinkt von 23.730 auf 23.370 Wörter, sodass nun
1.206 Wörter frei sind. Die zusätzliche Arbeit beim Start kostet im
typischen TEXT-Fall 529 Gastinstruktionen, im DESKTOP-Fall 516. In der
Fehlerbehandlung entstehen bis zu 820 zusätzliche Instruktionen. In der
großen Rechnung sind das sehr kleine Werte: Im TEXT-Test lief das vollständige
Startprogramm zuvor über drei Millionen Gastinstruktionen. Ohne Automount
bleibt der logische Ablauf sogar exakt gleich lang. Die Prüfungen der
Fenster- und Dateidienste wurden separat wiederholt. Diese Zahlen sind keine
Messungen am DE10-Nano, sondern aus der funktionalen Gastlaufzeit; der
synchrone CPU- und ROM-Prüfstand prüft zusätzlich die Bankumschaltung.

## Warum Eigenschaften eines Window in einer Objekttabelle liegen sollen

Für die kommende native Fensterverwaltung wollen wir nicht drei verschiedene
Objektlaufzeiten bauen. Die Grundidee ist eine kompakte Tabelle von
16-Bit-Wörtern. Ein Fenster besitzt einen Handle (eine vom System vergebene
Kennung), einen Typ, Eigenschaften wie Closable und Maximizable, einen
Zustand und eine Geometrie. Beim Maximieren wird die ursprüngliche Position
und Größe gesichert; Wiederherstellen benutzt genau diese Werte. Das
System übernimmt die Darstellung und das Ereignis des Bedienelements.

Das ist objektorientiertes Denken ohne zwingend objektorientierte Sprache:
Atlas BASIC und Atlas C können dieselben Methoden über Funktionen beziehungsweise
Befehle aufrufen. Ein zukünftiger Python-Dialekt könnte dasselbe über
Punktnotation ausdrücken. Die Systemroutine prüft Handle und Typ, nicht
bloß einen vom Anwender berechneten RAM-Zeiger. Diese Architektur ist
beschlossen, die zugehörige öffentliche API und das native Fensterverhalten
sind noch zu implementieren. Minimieren oder Hintergrundbetrieb werden
nicht vor einer wirklichen Multitasking-Unterstützung behauptet.

**Übung:** Berechne die Zeitkosten der 529 zusätzlichen Instruktionen für
ein idealisiertes Modell mit 25 Millionen Instruktionen pro Sekunde.
Warum ist dieser Wert kein gemessener Startzeitvergleich auf dem FPGA?
Welche Daten müssen beim Maximieren erhalten bleiben?

[Geprüfter ROMBANK9k-Entwurf und Messprotokoll](../Spec/atlas_native_boot_banked_design_v1.md).

# Entwicklungsnachtrag: Window als gemeinsames Systemobjekt

Schon frühere fensterorientierte Systeme trennten den Zustand eines Fensters
von der Zeichnung der Anwendung. AtlasAES verfolgt für den 16-Bit-Prozessor
denselben Grundgedanken in eigener Implementierung. Unser erster nativer
Prüfkern besitzt eine Tabelle mit vier Datensätzen zu jeweils 16
16-Bit-Wörtern. Ein angelegtes, aber nicht geöffnetes Objekt ist nur ein
Ressourcendeskriptor; es ist keine laufende Hintergrundanwendung. Genau
ein Fenster kann aktiv sein. Die Eigenschaften eines Fensters werden
deshalb nicht im BASIC-, C- oder Python-Programm jeweils anders verwaltet.

| Wort im Objekt | Bedeutung |
|---|---|
| 0, 1, 2 | Typ Window, Handle, Besitzer |
| 3 | Flags: Bit 0 Closable, Bit 1 Maximizable |
| 4, 5 | Zustand und Revision |
| 6–9 | Aktuelle Geometrie x, y, Breite, Höhe |
| 10–13 | Normale Geometrie für Wiederherstellen |
| 14–15 | Reserviert, null |

Der Handle ist eine Kennung, nicht die Speicheradresse des Datensatzes.
Der Systemkern sucht Typ, Kennung und Besitzer. Eine neue Belegung
eines vorher freigegebenen Tabellenplatzes bekommt einen neuen Handle.
Die Revision verhindert, dass ein längst überholtes Mausereignis ein
inzwischen verändertes Fenster trifft. Ein Klick auf das X ist zunächst
eine Anforderung zum Schließen; so kann die Anwendung später noch Daten
speichern oder die Aktion abbrechen. Beim Klick auf das Quadrat
wechselt der Zustand zwischen normal und maximiert. Die ursprüngliche
Geometrie bleibt erhalten. Der maximale Arbeitsbereich lässt Platz
für Menü- und Statusleiste.

```mermaid
flowchart TD
 A["Window-Handle und Besitzer"] --> B["Objekttabelle: Typ und Revision prüfen"]
 B --> C["Titelbutton innerhalb der Geometrie?"]
 C -->|"Schließen"| D["Schließanforderung an Besitzer"]
 C -->|"Maximieren oder Wiederherstellen"| E["Geometrie und Revision aktualisieren"]
 C -->|"Außerhalb oder deaktiviert"| F["Keine Aktion"]
 E --> G["Native Titelbuttons zeichnen"]
 G --> H["Bestätigte Bildumschaltung"]
```

![Native Fensterdarstellung im Browser-Prüfstand, nicht vom HTML als Fensterobjekt gezeichnet](figures/atlas-window-aes2a.png)

Die sichtbaren Symbole werden nicht durch HTML-Widgets im Bildschirm
erzeugt. Das native ROM verwendet den vorhandenen Rechtecktreiber und
10 × 10 Pixel große Bitmasken. Die Bitmap eines einzelnen Symbols passt
in zehn 16-Bit-Wörter; Bit 0 ist das linke Pixel einer Zeile. Beim
Wiederherstellen zeigen zwei sich überlagernde Quadrate den anderen
Fensterzustand an. Im isolierten Browser-Prüfstand werden die fertigen
RGB332-Pixel nach der nativen Bildumschaltung angezeigt. Die Anwendung
selbst ist noch nicht integriert; die vorhandenen Editor-, Writer- und
Calc-Frames nutzen absolute Vollbildkoordinaten, die erst kontrolliert
in einen Fensterbereich übertragen und beschnitten werden müssen.

Der optimierte Tabellenkern benötigt 1.007 statt ursprünglich 1.181
ROM-Wörter. Auf 1.122 identischen Testaufrufen fällt die Anzahl der
Gastinstruktionen von 401.773 auf 351.137. Die synchronen CPU-Tests
prüften 647.441 Aussagen. Die neue Fenstergeometrie und Symbole wurden
zusätzlich pixelgenau geprüft; zehn Aktionen im echten Offline-Browser
bestätigen Maximieren, Wiederherstellen, deaktivierte Eigenschaften,
Schließen und einen neuen Handle. Das ist noch keine Freigabe der
physischen Hardware oder des allgemeinen AtlasAES-ABI.

## Folgender Entwurf: MenuBar und kontrolliertes Herunterfahren

Ein Menü wird ebenfalls ein typisiertes Objekt. Ein Menübalken besitzt
Menügruppen, auswählbare Einträge, zulässige Objektverweise und
nicht auswählbare Trennlinien. Gerade ein Trenner darf kein versteckter
Befehl sein. Das Systemmenü benötigt außerdem einen eigenen
Herunterfahren-Eintrag, unabhängig von der Umschaltung in den Textmodus.
Bei diesem Vorgang darf der Rechner nicht nur das Bild abschalten:
Anwendungen und noch ungespeicherte Dokumente müssen behandelt, laufende
Schreibvorgänge abgeschlossen und der HPS kontrolliert beendet werden.
Diese Funktion bleibt bis zum geprüften Schreib- und Shutdown-Protokoll
eine geplante, nicht freigegebene Systemaktion.

**Übung:** Wie viele Bits sind für Closable und Maximizable notwendig?
Warum soll der Schließbutton nicht sofort den gesamten Window-Datensatz
löschen? Was muss der Kern prüfen, bevor ein Menüeintrag eine
Systemaktion auslöst?

[Native Window-Spezifikation und Prüfnachweis](../Spec/atlas_aes_window_core_v1.md).
[MenuBar-Entwurf](../Spec/atlas_aes_menubar_design_v1.md).

# Entwicklungsnachtrag: Fenster verschieben und in der Größe ändern

Ein Fenster darf nicht zwangsläufig verschiebbar oder skalierbar sein.
Ein modaler Einstellungsdialog kann eine feste Größe besitzen, ein Editor
dagegen soll sich in seine Arbeitsumgebung einpassen. Die Eigenschaften
Movable und Resizable gehören darum ebenso zum Systemobjekt Window wie
Closable und Maximizable. Zwei bisher reservierte Wörter des Datensatzes
bezeichnen im neuen Prüfkern MinWidth und MinHeight. Die Anwendung gibt
sie beim Erzeugen vor oder ändert sie später über einen geprüften
Systemaufruf. Kein Programm schreibt direkt in den Objektspeicher. Eine
neue Mindestgröße, die größer als die gespeicherte normale Geometrie
ist, wird abgelehnt; das System vergrößert ein Fenster nicht heimlich.

| Eigenschaft | Funktion |
|---|---|
| Closable | Schließanforderung per Titelbutton |
| Maximizable | Wechsel zwischen Normalzustand und maximalem Arbeitsbereich |
| Movable | Verschieben des gesamten Rechtecks |
| Resizable | Änderung von Breite/Höhe an Kanten und Ecken |
| MinWidth, MinHeight | Programmierbare untere Grenzen der Fenstergröße |

An einer fünf logische Pixel breiten Randzone eines normalen,
skalierbaren Fensters wählt der native Trefferprüfer eine Kante oder zwei
angrenzende Kanten. Damit bleibt auch die Ecke oben rechts erreichbar,
während der Innenbereich des Titelbuttons seine bisherige Funktion
behält. Der Mauszeiger zeigt die vom ROM ermittelte Ziehrichtung an.
Bei einem normalen Klick auf das X kontrolliert der Aufrufer separat,
dass Drücken und Loslassen denselben nativen Treffer und die gleiche
Fensterrevision besitzen. Maximierte Fenster können nicht gezogen
werden, solange sie nicht wiederhergestellt sind.

```mermaid
flowchart TD
 A["Maus drücken: Handle, Besitzer, Revision"] --> B["Titelgriff oder Randzone bestimmen"]
 B --> C["Originalrechteck und Startzeiger sichern"]
 C --> D["Bewegung: Vorschau aus Original und Delta"]
 D --> E{"Losgelassen?"}
 E -->|"Nein"| D
 E -->|"Ja"| F["Geometrie, Mindestgröße und Revision prüfen"]
 F --> G["Genau einmal neue Normalgeometrie speichern"]
 C -->|"Abbruch oder ungültiger Zustand"| H["Original bleibt erhalten"]
 D -->|"Esc, verlorene Probe oder stale Revision"| H
```

Der Ziehzustand ist vom eigentlichen Datensatz getrennt. Das Rechteck
in der Objekttabelle ändert sich während des Ziehens nicht. Bei einer
Bewegung betrachtet der Kern stets das ursprüngliche Rechteck und
die Differenz zum ursprünglichen Mauszeiger. Das vermeidet einen
kumulativen Fehler. Beim Ziehen der linken Kante bleibt der rechte
Rand fest. Ist die Mindestbreite erreicht, bewegt sich auch bei
weiterer Mausbewegung die Vorschau nicht mehr. Oben und unten gilt
dasselbe mit der Mindesthöhe. Erst das Loslassen schreibt Position
und Größe in die Tabelle und erhöht bei einer Änderung die Revision.

![Native gelbe Ziehvorschau, während die alte Fenstergeometrie noch gültig ist](figures/atlas-window-drag-aes2b.png)

Das Vorschaubild verwendet vier native Rechteckoperationen, keine
HTML-Umrandung. Der Kern prüft Besitzer, Handle, Revision, ursprüngliche
und vorgeschlagene Geometrie sowie die gespeicherte Ziehrichtung
erneut vor dem Zeichnen. Eine verlorene oder doppelte Zeigerprobe
wird erkannt; der Vorgang soll dann nicht irrtümlich mit unbekanntem
Endzustand gespeichert werden. Ein abgebrochener Ziehvorgang lässt
die normale Geometrie unangetastet. Im derzeitigen isolierten
Browser-Prüfstand zeichnet ein veränderter Vorschauzustand die
Basisfläche und den gelben Umriss in einen freien Bildpuffer, bevor
das native PRESENT den Puffer bestätigt. Ergibt eine weitere Bewegung
exakt denselben Umriss, etwa an der Mindestgröße, bleibt der bereits
präsentierte Puffer erhalten. Kein unnötiger Bildwechsel. Im Test genügten dafür 674 Gastinstruktionen,
gegenüber 131.076 bei einer anderen, tatsächlich veränderten Ziehvorschau mit
Neuzeichnung. Das ist eine Funktionsmessung, keine FPGA-Taktmessung.
3.296 native Testaufrufe und über 3,24 Millionen synchron geprüfte Aussagen
bestätigen die Eigenschaften und Zustände. Die spätere Einbindung in den
tatsächlichen Desktop kann zusätzlich nur die
beschädigten Bereiche aktualisieren.

Das ist eine native geprüfte Funktion, aber noch kein freigegebener
Atlas-BASIC-Befehl. In einer späteren Hochsprache können die
Eigenschaften beispielsweise über eine Window-Funktion oder
Objektbindung zugänglich gemacht werden. Die darunterliegende
Objekttabelle bleibt dieselbe. Das native Prüfbild deckt außerdem
programmgesteuerte Geometrieänderungen ab: Wenn Resizable deaktiviert ist,
wird ein Auftrag für eine neue Breite oder Höhe abgelehnt.
Verschieben bleibt unabhängig davon möglich, sofern Movable aktiv ist.

**Übung:** Ein Fenster liegt bei x=200 mit Breite 400. Seine Mindestbreite
ist 120. Seine linke Kante wird bis x=590 gezogen. Welche linke Kante
und Breite sind in der Vorschau zulässig? Was muss der gespeicherte
Datensatz ausweisen, bevor die Maus losgelassen wird?

[Native Spezifikation und Prüfnachweis](../Spec/atlas_aes_window_drag_v1.md).

# Entwicklungsnachtrag: Geschützter Speicher für Fensterobjekte

Die Zustände der Fenster dürfen nicht zufällig überschrieben werden,
wenn ein BASIC-Programm läuft oder der Editor einen Dateipuffer
benutzt. Die Adressen des ersten isolierten Prüfkerns sind darum
keine freigegebene gemeinsame Speicherbelegung. In einem zweiten
Experiment legen wir die eigentliche Objekttabelle in zwei
reservierbare Datenbänke. Bank A und Bank B enthalten jeweils 66
Wörter: 64 Wörter für vier Fensterdatensätze, eines für den letzten
Handle und eines für das aktive Fenster. Das nächste Wort enthält
eine additive 16-Bit-Prüfsumme. Sie ist eine begrenzte
Integritätskontrolle, kein kryptographischer Nachweis.

```mermaid
flowchart TD
 A["Aktive Bank A: geschützt"] --> B["66 Wörter lesen, Prüfsumme prüfen"]
 B --> C["Native Window-Operation im Arbeitsbereich"]
 C --> D{"Objektdaten verändert?"}
 D -->|"Nein"| E["Alte Bank bleibt gültig"]
 D -->|"Ja"| F["Inaktive Bank B schreiben"]
 F --> G["Schreibschutz setzen, sämtliche Wörter zurücklesen"]
 G -->|"Exakt richtig"| H["Alten Bankselector wiederherstellen"]
 H --> I["Bank B als neue gültige Tabelle bestätigen"]
 G -->|"Fehler"| X["Alte Tabelle bleibt gültig; sicheren Fehlerzustand melden"]
```

Der Trick entspricht dem Grundgedanken einer Transaktion. Wir ändern
niemals die gerade gültige Tabelle. Beim Lesen wählt der native
Treiber den Schreibschutz. Verändert die Operation nur die
Ziehvorschau, ist kein Schreiben der Objekttabelle nötig. Bei
einer bestätigten Änderung schreibt das ROM alle Wörter der
anderen Bank, setzt den Schutz wieder und prüft das vollständige
Resultat durch Rücklesen. Erst nachdem auch die ursprünglich
ausgewählte Speicherbank wiederhergestellt wurde, veröffentlicht
der Aufrufer den neuen gültigen Tabellenindex und den Erfolg.
Beim Fehler bleibt der alte gültige Index erhalten. Wenn der
physisch arbeitende Busadapter eine Fehlerantwort meldet, wird
die CPU angehalten; eine nicht abgeschlossene Transaktion wird
nicht als Erfolg ausgegeben.

Auf den 3.296 tatsächlichen Testaufrufen wurden 699 Änderungen
in die neue Bank übernommen; 2.597 Aufrufe verursachten keine
Schreibzugriffe auf die Objekttabelle. Im synchronen CPU- und
Bankadapter-Prüfstand wurden über 6,48 Millionen Prüfaussagen
ausgeführt. Ein bewusst injizierter Speicherantwortfehler
zeigte dort, dass der bisherige Tabellenindex erhalten blieb.
Auch der echte Browser-Prüfstand zeigte dieselben 52 Zustände
und Pixel wie die ungebankte Variante. Die Gastinstruktionen
des vollständigen interaktiven Beispiels stiegen von 5.631.051
auf 5.872.206, also um rund 4,3 Prozent. Die Schutzmaßnahmen
kosten Zeit; spätere Optimierungen sollen einen geprüften
aktiven Datensatz im exklusiven Ziehzustand zwischenspeichern,
ohne den Nachweis der Eigentümerschaft zu schwächen.

Die beiden Banknummern sind vorerst testweise ausgewählt;
dieser Prüfstand verwendet einen simulierten Speicherpartner,
nicht den physischen DDR-Speicher des DE10-Nano. Die Einbindung
in den vollständigen AtlasOS-Apppfad und die tatsächliche
Speicherreservierung bleiben eigene Abnahmeschritte.

**Übung:** Weshalb genügt es nicht, lediglich nach jedem
Schreibauftrag die Prüfsumme zu aktualisieren? Was passiert,
wenn das letzte Wort der zweiten Bank falsch zurückgelesen wird?

[Geprüfter nativer Banktransport](../Spec/atlas_aes_window_transport_v1.md).

# Entwicklungsnachtrag: Vom Vollbildprogramm zum ersten echten Calc-Fenster

Das kleine Calc-Programm des SDK32 berechnet in der Ausgangslage
9/3=3. Seine Anwendungen verwenden bisher Koordinaten direkt auf der
854 × 480 Pixel großen logischen Grafikfläche. Warum eignet sich Calc
als erster Kandidat für ein verschiebbares AtlasOS-Fenster? Es hat
drei kurze Beschriftungen und zwei Schaltflächen, jedoch kein großes
Text- oder Dokumentfeld. Bei AtlasEdit und AtlasWriter müssen wir
zunächst die Größenänderung der Dokumentfläche und das Scrollen
sorgfältig definieren.

In AES2d erhält das **vorhandene** Calc-Programm erstmals einen
nativen Fensterrahmen. Das ROM wählt die äußere Rechteckgrenze
\([200,640) × [80,340)\) und den inneren Clientbereich
\([204,636) × [104,336)\). Die rechte beziehungsweise untere Grenze
gehört jeweils nicht mehr zum Rechteck. Die Plus-Schaltfläche
mit lokalen Koordinaten (12, 30) erscheint dadurch bei (216, 134).
Dasselbe gilt beim Treffervergleich mit der Maus: Nicht der Browser
entscheidet, welcher Knopf angeklickt wurde, sondern derselbe native
ATX3-Datensatz in der gemeinsamen ROM-Routine.

```mermaid
flowchart TD
 A["Geprüfter nativer App-Datensatz: x=12, y=30"] --> B["Prüfen: Typ, Koordinaten, Ausdehnung und ID"]
 B --> C["Client-Ursprung addieren: x=216, y=134"]
 C --> D["Grafikroutine: Schaltfläche zeichnen"]
 C --> E["Eingabe: identischer Rechteck-Treffer"]
 E --> F["App-Ereignis + oder -"]
 G["Separater nativer X-Bereich"] --> H["Bestätigte Mausfreigabe"]
 H --> I["Eigentümerfreigabe und Rückkehr zum Desktop"]
```

Der Fensterrahmen entsteht erst nach vollständiger Prüfung des
kopierten App-Datensatzes auf der unsichtbaren Grafikfläche.
Der Blitter füllt Rahmen, Papier, Titelleiste und X-Schaltfläche.
Die kleinen Schriftmasken für den Titel und das X werden ebenfalls
vom ROM gezeichnet. Ein fehlerhafter Datensatz soll nicht eine
halb fertige Grafik sichtbar machen; selbst bei einem absichtlich
injizierten Fehler während der Rahmenzeichnung bleibt deshalb der
vorherige sichtbare Bildspeicher unverändert.

![Erstes reales Calc-Fenster im Atlas16-Emulator. Die Position und die beiden Rechenknöpfe werden vom nativen ROM berechnet.](figures/atlas-calc-client-aes2d.png)

Ein lehrreicher Integrationsfehler trat bei F2 auf. Die Hilfe
transportiert ihren eigenen Datensatz in einem vorübergehend
ausgeliehenen Bildrahmen. Würden dessen Koordinaten ebenfalls
als Calc-Koordinaten behandelt, wäre ein Maustreffer nicht mehr
gültig. Daher muss die Fensterzuordnung ausdrücklich sowohl die
Hilfe-Zeichenphase als auch die modale Eingabephase ausnehmen.
Beim Wiederherstellen der normalen Calc-Fläche ist die
Transformation dagegen wieder gültig. Dies wurde mit Maus,
F2, Enter und F1 im echten Offline-Browser geprüft, nicht durch
ein JavaScript-Fenster nachgebildet.

Der synchrone RTL-Prüfstand führte 3.186 Datensatz- und
1.737 Trefferfälle aus (2.231.058 Prüfaussagen). Das echte
native Programm nahm Plus und Minus an; das Fenster-X ging
über den vorhandenen App-Abschluss zurück zum Desktop, ohne
dem Programm einen zusätzlichen Schaltflächenbefehl zuzustellen.
15 fehlerhafte Datensätze wurden vor dem ersten Blitterauftrag
abgewiesen; der zusätzliche Fehler während des Rahmenaufbaus
blieb unsichtbar. Die 24 direkten Startvarianten, auch mit
bereits geladenen Ressourcen, blieben funktional. Für die
neue Rahmenzeichnung benötigt Calc in diesen logischen
Emulatormessungen rund 35.840 zusätzliche Gastinstruktionen.
Der gemeinsame ROM-Teil umfasst nun 23.991 von 24.576 Wörtern.

**Abgrenzung:** Dies ist die erste Anbindung an das vorhandene
Programm. Die Fenstergeometrie ist in AES2d noch fest.
Die beweglichen, vergrößerbaren Window-Objekte und der
geschützte Tabellenzugriff aus AES2b/c werden als nächstes mit
diesem Pfad verbunden. Mehrere gleichzeitig sichtbare
Anwendungen und Desktop-Compositing sind keine Funktionen
dieses Teststands. Eine Messung auf dem DE10-Nano steht aus.

**Übung:** Die lokale Plus-Schaltfläche ist 80 × 30 Pixel groß.
Welche Bildkoordinaten treffen ihre rechte und untere Kante?
Würde ein Mausereignis bei (296, 150) noch dazu gehören?
Warum muss die lokale Geometrie vor der Addition des
Client-Ursprungs geprüft werden, wenn unsere CPU nur
16-Bit-Arithmetik besitzt?

[Technische Spezifikation und Abnahmegrenzen](../Spec/atlas_aes_calc_client_design_v1.md).

# Entwicklungsnachtrag: Eine Datei sicher an den Speicherdienst übergeben

Unser bisheriger Schreibdienst DOS2a erzeugt eine vollständige neue
Generation eines AtlasFS-Abbilds. Das alte lesbare Abbild bleibt
erhalten. Was fehlt zwischen einem Programm, beispielsweise
AtlasWriter, und diesem transaktionalen Speicherdienst?
Ein Sender darf niemals annehmen, dass ein übertragener Block schon
auf der SD-Karte steht. Er muss die einzelnen bestätigten
Übertragungsschritte und die endgültige Veröffentlichung unterscheiden.

DOS2b definiert daher zunächst einen privaten, begrenzten
Schreibablauf. Ein geprüfter Besitzer erhält vom vertrauenswürdigen
Host eine eindeutige Schreibberechtigung, die zu genau einer
Speichergeneration gehört. Der Aufruf BEGIN nennt Dateiname,
erwartete Länge, SHA-256-Prüfsumme und die ausdrückliche
Erlaubnis zum Ersetzen einer vorhandenen Datei. Es folgen
höchstens 512 Byte je Block, in genau der vereinbarten Reihenfolge.
Ein identischer wiederholter letzter Block wird nur erneut
bestätigt, nicht ein zweites Mal angehängt. Eine Unterbrechung
vor COMMIT verwirft die vorübergehenden Daten.

```mermaid
flowchart TD
 A["Geprüfter Besitzer und aktuelle Generation"] --> B["BEGIN: Name, Länge, Prüfsumme"]
 B --> C["512-Byte-Blöcke in Reihenfolge"]
 C --> D{"Vollständig, SHA-256 stimmt?"}
 D -->|Nein| E["Nicht veröffentlichen"]
 D -->|Ja| F["COMMIT genau einmal"]
 F --> G["DOS2a: schreiben, prüfen, CURRENT umsetzen"]
 G --> H{"Endgültige Bestätigung?"}
 H -->|Ja| I["Neue Generation bestätigt; alter Mount unverändert"]
 H -->|Ungewiss| J["Sperren, Zustand lesend klären; nicht wiederholen"]
```

Der geprüfte Host-Prototyp übermittelte eine Datei von 4 MiB
in 8.192 Blöcken. Zwei gleichzeitig angeforderte COMMIT-Aufrufe
führten trotzdem zu nur einer Speicherschreibtransaktion.
Ein tatsächlich geöffneter C-Lesetreiber hielt währenddessen
sein altes Abbild fest. Danach verglich er nacheinander
jedes Byte der alten, der neuen und erneut der alten Generation.
16 Testgruppen und zehn absichtlich fehlerhaft veränderte
Implementierungsvarianten prüften die Besitz-, Zeitablauf-
und Fehlerpfade. Eine verständliche Fehlermeldung nennt
die Datei und beispielsweise den gesperrten logischen Sektor.
Bei ungewisser Veröffentlichung fordert sie ausdrücklich
zur Prüfung auf, nicht zur unkontrollierten Wiederholung.

Das ist noch kein native AtlasOS-Schreibaufruf. Der nächste
Schritt verbindet den Speicherdienst mit einem überprüfbaren
HPS-Transport und gestaltet die erneute Mount-Freigabe.
Ein FAT32-USB-Stick ist eine weitere, getrennt zu prüfende
Austauschmöglichkeit über die USB-Host-Funktion des ARM-HPS.
Die bisherigen POSIX-Transaktionsgarantien gelten nicht
automatisch für FAT32. Vor der größeren Textverarbeitung
muss diese Grundlage zuverlässig funktionieren.

## Was erhält ein Programm vom Dateidienst?

Die numerische Transaktionsnummer allein ist keine
Schreibberechtigung. Der Host muss zusätzlich den Besitzer
und die beim Öffnen nachgewiesene Speichergeneration kennen.
Im jetzigen Host-Prüfstand übernimmt ein nur innerhalb des
Prozesses gültiges Objekt diese Aufgabe; im späteren
HPS-Protokoll muss eine neue Sitzung nach einem Neustart
auch alte Nummern zuverlässig ungültig machen. Die
SHA-256-Prüfsumme schützt die Übertragung gegen unerwartet
veränderte Daten, sie ersetzt nicht die Prüfung der
Berechtigung.

| Ergebnis | Bedeutung und Verhalten des Programms |
|---|---|
| COMMITTED | Neue Generation wurde veröffentlicht und erneut gelesen; altes Abbild bleibt bis zum bewussten Remount bestehen. |
| UNCHANGED | Dieser Vorgang hat keine neue Generation veröffentlicht. Bei einem Fehler in der alten Datei muss diese dennoch geprüft werden. |
| UNKNOWN | Veröffentlichung möglicherweise erfolgt. Die Schreibberechtigung bleibt gesperrt; nicht erneut schreiben. |
| PROPOSED_VISIBLE | Eine lesende Nachprüfung hat die erwartete neue Generation gefunden. Das ersetzt keine Prüfung nach einem echten Stromausfall. |
| PRIOR_VISIBLE / OTHER_GENERATION | Die bisherige oder eine andere Generation ist sichtbar; keine Wiederholung ohne neue geprüfte Freigabe. |

Betrachten wir einen Fehler im dritten logischen Sektor
(LBA 2, da wir bei null beginnen). Beim geprüften
BLOCKED_WRITE-Test bleibt das alte Abbild unverändert,
die Fehlermeldung nennt A.TXT und LBA 2. Wer lediglich
einen Fehlercode ohne Kontext erhielte, müsste diesen
Zusammenhang separat ermitteln. Die spätere AtlasDOS-API
soll dieselben Informationen dem Anwendungsprogramm und
dem Anwender zur Verfügung stellen.

Bei einem FAT32-Wechseldatenträger reicht es nicht,
einfach das Dateihandle zu schließen und den Stick
herauszuziehen. Die Schreibpuffer müssen geleert,
das Ergebnis erneut geprüft und der Datenträger sicher
ausgehängt werden. Ein bereits ausgezogener Stick darf
nicht durch ein neu eingestecktes Medium mit zufällig
derselben Gerätenummer ersetzt werden. Deshalb ist auch
hier eine eindeutig geprüfte Mount-Generation erforderlich.

**Übung:** Weshalb darf ein zweiter COMMIT nach einer
Zeitüberschreitung nicht einfach wieder alle Daten speichern?
Wie unterscheidet sich die Meldung „alte Generation unverändert“
von „Speicherzustand ungewiss“?

[Technischer DOS2b-Schreibdienst](../Spec/atlasfs_write_service_v1.md).

# Entwicklungsnachtrag: Vom Dateidienst zum geschützten HPS-Transport

Der vorige Entwicklungsnachtrag zeigte bereits, dass eine Datei als
neue Generation sicher vorbereitet und veröffentlicht werden kann.
AtlasOS muss dafür noch lernen, dem HPS einen **Dateiauftrag** zu
übergeben. Ein einfacher WRITE-Befehl für einen beliebigen Sektor
wäre hier die falsche Lösung: Ein geöffnetes altes Abbild muss auch
während des Speicherns eines neuen Dokuments unverändert bleiben.

## Ein Byteprotokoll für einen 16-Bit-Rechner

DOS2c definiert deshalb einen eigenen, bislang nicht auf physische
Registeradressen abgebildeten Dateidienst. Das Paket AFW1 enthält
564 Bytes; die Antwort AFR1 enthält 124 Bytes. Beide werden explizit
Little Endian kodiert. Das heißt beispielsweise: Die vier
Kennbytes `41 46 57 31` des Auftrags werden auf dem Hack+ als
die beiden 16-Bit-Wörter `4641` und `3157` übertragen.
Der C-Compiler darf nicht entscheiden, wie eine Struktur im
gemeinsamen Datenstrom ausgerichtet wird.

| Feld (Auftrag) | Offset und Bedeutung |
|---|---|
| Kennung, Version, Operation | Byte 0–5, versioniertes Protokoll |
| Boot-Epoche, Grant-Epoche, Besitzer | Byte 8–21, Rückbezug auf bekannte Sitzung |
| Nutzlänge, Transaktionsnummer, Offset | Byte 22–31, begrenzte und geordnete Übertragung |
| Dateiname und Nutzdaten | Byte 32–559; bis zu 512 Nutzbytes |
| CRC32 | Byte 560–563, Prüfung des vollständigen Auftrags |

Die Berechtigung kommt **nicht** aus den Zahlen im Paket.
Der vertrauenswürdige Transport muss den wirklichen Besitzer
sowie Boot-Epoche und Lease außerhalb der Gastdaten nachweisen.
Der C-Dienst prüft beides. Die CRC erkennt eine beschädigte
Übertragung; die SHA-256-Prüfsumme der Datei sichert die
vollständige Zusammensetzung aller Blöcke. Beide Prüfsummen
sind kein Ersatz für die Kontrolle des Eigentümers.

```mermaid
flowchart TD
 A["Gast: Datei schreiben"] --> B["282 Wörter in privatem Puffer"]
 B --> C["HPS erfasst gesamten Auftrag"]
 C --> D["C-Dateidienst prüft Besitzer und CRC"]
 D --> E["Blockfolge und SHA-256 geprüft"]
 E --> F["Einmal DOS2a speichern"]
 F --> G["Genaues aktuelles Abbild erneut lesen"]
 G --> H["62 Wörter Antwort veröffentlichen"]
 H --> I["Gast liest vollständig und bestätigt"]
```

Der HPS-förmige C-Dienst erhielt eine von seiner eigenen
Speicheranforderung getrennte Bestätigung der aktuellen
Generation. Meldet der Speicher zum Beispiel eine plausible
neue Generation, die bei der Rückfrage nicht tatsächlich
sichtbar ist, wird der Abschluss ausdrücklich als UNKNOWN
festgehalten. Ein zweiter COMMIT löst dann keine weitere
Schreiboperation aus. Auch ein dauerhafter Blockierfehler oder
ein Zeitablauf führen nicht zu willkürlichen Wiederholungen.
Der Test mit einer erzeugten Datei von 4 MiB übertrug 8.192
komplette Nutzdatenblöcke; eine Datei mit der erwarteten
Prüfsumme und exakt derselben Größe ist Voraussetzung für
den Schreibabschluss.

## Speicherzellen und Zustände im FPGA

DOS2d verbindet das Protokoll mit einem eigenständigen
synchronen Wortpuffer. Die 282 Wörter für den Auftrag
belegen 4.512 Bits. Erst nachdem der HPS den kompletten
Auftrag gelesen hat, wird derselbe Speicher für die kürzere
Antwort von 62 Wörtern benutzt. Diese Anordnung vermeidet
eine zweite konkurrierende Datenbus-Schreibstelle. Eine
generische Synthese erkannte einen synchronen Speicher mit
einem Lese- und einem Schreibport sowie 234 zusätzliche
Registerbits. Dies ist noch keine Quartus-ALM-Belegung
oder Taktfreigabe des Cyclone V.

```mermaid
flowchart LR
 A["IDLE"] --> B["FILL"]
 B --> C["QUEUED"]
 C --> D["CLAIMED"]
 D --> E["RESPONSE"]
 E --> F["READY"]
 F --> A
 C --> A
 D --> X["FENCED"]
 E --> X
 F --> X
```

Die Skizze stellt die Richtung der Übergaben dar. Ein
unvollständig geschriebener Auftrag darf nicht in QUEUED
wechseln. CLAIMED bedeutet, dass der HPS die Verantwortung
übernommen hat; er kann den Auftrag jetzt ausführen. Bis
zur vollständigen Antwort sind Lesezugriffe des Gasts
gesperrt. READY bedeutet, dass alle Antwortwörter vorliegen,
und erst nach deren vollständigem Lesen darf der Gast
bestätigen. Der abgebrochene Auftrag vor der Übernahme
kann verworfen werden (zurück in IDLE);
nach der Übernahme ist möglicherweise bereits eine Datei
gespeichert. In diesem Fall sperrt FENCED die Schnittstelle.
Eine erneute Freigabe erfordert einen neuen geprüften
Besitzerbezug und eine externe Bestätigung der
Wiederherstellung. Ein FPGA-Reset allein ist keine
Bestätigung über den Inhalt des Datenträgers.

## Was haben wir tatsächlich getestet?

Der C-Dateidienst wurde sowohl für PC x86-64 als auch
für ARMv7 mit Cortex-A9-Option übersetzt. Im QEMU-Emulator
erzeugten beide Varianten bei 8.253 vollständigen Antworten
denselben Datenstrom und denselben Inhalt des finalen
Testabbilds. Ein unabhängig geöffneter C-Lesetreiber hielt
die alte Generation fest und las später alte/neue/alte
Daten (4.198.912 Byte) exakt. Der PC-Prüflauf erfolgte
zusätzlich mit Address- und Undefined-Behavior-Sanitizer;
eine LeakSanitizer-Prüfung war in der Testumgebung nicht
möglich.

Der einzelne Wortpuffer wurde wirklich mit Icarus
simuliert. Ein Host-Testprogramm holte die vollständigen
Auftragswörter aus der Simulation, rief den C-Dienst auf
und stellte die Antwortwortfolge wieder hinein. 13.451
RTL-Portoperationen pro Variante, einmal mit x86 und einmal
mit dem emulierten ARM-Dienst, führten zu denselben
Antworten und demselben finalen Abbild. Geprüft wurde
auch, dass eine bereits gespeicherte Datei nicht erneut
geschrieben wird, wenn der Gast die Antwort nach dem
Speichern verliert. 15 absichtlich fehlerhaft veränderte
C-Implementierungen und 14 fehlerhafte RTL-Varianten
wurden durch die Testfälle zurückgewiesen.

Diese Nachweise betreffen einen abgegrenzten Transport
und den POSIX-Testdatenträger. Ein echter Hack+-SYS-Aufruf,
die physische Registerbrücke zum HPS, der produktive
ARM-Speicherdienst, die erneute Mount-Freigabe und der
gesonderte FAT32-USB-Pfad sind die folgenden Aufgaben.

**Übung:** Welche beiden verschiedenen Informationen
müssen nach einem Zeitablauf in CLAIMED ermittelt werden?
Warum ist das letzte bestätigte Sektorlese-Abbild noch
nicht automatisch die neu gespeicherte Datei?

[Spezifikation des Dateidiensts](../Spec/atlasfs_file_rpc_v1.md)
und [Spezifikation des Wortpuffers](../Spec/atlasfs_file_transport_v1.md).

# Entwicklungsnachtrag: Der native Dateiauftrag und seine Antwort

Bislang wurden die Register des Dateitransports durch ein
Testprogramm angesprochen. Für die spätere Systemroutine ist
ein weiterer Nachweis wichtig: dieselben Schreib- und Lesevorgänge
müssen tatsächlich von der Hack+-CPU ausgeführt werden. Der
Versuch DOS2e verbindet dazu den echten CPU-Kern aus
`Hardware/hack_cpu.sv` mit dem separaten Dateiwortpuffer und
einem C-Dateidienst auf einem gewöhnlichen Testabbild.

## Wann ist ein Zugriff wirklich ausgeführt?

Die CPU kann eine Speicheradresse bereits ausgeben, bevor die
Instruktion abgeschlossen ist. Das Signal `mem_read_intent`
gibt lediglich an, dass die ALU einen Speicheroperanden benötigt.
`retire` zeigt hingegen den Takt an, in dem die Instruktion
tatsächlich abgeschlossen wird. Die Datei-Schnittstelle darf
nicht schon beim bloßen Anzeigen der Adresse ein Wort entfernen.

Für die isolierte Untersuchung verwenden wir sechs Register.
Die Testadresse ist bewusst **noch nicht** im produktiven
Atlas16-Adressraum reserviert.

| Register | Funktion |
|---|---|
| CMD | Auftrag vorbereiten, abschicken, bestätigen oder abbrechen |
| STATUS | Zustand, Freigabe, Daten gültig, Fehler, FETCH ausstehend |
| PUT | Ein Anforderungswort übergeben |
| FETCH | Das nächste Antwortwort anfordern |
| DATA | Das gültige Antwortwort bei einer vollendeten Leseinstruktion übernehmen |
| COUNT | Anzahl der bisher übertragenen Wörter |

```mermaid
flowchart TD
 A["Guest fordert Wort mit FETCH an"] --> B["Puffer liest synchron"]
 B --> C["Wort im Halteregister und VALID"]
 C --> D["CPU liest DATA mit retire"]
 D --> E["VALID wird gelöscht"]
 E --> F["Nächster FETCH oder ACK"]
```

Der FETCH-Befehl startet den synchronen Speicherzugriff. Bis
das Halteregister gültig ist, liest der Gast den Status.
Ein zweiter FETCH ist verboten, solange das vorherige Wort
noch nicht übernommen wurde. Erst wenn die CPU alle 62
Antwortwörter tatsächlich gelesen hat, ist ACK zulässig.
Ein Lese- und Schreibbefehl in derselben C-Instruktion
darf nicht als zwei Aufträge ausgelegt werden.

In der isolierten Test-ROM-Version benötigt der reine
Transport 180 Instruktionswörter. Im FPGA verwendet die
generische Synthese weiterhin nur einen RAM mit 4.512 Bit,
einem synchronen Lese- und einem synchronen Schreibport.
Die neue Registerlogik hat gegenüber dem vorhergehenden
Versuch 19 zusätzliche Registerbits. Das ist noch keine
Quartus-Ressourcen- oder Timing-Abnahme.

## Wer darf auf eine Datei schreiben?

Ein Besitzerkennzeichen in einem Datenpaket beweist nichts.
Zuvor hatte der echte DOS1f4b2c-Gast bereits die geschützten
Verzeichnisdaten und den nativ geladenen Programmbesitzer
geprüft. Ein neuer vertrauenswürdiger Host-Versuch verknüpft
nun genau dieses Besitzerobjekt mit der unabhängig bestätigten
Dateisystemgeneration und einer eigenen, einmal verwendbaren
Freigabe. Die interne Generationsnummer des Medienanbieters
ist nicht die Generationsnummer auf dem POSIX-Datenträger.
Sie werden über die exakte Identität des eingebundenen
Abbilds miteinander verbunden.

```mermaid
flowchart TD
 A["Native Besitzerfreigabe"] --> B["Exaktes eingebundenes Abbild"]
 C["Unabhängige aktuelle Speicherbestätigung"] --> B
 B --> D["Einmalige Freigabe und C BIND"]
 D --> E["Antwort an denselben Besitzer"]
 E --> F["Besitzerverlust: Freigabe entziehen"]
 F --> G["Abgleich und bestätigte Wiederherstellung"]
```

Der tatsächliche bisherige ROM-Test lädt das Counter-Programm,
liest 84 geprüfte Verzeichniseinträge (1.344 Wörter) und erzeugt
seine native Besitzerfreigabe. In einem getrennten CPU-RTL-Modell
läuft anschließend der neue Dateitransport mit dem unabhängig
gebundenen Besitzer. Der C-Dienst liest und schreibt dasselbe
byte-identische Ausgangsabbild. Ein wiederholtes COMMIT erzeugt
keinen zweiten Speichervorgang. Wird das Medium im ursprünglichen
ROM-Test zurückgezogen, während noch eine Antwort vorliegt,
sperrt der Transport die Übernahme, und die Test-ROM verwirft
ihren Antwortpuffer. Die alte Generation bleibt unverändert.

**Wichtig:** Das ist ein durch einen vertrauenswürdigen
Testprozess verbundenes Paar von Simulationen, kein einzelnes
bereits fertig integriertes AtlasOS und kein physischer Schutz
gegen beliebige RAM-Manipulation. Die dauerhafte Freigabe über
einen Neustart ist noch zu qualifizieren.

## Prüfsumme und Laufzeitkosten

Ein vollständiger Antwortpuffer kann dennoch beschädigt sein.
Die neue Assembler-Routine kontrolliert deshalb vor ACK die
AFR1-Kennung, Version, Operation, Besitzer- und Freigabe-
Kennzeichen, Transaktionsnummer sowie den zulässigen Bereich
von Status, Zustand und Ergebnis. Sie berechnet zusätzlich
die CRC32 über die ersten 120 Byte der Antwort und vergleicht
sie mit den letzten vier Byte.

Die CRC verwendet zwei 16-Bit-Register als 32-Bit-Zustand.
Jeder Bit-Schritt verschiebt den Zustand nach links und
verknüpft ihn bei einer gesetzten Rückkopplung
mit dem Polynom `0x04c11db7`. Übertrag aus dem unteren Wort
gelangt in das obere Wort. Die Bytes kommen in der
reflektierten IEEE-Reihenfolge (niedrigstes Bit zuerst);
am Ende wird der invertierte Zustand bitumgekehrt verglichen.
Eine CRC ist zur Erkennung von Übertragungsfehlern gedacht,
nicht als kryptografischer Identitätsnachweis.

Da der Hack keine direkte XOR-Instruktion besitzt, verwenden
wir die boolesche Gleichung:

```text
x XOR y = (x OR y) AND NOT(x AND y)
```

Hier lernen wir einen sehr konkreten Grund für die
Hardware-Software-Abwägung kennen. Bei sechs paarweise
identischen Antworten im tatsächlichen CPU-RTL-Test
kostete der reine Transport 5.656–5.658 abgeschlossene
Instruktionen. Mit der vollständigen Software-Prüfung
waren es 58.838–60.054. Die zusätzlichen
53.180–54.396 Instruktionen sind ein gemessener
Simulationsaufwand, keine Messung der DE10-Nano.

| Beispiel | Transport | Mit Software-Prüfung |
|---|---:|---:|
| Gültige Fehlermeldung | 5.656 | 59.964 |
| Datei vorbereiten | 5.658 | 58.838 |
| Datenblock | 5.658 | 59.746 |
| Speichern | 5.658 | 60.054 |
| Speichern erneut bestätigen | 5.658 | 60.054 |
| Freigabe schließen | 5.658 | 59.534 |

Der reine Transport und die abgesicherte Variante erzeugten
identische Antwortbytes und identische gespeicherte Daten.
Eine Beschleunigung der CRC könnte daher eine sinnvolle
Ergänzung sein. Eine frühere isolierte CRC-Hardwareversion
ist noch nicht für diese reflektierte Bytefolge qualifiziert.
Sie muss den Software-Referenzlauf mit denselben Daten,
Integritäts- und Abbruchtests bestehen. Eine korrekte
Software-Ausweichroutine bleibt unverzichtbar.

In 18 Fehlerfällen wurde eine beschädigte Antwort vor der
Bestätigung verworfen. Bei einem tatsächlich erfolgreichen
Speichern mit absichtlich verfälschter Antwort-CRC konnte
der Gast den Erfolg nicht bestätigen. Das Abbild enthielt
die gespeicherte Datei trotzdem. Hier muss die endgültige
AtlasDOS-Fehlermeldung verständlich auf das ungewisse
Ergebnis und die notwendige Prüfung hinweisen, statt
einfach erneut zu speichern.

**Übung:** Weshalb können zwei korrekte Dateiübertragungen
verschiedene CRC-Rechenzeiten haben? Welcher Teil der
Testresultate würde für eine belastbare Aussage zur
tatsächlichen Geschwindigkeit noch fehlen?

[Native Dateischnittstelle und Nachweise](../Spec/atlasfs_file_guest_v1.md).

# Entwicklungsnachtrag: Der dauerhaft abgesicherte Dateispeicher

Ein Betriebssystem verliert beim Neustart seinen Arbeitsspeicher.
Was aber geschieht, wenn der Schreibdienst eine Datei bereits
gespeichert hat und genau danach ausfällt? Die CPU erhält keine
Antwort, der neue Dateiinhalt ist möglicherweise trotzdem
vorhanden. Die früher geprüfte flüchtige Sperre gegen doppelte
Schreibbefehle reicht für diesen Fall nicht aus. Deshalb ergänzen
wir den Dateidienst durch einen persistenten Nachweis.

## Boot-Epoche und Transaktionsjournal

Die Boot-Epoche ist ein monotoner 64-Bit-Zähler, den der HPS
beim Start des Dateidiensts dauerhaft erhöht. Ein alter Auftrag
gehört damit nicht zu einer neu gestarteten Instanz, selbst wenn
die Atlas-CPU wieder dieselbe Besitzernummer verwendet. Der
Zähler darf nicht überlaufen. Ein fehlender oder beschädigter
Nachweis darf insbesondere nicht durch eine automatisch neu
initialisierte Epoche eins ersetzt werden.

Das getrennte Journal befindet sich in einem vertrauenswürdig
konfigurierten, privaten Linux-Verzeichnis. Sein exklusives
Dateischloss wird über die gesamte Lebensdauer des Diensts
gehalten. Der Gast darf weder dessen Pfad noch die Boot-Epoche
selbst bestimmen. Das Journal enthält einen festen,
versionsgebundenen Datensatz von 440 Byte:

| Offset | Feld und Bedeutung |
|---:|---|
| 0–7 | Kennung AEJ1, Version, Zustand, Ergebnis, Ersetzen-Flag |
| 8–23 | Aktuelle Boot-Epoche und monotoner Journalzähler |
| 24–47 | Ursprüngliche Boot-Epoche, Freigabe, Besitzer, Länge |
| 48–95 | Erwartete Datei-Prüfsumme (SHA-256) und Name |
| 96–197 | Exakter bisheriger Generationsbeleg |
| 198–299 | Exakter vorgesehener Generationsbeleg |
| 300–401 | Unabhängig beobachteter Generationsbeleg |
| 402–407 | Reserviert, muss null sein |
| 408–439 | SHA-256 des vorangehenden Datensatzes |

Die Zahlen werden ausdrücklich im Little-Endian-Format
serialisiert. Die gleiche Datei muss auf einem PC und einem
32-Bit-ARM-Prozessor identisch interpretierbar sein; eine
direkte Ablage einer C-Struktur wäre wegen unterschiedlicher
Ausrichtung, Auffüllung und Datentypen unzuverlässig.

```mermaid
flowchart TD
 A["CLEAR: keine ausstehende Transaktion"] --> B["PENDING: dauerhafte Absicht"]
 B --> C["Unabhängig alter Beleg sichtbar"]
 B --> D["Unabhängig neuer Beleg sichtbar"]
 B --> E["Anderer oder unbekannter Beleg: gesperrt"]
 C --> F["RESOLVED: Ergebnis nachgewiesen"]
 D --> F
 F --> G["Transport nachweislich entleert"]
 G --> A
```

Der Dienst darf eine neue Speicherung beginnen, wenn die
dauerhafte Absicht erfolgreich geschrieben, synchronisiert und
zurückgelesen ist. Er darf sie erst freigeben, wenn das
Ergebnis unabhängig überprüft wurde und keine alte Antwort
mehr zugestellt werden kann. Eine Gastmeldung RELEASE allein
reicht nicht aus. Wenn nach dem Neustart ein anderer
Generationsbeleg gefunden wird, bleibt der Dienst gesperrt.
Ein Administrator muss dann den Zustand untersuchen; der
Speichervorgang wird niemals blind wiederholt.

## Eine vollständige Speicherung in nativem C

Der neue C-Dienst implementiert das flache AtlasFS v1 aus
dem früheren GenerationStore nun unabhängig vom Python-Code.
Dieser wird weiterhin als **Referenz für Tests** verwendet.
Die C-Implementierung akzeptiert ausschließlich bereits
eingerichtete private Verzeichnisse mit regulären Dateien.
Sie überprüft die eigentliche CURRENT-Markierung, den
vollständigen Namen, Umfang, SHA-256 und kanonischen Aufbau
des ausgewählten Abbilds. Symbolische Links,
Geräte, FIFOs und mehrfach verlinkte Generationen werden
nicht als Abbilder geöffnet.

Die neue Generation entsteht als vollständige Kopie,
die nach dem Schreiben sektorweise unabhängig zurückgelesen
und versiegelt wird. Das ursprüngliche Abbild bleibt
unverändert und kann weiterhin von einem Lesedienst
verwendet werden. Es gibt keinen direkten Schreibzugriff
auf seine Sektoren.

```mermaid
flowchart TD
 A["Bisherige Generation lesen und prüfen"] --> B["Kanonische neue Kopie erzeugen"]
 B --> C["Sektoren schreiben und synchronisieren"]
 C --> D["Kopie zurücklesen und versiegeln"]
 D --> E["Neue Generation exklusiv ablegen"]
 E --> F["CURRENT-Entwurf prüfen"]
 F --> G["Genauen neuen Beleg im Journal sichern"]
 G --> H["CURRENT einmalig ersetzen"]
 H --> I["Verzeichnis synchronisieren"]
 I --> J["CURRENT und neues Abbild erneut prüfen"]
```

Der entscheidende Schritt ist das **dauerhafte Sichern des
genauen vorgesehenen Generationsbelegs vor dem Ersetzen von
CURRENT**. Gibt die Journalfunktion einen Fehler zurück, darf
der dahinterliegende Speicherdienst CURRENT nicht umschalten.
Bei einem fehlerhaften oder ungewöhnlichen Ergebnis nach
Beginn der Umschaltoperation bleibt der genaue vorab
gesicherte Beleg erhalten. Der nächste Start kann die
tatsächlich sichtbare Generation mit der bisherigen und
der vorgesehenen vergleichen, ohne erneut zu schreiben.

Für einen einzelnen Dateiauftrag gelten 4 MiB maximale
Nutzlast, 256 geordnete Verzeichniseinträge und 32.767
Sektoren je Abbild. Die Vorprüfung verbietet einen
Schreibvorgang auf bestätigte gesperrte logische Sektoren.
Bei einem vorübergehenden Zugriffsausfall darf der
Speicherdienst eine begrenzte Anzahl Versuche durchführen.
Bei fehlendem Platz oder einem Schreibschutz soll er
dagegen nicht weiter versuchen, sondern Ursache,
Datei und betroffenen Sektor möglichst genau angeben.
Diese logischen Sperren sind keine Diagnose der internen
physischen Speicherzellen eines SD-Controllers.

## Wissenschaftlicher Nachweis auf zwei Prozessorarchitekturen

Der komplette native C-Dateidienst wurde für PC x86-64 und
ARMv7 Cortex-A9 mit den jeweils passenden Compiler-Optionen
übersetzt. Auf beiden Systemen wurden dieselben
Datei-Befehle ausgeführt. Beim ARM-Test emuliert QEMU
den Prozessor, während der C-Dienst selbst die tatsächlichen
regulären POSIX-Testdateien liest und schreibt. Python
liefert nur den unabhängigen Prüfmaßstab; es führt nun
nicht mehr die Dateioperationen für den ARM-Dienst aus.

| Durchführung | Ergebnis |
|---|---|
| Vollständiger C-Dienst, PC und Cortex-A9-QEMU | 8.252 identische Antwortpakete, identische finale Abbildbytes |
| Größte Datei | 4.194.304 Nutzlastbytes |
| Unabhängiger C-Leser | 4.198.912 Byte aus Alt/Neu/Alt exakt verglichen |
| Unterbrochene C-Prozesse | Drei tatsächliche Abbrüche an der Umschaltgrenze im gepaarten Lauf |
| Native CPU mit geprüftem RTL-Transport und C-Speicher | 15 vollständige Antworten, 922.334 abgeschlossene CPU-Instruktionen je Variante |
| CRC-Fehler nach tatsächlichem Speichern | Bestätigung verweigert, Datei nach unabhängiger Prüfung vorhanden |
| C-Prozessausfall während Umschaltung | Native CPU wartet begrenzt, sperrt und akzeptiert erst eine frisch geprüfte Boot-Epoche |

Die drei getrennten C-Tests für Journal, Adapter und
Dateiablage behandeln außerdem absichtlich fehlgeschlagene
Synchronisationsschritte, fehlerhafte Abbilder, alte
Freigaben, gesperrte Sektoren und die exakten Grenzen der
Verzeichnisstruktur. Ein unabhängiger Parser-Vergleich
mit 108 Bildvarianten ergab sechs gültige und 102
verweigerte Abbilder; beide Implementierungen entschieden
übereinstimmend.

## Was bedeutet dauerhaft in diesem Test?

Ein tatsächlicher Prozessabbruch auf einem weiterlaufenden
Linux-System ist etwas anderes als ein plötzlicher Verlust
der Stromversorgung eines Flash-Speichers. Wir können im Test
nachweisen, welcher vollständige Datensatz nach dem
Prozessabbruch sichtbar ist und ob der Dienst alte
Boot-Epochen verwirft. Wir können dadurch noch nicht
beweisen, dass ein bestimmter SD-Controller alle
Synchronisationsanforderungen unter physischem Stromverlust
tatsächlich korrekt erfüllt. Diese Abnahme ist noch offen.

Der vollständige C-Dateidienst ist damit ein wesentlich
weiter entwickelter Baustein der künftigen HPS-Software.
Die produktive Verbindung zum einzelnen AtlasOS-ROM,
die echte MMIO-/Taktdomänenbrücke, der Boot-Supervisor,
die physische Abnahme und FAT32-/USB-Austausch sind
weiterhin gesonderte Entwicklungsschritte.

**Übung:** Angenommen, der Dienst wurde unmittelbar vor
dem Umschalten von CURRENT beendet. Welcher Beleg
sollte beim Wiederöffnen sichtbar sein? Wie ändert sich
Ihre Aussage, falls die Umschaltung ausgeführt wurde,
aber der Dienst keine Abschlussmeldung senden konnte?
Warum genügt allein die Kenntnis des Dateinamens
nicht für die Wiederaufnahme einer Transaktion?

[Quellenspezifikation des nativen Dateidiensts](../Spec/atlasfs_native_store_v1.md).

# Entwicklungsnachtrag: Der native Dateiaufruf im gebankten ROM

Ein Programm kann eine Zeichenkette und den gewünschten
Dateiauftrag im Speicher beschreiben. Weshalb darf eine
solche Beschreibung nicht unmittelbar als Schreibbefehl
für ein Gerät verstanden werden? Der Dateidienst soll
Aufträge eines gültigen Besitzers verarbeiten, nicht
beliebige Zeiger oder Sektoradressen eines Programms
akzeptieren. Ferner muss ein fehlender oder fehlerhafter
Rückgabewert von einem tatsächlich nicht erfolgten
Schreibvorgang unterschieden werden.

Der bisherige Test nutzte zwei getrennte CPU-Modelle.
Nun sind die native Besitzerfreigabe und ein privater,
fest angesprungener Dateiaufruf in **einem**
gebankten AtlasOS-ROM-Kandidaten miteinander verbunden.
Der echte synchrone Hack-CPU-Kern wird im Simulator
ausgeführt. Die anfängliche Anwendungs- und Metadatenfreigabe
sowie die vertrauenswürdige HPS-Zuordnung bleiben
bewusst Eingaben der Testumgebung. Die produktive
Betriebssystemfreigabe ist noch nicht erteilt.

## Der Ablauf vom Aufruf bis zur Rückmeldung

```mermaid
flowchart TD
 A["Common: Besitzer und Phase, Bank 5"] --> B["AFW1 aus Parametern, CRC32"]
 B --> C["PUT, SUBMIT (retirierte Befehle)"]
 C --> D["C-Dateidienst und Journal"]
 D --> E["FETCH, Echos, CRC, Ergebnisprüfung"]
 E -->|gültig| F["ACK"]
 E -->|ungültig| G["CANCEL, Antwort löschen"]
 F --> H["Staging löschen, Bank wiederherstellen"]
 G --> H
 H --> I["Rückgabestatus zuletzt"]
```

| Privater Bereich | Zweck |
|---|---|
| RAM3616–3639 | Auftragsparameter, Epochen-Echos, Ergebnis |
| RAM4096–4377 | 282 nativ erzeugte Auftragswörter |
| RAM4380–4441 | 62 geprüfte Antwortwörter |
| RAM4500–4519 | Zähler, CRC und temporäre Werte |
| RAM4736–4991 | Höchstens 512 Nutzbytes |

Diese Adressen gehören nur zum beschriebenen
Versuchskandidaten. Das alte BASIC benutzt teilweise
denselben Arbeitsspeicher. Wenn der Interpreter ihn
belegt, darf kein Datei-Aufruf die Daten löschen oder
die Instruktionsbank umschalten. Eine eigene
Phasenprüfung verhindert deshalb schon vor dem
Eintreten in die Bank die Wiederverwendung des
Arbeitsbereichs. Der künftige öffentliche Aufruf muss
die Speicherlebensdauer auch in den weiteren
Anwendungsprofilen nachweisen.

## Eine Nachricht aus einzelnen Wörtern zusammensetzen

Die CPU erzeugt den Auftrag aus fester Kennung,
Operationsnummer, Dateinamen, Länge, Besitzer und
Epochen-Echos. Sie überträgt keinen Zeiger auf einen
beliebigen Speicherbereich. Bei einer Nutzlast von
drei Bytes 0x78, 0x79 und 0x7A stehen in der
Little-Endian-Wortfolge die Werte 0x7978 und 0x007A.
Das ungenutzte höherwertige Byte des letzten Wortes
muss null sein, selbst wenn es im vorherigen
Arbeitsspeicher einen anderen Wert enthielt.
Der gesamte verbleibende Auftragsbereich wird ebenfalls
mit Null gefüllt. Anschließend berechnet die CPU die
CRC32-Prüfsumme über alle 560 Bytes vor dem
vier Byte langen Prüfsummenfeld.

Die Dateiposition ist ein 32-Bit-Wert aus zwei
16-Bit-Wörtern. Beispiel: Addieren wir bei Position
0x0000FFFF genau ein Byte, entsteht 0x00010000.
Die untere Hälfte ist null, die obere Hälfte muss
um eins wachsen. Ein alleiniger Vergleich der
vorzeichenbehafteten unteren Hälfte würde bei
anderen Eingangswerten die Reihenfolge verfälschen.
Daher prüft die Routine erst die obere Hälfte
und bei Gleichheit die untere Hälfte als
vorzeichenlose Zahl. Die Dateigröße bleibt auf
4 MiB begrenzt.

Die Gegenstelle verifiziert den Auftrag unabhängig.
Insbesondere ist die Boot-Epoche im Auftrag nur ein
Echo. Die tatsächliche Freigabe mit Besitzer und
Lease wird außerhalb des Auftrags geprüft. Eine
korrekte CRC32 kann ein absichtlich falsches
Epochen-Echo nicht zu einer Berechtigung machen.

## Warum der Rückgabewert allein nicht genügt

| Nativer Rückgabewert | Interpretation |
|---:|---|
| 1 | Die gesamte Antwort ist geprüft. Sie kann dennoch einen Dateifehler enthalten. |
| 2 | Der lokale Auftrag war ungültig. Es wurde kein Dateiauftrag ausgelöst. |
| 3 | Transport oder Antwortprüfung fehlgeschlagen. Kein Wiederholen eines unbekannten Schreibvorgangs. |

Vor der Bestätigung bewertet die CPU nun auch
die inhaltliche Form des Ergebnisses: Ist der
Status zu der Operation zulässig? Ist bei einer
erfolgreichen Speicherbestätigung die erwartete
Dateigröße vollständig übertragen? Ist die
Anzahl der Sektoren plausibel? Sind in einer
Fehlermeldung überhaupt Speicherbelege erlaubt?
Eine Antwort, die ein erfolgreiches Speichern
meldet, aber keinen gültigen Endzustand trägt,
wird auch dann nicht akzeptiert, wenn ihre CRC
absichtlich korrekt neu berechnet wurde.

## Zeit ist die Währung des Rechnerentwurfs

| Versuch (native CPU-Simulation) | Abgeschlossene Instruktionen |
|---|---:|
| Aufbau und Absenden eines 512-Byte-Blocks | 266.362 |
| Antwort prüfen und zum Aufrufer zurückkehren | 61.745 |
| Gesamter 512-Byte-Block | 328.107 |
| Vergleich: Block mit drei Nutzbytes | 315.527 |

Im Versuch wurden zwölf vollständige Aufträge auf
dem gleichen CPU-Kern übertragen; die Auftragsbytes
und CRC-Werte stimmten jedes Mal mit einer unabhängig
berechneten Referenz überein. 17 ungültige lokale
Aufträge wurden ohne Dateizugriff zurückgewiesen.
Sieben absichtlich fehlerhaft übersetzte Varianten
wurden von den Tests erkannt. Auch der echte
Timer-Interrupt trat während der CRC-Berechnung auf,
ohne den privaten Dateiarbeitsbereich zu verändern.

Rechnen wir mit der Entwurfsannahme von zwei Takten
pro Instruktion und 50 MHz, ergibt der volle Datenblock
328.107 × 2 / 50.000.000 ≈ 13,12 ms allein an CPU-Zeit.
Hochgerechnet auf 8.192 gleich teure Blöcke wären
das etwa 107,5 Sekunden für 4 MiB. Dies ist noch
keine Durchsatzmessung des physischen Rechners,
sondern eine Rechnung mit den gemessenen
Instruktionszahlen. Die Prüfsumme ist datenabhängig und
die realen Wartezeiten des HPS und Speichers fehlen.

Eine zusätzliche Zählung ausschließlich in den
Instruktionsbereichen der CRC-Routinen ergibt
252.049 Instruktionen für den Auftrag und 54.436
für die Antwort. Zusammen sind das 306.485,
also 93,41 % aller Instruktionen dieses Datenblocks.
Selbst ein hypothetischer Beschleuniger ohne jeden
Aufrufaufwand ließe noch 21.622 Instruktionen übrig.
Die erreichbare Beschleunigung muss deshalb mit
tatsächlichen Aufruf-, Bus- und Wartezeiten
gemessen werden.

Das ist eine gute Fragestellung für die Abwägung
zwischen Hard- und Software: Der HPS prüft bereits
seine eigene Nachricht. Würde er auch die
unabhängige Prüfung der Hack-CPU übernehmen,
ginge ein wichtiger Teil der Kontrolle verloren.
Ein kleiner FPGA-Beschleuniger für die reflektierte
CRC kann dagegen die gleiche unabhängige Berechnung
mit weniger CPU-Arbeit durchführen. Die bestehende
CRC-Hardware für Verzeichniseinträge beherrscht
ein anderes Datenformat; sie lässt sich nicht
ungeprüft dafür einsetzen. Eine gekoppelte
Vergleichsmessung mit identischen Daten und
Fehlerfällen sowie die Ressourcenprüfung stehen
noch aus.

Der Versuch benutzt den in C implementierten
Dateidienst und synthetische, reguläre POSIX-Dateien.
Die physische HPS-Brücke, der Boot-Supervisor,
die Remount-Funktion des öffentlichen AtlasDOS,
FAT32 und USB sind noch nicht freigegeben.

**Übung:** Welche Grenzen besitzt der beweisbare
Zusammenhang zwischen einem korrekten CRC-Wert,
der Gültigkeit einer Antwort und einer tatsächlich
auf ein Medium geschriebenen Datei? Nenne je einen
Fehler, der erst auf einer nachgeschalteten Ebene
festgestellt werden kann.

[Quellenspezifikation des gebankten privaten Aufrufs](../Spec/atlasfs_native_gate_v1.md).

# Entwicklungsnachtrag: Zeitgewinn durch einen CRC-Beschleuniger

Im vorigen Versuch haben wir festgestellt, dass
306.485 von 328.107 abgeschlossenen Instruktionen
eines 512-Byte-Dateiabschnitts der Berechnung von
Prüfsummen dienen. Die eigentliche Aufgabe der
CPU, eine Datei zu übertragen und die Antwort
auszuwerten, ging im Aufwand dieser
wiederkehrenden Bitoperationen beinahe unter.

Eine plausible Hypothese lautet deshalb:
Wenn wir die Prüfsumme in eine kleine
Schaltung im FPGA verlagern und der
Hack+-CPU nur noch die Übergabe der
Datenwörter überlassen, müsste dieselbe
Operation erheblich weniger CPU-Zeit
beanspruchen. Das Ergebnis selbst darf
sich jedoch nicht verändern. Wir müssen
zudem beweisen, dass die Beschleunigung
keine fehlerhaften Aufträge akzeptiert.

## Zwei Beschleunigerschaltungen

```mermaid
flowchart TD
 A["Ein 16-Bit-Wort, niederwertiges Bit zuerst"] --> B["Seriell: ein Bit pro Takt"]
 A --> C["Parallel: 16 Bit-Schritte pro Takt"]
 B --> D["32-Bit-Zustandsregister"]
 C --> D
 D --> E["Exakt 280 oder 60 Wörter"]
 E --> F["Komplement: CRC32 lesen"]
```

Der reflektierte CRC-Algorithmus verschiebt
das 32-Bit-Zustandsregister nach rechts.
Abhängig von der XOR-Verknüpfung des
niederwertigsten Zustandsbits mit dem
Eingangsbit wird zusätzlich das Polynom
0xEDB88320 per XOR eingemischt. In
SystemVerilog lässt sich ein einzelner
Schritt so beschreiben:

```systemverilog
bit_step = (state >> 1) ^
           ((state[0] ^ value) ?
                32'hedb88320 : 32'd0);
```

Die serielle Schaltung wiederholt diesen
Schritt sechzehnmal über sechzehn Takte.
Die parallele Schaltung berechnet denselben
Wert durch sechzehn miteinander verbundene
Schritte in einer kombinatorischen Funktion
und speichert ihn bei der Übernahme des
Wortes. Die Identität der logischen
Berechnung bedeutet nicht automatisch
eine identische maximale Taktfrequenz:
Ressourcenverbrauch und Laufzeit der
kombinatorischen Pfade müssen gesondert
untersucht werden.

## Drei Orte für eine Implementierung

| Ort | Vorteil und Grenze |
|---|---|
| Software in der Hack+-CPU | Flexibel; keine zusätzliche Schaltungslogik. Hoher Aufwand an Befehlen. |
| HPS | Der ARM-Prozessor prüft den Auftrag des Dateidienstes ohnehin unabhängig. Übernähme er auch die Prüfung der CPU, entfiele die unabhängige Gegenkontrolle. |
| FPGA | Kleine spezialisierte Logik übernimmt die Bitrechnung; die CPU bleibt Urheber ihres eigenen Auftrags und Prüfer der Antwort. |

Wir belassen die Softwareversion im ROM.
Eine eindeutige Gerätekennung entscheidet,
ob die optionale Beschleunigerschaltung
verfügbar ist. Eine falsche oder fehlende
Kennung darf keine Hardwaretransaktion
auslösen. Die ältere CRC-Hardware für
Verzeichnisdaten wird nicht verändert;
sie verwendet ein anderes Eingabeformat.

## Gepaarte Messung an der echten CPU-Simulation

Wir übergeben dem gleichen synchronen
Hack+-CPU-Kern zwölf identische Dateiaufträge.
Die native C-Gegenstelle bearbeitet
synthetische persistente Abbilder. Die
vollständigen Auftrags- und Antwortbytes
sowie die abschließenden SHA-256-Prüfsummen
der Abbilder stimmen in allen sieben
Versuchsvarianten exakt überein.

| Variante | Instruktionen je vollem Block |
|---|---:|
| Original: reine Software | 328.107 |
| Neues ROM, keine CRC-Hardware vorhanden | 328.179 |
| FPGA seriell (simuliert) | 37.470 |
| FPGA parallel (simuliert) | 37.470 |
| Falscher gemeldeter CRC-Datenzähler | 328.355 |
| Falsches CRC-Ergebnis der Antwort-Hardware | 91.905 |

Beide Hardwarevarianten reduzieren die
Zahl der abgeschlossenen CPU-Instruktionen
um 290.637, also 88,58 Prozent. Der
volle Block benötigt rund ein Achtel
des früheren Instruktionsaufwands
(genau Faktor 8,76). Der Vergleich
der tatsächlich simulierten Takte
ergibt 656.563 gegenüber 75.289.

Warum sind die serielle und parallele
Schaltung in dieser Messung gleich
schnell? Weil die CPU mit ihrem
Treiber nicht schnell genug neue
Wörter liefert, um die schnellere
Schaltung überhaupt auszulasten.
Sie führt Adressierung, Statusprüfung
und die Übertragungsbefehle aus.
Wenn sie das nächste Wort übergeben
kann, hat auch der serielle
Beschleuniger seine sechzehn Takte
bereits abgeschlossen.

Unter der bisherigen Modellannahme von
50 MHz und zwei Takten pro Instruktion
reduziert sich allein die rechnerische
CPU-Zeit pro Block von 13,124 ms auf
1,499 ms, aus einer exemplarischen
Hochrechnung für gleichartige
4-MiB-Dateien also von 107,5 auf
12,3 Sekunden. Das ist keine
Durchsatzmessung des realen
DE10-Nano, denn HPS-, Bus- und
Speicherwartezeiten sind darin
nicht enthalten.

## Logikbudget und die Entwurfsentscheidung

| Generische Synthese des isolierten Blocks | Seriell | Parallel |
|---|---:|---:|
| LUT-Proxys mit sechs Eingängen | 113 | 133 |
| Zustands-Flipflops | 66 | 45 |
| Längste kombinatorische LUT-Kette | 4 | 4 |

Diese Zahlen stammen aus Yosys/ABC und sind
**keine** Quartus-Fitterwerte. Für den
jetzigen, von der CPU gepollten
Dateidienst würde ich die serielle
Schaltung wählen: Die geringere
LUT-Anzahl genügt ohne nachweisbaren
Zeitnachteil. Die parallele Variante
bleibt als Vergleich erhalten;
bei einer späteren blockweisen
DMA-Übergabe könnte sie einen
Vorteil besitzen. Das gemeinsame
ROM wird durch den neuen Treiber
nicht größer; die private Bank 5
wächst um 241 Instruktionswörter.

## Fehlerprüfungen und wissenschaftliche Grenze

In beiden Schaltungen wurden je
38 unabhängige Prüfsmuster mit einer
Software-Referenz verglichen. Weitere
Tests decken fehlerhafte Statusmeldungen,
falsche Prüfsummen, einen während der
Berechnung widerrufenen Besitzer und
eine unbestätigte Rücksetzung nach
wirklichem Speichern ab. Wird keine
sichere Rücksetzung festgestellt,
gibt die CPU keine Erfolgsmeldung
aus; das externe Gegenstück muss
den Dateizustand unabhängig ermitteln.

Die generisch abgebildeten LUT-Netze wurden
zusätzlich auf binäre Äquivalenz geprüft.
Eine Rücksetzung aus beliebigen definierten
binären Registerzuständen wurde formal
verifiziert. Eine zunächst versuchte
Vier-Zustands-Simulation des abgebildeten
Netzes lieferte bei uninitialisierten
Werten ein unbekanntes Signal.
Das ist ein wichtiges Beispiel dafür,
dass die Modellsemantik eines
Simulators und die elektrische
Realisierung unterschieden werden
müssen. Weder der formale Beweis
noch die generische Synthese
ersetzen einen echten FPGA-Timing-
und Rücksetzungstest.

**Übung:** Vergleichen Sie die beiden
Schaltungen mit einer theoretischen
Wortübergabe alle zwei Takte.
Welche Schaltung wäre dann schneller?
Welche zusätzlichen Messungen
würden Sie für die Entscheidung
in einer realen DMA-Architektur
benötigen?

[Quellenspezifikation und Messverfahren](../Spec/atlasfs_reflected_crc_v1.md).

# Entwicklungsnachtrag: Der vertrauenswürdige Dateidienst auf der HPS-Seite (DOS2m)

Ein Rechner muss nicht nur eine Datei speichern können. Er muss
auch wissen, **wer** den Auftrag erteilt, ob dieser Auftrag vollständig
übertragen wurde und ob das Ergebnis noch zu genau diesem Auftrag
gehört. Für den Atlas16 übernimmt ein neuer Host-Controller den
Ablauf auf der Seite des HPS. Der C-Controller ist ein eigenständiges
Modul; die physische Verbindung zu den Registern des HPS wird in
einem späteren Schritt implementiert und geprüft.

## Steuerung und Daten sind verschiedene Dinge

Der Hack+-Kern übermittelt die Daten. Eine getrennte, vertrauenswürdige
Steuerung verwaltet die Berechtigung: Start-Epoche, Besitzer und
eine einmalig verwendbare Sitzungsnummer. Diese Werte dürfen nicht
aus einer beliebigen Datei oder allein aus einem Datenpaket abgeleitet
werden. Ohne diese Trennung könnte fehlerhafter Programmcode seine
eigene Berechtigung behaupten.

Auch die zugeordnete Dateisystemgeneration wird unabhängig überprüft.
Der Host-Dienst liest dazu den aktuellen, vollständigen Beleg des
Speichermediums. Ein Beleg enthält unter anderem die Generation,
die Länge des Abbilds und eine SHA-256-Prüfsumme. Ein älterer Beleg
darf keinen neuen Schreibvorgang freigeben. Der tatsächlich geprüfte
Speicher ist hier noch ein reguläres POSIX-Testabbild, kein USB-Stick.

```mermaid
flowchart TD
 A["Vertrauenswürdiger Besitzer und Mount-Beleg"] --> B["HPS-Controller in C"]
 C["Hack+-CPU"] --> D["Begrenzte Wort-Mailbox"]
 D --> B
 B --> E["Persistenter Native-C-Dateidienst"]
 E --> F["Journal und überprüftes Abbild"]
 B --> D
```

## Ein vollständiger Auftrag

Der Controller holt nicht wahllos Daten aus dem Speicher der CPU.
Die Mailbox übergibt genau 282 Wörter zu je 16 Bit. Dies sind
564 Byte. Jedem Wort ist ein nachprüfbarer Zählerstand zugeordnet.
Die Reihenfolge ist wichtig: Erst nachdem der vollständige Auftrag
in einem privaten Puffer angekommen ist, darf die Dateiroutine
ausgeführt werden.

| Schritt | Zweck |
|---|---|
| CLAIM | einen eindeutigen Auftrag übernehmen |
| READ | 282 Wörter der Anforderung vollständig erfassen |
| RESPONSE_BEGIN | den Antwortbereich vorbereiten |
| WRITE | exakt 62 Wörter der Antwort ablegen |
| PUBLISH | die vollständige Antwort sichtbar machen |
| ACK (Gast) | den tatsächlich gelesenen Antwortbereich freigeben |

Diese Befehle entsprechen den Zuständen eines endlichen Automaten.
Der Zähler und die Auftragsnummer sind keine bloßen Hilfsvariablen,
sondern Teile des Protokolls. Liefert eine Übertragung einen
unerwarteten Zählerstand, darf der Controller nicht einfach mit
dem nächsten Wort weitermachen. Er verwirft den Zugang und
verhindert eine automatische Wiederholung des Speichervorgangs.

Die Transport-Schnittstelle des Controllers verlangt jeweils einen
zusammenhängenden, zum gerade ausgeführten Befehl gehörenden
Status. Das ist bei einer realen Übertragung zwischen unterschiedlichen
Taktdomänen besonders wichtig. Würden Auftragsnummer und Zähler
unabhängig und zu unterschiedlichen Zeitpunkten gelesen, könnten
sie aus verschiedenen Zuständen stammen. Eine dafür geeignete
Hardware-Verbindung muss noch entworfen und geprüft werden.

## Warum ein verlorenes ACK kein verlorener Schreibvorgang ist

Stellen Sie sich vor, der Rechner hat die Datei vollständig geschrieben
und das neue Abbild veröffentlicht. Bevor die CPU die Antwort lesen
kann, wird die Berechtigung widerrufen oder die Übertragung bricht ab.
Eine fehlende Antwort beweist weder, dass die Datei gespeichert wurde,
noch, dass der Vorgang keinen Effekt hatte.

```mermaid
flowchart TD
 A["Datei schreiben und Beleg sichern"] --> B["Neue Generation sichtbar"]
 B --> C{"Antwort bestätigt?"}
 C -->|ja| D["Normaler Abschluss"]
 C -->|nein| E["Zugang sperren und Transport leeren"]
 E --> F["Tatsächlich sichtbare Generation lesen"]
 F -->|alte oder vorgeschlagene| G["Ergebnis unabhängig auflösen"]
 F -->|andere| H["Gesperrt lassen; nicht wiederholen"]
```

Der Controller trennt deshalb drei Vorgänge: das Sperren des Zugangs,
das nachgewiesene Leeren der Transportverbindung und die unabhängige
Wiederermittlung des Dateizustands. Auch bei einem Neustart wird ein
zurückgebliebener Beleg nicht einfach gelöscht. Erst die tatsächliche
Übereinstimmung mit einem vorher bekannten Zustand ermöglicht
den Abschluss.

## Überprüfung mit dem wirklichen CPU-Modell

Die erste vollständige Verbindung des wiederverwendbaren
C-Controllers mit unserem CPU-Modell und der tatsächlichen
RTL-Mailbox wurde durchgeführt. Der Gast verwaltete die
native Besitzerfreigabe und führte sechs wirkliche Dateiaufträge
aus: BEGIN, zwei Datenblöcke, zweimal COMMIT und RELEASE.
Die zweite COMMIT-Anforderung darf die Datei nicht nochmals
speichern. Aus einem getrennten Port-Test und aus dem CPU-Modell
entstanden bytegenau dieselben Anforderungen, Antworten und
Dateiabbilder.

| Messgröße | Ergebnis |
|---|---:|
| Vollständig geprüfte Datenrahmen aus allen 18 Gruppen | 44 |
| Testoperationen an den RTL-Modellen | 35.736 |
| Verworfene absichtlich fehlerhafte C-Varianten | 11 |
| Native Instruktionen pro vollem 512-Byte-Block | 37.470 |

Die neue HPS-seitige Steuerung änderte weder das ROM noch die
RTL der CPU. Deshalb blieb der Instruktionsaufwand für den
vollständigen Block identisch zum vorhergehenden CRC-Versuch.
Bei kontrollierten Fehlern vor und nach dem tatsächlichen
Veröffentlichen einer neuen Testgeneration blieb das Journal
erhalten. Weitere Versuche unterbrachen die Übertragung nach
einem Teil der 282 Wörter, widerriefen den Besitzer während
des Speicherns und ließen die Bestätigung ganz ausfallen.

Diese Resultate stammen aus dem synchronen CPU-/RTL-Modell
und dem tatsächlich ausgeführten nativen C-Controller auf dem
Testrechner. Der neue Controller ist noch nicht auf dem
Cortex-A9 des DE10-Nano abgenommen. Die HPS-Registerbrücke,
ihre Taktdomänen, der Boot- und Mount-Dienst sowie der wirkliche
USB-FAT32-Zugriff sind eigenständige offene Arbeitsschritte.
Der vorangegangene ARM-Test des persistenten Speicherbackends
ist kein Nachweis für diese neue Verbindung.

**Übung:** Entwerfen Sie eine Wahrheitstabelle, aus der hervorgeht,
ob nach einem Fehler vor CLAIM, nach CLAIM, nach COMMIT oder
nach PUBLISH ohne ACK eine erneute Ausführung zulässig ist.
Welche Zusatzinformationen benötigen Sie? Erklären Sie, weshalb
ein lesender Wiederermittlungsversuch etwas anderes als eine
Wiederholung des Schreibvorgangs ist.

[Technische Spezifikation und reproduzierbare Tests](../Spec/atlasfs_hps_supervisor_v1.md).

# Entwicklungsnachtrag: Eine Registerbrücke zwischen zwei Taktdomänen (DOS2n)

Das bisherige Modell der Datei-Mailbox benutzt einen gemeinsamen
Takt. Auf dem DE10-Nano arbeitet der ARM-Prozessor des HPS jedoch
mit einem anderen Takt als die Logik unserer Hack+-CPU. Eine
Verbindung zwischen solchen Schaltungen ist eine Taktdomänenkreuzung
(Clock Domain Crossing, CDC). Einfach jeden einzelnen Draht mit
einem Flipflop zu versehen, würde noch keine sichere Übertragung
einer mehrstelligen Zahl gewährleisten.

## Zusammengehörende Daten müssen zusammenbleiben

Die neue relative Registerbrücke benutzt ein Verfahren, bei dem
die Daten während einer Übergabe unverändert gehalten werden.
Nur das Steuersignal für einen neuen Auftrag wird durch zwei
hintereinandergeschaltete Flipflops in die andere Taktdomäne
überführt. Dort werden die zusammengehörenden Daten an einem
festgelegten Zeitpunkt übernommen. Dasselbe Prinzip wird für die
Antwort in umgekehrter Richtung benutzt.

```mermaid
flowchart TD
 A["HPS: Auftrag einfrieren"] --> B["Anforderungs-CDC"]
 B --> C["CPU: ausführen und Ergebnis erfassen"]
 C --> D["Antwort-CDC"]
 D --> E["HPS: stabiler Status bis ACK"]
```

Insbesondere darf der CPU-seitig ermittelte Zählerstand nicht
verändert werden, während der HPS die Antwortregister ausliest.
In einem Versuch las die Gast-CPU bereits alle 62 Antwortwörter
und bestätigte sie, während der HPS noch den vorher erfassten
Status der Veröffentlichung auslas. Die ursprünglich bestätigten
Zähler blieben dabei korrekt erhalten.

Die Brücke hat zusätzlich einen separaten STOP-Eingang. Dieser
ist nicht Teil der gewöhnlichen Folge der Datenbefehle. Auch
wenn ein Auftrag noch in der Taktdomänenkreuzung unterwegs ist,
kann der vertrauenswürdige Host den Zugang damit entziehen.
Das bedeutet noch nicht, dass eine Datei nicht gespeichert wurde.
Der Dateidienst überprüft den persistenten Zustand weiterhin
unabhängig.

## Die Register der Brücke

Die folgenden Angaben sind **Wortoffsets** im relativen
32-Bit-Registerfenster (keine endgültigen physikalischen
Adressen). Mit dem CAP-Register erkennt der C-Treiber die
passende Protokollversion. Die Auftragssequenz des HPS
ist von der Dateitransaktionsnummer zu unterscheiden.

| Wortoffset | Funktion |
|---:|---|
| 0–3 | Kennung, Status, nächste Sequenz, belegte Eingabefelder |
| 8–15 | Befehl, Start-Epoche, Sitzungsnummer, Besitzer, Auftrags- und Sequenznummer |
| 16–19 | Start des Auftrags, Bestätigung, STOP, kontrolliertes Löschen eines Fehlers |
| 20–27 | eingefrorene Antwort mit Identität, Datenwort und Status |

Die konkrete Zuordnung der Bitfelder und die Zustandsübergänge
finden Sie in der technischen Spezifikation. Der HPS-Treiber
in C prüft den vollständigen Auftrag, die genaue Sequenznummer
und den unveränderten Antwortblock. Bei einem Fehler wiederholt
er den ursprünglichen Speicherauftrag nicht automatisch.

## Messen, bevor wir optimieren

Drei Versuche mit verschiedenen Verhältnissen zwischen dem
HPS- und dem CPU-Takt erzeugten bytegenau dieselben sechs
Dateiaufträge und Antworten sowie dasselbe endgültige Dateiabbild.
Zusätzliche Versuche unterbrachen die Verbindung beim tatsächlichen
Speichern oder verzerrten ein Antwortregister. Alle sechs absichtlich
veränderten Hardwarevarianten und die drei fehlerhaften
C-Treibervarianten wurden durch unsere Tests erkannt.

Die einzelne Wortübertragung über eine vollständig geprüfte
Registertransaktion erweist sich jedoch als aufwendig. Für einen
512-Byte-Datenblock ergeben sich im Modell:

| HPS:CPU Halbtakte | HPS-Lesezugriffe | HPS-Schreibzugriffe | simulierte CPU-Takte |
|---|---:|---:|---:|
| 3:5 | 13.051 | 3.480 | rund 9.919 |
| 7:2 | 9.744 | 3.480 | rund 46.283 |
| 2:9 | 20.010 | 3.480 | rund 5.220 |

Die Zeit eines echten Festplatten- oder USB-Schreibvorgangs
ist hierbei noch nicht enthalten. Die aktuelle Warteschleife
der nativen Datei-Routine hat bei 1.024 Versuchen mit je
24 Instruktionen und zwei angenommenen Takten pro Instruktion
ein rechnerisches Budget von 49.152 Takten. Im zweiten Versuch
würde allein der idealisierte Registertransport bereits
94,2 Prozent dieser Zeit beanspruchen.

Auch die Fläche spielt eine Rolle: Die generische Abbildung der
neuen Brücke einschließlich der Mailbox und Taktdomänenlogik
auf Sechs-Eingangs-LUTs liefert 2.164 LUT-Proxys und 1.965
Flipflops. Die bisherige einfache Mailbox benötigt unter
denselben Bedingungen 540 LUT-Proxys und 234 Flipflops.
Diese Angaben sind keine Cyclone-V-ALM-Zahlen und ersetzen
keine Quartus-Analyse.

## Die nächste Entwurfsentscheidung

Wir wollen nicht einfach die Warteschleife verlängern. Bei einem
wirklichen Speichervorgang könnte die CPU dadurch sehr lange
blockiert werden. Stattdessen soll die Hardware künftig einen
vollständigen Block nach einer einzigen geprüften Übernahme
transportieren. Die CPU kann den wartenden Dateivorgang als
eigenen, fortsetzbaren Zustand behandeln und, soweit ihre
Systemarchitektur es erlaubt, andere Arbeiten ausführen.

```mermaid
flowchart TD
 A["Ein begrenzter Datei-Auftrag"] --> B["Autonomer Blocktransfer"]
 B --> C["HPS speichert und prüft"]
 C --> D["Ergebnis eindeutig bereit"]
 A --> E["CPU: auf Ergebnis warten oder weiterarbeiten"]
 D --> F["Geprüfte Fortsetzung der CPU"]
 E --> F
```

Das ist wieder eine jener Entscheidungen, die nicht mit einer
möglichst hohen theoretischen Taktrate beantwortet werden
können. Wir müssen die Anzahl der Registerzugriffe, die Länge
der Wartezeit, den Hardwarebedarf und die Zuverlässigkeit
des gesamten Vorgangs betrachten.

Die bisherige Abnahme besteht aus drei direkten Brücken-
und 18 C/RTL-Dateidienst-Versuchsgruppen mit 48 vollständig
geprüften Datei-Datenrahmen. Die tatsächliche Registerbrücke
wurde im Modell ausgeführt; die physische Abnahme auf dem
DE10-Nano, die Verbindung mit der nativen MMIO-CPU-Routine,
der Blocktransfer und die Geräteintegration bleiben offen.

**Übung:** Berechnen Sie aus der Tabelle die Anzahl der
HPS-Registerzugriffe je übertragenem Byte. Schlagen Sie eine
Blockübertragung mit geringerem Auftragsaufwand vor. Wie
würden Sie mit einer Prüfsumme, einem eindeutigen Beleg und
einem unabhängigen Widerruf auch deren Korrektheit prüfen?

[Registerkarte, Quellen und Messprotokoll](../Spec/atlasfs_hps_bridge_v1.md).

# Entwicklungsnachtrag: Autonomer Blocktransfer und die wirkliche CPU (DOS2o)

Im vorangegangenen Versuch benötigte der HPS für einen einzigen
Dateiauftrag viele Tausend Registertransaktionen. Der Aufwand
entstand nicht in der Berechnung des Dateiinhalts, sondern beim
Verwalten jedes einzelnen Datenwortes. Die einfachste technische
Lösung bildete deshalb nicht die schnellste Architektur. Nun
übernimmt eine kleine Zustandsmaschine die gesamte Wortfolge
selbständig. Ein solcher Transfercontroller ist eine begrenzte
Form der direkten Datenübertragung; er hat keine Möglichkeit,
beliebige Speicheradressen oder beliebig lange Blöcke zu bearbeiten.

## 16 Bit im Atlas, 32 Bit im HPS

Ein Datei-Auftrag besitzt in diesem Protokoll genau 564 Bytes.
Der Atlas16 überträgt ihn als 282 Worte zu 16 Bit, der HPS
erhält denselben Inhalt als 141 Worte zu 32 Bit. Die Wortreihenfolge
ist unverändert: Das erste 16-Bit-Wort eines Paars bildet die
unteren 16 Bits, das nächste die oberen.

Auch die Gegenrichtung ist fest definiert. Die 124 Bytes der
Antwort entsprechen 31 Worten zu 32 Bit bzw. 62 Worten zu 16 Bit.
Zwei kleine Speicher verbinden die Taktdomänen. Der eine wird
ausschließlich vom CPU-seitigen Controller geschrieben und vom
HPS gelesen, der andere besitzt die umgekehrten Zuständigkeiten.
Die vollständige Datenfolge darf erst nach einer nachweislich
korrekten Übernahme sichtbar werden.

```mermaid
flowchart TD
 A["Hack+ : 282 × 16 Bit"] --> B["Controller: paarweise zusammenfassen"]
 B --> C["141 × 32 Bit · HPS liest"]
 C --> D["Dateidienst"]
 D --> E["31 × 32 Bit · HPS schreibt"]
 E --> F["Controller: Worte aufteilen"]
 F --> G["Hack+ : 62 × 16 Bit"]
```

Der HPS erkennt die neue relative Registerbrücke an der Kennung
AFSB. Erst nach der vollständigen Übernahme und Bestätigung des
kontrollierten Auftrags darf er ihre Datenregister lesen. Nach
genau 141 aufeinanderfolgenden Lesezugriffen darf er die
31 Antwortworte schreiben. Ein falscher Index, ein verlorener
Schreibzugriff oder eine falsche Auftragsnummer werden nicht
durch stillschweigende Wiederholung ausgeglichen.

Die Hardware zählt selbst die wirklichen Datenworte. Der
C-Dateidienst darf keine frei erfundenen Zwischenzustände an
das Gastbetriebssystem melden. Ein getrenntes STOP-Signal
widerruft den Zugang; die Feststellung des Dateizustands bleibt
Aufgabe des persistenten Dateidienstes.

## Die Rechnung mit dem vollständigen Datenblock

Unter denselben drei modellierten Taktverhältnissen wie beim
vorangegangenen Versuch ergeben sich für einen Datenblock von
512 Inhaltsbytes folgende Werte. Berücksichtigt werden die
tatsächlichen Registerzugriffe und die simulierte Zeit des
Transportabschnitts, nicht die physische Schreibzeit eines
Datenträgers.

| HPS:CPU Halbtakte | Einzelwortzugriffe | Blockzugriffe | Beschleunigung im Transportmodell |
|---|---:|---:|---:|
| 3:5 | 16.531 | 1.482 | 10,19-fach |
| 7:2 | 13.224 | 499 | 20,70-fach |
| 2:9 | 23.490 | 3.499 | 6,45-fach |

Im ungünstigeren Verhältnis 7:2 sank der modellierte Aufwand
von etwa 46.283 auf 2.236 CPU-Takte. Die neue generische
Logikabbildung benötigt insgesamt 2.958 LUT-Proxys und
2.419 Flipflops. Gegenüber der zuvor gemessenen Registerbrücke
sind dies 794 LUT-Proxys, 454 Flipflops und 5.504 Speicherbits
mehr. Die logische Synthese hat die beiden neuen RAMs mit
getrennten Lese- und Schreibtakten erkannt.

Diese Messwerte stellen eine nachvollziehbare Abwägung zwischen
Zeit und Hardwarefläche dar. Sie sind jedoch weder die ALM-Zahl
des Cyclone V noch der gemessene Durchsatz eines realen
USB-Laufwerks.

## Der echte native Code ist nun im Modell verbunden

In den früheren Brückenversuchen wurden die Gast-Datenworte
durch eine Teststeuerung geschrieben. Jetzt führt das wirklich
simulierte Hack+-CPU-Modell den bestehenden nativen ROM-Code
aus und übergibt die Daten über seine geprüften MMIO-Befehle
an die neue Blockbrücke. Die C-Gegenstelle speichert das
Dateiabbild tatsächlich auf dem Testrechner. Der ROM-Inhalt
bleibt exakt unverändert.

Der native Code prüft am Ende unabhängig die Prüfsumme der
Antwort. In drei gekoppelten CPU-Profilen entstanden dieselben
sechs korrekten Datei-Anforderungen, Antworten und Abbilddaten
wie im vorangegangenen Versuch. Die CPU kann während der
simulierten HPS-Registerzugriffe tatsächlich weiterlaufen.

| CPU-Modell | Instruktionen pro vollständigem Datenblock |
|---|---:|
| CPU während HPS-Transport angehalten, Vergleichsbasis | 37.470 |
| CPU läuft, normales simuliertes HPS-Verhältnis | 38.190 |
| CPU läuft, langsameres simuliertes HPS-Verhältnis | 38.790 |

Der Unterschied entsteht durch die wirklich ausgeführte
Warteschleife. In der Praxis muss der Rechner auch damit umgehen,
dass ein Speichervorgang viel länger als diese reine
Registerübertragung dauern kann.

## Was passiert bei einer wirklichen Unterbrechung?

Ein gezielter Versuch ließ die C-Gegenstelle den neuen
Dateistand erfolgreich speichern, verzögerte danach aber die
Antwort um 65.000 simulierte CPU-Takte. Der native Code
erreichte seine Wartegrenze, stornierte die Transportverbindung,
verwarf den Antwortpuffer und meldete einen Fehler. Die Datei
war trotzdem gespeichert. Erst die unabhängige Prüfung des
Journals konnte dieses Ergebnis sicher feststellen.

Ein weiterer Versuch verfälschte ein Wort der Antwort nach
dem tatsächlichen Speichern. Der native Code verweigerte wegen
der nicht stimmenden CRC die Bestätigung. Auch hier wurde der
wirklich sichtbare Zustand unabhängig ermittelt und nicht etwa
der Schreibauftrag erneut ausgeführt.

```mermaid
flowchart TD
 A["Speichervorgang tatsächlich beendet"] --> B["Antwort verspätet oder beschädigt"]
 B --> C["Gast: abbrechen und sperren"]
 C --> D["Host: Journal unabhängig prüfen"]
 D --> E["Bekannte Generation bestätigt"]
 D --> F["Unbekannte Generation: weiter gesperrt"]
```

Dies ist ein besonders gutes Beispiel dafür, warum das
Betriebssystem zwischen einem gemeldeten Fehler und einer
unveränderten Datei unterscheiden muss. Der nächste
Ausbauschritt muss den Dateiauftrag in einen sicheren,
fortsetzbaren Zustand überführen, ohne die CPU während der
gesamten Wartezeit zu blockieren. Eine bloße Verlängerung
der Schleife wäre keine befriedigende Lösung.

**Prüfstatus:** 33 direkte Brücken- und C/RTL-Versuchsgruppen,
fünf gekoppelte native CPU-Gruppen, 15 absichtlich fehlerhafte
Hardware- und C-Varianten erkannt. Die Tests benutzten
reguläre Dateisystemabbilder auf dem Testrechner. Physische
HPS-/FPGA-Abnahme, tatsächliche Laufwerke und USB/FAT32 sind
weiterhin gesondert nachzuweisen.

**Übung:** Legen Sie für einen asynchronen Schreibauftrag
Zustände für „übertragen“, „wartend“, „Ergebnis geprüft“ und
„Ergebnis ungewiss“ fest. Welche dieser Übergänge darf ein
Anwendungsprogramm selbst auslösen? Wie verhindern Sie, dass
ein Anwendungswechsel den geschützten Antwortpuffer verändert?

[Technische Beschreibung und Messdaten](../Spec/atlasfs_hps_bulk_v1.md).

# Entwicklungsnachtrag: Asynchrone Dateiaufträge und die Zeit (DOS2p)

Eine schnelle Datenleitung allein macht noch kein schnelles Betriebssystem.
Ein Speichermedium kann einen Schreibauftrag bereits angenommen haben, aber
auf die endgültige Bestätigung lange warten lassen. In der vorigen Version
musste der Hack+-Prozessor während dieser Zeit wieder und wieder den Status
abfragen. Ein schnellerer Bus verkürzte diese Schleife, beseitigte aber
das grundlegende Problem nicht.

In einem asynchronen Verfahren merkt sich das Betriebssystem, welcher
Auftrag noch aussteht. Es kann dann die Kontrolle abgeben und später an
einem genau definierten Punkt weiterarbeiten. Das ist etwas anderes als
Multitasking: Die Fähigkeit, einen Auftrag sicher zu unterbrechen, ist
zunächst nur eine Voraussetzung dafür.

## Ein geschützter Fortsetzungspunkt

Der Atlas-Kandidat DOS2p behält das exklusive Ticket eines Dateiauftrags
und restauriert vor dem wartenden Zustand die ursprüngliche ROM-Bank.
Ein fester Einstiegspunkt prüft dieses Ticket und die Bank erneut.
Ein beliebiger Rücksprung in einen fremden Programmteil ist nicht erlaubt.

```mermaid
flowchart TD
 A["Auftrag absenden: Bank 5"] --> B["Ticket und Puffer behalten"]
 B --> C["Ursprüngliche ROM-Bank wiederherstellen"]
 C --> D["PENDING: auf Antwort warten"]
 D --> E["Fester Fortsetzungspunkt"]
 E --> F{"Ticket, Besitzer, Bank und Zeit gültig?"}
 F -->|Ja| G["Antwort in Bank 5 prüfen"]
 F -->|Nein| H["Abbruch oder Schutzfalle"]
 G -->|Noch keine Antwort| B
 G -->|Geprüfte Antwort| I["Ergebnis zurückgeben"]
```

Der aktuelle Versuch ist eine isolierte, native ROM-Variante. Der
Testrechner gibt den Prozessor am definierten Wartepunkt wieder frei;
ein vollständiger Betriebssystem-Scheduler ist noch nicht integriert.
Das verhindert eine voreilige Freigabe der öffentlichen Datei-API.

## Die Uhr als Grenze

Die Zeit wird in einem 32-Bit-Zähler aus zwei 16-Bit-Wörtern abgelegt.
Bei einem 50-MHz-Modelltakt erzeugt der Timer alle 50.000 Takte
einen Interrupt. Die vorhandene Interrupt-Routine erhöht den
niederwertigen Teil und bei dessen Überlauf den höherwertigen Teil.
Drei Lesezugriffe (High, Low, High) prüfen, ob der Überlauf zwischen
zwei Zugriffen stattgefunden hat.

```mermaid
flowchart TD
 A["High lesen"] --> B["Low lesen"]
 B --> C["High erneut lesen"]
 C --> D{"High unverändert?"}
 D -->|Ja| E["Zusammenhängender Zählerwert"]
 D -->|Nein| F["Begrenzt wiederholen"]
 F --> A
 E --> G["Zeitdifferenz und Deadline prüfen"]
```

Die Deadline liegt im Modell bei 5.000 Millisekunden. Das obere Wort
muss genau zu einem Übertrag im unteren Wort passen. Damit bleibt die
Zeitdifferenz sogar am regulären Überlauf von 32 Bit korrekt. Eine
zusätzliche endliche Zahl zulässiger Fortsetzungen verhindert endloses
Warten, wenn der Zähler trotz konfiguriertem Timer stehenbleibt.

Die Grenze bedeutet nicht, dass die Datei unverändert geblieben ist:
Ein Host kann den Schreibauftrag schon abgeschlossen haben. Dann muss
das Journal unabhängig geprüft werden. Der Gast darf den Schreibauftrag
nicht blind erneut absenden.

## Versuchsergebnisse

Elf Gruppen mit real simuliertem Hack+-Prozessor, AFSB-Hardwaremodell und
C-Dateidienst prüften den Ablauf. Die sechs normalen Nachrichtenpaare
blieben gegenüber dem Vorgänger bytegenau gleich. Ein voller
512-Byte-Block benötigte 38.034 abgearbeitete Befehle; 65 davon wurden
für die Veröffentlichung des wartenden Zustands gezählt. Der alte
laufende Polling-Versuch benötigte 38.190. Das ist noch kein
Zeitbenchmark einer tatsächlichen Festplatte oder SD-Karte.

Ein verzögerter Schreibabschluss nach 1.500 Timer-Interrupts wurde
sogar über den 32-Bit-Überlauf hinweg korrekt bestätigt. Nach 5.000
Interrupts ohne Antwort wurde dagegen abgebrochen, obwohl der
C-Dienst bereits geschrieben hatte; die Generation wurde anschließend
unabhängig über das Journal bestätigt. Falsche Bank, falscher
Besitzer, fehlerhafter Wartestatus und defekter Timer wurden ebenfalls
geprüft.

**Übung:** Angenommen, eine Datei wird gespeichert und das Gerät
antwortet wegen eines Übertragungsfehlers nicht. Welche drei
Informationen braucht das Betriebssystem, um anschließend entscheiden
zu können, ob die neue Dateiversion wirklich existiert? Warum genügt
die Zeitgrenze alleine nicht?

## Rechenbeispiel: Zeit über einen Überlauf hinweg

Zu Beginn beträgt der Zähler 0xFFFFFFFE, nach 1.500 Interrupts
0x000005DA. Das niederwertige Wort ist von 65.534 auf 1.498 gefallen.
Die Differenz modulo 65.536 beträgt

**(1.498 + 65.536) − 65.534 = 1.500 Ticks.**

Das höherwertige Wort ist von 65.535 auf null übergelaufen. Sein
modularer Unterschied ist genau eins, wie es zum Übertrag des
unteren Wortes passt. Die Deadline von 5.000 Ticks ist folglich
noch nicht erreicht. Würde das obere Wort dagegen einen weiteren
Sprung anzeigen, könnte der kleine Unterschied des unteren Wortes
einen viel größeren Zeitabstand verschleiern. Das Programm lehnt
diesen Wert deshalb ab.

| Ereignis | Erwartetes Verhalten |
|---|---|
| Antwort gültig, Zeit unter der Grenze | Genau einmal bestätigen |
| Antwort ausstehend, Zeit unter der Grenze | Geschützt weiter warten |
| Zeitgrenze erreicht | Auftrag abbrechen, Zustand prüfen |
| Timerkonfiguration verändert | Fehler melden, nicht wiederholen |
| Fremder Besitzer oder falsche ROM-Bank | Schutzfalle statt Rücksprung |

## Lösungshinweis zur Übung

Das Betriebssystem benötigt die eindeutige Identität des Auftrags,
den bekannten Ausgangszustand der Datei und einen unabhängig lesbaren
Nachweis des endgültigen Zustands (hier die Transaktion im Journal).
Eine Frist sagt nur aus, dass eine Bestätigung nicht rechtzeitig
eingetroffen ist. Sie sagt nicht, dass die physische Schreiboperation
fehlgeschlagen ist.

Sieben absichtlich fehlerhaft übersetzte Varianten, unter anderem
ohne Besitzerprüfung oder Deadline, wurden zusätzlich von den
nativen Tests abgelehnt. Zwei Regressionstests bestätigten den
vorherigen normalen Transport mit unveränderten Daten und Zählwerten.

[Technischer Nachweis und Messdaten](../Spec/atlasfs_native_pending_v1.md).

# Entwicklungsnachtrag: Warten ohne Befehle abzuarbeiten (DOS2q)

Eine CPU muss während eines Dateiauftrags nicht ständig neue Befehle
abarbeiten. Das vorherige Experiment hatte bereits einen geschützten
Fortsetzungspunkt. Nun wird gezeigt, wie die Steuerung des Prozessors
an diesem festen ROM-Einstieg tatsächlich anhalten und auf ein
Ereignis reagieren kann.

Der Versuch benutzt erstmals den echten AtlasOS-Einstieg, der den
Timer und die Interruptsteuerung programmiert, und den Abschluss
der Bildschirmdarstellung einer Anwendung als privaten Einstieg
in den Dateidienst. Das Anwendungsprogramm liefert in diesem Versuch
noch keine öffentlichen Dateiaufrufe: Die Testumgebung stellt den
bereits geprüften Auftrag und sein exklusives Ticket bereit.

## Ein definierter Wartezustand statt eines neuen Prozessors

Der Hack+-Prozessor besitzt bereits ein Hold-Signal. Mit Hold bleiben
Befehlsabruf und Befehlsausführung in ihrer aktuellen Phase stehen.
Die neue Schaltung nutzt ausschließlich diesen vorhandenen Eingang.
Sie schaltet nicht den FPGA-Takt aus und verändert weder den
Befehlssatz noch den Programmzähler. Der HPS und der Timer laufen
unabhängig weiter.

```mermaid
flowchart TD
 A["AtlasOS: darstellungsfertige Anwendung"] --> B["Exklusiven Dateiauftrag prüfen"]
 B --> C["PENDING: fester gemeinsamer ROM-Einstieg"]
 C --> D{"Antwort, Interrupt oder Schutzfehler?"}
 D -->|Noch nicht| E["CPU-Hold, Timer und HPS laufen"]
 E --> D
 D -->|Ja| F["Hold lösen und festen Sprung ausführen"]
 F --> G["Besitzer, Bank, Zeit und Antwort prüfen"]
 G -->|Noch wartend| C
 G -->|Ergebnis geprüft| H["Zurück zum normalen KEY_POLL"]
 G -->|Fehler| I["Abbruch oder Schutzfalle"]
```

Der Wartezustand ist nur an dieser genau bezeichneten Stelle im
gemeinsamen ROM zulässig. Eine fremde Anwendung darf ihn nicht durch
eine beliebige Adresse auslösen. In einem späteren realen FPGA-Aufbau
muss die Herkunft aller Freigabesignale ebenfalls eindeutig abgesichert
sein. Unser Versuch koppelt die Module im Simulator, nicht im
Produktions-Bitstream des DE10-Nano.

## Warum das Aufwecken gespeichert wird

Ein Interrupt kann zwischen zwei Taktflanken auftreten. Würden wir
Hold nur für diesen einen Moment lösen, könnte die CPU wieder
angehalten werden, bevor der erste Befehl ausgeführt wurde. Die
Schaltung merkt sich daher, dass das Aufwecken begonnen hat, bis
der festgelegte Programmzählerstand wirklich verlassen wurde.

```mermaid
flowchart TD
 A["Fester PC: warten"] --> B{"Weckereignis?"}
 B -->|Nein| A
 B -->|Ja| C["Weckmarke speichern"]
 C --> D["CPU kann Abruf und Ausführung abschließen"]
 D --> E{"PC verlassen?"}
 E -->|Nein| D
 E -->|Ja| F["Weckmarke und Wartezähler löschen"]
```

Die genaue Interrupt-Routine bleibt dieselbe: Sie erhöht den
32-Bit-Zähler in zwei 16-Bit-Wörtern und kehrt mit restauriertem
A-, D- und Programmzählerkontext zurück. Die native Fortsetzung
prüft den Besitzer, die Bank, den Auftragszustand und die Zeit erneut.

## Zeitmessung und ein zweiter Sicherheitsmechanismus

Bei unserem Modelltakt von 50 MHz entsprechen 200.000 Takte
genau vier Millisekunden. In einem ausdrücklich verzögerten
Antwortversuch blieb der CPU-Hold für 195.476 dieser Takte aktiv:
97,738 Prozent der Beobachtungszeit! Tatsächlich wurden während
des Intervalls nur 2.262 Befehle abgearbeitet. Vier echte
Timer-Interrupts führten über den Überlauf des 32-Bit-Zählers
hinweg zum Fortsetzungspunkt und kontinuierlich zurück zum
wartenden Zustand.

Die 512-Byte-Übertragung braucht insgesamt 38.129 abgearbeitete
Befehle im normalen Modellversuch einschließlich der neuen
Start- und Rückkehrpfade und der realen Timer-Interrupts. Die
vorherige Variante mit kontinuierlicher Statusabfrage benötigte
38.190. Der entscheidende Vorteil ist daher nicht ein großer
Geschwindigkeitsfaktor für einen sofortigen Auftrag, sondern
die Vermeidung von Befehlsarbeit während einer langen Wartezeit.

Was geschieht, wenn der Timer zwar eingeschaltet ist, die
Interrupts jedoch nicht mehr eintreffen? Der unabhängige Hardware-
Wächter lässt Hold spätestens nach 65.536 Takten wieder los.
Bei vier aufeinanderfolgenden Fortsetzungen ohne Uhrfortschritt
und weiterhin fehlender Antwort bricht der native Dienst ab.
Ein gültiger Abschluss darf dagegen auch im selben Uhrtick
eintreffen und wird normal geprüft. Die ursprüngliche Zeitgrenze
von 5.000 Ticks bleibt bestehen.

## Das Ergebnis ist noch kein Multitasking

Das Betriebssystem kann nun im getesteten Kandidaten den
Dateidienst über tatsächlich ausgeführte ROM-Einstiege erreichen
und ohne fremden Rücksprung fortsetzen. Es führt während dieses
privaten Wartezustands aber keine zweite Anwendung aus. Ein
allgemeiner Scheduler benötigt zusätzlich geschützte Prozess-
und Pufferzustände sowie ein verbindliches Verfahren für
Ressourcenfreigabe und Rückgabe von Ergebnissen.

Der isolierte Hardware-Wächter benötigt im generischen
6-Eingang-LUT-Modell 30 LUTs und 18 Flipflops. Die tatsächliche
Cyclone-V-Ressourcenbelegung, Taktgrenze und Leistungsaufnahme
sind damit noch nicht gemessen.

**Übung:** Was würde geschehen, wenn Hold nach dem Weckimpuls
schon vor der Ausführung des ersten Befehls wieder aktiv würde?
Warum benutzen wir ein getrenntes Signal für die gespeicherte
Weckentscheidung? Zeichnen Sie ein Zeitdiagramm für einen
zweiphasigen Befehlsabruf über drei Taktflanken.

**Lösungshinweis:** Der Prozessor könnte im Abruf stehen bleiben
und den Interrupt nicht annehmen. Die gespeicherte Weckentscheidung
hält den Freigabezustand so lange stabil, bis der definierte
Programmzählerstand tatsächlich verlassen ist. Der Wächter ist
kein Ersatz für die Prüfungen im nativen Betriebssystem.

## Vom Signal zum Gatter

Betrachten wir vereinfachend vier Freigabesignale:
P kennzeichnet den festen Warte-PC, S den geprüften Auftragszustand,
I einen anstehenden Interrupt und W die bereits gespeicherte
Weckentscheidung. Das Hold-Signal enthält dann unter anderem den
Booleschen Ausdruck

**Hold = P ∧ S ∧ ¬I ∧ ¬W.**

Reset, gültige Autorisierung, Timerkonfiguration, zulässige
Transportzustände und das Watchdog-Signal sind weitere Eingänge.
Die Formel beschreibt deren Zusammenspiel, nicht die tatsächliche
physische NAND-Netzliste des FPGA.

| P | S | I | W | Hold (vereinfacht) |
|---|---|---|---|---|
| 0 | 1 | 0 | 0 | 0, normaler CPU-Betrieb |
| 1 | 1 | 0 | 0 | 1, geschütztes Warten |
| 1 | 1 | 1 | 0 | 0, Interrupt annehmen |
| 1 | 1 | 0 | 1 | 0, Fortsetzung abschließen |
| 1 | 0 | 0 | 0 | 0, nativen Schutzpfad ausführen |

Der Wartezähler muss sowohl null als auch 65.536 darstellen:
Mit 16 Bit endete sein Wertebereich bei 65.535. Daher werden
17 Bits benötigt. Zusammen mit der Weckmarke erklärt dies
die 18 Flipflops des generischen Syntheseversuchs.

## Kontrollversuche

Der Test verlor absichtlich Timerereignisse nach einem echten
C-Schreibabschluss. Nach vier Wächterereignissen brach der Gast ab.
Auch die 5.000 beschleunigt ausgelösten Interrupts führten zum
Abbruch mit unabhängiger Journalprüfung. Neun fehlerhafte
Hardwarevarianten wurden erkannt. Kein physischer Zeitnachweis.

[Technischer Nachweis und Messdaten](../Spec/atlasfs_native_dispatch_v1.md).

# Entwicklungsnachtrag: Programm laden, ROM-Bank wechseln (DOS2r)

Der Atlas16 trennt die logischen Adressen seines Prozessors von
den physisch gespeicherten Befehlswörtern. Diese Trennung erlaubt
es, häufig benötigte Betriebssystemroutinen im gemeinsamen ROM
zu belassen und selten benötigte Routinen in eine zusätzliche
Programmbank auszulagern.

Im aktuellen Dateisystemprojekt benötigen wir Platz für die
geschützte Übergabe von Daten aus Anwenderprogrammen. Eine neue
Routine soll nicht jeden Durchlauf der Tastatur- oder Ereignis-
schleife verteuern. Daher betrachten wir den ATX3-Lader: Dieser
wird nur beim Start eines Programms benutzt und ist ein
geeigneter Kandidat für eine weitere Bank.

## Zwei verschiedene Arten von Speicherbänken

Die Bank des Befehls-ROM ist ausdrücklich **nicht** das Fenster
für die Daten des angeschlossenen DDR-Speichers.

```mermaid
flowchart TD
 A["Hack+ Programmzähler: 15 Bit"] --> B{"PC kleiner als 24576?"}
 B -->|Ja| C["Gemeinsames ROM"]
 B -->|Nein| D["Ausgewählte 8-KiW Programmbank"]
 D --> E["Physische Befehlsadresse PC plus 8192 mal Bank"]
 F["Hack+ Datenadresse"] --> G["Lokale RAM / Register"]
 F --> H["Geschütztes DDR-Datenfenster"]
 H --> I["Anderer Datenbank-Selektor"]
```

Die ersten 24.576 logischen Befehlswörter bleiben in jeder
Programmbank gleich. Die oberen 8.192 Adressen gehören dagegen
dem ausgewählten Programmabschnitt. Der Lader selbst benötigt
295 Befehlswörter. Er erhält seine neue Heimat in Programmbank 6.

Das Umschalten einer Programmbank verändert weder den Inhalt der
ATX3-Datei noch die Lage ihrer bereits verifizierten Anwendungs-
daten. Die Datenbank für die lokalen ATX3-Zustände bleibt ebenfalls
eine eigene Ressource.

## Warum der Rücksprung fest sein muss

Beim Auslagern genügt es nicht, den Programmzähler auf einen
anderen Ort zu setzen. Erfolgt ein Rücksprung, während die falsche
Bank aktiv bleibt, könnte dieselbe logische Adresse eine völlig
andere Instruktion ausführen. Deshalb speichert das gemeinsame
ROM den ursprünglichen Selektor und zusätzlich sein Einerkomplement.
Die Summe beider Werte plus eins muss modulo 65.536 null ergeben.

```mermaid
flowchart TD
 A["Shell: vorherigen Besitzer widerrufen"] --> B["Exklusive Loader-Freigabe prüfen"]
 B --> C["Selektor und Komplement speichern"]
 C --> D["Bank 6 auswählen und rücklesen"]
 D --> E["Datei und alle ATX3-Befehle prüfen"]
 E --> F{"Datei gültig?"}
 F -->|Ja| G["Ganzes geprüftes Programm kopieren"]
 F -->|Nein| H["Fehlerstatus, alte Kopie behalten"]
 G --> I["Geschützte Rückkehr"]
 H --> I
 I --> J["Ursprüngliche Bank restaurieren und prüfen"]
 J --> K["Nur SHELL_APP_LOADED als Fortsetzung"]
 I -->|Schutzfehler| L["Schutzfalle, kein neuer Besitzer"]
```

Während des Ladevorgangs darf kein anderer Dateiauftrag aktiv
sein. Auch die Interruptkonfiguration wird überprüft: Nur der
bekannte Timer-Handler ist in diesem Kandidaten zugelassen,
wenn Interrupts eingeschaltet sind. Der Rücksprung prüft die
Bank und die exklusive Freigabe erneut.

## Versuchsergebnisse: gezielt ROM freimachen

In der geprüften Fassung wurden 85 gemeinsame ROM-Wörter frei.
Damit sind 24.445 von 24.576 Wörtern belegt; 131 bleiben
für weitere gemeinsame Routinen. Bank 6 enthält einschließlich
der neuen Schutzroutinen 385 Wörter.

| Kennzahl | Vorher | Nachher |
|---|---:|---:|
| Gemeinsames ROM in Wörtern | 24.530 | 24.445 |
| Freie gemeinsame ROM-Wörter | 46 | 131 |
| Alle 1.690 Start-/Ladeversuche: Befehle im Ladepfad | 1.500.358 | 1.997.218 |
| Sieben tatsächliche ATX3-START-Ereignisse: Befehle | 553.582 | 553.582 |

Der Preis für den Platzgewinn sind 294 zusätzliche Befehle
beim kalten Ladevorgang. Bei einem angenommenen 50-MHz-
Modelltakt und zwei Takten pro Befehl entspräche dies etwa
11,76 Mikrosekunden reiner Befehlsarbeit. Die tatsächliche
Zeit auf dem FPGA ist noch zu messen. Die sieben eigentlichen
Anwendungsereignisse benötigen dagegen exakt dieselbe
Zahl von Befehlen wie vorher. Hier ist besonders wichtig,
dass der Zugewinn an ROM-Platz nicht mit einem langsameren
Ereignis- oder Tastaturbetrieb erkauft wurde.

1.690 Prüfungen verwendeten den echten simulierten Prozessor
und die gelinkte ROM-Bank: 240 Programmdateien waren gültig,
1.450 wurden abgelehnt. Sieben davon liefen danach über
den tatsächlichen START-Pfad und die simulierten Datenbänke.
Bei diesen sieben Programmen wurde jedes veröffentlichte
Zustands- und Bildbeschreibungswort überprüft. Insgesamt
568 gezielt ausgelöste Timer-Interrupts wurden korrekt
angenommen und beendet.

## Fehlerfälle und Folgerung

Vierzehn zusätzliche Schutzversuche prüften unter anderem
eine falsche Freigabe, fehlerhafte gespeicherte Selektoren,
unzulässige Interruptkonfiguration und eine fehlgeschlagene
Bankrestaurierung. Bei einem Fehler **vor** dem Kopieren wird
kein Programmwort der geprüften Kopie verändert. Tritt der
Fehler erst nach der Kopie ein, darf das Betriebssystem
trotzdem keinen neuen Anwendungsbesitzer ausgeben oder das
Programm normal starten lassen.

Neun absichtlich beschädigte Schutzvarianten wurden durch
die nativen Tests erkannt. Eine Veröffentlichung als
Betriebssystemfreigabe wäre jedoch verfrüht: Dieses Modell
enthält noch keinen öffentlichen Dateiaufruf aus einem
Anwenderprogramm. Die zukünftige Schnittstelle muss in der
Lage sein, den Auftrag und die Quelldaten an genau das
geprüfte Anwendungsereignis zu binden.

**Übung:** Der alte Programmbank-Selektor sei 3. Wie lautet
sein 16-Bit-Einerkomplement hexadezimal? Welche Werte erhält
die Summe aus beiden Wörtern und anschließend die Summe
plus eins, wenn auf 16 Bit begrenzt wird?

**Lösungshinweis:** 3 ist 0x0003, sein Komplement 0xFFFC.
Die erste Summe ist 0xFFFF, nach der Addition von eins
bleibt 0x0000. Bei einer falschen Einzeländerung erkennt
die Prüfung den Widerspruch. Sie ist aber keine kryptografische
Authentisierung: Der exklusive Zugriffsschutz bleibt notwendig.

## Ein Blick in den Kontrollcode

Der folgende Ausschnitt des nativen Schutzpfades prüft
die Redundanz des gespeicherten Selektors. Anders als bei
einer Hochsprache besteht hier jede Zeile aus einem einzelnen
adressierenden oder rechnenden Hack-Befehl.

```asm
@3523        // gespeichertes Komplement
D=M
@3524        // gespeicherte Programmbank
D=D+M
D=D+1
@DOS2R_LOADER_TRAP
D;JNE        // ungleich null: keine Freigabe
```

Der Assembler setzt die symbolische Sprungmarke auf die
Adresse des gemeinsamen Schutzpfades. Die ALU addiert
mit 16 Bit; ein Übertrag oberhalb dieses Wertebereiches
wird verworfen. Deshalb funktioniert die Nullprüfung
auch dann, wenn die beiden Werte zusammen 0xFFFF ergeben.

Nehmen wir nun an, der Programmzähler stehe in Bank 6 auf
0x6010 (24.592). Die physische Wortadresse lautet
24.592 + 6 × 8.192 = 73.744. Der physische Speicher muss
also mehr als 16 Adressbits besitzen, obwohl der
logische Programmzähler weiterhin nur 15 Bits breit ist.
Die gesamte achtseitige ROM-Datei enthält 90.112 Wörter
beziehungsweise 176 KiB. Der Test verwendet den
tatsächlichen 17-Bit-Adresspfad der synchronen ROM-Hardware.

[Technischer Nachweis und Messdaten](../Spec/atlas_atx3_loader_bank_v1.md).

# Entwicklungsnachtrag: Vom Anwendungsprogramm zum geschützten Puffer (DOS2s)

Bevor ein Anwendungsprogramm eine Datei speichern darf, muss das
Betriebssystem wissen, wem die Daten gehören, woher sie kommen und
ob ihre Länge und ihre Lebensdauer zum Auftrag passen. Ein vom
Anwendungsprogramm übergebener Zeiger darf nicht ungeprüft als
physische Speicheradresse verwendet werden.

In diesem Experiment ergänzt der ATX3-Interpreter ausschließlich
in einer ausdrücklich ausgewählten Test-ROM-Variante einen
privaten Aufruf zur Datenkopie. Der experimentelle Aufruf SYS42 ist
keine freigegebene AtlasOS-Schnittstelle. Er schreibt keine Datei;
auch mit gültigen Daten wird noch kein HPS-Dateiauftrag ausgelöst.

## Ein Ereignis besitzt seine Arbeitsdaten

Das Programm selbst legt zwei Werte auf den Operandenstapel:
einen Wortindex innerhalb seines eigenen Arbeitsspeichers und
eine Byteanzahl von 1 bis 512. Die absolute RAM-Adresse kennt es
nicht. Der Interpreter prüft zunächst den Stapel, die deklarierte
Heap-Größe und die vollständige Ausdehnung des gewünschten
Datenbereiches. Erst dann werden die Bytes in einen separaten
geschützten Puffer kopiert. Ein späterer Schreibzugriff des
Programms auf die Quelldaten verändert die Kopie nicht mehr.

```mermaid
flowchart TD
 A["ATX3-Ereignis: Tastendruck oder Aktion"] --> B["Logischer Heap-Index und Bytezahl"]
 B --> C{"Besitzer, Bereich und Länge gültig?"}
 C -->|Nein| D["Ereignis abweisen"]
 C -->|Ja| E["Private Kopie herstellen: Marker 1"]
 E --> F{"Ereignis mit YIELD erfolgreich?"}
 F -->|Nein| G["Spekulativen Puffer löschen"]
 F -->|Ja| H["Besitzer und Arbeitsbank erneut prüfen"]
 H --> I["Ereigniszustand veröffentlichen"]
 I --> J["Private Kopie bestätigt: Marker 2"]
 J --> K["Noch keine Dateioperation"]
```

Der Marker 1 bezeichnet ausschließlich vorläufige Daten. Selbst
ein korrekt kopierter Puffer darf nicht verwendet werden, solange
das Ereignis beispielsweise wegen eines Stapelfehlers noch
scheitern kann. Erst bei einem gültigen Abschluss des Ereignisses
darf der Marker 2 erscheinen. Auch dieser zweite Marker ist
noch keine Berechtigung zum Schreiben auf ein Medium.

## Warum Byte- und Wortgrenzen wichtig sind

Ein 16-Bit-Wort enthält zwei Bytes. Angenommen, eine Anwendung
liefert die Worte 0x1234 und 0xABCD und verlangt drei Bytes.
Bei der im Atlas-Protokoll verwendeten Reihenfolge steht das
niederwertige Byte zuerst. Die gültigen Bytes sind also
0x34, 0x12 und 0xCD. Das obere Byte des zweiten Wortes
muss verschwinden; der Puffer enthält 0x1234 und 0x00CD.
Die ALU erreicht das durch eine UND-Verknüpfung mit 0x00FF.

Bei einer Länge von 512 Bytes benötigt der Puffer genau 256
16-Bit-Wörter. Mit der vorher geprüften kleinen Obergrenze
vermeiden wir einen Überlauf in der Adressberechnung.
Nicht gebrauchte Pufferwörter bleiben null. Bei einem
fehlgeschlagenen Ereignis wird die vorläufige Kopie vollständig
gelöscht.

## Die schwierige Lebensdauer

Die Anwendung darf ein bereits bestätigtes, aber noch nicht
übernommenes Paket nicht durch ein neues Ereignis überschreiben.
Der aktuelle Versuch lehnt deshalb das folgende Ereignis ab,
bis der private Auftrag übernommen oder der Anwendungsbesitzer
ordnungsgemäß widerrufen wird. Beim normalen Schließen der
Anwendung wird der Puffer vor der erneuten Dateinutzung gelöscht.

Hier ist eine Besonderheit der aktuellen Speicheraufteilung
entscheidend: Der private Kopierbereich liegt in einem RAM-
Abschnitt, der in einer früheren Phase zum Laden von Dateien
verwendet wird. Eine verspätete Löschung beim Start einer
neuen Anwendung könnte bereits neu eingelesene Bytes zerstören.
Deshalb muss die Freigabe am richtigen Lebenszykluspunkt
stattfinden. Ein verspäteter Start mit noch ausstehender Kopie
führt im Versuch zur Schutzfalle, nicht zu einem Löschen auf
Verdacht.

## Was bereits geprüft wurde

16 tatsächliche simulierte Hack+-CPU-Versuche führten echte
ATX3-Programme mit der experimentellen Datenübergabe aus.
Der Quellpuffer wurde nach dem Kopieren absichtlich verändert.
Die Kopie blieb stabil. Ein Stapelfehler, ein doppelter Auftrag,
eine ungültige Länge, ein unzulässiger Index und ein Besitzer-
wechsel vor dem Commit wurden gezielt geprüft. Insgesamt wurden
1.573.085 Prüfungen im Modell ausgeführt; die Anwendungen
lieferten ihre eigenen Operanden statt eines künstlich
eingesetzten nativen Auftrags.

Das gemeinsame ROM umfasst in dieser Variante 24.574 von
24.576 Wörtern. Wir haben also noch zwei gemeinsame
Wörter frei. Für den vollständigen Dateiaufruf und seine
öffentliche Ergebnisübergabe muss sorgfältig mehr gemeinsamer
Platz gewonnen werden. Die Bankstrategie bleibt deshalb
wesentlich für das Gesamtprojekt.

**Übung:** Eine Anwendung besitzt 256 Heap-Wörter und beginnt
bei Wort 255. Wie viele Bytes darf sie maximal anfordern?
Warum wäre eine Anfrage nach drei Bytes ungültig, obwohl
sie viel kleiner als die maximale Puffergröße von 512 Bytes
ist?

**Lösungshinweis:** Es bleibt genau ein Wort, also zwei Bytes.
Die globale Puffergröße allein beweist nicht, dass die Quelle
im tatsächlich zugewiesenen Arbeitsbereich liegt.

[Technischer Nachweis und Messdaten](../Spec/atlas_atx3_file_stage_v1.md).

# Entwicklungsnachtrag: ROM-Platz durch eine geschützte Desktop-Szene (DOS2t)

Im letzten Experiment waren im gemeinsamen ROM nur noch zwei
16-Bit-Wörter frei. Der nächste Schritt ist kein größerer
Grafikprozessor und auch keine Auflösungsreduktion. Wir trennen
die nur beim Desktopaufbau benötigten statischen Szenendaten
von den häufig benutzten Grafikfunktionen. Der eigentliche
Renderer bleibt im gemeinsamen ROM.

## Wo die Daten liegen und warum das gefährlich werden kann

Der vorbereitende Code schreibt feste Rechteck-, Text- und
Glyphenbeschreibungen in RAM 4096 bis 5435. Dieser Bereich
wurde während des Dateiladens bereits anders genutzt. Der
geschützte Anwendungspuffer aus DOS2s belegt RAM 4992 bis 5247
und liegt somit mitten in diesem Bereich. Ein Desktopaufbau
darf keinen noch nicht übernommenen Dateiauftrag überschreiben.

In Bank 7 liegen deshalb nur die festen, vorab geprüften
Szenenbefehle. Vor dem Bankwechsel prüft der Kernel unter
anderem Dateibesitzer, ausstehende Aufträge, Pufferzustand,
Grafik- und Interruptzustand. Beim Eintritt und bei der
Rückkehr werden die exklusiven Kennzeichen und der alte
Bankwert erneut geprüft. Der komplementierte Bankwert
erlaubt das Erkennen einer einzelnen Änderung des gespeicherten
Wertes. Im Fall eines Fehlers wird nicht zum Renderer
weitergesprungen.

```mermaid
flowchart TD
    A["Desktop: fester Aufrufer"] --> B{"Datei- und Grafikbereich frei?"}
    B -->|Nein| C["Fehler an bekannten Aufrufer"]
    B -->|Ja| D["Bankwert und Komplement sichern"]
    D --> E["ROM-Bank 7 auswählen"]
    E --> F{"Rolle, Besitzer und Bank gültig?"}
    F -->|Nein| T["Schutzfalle"]
    F -->|Ja| G["Statische Szenendaten schreiben"]
    G --> H{"Rückkehr erneut geprüft?"}
    H -->|Nein| T
    H -->|Ja| I["Alte Bank wiederherstellen und prüfen"]
    I --> J["Gemeinsamer Renderer"]
```

Der ursprüngliche Szenencode ist nicht mit der ALU oder
dem Grafikcontroller gleichzusetzen: Es handelt sich
um eine Softwaresequenz, die in einem anderen Abschnitt
des Instruktionsspeichers abgelegt wurde. Das FPGA benötigt
keinen zusätzlichen Datenpfad für diese Verlagerung.

## Messung statt Vermutung

Das gemeinsame ROM benötigt jetzt 22.174 statt 24.574 Wörter.
Damit stehen 2.402 Wörter für gemeinsame Schnittstellen
zur Verfügung. Bank 7 enthält 2.900 belegte Wörter. Die
Schutzprüfung kostet Zeit: In der unabhängigen
Instruktionssimulation benötigte ein vollständiger erster
Desktopaufbau zuvor 1.301.743, jetzt 1.302.233 Instruktionen.
Der Mehrbedarf ist 490 Instruktionen, ungefähr 0,038 Prozent.
Ein zweiter Aufbau benötigt ebenfalls genau 490 zusätzliche
Instruktionen. Beide Bilder mit jeweils 204.960 16-Bit-Wörtern
und der Mauszeiger bleiben bitgenau gleich.

43 Versuche am tatsächlichen simulierten CPU- und ROM-Bank-RTL
überprüfen jede gültige Ausgangsbank mit und ohne Timerinterrupt
sowie 27 Fehlerfälle vor, während und nach dem Bankwechsel.
Die 2.483 einzelnen Szenenschreibzugriffe bleiben exakt
gleich. Bei bereits vorliegendem Anwendungspuffer wird kein
Szenenwort geschrieben. Die Messung gilt zunächst für die
Simulation; ein echter Quartus-Build und die physische
Abnahme folgen separat.

**Übung:** Rechne den gewonnenen gemeinsamen ROM-Platz in
Bytes um. Warum ist es sinnvoller, eine selten benötigte
Szenenroutine zu verlagern statt einen bei jedem Tastendruck
aufgerufenen Systemdienst?

**Lösungshinweis:** 2.400 Wörter entsprechen 4.800 Bytes.
Der zusätzliche Aufwand tritt nur beim Desktopaufbau auf,
nicht bei jeder späteren Tastaturabfrage.

[Technischer Nachweis und Messdaten](../Spec/atlas_dos_scene_bank_v1.md).

# Entwicklungsnachtrag: Vom Dateiwunsch zum typisierten Auftrag (DOS2u)

Eine Anwendung soll später beispielsweise ein Dokument unter
dem Namen TEST.BIN speichern können. Dafür muss sie dem
Betriebssystem nicht mitteilen, an welcher physischen Adresse
eine SD-Karte liegt. Auch ein Transaktionsschlüssel oder eine
Berechtigung darf nicht einfach aus den Eingabedaten stammen.

In diesem Experiment baut ein tatsächliches ATX3-Programm
einen 56 Byte langen Anforderungsblock in seinem Arbeitsbereich
auf. Der experimentelle Systemaufruf SYS43 übergibt diesen
Block an die bekannte geschützte Kopierroutine. Ein eigener
Aufrufkennwert unterscheidet den typisierten Auftrag von
der bisherigen allgemeinen Datenkopie. Der Originalblock im
Anwendungsheap kann danach verändert werden, ohne den
kopierten Auftrag zu verändern.

## Ein Datenformat mit ausdrücklichen Grenzen

| Byteoffset | Länge | Funktion |
|---:|---:|---|
| 0 | 2 | Operation BEGIN |
| 2 | 2 | Option: Datei ersetzen |
| 4 | 4 | Gesamtlänge, 0 bis 4.194.304 Byte |
| 8 | 16 | kanonischer Dateiname |
| 24 | 32 | erwarteter SHA-256-Wert |

Der Name ist keine beliebige Zeichenfolge aus einem
Hostdateisystem: Das erste Zeichen muss ein Großbuchstabe
oder eine Ziffer sein. Später sind auch Punkt, Unterstrich
und Bindestrich erlaubt. Nach einem Nullbyte dürfen nur
noch Nullbytes folgen. Die Länge ist ein vorzeichenloser
32-Bit-Wert aus zwei 16-Bit-Wörtern. Die Prüfsumme ist hier
noch eine unbestätigte Behauptung der Anwendung; erst der
Speicherdienst kann sie anhand der übertragenen Daten prüfen.

## Eine Zustandsmaschine verhindert halbfertige Aufträge

Die vorläufige Kopie wird erst nach erfolgreichem Abschluss
des VM-Ereignisses bestätigt. Der eigentliche native
Dateiauftrag entsteht anschließend am erfolgreichen Ende
der Textdarstellung. Ein beschäftigter Renderer belässt
die Kopie; ein Darstellungsfehler führt über den vorhandenen
Abbruchpfad. Keiner dieser Fälle gibt einen Auftrag frei. Der Kernel kontrolliert den
Besitzer, die Betriebsart, die aktive Speicherbank und
die übrigen Dateivorgänge erneut. Während er die einzelnen
Felder schreibt, kennzeichnet Marker 4 den Zwischenzustand.
Nach einer weiteren Kontrolle veröffentlicht er Marker 3
als vollständig vorbereiteten, aber noch nicht freigegebenen
Auftrag. Marker 3 bedeutet ausdrücklich nicht, dass die
Datei geschrieben wurde.

```mermaid
flowchart TD
    A["SYS43: 56 Byte aus App-Heap"] --> B["Geschützte Kopie: Marker 1"]
    B --> C{"VM-Ereignis erfolgreich?"}
    C -->|Nein| X["Kopie verwerfen"]
    C -->|Ja| D["Marker 2: Kopie bestätigt"]
    D --> E{"Textdarstellung akzeptiert?"}
    E -->|Beschäftigt| D
    E -->|Fehler| X
    E -->|Ja| F{"Besitzer und Status gültig?"}
    F -->|Nein| T
    F -->|Ja| V{"Dateifelder gültig?"}
    V -->|Nein| X
    V -->|Ja| G["Marker 4: native Felder schreiben"]
    G --> H{"Besitzer und Status erneut gültig?"}
    H -->|Nein| T["Schutzfalle: kein fertiger Auftrag"]
    H -->|Ja| I["Marker 3: lokal vorbereitet"]
    I --> J["Unabhängige Speicherfreigabe folgt"]
```

Die lokale Vorbereitungsroutine kann weder selbst eine
Host-Berechtigung erteilen noch eine Datei auf einem
physischen Medium ändern. Der HPS-Speicherdienst muss
später separat den gültigen Besitzer und den aktuellen
Datenträger überprüfen und eine echte Transaktionsquittung
zurückliefern. Ein bereits im vorherigen Test entwickelter
Datei-Transport ist deshalb noch keine öffentliche
Dateisystem-Schnittstelle für diese Anwendung.

## Forschungsaufgabe: Welche Dateinamen sind gültig?

Der unabhängige Test probiert 1.056 Namensvarianten aus,
darunter alle 256 möglichen Bytewerte an vier
Zeichenpositionen sowie die Grenzen der Nullauffüllung.
170 Varianten sind gültig, 886 werden abgewiesen. Das
Testergebnis betrifft die implementierte AtlasFS-Regel,
nicht automatisch die Namensregeln von FAT32 oder NTFS.

**Übung:** Prüfe von Hand die Namen 7TEST.BIN, _TEST.BIN,
Test.bin und die Bytefolge aus A, Nullbyte, B. Begründe,
warum nur der erste Name im vorliegenden Modell gültig
ist. Was muss der Kernel tun, wenn er eine Anwendung
während des Materialisierens des Auftrags beendet?

**Lösungshinweis:** Die erste Stelle muss alphanumerisch
sein; Kleinbuchstaben und Zeichen nach der Nullauffüllung
sind ausgeschlossen. Ein abgebrochener, noch nicht
freigegebener Auftrag darf nicht als vollständig
veröffentlicht werden. Bei kontrolliertem Besitzerwechsel
müssen die privaten Auftragsfelder gelöscht werden.

[Technischer Nachweis und Messdaten](../Spec/atlas_atx3_file_begin_v1.md).

# Entwicklungsnachtrag: Die Berechtigung kommt nicht aus dem Dateiauftrag (DOS2v)

Ein Dateiname, eine Länge und eine Prüfsumme bestimmen den
Dateiauftrag, aber keine Speicherberechtigung. Eine Prüfsumme
schützt vor Datenfehlern; sie ist kein Berechtigungsschlüssel.

Ein vertrauenswürdiger HPS-Betreuer verbindet zuerst Besitzer
und Sitzung mit dem Speicherdienst. Erst dann darf er dem
nativen Kernel die Boot- und Freigabe-Epoche (eine vergebene
Identifikationsnummer) lesbar machen. Der undurchsichtige
64-Bit-Sitzungsschlüssel bleibt geschützt.

```mermaid
flowchart TD
    A["Vertrauenswürdige HPS-Freigabe"] --> B["Transport: Besitzer und Sitzung"]
    A --> C["Angebot: Boot, Sitzung, Besitzer, Epoche"]
    B --> D{"Lebender Transport und gleiche Kennung?"}
    C --> D
    D -->|Ja| E["Geschützter Register-Schnappschuss"]
    D -->|Nein| X["Keine lesbare Freigabe"]
    E --> F["Nativer ROM-Dienst: Boot, Besitzer, Epoche lesen"]
    E -->|Widerruf| X
    F --> G["Auftrag bleibt getrennt vom Berechtigungsnachweis"]
```

Der Schnappschuss kann nicht von einem neuen Angebot
überschrieben werden, solange die alte Freigabe besteht.
Beim Widerruf, einem CPU-Reset oder einem Besitzerwechsel
werden die Werte sofort unlesbar. Eine frühere Epoche
derselben Boot-Sitzung lässt sich nicht erneut installieren.
Das ist keine vollständige Wiederanlaufgarantie über einen
Hardware-Neustart: Dafür benötigt der Host eine frische,
unabhängig nachgewiesene Boot-Kennung.

## Was kostet die zusätzliche Schaltung?

In 224 gezielten und 8.192 zufallsbasierten
RTL-Vergleichen prüften wir Freigabe, Widerruf, Sichtbarkeit,
unberechtigte Leser und Wiederholungen. 15 gezielt veränderte
Schaltungsvarianten wurden durch die Tests erkannt.
Die generische Synthese ergab 399 Sechseingangs-LUTs und
274 Flipflops. Dies sind keine zugesicherten Cyclone-V-ALM-Zahlen.
Im endgültigen Entwurf könnten vorhandene Transportregister
mitgenutzt werden; die Schutzwirkung muss erhalten bleiben.

**Übung:** Welche Folgen hätte es, wenn das lesbare
Registerfenster statt der Boot-Kennung den geheimen
Sitzungsschlüssel enthält? Warum darf allein das Lesen der
Epoche noch keine Dateiübertragung starten?

[Technischer Nachweis und Messdaten](../Spec/atlas_file_grant_echo_v1.md).

# Entwicklungsnachtrag: Der erste native Dateiauftrag erreicht den Speicherdienst (DOS2w)

Nun verbinden wir die zuvor einzeln geprüften Komponenten.
Ein echtes ATX3-Programm startet im simulierten Hack+-Kern,
baut einen Dateiauftrag auf und bestätigt ihn nach dem
Ereignis. Der native Renderer nimmt die Textausgabe entgegen.
Der Host-Betreuer hat seinerseits eine gültige Sitzung mit
dem C-Speicherdienst eingerichtet und den Datei-Transport
freigegeben. Keine der beiden Seiten darf dabei die
Berechtigung von der anderen bloß unterstellen.

## Zwei Nachweise müssen zusammenpassen

Der Kernel liest die Boot- und Freigabe-Epoche zweimal
aus dem geschützten Registerfenster. Er überprüft außerdem
Besitzer, Dateiname, Länge und die Prüfsumme gegenüber
der ursprünglichen, unveränderlichen Kopie. Erst wenn
beide Lesevorgänge übereinstimmen und der Besitzer noch
gültig ist, wird der native Transport aufgerufen.

```mermaid
flowchart TD
    A["ATX3-Ereignis: BEGIN vorbereiten"] --> B["Native Darstellung akzeptiert"]
    C["C-Speicherdienst: gültige Sitzung"] --> D["Geschützte Freigabe-Epoche"]
    B --> E["Kernel liest und prüft zweimal"]
    D --> E
    E --> F{"Auftrag und Besitzer gültig?"}
    F -->|Nein| X["Keine Dateiübertragung"]
    F -->|Ja| G["Native AFW1-Anforderung und CRC"]
    G --> H["AFSB zum C-Speicherdienst"]
    H --> I["Verifizierte AFR1-Antwort"]
    I --> J{"Identität und Transaktion stimmen?"}
    J -->|Nein| T["Ungewiss: kein automatischer Wiederholungsversuch"]
    J -->|Ja| K["Transaktion oder verständlichen Fehler behalten"]
```

Der Dienst beantwortet BEGIN entweder mit einem
Transaktionsschlüssel oder einer Fehlermeldung. Der
Schlüssel muss an den Dateinamen, die erwartete Länge,
die Freigabe und den Besitzer gebunden bleiben. BEGIN
allein schreibt noch keine Datei. Es eröffnet einen
Speichervorgang, dem später Datenblöcke, Commit und die
explizite Freigabe folgen.

## Warum das Betriebssystem einen aktiven Vorgang nicht einfach vergisst

Ein Verlassen der Anwendung oder ein Wechsel der Betriebsart
darf eine laufende Transaktion nicht unbemerkt löschen.
Darum bleibt bei einem unklaren Transportzustand die
Information über den Auftrag erhalten. Ein defekter
Rückkanal bedeutet nicht automatisch, dass eine Änderung
nicht erfolgt oder ungeschehen ist. Die spätere Benutzeroberfläche
muss unterscheiden können: Der Auftrag war ungültig,
der Speicherdienst hat ihn sicher abgelehnt, der Vorgang
ist noch aktiv oder das Ergebnis ist ungewiss.

Im vorliegenden Versuch läuft der tatsächliche native
BEGIN bis zu einem echten C-Dienst im Testsystem.
Der Speicherdienst verwendet dafür nur
synthetische reguläre Dateien; die SD-Karte und der USB-Stick
werden nicht beschrieben. Die physische Abnahme und der
vollständige native Dateischreibzyklus sind weiterhin
getrennte Arbeitsschritte.

In 14 Versuchen auf dem gemeinsamen simulierten CPU- und
HPS-Transportpfad wurden unter anderem die Eröffnung neuer Dateien,
bereits vorhandene Dateien, fehlende oder fremde Freigaben,
veränderte Antworten sowie Beenden und Moduswechsel bei aktiver
Transaktion geprüft. Sieben absichtlich fehlerhaft veränderte
Implementierungen fielen durch die Prüfungen. Ein erfolgreicher
erster BEGIN mitsamt erneuter Textdarstellung benötigt im Modell
118.200 Instruktionen. Das ist keine gemessene SD-Karten-Schreibzeit;
der Dienst hält den Auftrag lediglich offen.

**Übung:** Welche Folgen hätte es, wenn die Anwendung nach
einer fehlerhaften Antwort denselben Auftrag sofort erneut
sendet, ohne den vorherigen Status zu prüfen? Erkläre,
wo die Transaktionskennung gespeichert werden muss und
warum ein bloßer Dateiname nicht ausreicht.

[Technischer Nachweis und Messdaten](../Spec/atlas_atx3_file_begin_dispatch_v1.md).

# Entwicklungsnachtrag: Vom Anwendungsprogramm zur gespeicherten Datei (DOS2x/y)

Der erste vollständige, begrenzte Speicherversuch verbindet den nativen
Anwendungsaufruf mit dem C-Speicherdienst. Die selten benutzte Freigabeprüfung
liegt in einer ROM-Bank, damit die häufig benutzten Kernelroutinen den
gemeinsamen ROM-Bereich behalten können. Ein Wechsel der Bank verlangt
die Sicherung und Überprüfung der bisherigen Bank und des Interruptzustands.

```mermaid
flowchart TD
 A["Anwendung: SAVE (maximal 456 Bytes)"] --> B["Geschützte Daten und Freigabe"]
 B --> C["BEGIN: Transaktionskennung"]
 C --> D["CHUNK: Daten (falls nicht leer)"]
 D --> E["COMMIT: Ergebnis und Beleg"]
 E --> F{"Antwort geprüft?"}
 F -->|Ja| G["RELEASE: Auftrag freigeben"]
 F -->|Nein| H["Ungewiss: anhalten und klären"]
 G --> I["Anwendung fortsetzen"]
```

Der Dienst darf nur die vom Kernel bestätigten Daten verwenden. Die
Transaktionskennung stammt aus seiner BEGIN-Antwort, nicht aus der Anwendung.
Der Beleg umfasst die Generation und den Prüfsummenwert des gespeicherten
Abbilds. Eine fehlende Antwort kann bedeuten, dass der Commit trotzdem
gelungen ist. Das System darf einen solchen Vorgang nicht blind wiederholen.

Dieser Versuch benutzt ausschließlich künstliche Dateien im POSIX-Testsystem.
Das ist noch kein Beweis für tatsächliche SD-Karten, FAT32, USB-Sticks oder
Stromausfallsicherheit. Auch das Hardware-Timing auf dem DE10-Nano muss
gesondert geprüft werden.

**Übung:** Warum ist eine vorherige Version der Datei hilfreich, wenn die
Commit-Antwort verloren geht? Welche Daten muss der Kernel behalten?

[Technische Beschreibung](../Spec/atlas_atx3_file_save_v1.md).

# Entwicklungsnachtrag: Eine Datei in mehreren Blöcken schreiben (DOS2z)

BEGIN eröffnet einen Schreibvorgang mit bekannter Gesamtlänge. Danach
übergibt die Anwendung einzelne Datenblöcke; allein das Betriebssystem
verwaltet Offset und Transaktionskennung. Erst COMMIT übernimmt die Datei.

```mermaid
flowchart TD
 A["BEGIN: Name und Gesamtlänge"] --> B["Gesicherter Zustand: offen"]
 B --> C["CHUNK: 1 bis 510 Bytes"]
 C --> D{"Position plus Länge zulässig?"}
 D -->|Nein| B
 D -->|Ja| E["Antwort prüfen, Position erhöhen"]
 E --> B
 B --> F["COMMIT bei vollständigen Daten oder ABORT"]
 F --> G["Terminales Ergebnis prüfen"]
 G --> H["RELEASE bestätigt"]
 G --> I["Antwort unklar: anhalten"]
 H --> J["Anwendung fortsetzen"]
```

Für Positionen ab 65.536 braucht der 16-Bit-Prozessor zwei Wörter.
Auf 65.535 folgt ein Übertrag in das höherwertige Wort. Der Vergleich
muss vorzeichenlos erfolgen: 32.768 ist als vorzeichenbehaftetes Wort
negativ, als Dateiposition positiv. Die Routine prüft die Grenze von
4 MiB vor jedem Auftrag.

Beispiel: Auf 257 Bytes eines Dokuments von 515 Bytes folgen 258 Bytes.
Erst nach beiden Bestätigungen darf COMMIT erfolgen. Vorzeitiges COMMIT
und zu lange Blöcke werden lokal abgewiesen. ABORT ändert die Datei nicht.
Bei unklarer Antwort hält der Kernel den Vorgang bis zur unabhängigen
Klärung fest.

**Übung:** Rechne den Übergang von Position 65.535 um zwei Bytes in
zwei 16-Bit-Wörtern aus. Welche Position erhält der Dienst? Warum darf
der Gast nach einer beschädigten Empfangsbestätigung nicht eigenmächtig
erneut dieselben Bytes senden?

Nachweis: simulierte CPU und C-Dienst mit künstlichen Abbilddateien.
USB, FAT32 und FPGA-Abnahme bleiben getrennt. Arithmetische Grenztests
belegen nicht die Laufzeit eines vollständigen 4-MiB-Dokuments.

[Technische Spezifikation und Prüfnachweis](../Spec/atlas_atx3_file_stream_v1.md).

# Entwicklungsnachtrag: Fehlermeldungen für Anwendungen (DOS2aa)

Der experimentelle SYS46 gibt der Anwendung ein ausgewähltes Statuswort
zurück. Der Kernel prüft Besitzer, Betriebsart, Freigabe und Zustand.
Die Anwendung erhält keine Transaktionskennung oder Speicherfreigabe.

```mermaid
flowchart TD
 A["Anwendung: Feldnummer"] --> B["Kernel: Besitzer und Zustand prüfen"]
 B --> C{"Feld 0 bis 11 zulässig?"}
 C -->|Nein| D["VM-Ereignis ablehnen"]
 C -->|Ja| E["Fest zugeordnetes Statuswort lesen"]
 E --> F["Wert an die Anwendung zurückgeben"]
```

| Feld | Inhalt |
|---:|---|
| 0–3 | Zustand, Ergebnisart, Fehlercode, letztes bestätigtes Ergebnis |
| 4–5 | bisherige Position in Bytes (zwei Wörter) |
| 6–7 | deklarierte Dateigröße (zwei Wörter) |
| 8–9 | betroffener logischer Sektor (LBA, zwei Wörter) |
| 10 | Phase des Vorgangs und Anzahl der Versuche |
| 11 | Betriebssystem-Fehlernummer des Speicherdienstes |

Ein bestätigtes Ergebnis unterscheidet sich von einer lokalen Ablehnung.
Bei gesperrtem Sektor oder Zeitüberschreitung blieb im Testabbild die
ursprüngliche Datei erhalten. Die Statuswerte ermöglichen einen
verständlichen Dialog. Ungewisse Commits bleiben zur Klärung gesperrt.

**Übung:** Formuliere einen Schreibfehlerdialog für einen gesperrten
Sektor und für eine ungewisse Antwort. Welche Informationen unterscheiden
die beiden Fälle?

[Technische Felddefinition und Tests](../Spec/atlas_atx3_file_status_v1.md).
Die Schnittstelle ist experimentell; die unabhängige physische
SD-/USB- und FPGA-Abnahme steht aus.

# Entwicklungsnachtrag: Dateifreigabe über zwei Taktbereiche (DOS2ab/ac)

Das HPS und der Hack+-Kern können unterschiedliche Takte besitzen.
Der HPS-Speicherdienst erteilt eine Freigabe erst nach der Prüfung des
Datenträgers und des zugehörigen Besitzers. Die Freigabe darf nicht
durch Daten eines Anwendungsprogramms ersetzt werden. Dazu dient das
separate vorläufige HPS-Registerfenster AFGE.

```mermaid
flowchart TD
 A["HPS: vertrauenswürdiger C-Speicherdienst"] --> B["Stabile Freigabedaten und Sequenz"]
 B --> C["Taktübergang: Handshake"]
 C --> D["CPU: unabhängige Transportidentität prüfen"]
 D --> E{"Freigabe gültig?"}
 E -->|Ja| F["Nur lesender Status für den nativen Kernel"]
 E -->|Nein| G["Keine Freigabe"]
 F --> H["Bestätigte Identität an HPS zurück"]
 F --> I["Widerruf: Transport sperren"]
```

Die Datenwörter bleiben über den Übergang hinweg stabil. Nur
Steuersignale werden mit zwei Flipflops synchronisiert; nach dem
Handshake übernimmt der Empfänger das vollständige Datenpaket.
Ein Prozessorreset darf kein vor dem Reset gesendetes Angebot
nachträglich aktivieren. Der HPS-Dienst vergleicht die bestätigte
Identität einschließlich der vom Dienst vergebenen Laufzeitkennung
(Epoche) mit seiner ursprünglichen Freigabe. Bei einer Abweichung
zieht er die Freigabe zurück, statt die Sendung zu wiederholen.

**Übung:** Warum reicht es nicht, nur eine Bestätigung ohne Inhalt
zu senden? Welche Gefahr entsteht, wenn die Epoche durch einen
Übertragungsfehler verändert wird?

Der neue Pfad wird in der CPU-/HPS-RTL-Simulation mit dem echten
C-Speicherdienst und künstlichen Abbilddateien geprüft. Privilegierte
Hardware-Adressen, physische Taktgrenzen sowie echte SD-/USB-Medien
sind noch nicht qualifiziert.

[Technische Beschreibung und Prüfprotokoll](../Spec/atlas_file_hps_grant_v1.md).

# Entwicklungsnachtrag: Der native Besitzer als Hardwarezeuge (DOS2ad)

Eine Anwendung darf sich nicht selbst zum Besitzer einer Datei erklären.
Der Kernel verwaltet dafür einen geprüften Status in reservierten
RAM-Wörtern. Die neue RTL-Komponente beobachtet die tatsächlichen
abgeschlossenen Schreibbefehle der CPU und spiegelt nur diese
festgelegten Kernelwörter.

```mermaid
flowchart TD
 A["Authentifizierter ROM-Stand"] --> B["Tatsächlich abgeschlossener CPU-Schreibbefehl"]
 B --> C["Festgelegte Kerneladresse?"]
 C -->|Nein| D["Keine Änderung des Zeugen"]
 C -->|Ja| E["Besitzer, Modus und Freigabe spiegeln"]
 E --> F["Unabhängigen HPS-Besitzer vergleichen"]
 F --> G["Aufrufbereich und ROM-Bank prüfen"]
 G --> H["Dateidienst oder Lesezugriff gestatten"]
```

Der Zeuge muss weder auf den Arbeitsspeicher des Gastes zugreifen noch
einen Schreibauftrag auslösen. Er vergleicht den nativen Besitzer mit
dem unabhängig festgestellten Besitzer auf der HPS-Seite. Dazu gehören
die ROM-Bank, der Programmzähler, der Fortschritt des Kernelaufrufs und
der Interruptzustand. Ein Interrupt kann den Dateizugriff unterbrechen,
ohne den Besitzer selbst ungültig zu machen.

Das gilt nur für die exakt überprüfte ROM-Version. Ein anderes ROM oder
unbeobachtete Schreibzugriffe auf den reservierten Speicher würden die
Aussage des Zeugen ungültig machen. Beim Reset oder bei fehlender
ROM-Freigabe werden seine Werte gelöscht.

**Übung:** Weshalb darf die Hardware einen Speicherwert nicht schon
spiegeln, wenn ein Speicherbefehl wegen einer Buswartezeit noch nicht
abgeschlossen ist? Welche weiteren Voraussetzungen muss die HPS-Seite
prüfen?

[Technische Beschreibung](../Spec/atlas_file_native_scope_v1.md).
Die nachgewiesene Simulation ersetzt nicht die physische Abnahme
der ROM-Ladekette und HPS-Speicheranbindung.

# Entwicklungsnachtrag: Acht ROM-Bänke im System-Top (DOS2ae)

Der separat entwickelte Instruktionsspeicher konnte schon acht Bänke verwalten. Im System-Top waren seine Anschlüsse jedoch noch auf vier Bänke dimensioniert. Das ist eine lehrreiche Schnittstellenfalle: Ein 16-Bit-Wort bleibt ein 16-Bit-Wort, aber die **physische Wortadresse** und die Anzahl der Wörter wachsen. Bei 24.576 gemeinsamen und achtmal 8.192 Bankwörtern hat das Image 90.112 Wörter oder 176 KiB. 16 Adressbits reichen nur bis 65.535, also ist ein zusätzliches Bit nötig. Der logische Programmzähler bleibt 15 Bit breit.

```mermaid
flowchart LR
    L["Loader: 17 Bit"] --> R["ROM: 90.112 Wörter"]
    R --> V["Rücklesen / Freigabe"]
    V --> C["CPU: PC 15 Bit"]
    B["Bank: 3 Bit"] --> R
```

Der Anschluss `OVERLAY_MAX_PAGES` in `Hardware/atlas16_top.sv` legt diese Breiten über `$clog2` passend aus. Die vierbänkige Voreinstellung behält ihre bisherigen Anschlüsse. Beim Achtbankprofil benötigt die Seitenanzahl vier Bits (0 bis 8), der Selektor dagegen drei Bits (0 bis 7). Verwechseln wir Anzahl und Index, kann der Wert 8 als 0 ankommen.

| Prüfung im tatsächlichen RTL-System-Top | Ergebnis |
|---|---:|
| Vier Bänke | 721.063 Prüfungen |
| Acht Bänke | 1.114.355 Prüfungen |
| Vorheriger Top-Level-Test | 624.548 Prüfungen |
| Achtbank-Speicher isoliert | 1.990.788 Prüfungen |

In beiden Systemprofilen wird zuerst das letzte erwartete Wort absichtlich falsch angegeben: Der Loader muss die Freigabe verweigern. Anschließend wird das vollständige Image korrekt geladen und rückgelesen. Der Prozessor führt Code in jeder Bank einschließlich des höchsten physisch adressierten Wortes aus, nimmt einen echten Timer-Interrupt aus der letzten Bank an und kehrt dorthin zurück. Das Testprogramm prüft bei jedem ausgeführten Befehl seine physische Herkunft.

**Übung.** Berechnen Sie die Mindestbreite für den Ladezähler bei vier und acht Seiten. Ändern Sie in einer isolierten Testkopie den Achtbankanschluss auf 16 Bit. Bei welcher Wortnummer wird die vollständige Verifikation unmöglich? Vergleichen Sie die Diagnose der Simulation mit dem mathematischen Ergebnis. Die reproduzierbaren Testdateien stehen in `Tools/test_atlas_instruction_overlay_top8.py` und `Hardware/tb_atlas_overlay_top8.sv`.

Der Nachweis gilt für das RTL-Modell, nicht für einen physischen Quartus-Fit oder eine HPS-/SD-/USB-Abnahme. Die vollständige Dateifreigabe und ihre geschützte ROM-Identität müssen als nächstes an den System-Top und den vertrauenswürdigen HPS-Dienst angeschlossen werden.

# Entwicklungsnachtrag: Das Dateigerät am CPU-Bus (DOS2af)

Ein Dateiauftrag des 16-Bit-Prozessors muss das Betriebssystem des ARM-HPS erreichen, ohne dass ein beliebiges Gastprogramm die Freigabe erteilen kann. Bisher waren die beteiligten Module als gemeinsam getestete Versuchsanordnung verbunden. Jetzt werden sie in einem ausdrücklich zuschaltbaren Profil des tatsächlichen System-Top verbunden. Der reguläre Rechner bleibt unverändert.

```mermaid
flowchart LR
  A["Hack+ CPU"] --> B["Adressdecoder / ROM-Bereich"]
  B --> C["Dateiport + CRC"]
  B --> D["Freigabe-Echo"]
  C --> E["AFSB / HPS"]
  D --> F["AFGE / HPS"]
```

| CPU-Wortadresse (Versuchsprofil) | Aufgabe |
|---|---|
| 0x66C0–0x66C7 | Datei-Auftrag und Ergebnis (AFSB) |
| 0x66C8–0x66CF | Reflektierte CRC32-Prüfsumme |
| 0x66D0–0x66D7 | Rücklesen der Freigabe (AFGE) |

AFSB und AFGE haben **getrennte HPS-Anschlüsse**. Der Gast kann über seine CPU-Adressen keine HPS-Freigabe erzeugen. Das System-Top nimmt die ROM-Qualifikation erst bei einer neuen positiven Flanke während gehaltenem Prozessor und nach vollständigem Rücklesen aller 90.112 Wörter an. Ein altes High-Signal beim Neustart ist nicht ausreichend. Der eigentliche Identitätsnachweis des ROM-Images ist Aufgabe eines vertrauenswürdigen Loaders; die Wortanzahl allein beweist keine Authentizität.

Der Test verwendet ein eigens konstruiertes ROM, dessen Prüf-Qualifikation nur im Testbench gesetzt wird. Die echte CPU schreibt die privaten Zustandswörter, liest die Prüfsummenregister und tauscht einen vollständigen Auftrag aus: 282 Wörter (564 Bytes) hin, 62 Wörter (124 Bytes) zurück. Die 32-Bit-HPS-Seite empfängt jeweils zwei 16-Bit-Wörter zusammen. Die Prüfsumme über 280 bekannte Wörter und das Freigabe-Echo stimmen. Nach Verlust einer Freigabe müssen Aufträge und lesbare Berechtigungsdaten verschwinden.

**Übung.** Warum genügt eine gültige AFSB-ARM-Antwort noch nicht zur Dateifreigabe? Prüfen Sie die unabhängigen Bedingungen für AFGE und verfolgen Sie den Lesemultiplexer. Erklären Sie außerdem, weshalb eine Simulation mit einem künstlichen ROM-Testsignal keine Echtheitsprüfung des Betriebssystem-ROMs ersetzt.

Die Matrix enthält elf Fälle mit 2.713.161 Prüfungen, darunter das vollständige ROM-Laden, drei Taktverhältnisse und negative Freigabefälle. Sechs absichtlich veränderte, kompilierbare Schaltungen werden durch die Tests abgelehnt. Der Nachweis umfasst die echte RTL-Verdrahtung und getrennte CPU-/HPS-Takte. Er ersetzt keine physische ARM-/FPGA-, SD- oder USB-Abnahme und noch keinen Linux-Mount-Identitätsnachweis. Das bislang separat verifizierte taktsparende Warten wird erst mit einem nachgewiesenen Timer-/IRQ-Zustand zugeschaltet.

# Entwicklungsnachtrag: Mount-Identität und Dateisicherheit (DOS2ag)

Wer einen USB-Stick abzieht und einen anderen einsteckt, kann unter Linux denselben Verzeichnispfad wiedersehen. Für eine laufende Dateitransaktion wäre es fatal, diesen neuen Datenträger automatisch mit dem alten gleichzusetzen. Eine Pfadangabe ist kein Identitätsnachweis.

```mermaid
flowchart LR
   P["Administrativer Pfad"] --> F["Geöffneter Verzeichnis-FD"]
   F --> I["Gerät / Inode / Mount-ID"]
   I --> V["Erneute Prüfung"]
   V --> G["Schreibdienst"]
   V --> S["Abweichung: Sperre"]
```

Der HPS-Linux-Versuchsdienst hält einen Verzeichnis-Dateideskriptor offen. Er vergleicht dessen Geräte- und Inode-Nummer, Linux-Mount-ID und Mount-Namespace mit dem erneut ohne symbolische Links geöffneten ursprünglichen Pfad. Ein Ersatzverzeichnis auf demselben Gerät genügt nicht. Bei einer Abweichung bleibt die Freigabe widerrufen, auch wenn der alte Pfad später wieder erscheint.

Der Dateidienst verwendet ein Duplikat genau dieses Deskriptors. Ein Austausch des Pfads kann deshalb keinen Schreibzugriff auf das Ersatzverzeichnis umleiten. Vor dem sichtbaren Commit und nach dem Commit sowie an wichtigen Phasengrenzen wird die Identität erneut überprüft. Kann das ursprüngliche Image nicht mehr unabhängig rückgelesen werden, lautet der Rückgabestatus **ACCESS / UNKNOWN**. Das Journal bleibt offen: Ein automatischer Wiederholungsversuch wäre falsch.

| 4 MiB, gleiche Daten, Linux-Testsystem | Ohne Mount-Prüfung | Mit Mount-Prüfung |
|---|---:|---:|
| Prüfung nach jedem Sektor | 0,034 s | 1,028 s |
| Prüfung alle 32 Transfers + Phasengrenzen | 0,058 s | 0,087 s |

Die beiden Paare sind einzelne gemessene Host-Laufzeiten, keine garantierten Zeiten des Cortex-A9 oder der SD-Karte. Wir prüfen die aufwendige Identität nun spätestens alle 32 erfolgreichen Transfers (maximal 16 KiB) sowie an jeder kritischen Übergangsgrenze. Der Deskriptor bleibt dabei auf das ursprüngliche Verzeichnis fixiert. Das ist eine bewusste Abwägung von Sicherheit und Laufzeit; ein Linux-I/O-Aufruf kann trotzdem blockieren.

**Übung.** Erklären Sie, weshalb nach dem Verlust des Mediums vor und nach dem Commit dieselbe Antwort UNKNOWN sinnvoll sein kann. Vergleichen Sie die tatsächlichen Original- und Ersatzdateien in den Tests `Tools/test_atlas_file_mount_store.py`. Unterscheiden Sie den Nachweis auf regulären Testimages vom späteren Test auf echter SD-Karte oder USB-Stick.

# Entwicklungsnachtrag: Der vertrauenswürdige HPS-Dateidienst (DOS2ah)

Ein Dateiauftrag des 16-Bit-Prozessors ist noch keine Erlaubnis, eine Datei zu verändern. Dem HPS-Dienst gehören nun der geprüfte Datenträgerpfad, das davon getrennte interne Transaktionsjournal, der kontrollierte Schreibdienst und beide Bus-Schnittstellen. Das Betriebssystem darf weder den privaten Pfad des ARM-Linux noch die Freigabe des HPS selbst bestimmen.

```mermaid
flowchart LR
   A["Hack+ Auftrag"] --> B["AFSB + AFGE"]
   B --> S["HPS-Dienst"]
   S --> J["Internes Journal"]
   S --> M["Geprüfter Volume-FD"]
```

Der Dienst öffnet beide Verzeichnisse über festgehaltene Dateideskriptoren. Beim Start muss er zunächst nachweisen, dass beide Hardware-Schnittstellen stillgelegt sind. Erst dann darf er eine neue Sitzung mit einer frischen, unabhängig bestätigten Berechtigung eröffnen. Die aktuelle Image-Identität ermittelt er selbst; eine alte Version des Datenträgers darf nicht als aktuelle akzeptiert werden.

| Situation | Verhalten |
|---|---|
| Regulärer Auftrag | Prüfen, Journal schreiben, Commit verifizieren, Antwort senden |
| Zugang oder Volume verloren | Keine neue Veröffentlichung zulassen, beide Schnittstellen stoppen |
| Antwort verloren | Nicht wiederholen, erhaltenes Journal prüfen |
| Unvollständige Stilllegung | Keine Freigabe oder Wiederaufnahme |

Im Test wurde tatsächlich ein 515 Byte großer Dateiauftrag aus dem nativen Atlas-ROM mit zwei CHUNK-Aufrufen verarbeitet. Alle fünf Auftrags- und Antwortpaare stimmen exakt mit dem früheren Referenztest überein. Dazu wurden 1.029.720 unabhängige Zustandsprüfungen durchgeführt. Die CPU benötigte wie zuvor 1.013.783 Instruktionsabschlüsse: Die neue HPS-Sicherheitslogik hat diesem Test keine Gastinstruktionen hinzugefügt.

Ein zweiter Versuch unterbricht die Antwort nach dem dauerhaften Commit, indem das Testverzeichnis ausgetauscht wird. Der ARM-seitige Dienst sendet keinen neuen PUBLISH-Befehl. In einer ausdrücklich neu eröffneten Sitzung kann der vorher journalisierte, exakt geprüfte Zustand ohne Schreibwiederholung festgestellt werden.

**Übung.** Warum muss die Stilllegung beider Ports geprüft werden, bevor das Journal freigegeben wird? Vergleichen Sie die Zustände im Modul `atlas_file_hps_service.c` und erklären Sie, warum auch nach einer korrekt nachgewiesenen Transaktion eine fehlende Antwort niemals ein automatischer Wiederholungsauftrag sein darf.

Die Simulation vereint tatsächliches natives ROM, CPU, Bus-RTL und C-Dienst. Sie ersetzt nicht die physische ARM-/FPGA-Abnahme, die Zuordnung der HPS-Register, die vertrauenswürdige Boot-Berechtigung oder die Prüfung eines echten FAT32-/USB-Datenträgers.

# Entwicklungsnachtrag: FAT32 und Dateiaustausch mit PCs (DOS2ai)

AtlasFS speichert unsere eigenen Dateien in einem einfachen, überprüfbaren Format. Für den Austausch mit gewöhnlichen PCs ist FAT32 interessant. Dieses Dateisystem verwaltet Speicherbereiche als Cluster. Der Verzeichniseintrag enthält den ersten Cluster und die Dateigröße; die File Allocation Table (FAT) enthält die Verweise auf alle weiteren Cluster.

```mermaid
flowchart LR
   A["Root-Verzeichnis: Datei"] --> B["Cluster 3"]
   B --> C["Cluster 8"]
   C --> D["Cluster 9"]
   D --> E["Ende der Kette"]
```

Der Referenzversuch benutzt echte FAT32-Images, die mit `mkfs.fat` erstellt wurden. Die beiden FAT-Kopien müssen übereinstimmen. Eine Clusterkette darf keine Schleife bilden oder einen bereits von einer anderen Datei belegten Cluster referenzieren. Ein ausdrücklich als defekt markierter Cluster wird nicht neu belegt.

| FAT32-Kettenwert (untere 28 Bit) | Bedeutung |
|---|---|
| 0x00000000 | Frei |
| 0x00000002 bis zum gültigen Clusterende | Weiterer Cluster |
| 0x0FFFFFF7 | Defekter Cluster |
| 0x0FFFFFF8 bis 0x0FFFFFFF | Ende der Kette |

Unser Python-Referenzprogramm `atlas_fat32_exchange.py` liest aus einer unveränderlichen Kopie, importiert ausgewählte Dateien nach AtlasFS und exportiert Atlas-Dateien in ein neues FAT32-Image. Für den ersten Versuch sind kurze DOS-Dateinamen (8.3) im Wurzelverzeichnis vorgesehen. Unbekannte Formate, lange Namen, Unterverzeichnisse bzw. fehlerhafte Zuordnungen werden nicht stillschweigend beschädigt.

Sechs erzeugte FAT32-Images, darunter eine 4-MiB-Datei, bestanden die unabhängige Prüfung mit `fsck.fat` und das bytegenaue Rücklesen mit GNU mtools. Hinzu kommen 19 Fälle mit falschen oder nicht unterstützten Zuständen und sieben gezielte Fehler-Mutationen. Die Original-Images blieben unverändert.

**Laborübung.** Im PC-Testpaket `Atlas16-FAT32-Austauschtest.zip` liegt neben dem nativen AtlasFS-Image ein echtes 64-MiB-FAT32-Volume-Image. Importieren Sie `PCTEXT.TXT` und exportieren Sie `HELLO.BAS` zurück. Prüfen Sie die jeweils neu erzeugte Datei mit dem zweiten Dateisystem. Warum ist es wichtig, den bisherigen Cluster einer Datei erst nach der erfolgreichen neuen Zuordnung freizugeben?

Für ein wirklich abziehbares Medium sind andere Nachweise erforderlich: Die physische Linux-FAT32-Einbindung, die HPS-/AtlasOS-Anbindung, ein sicherer Auswurf und Schreibfehler am Gerät müssen noch geprüft werden. Der PC-Versuch ist weder eine USB-Treiber-Freigabe noch ein Test unter Windows.

# Entwicklungsnachtrag: Mount-Identität und sicherer Dateiaustausch (DOS2aj)

Der FAT32-Test mit einer Image-Datei hat gezeigt, wie die Cluster und Verzeichnisse auf dem Datenträger organisiert sind. Beim eingesteckten USB-Stick ist das Linux-Dateisystem des HPS hingegen für diese Verwaltung verantwortlich. AtlasOS soll über einen eng begrenzten Dienst mit dem Datenträger kommunizieren. Man darf dazu nicht einfach einen beliebigen Verzeichnispfad öffnen: Nach dem Abziehen könnte an derselben Stelle ein anderer Datenträger eingehängt werden.

```mermaid
flowchart LR
   A["Mount-ID prüfen"] --> B["FD festhalten"]
   B --> C["Datei vorbereiten"]
   C --> D["Rücklesen"]
   D --> E["Sync und Freigabe"]
```

Die Mount-ID, Gerät und Inode werden bei der Aufnahme überprüft. Bei jedem wichtigen Schritt wird kontrolliert, ob der ursprüngliche Mount noch existiert und weiterhin genau zum freigegebenen Pfad passt. Die Freigabe erlischt dauerhaft, wenn die Identität nicht mehr stimmt. Der Linux-Typ `vfat` allein ist kein Nachweis über die genaue FAT-Variante auf einem physischen Medium.

| Fehlerzustand | Reaktion des Dienstes |
|---|---|
| Datei existiert bereits | Original nicht überschreiben |
| Lese-/Schreibfehler vor Veröffentlichung | Keine neue Datei freigeben |
| Mount-Identität verloren | Zugriff sperren |
| Ergebnis nach Veröffentlichung ungeklärt | Anhalten, keinesfalls automatisch wiederholen |
| Vorbereitete temporäre Datei vorhanden | Explizite Prüfung erforderlich |

Der erste C-Dienst liest und erstellt neue Dateien bis 4 MiB. Er unterstützt kurze ASCII-Dateinamen und maximal 256 reguläre Dateien im Wurzelverzeichnis. Aktualisieren und Löschen bestehender Dateien sind noch nicht freigegeben. Bei Schreibvorgängen wird zunächst eine temporäre Datei geschrieben und rückgelesen; die Veröffentlichung erfolgt ausschließlich ohne Überschreiben. Beim Lesen wird erst nach vollständiger Prüfung das Ergebnis an den Aufrufer übergeben.

**Nachweis.** 34 Mountinfo-Prüffälle, sieben echte Ablehnungen normaler Linux-Verzeichnisse/Pfade, 21 Dateitestgruppen auf normalen Linux-Verzeichnissen, 16 gezielt injizierte Systemaufruffehler und 14 bewusst fehlerhafte Programmvarianten. Der 4-MiB-Test ist bytegenau; unterbrochene Systemaufrufe werden begrenzt wiederholt.

**Übung.** Unterscheiden Sie die Testfälle `write-eio`, `final-fsync` und `rename-uncertain` in `Tools/test_atlas_vfat_exchange_faults.py`. Warum darf nur im ersten Fall von einer nicht veröffentlichten Datei gesprochen werden?

Der vorliegende Versuch hat keinen tatsächlichen USB-Stick eingehängt oder verändert. Ein Flush und das Schließen der Sitzung sind noch kein sicherer Auswurf; dafür muss auch das Betriebssystem den Datenträger nachweislich aushängen. Die native Gastanbindung und physische Prüfung am DE10-Nano stehen noch aus.

# Entwicklungsnachtrag: Dateiaustausch und Architekturgrenzen (DOS2ak)

Beim Datenaustausch treffen zwei verschiedene Dateisysteme aufeinander. AtlasFS verwaltet eigene, mit SHA-256 abgesicherte unveränderliche Generationen. Das Linux-Dateisystem des HPS verwaltet die Dateien auf dem externen Datenträger. Ein Datenträger darf nicht zugleich als internes AtlasFS und als direkt beschreibbares FAT32-Volume behandelt werden.

```mermaid
flowchart LR
   A["AtlasFS-Generation"] --> B["Datei und SHA-256"]
   B --> C["HPS-Austauschdienst"]
   C --> D["Externe Datei"]
```

Beim Export wird die genau bezeichnete aktuelle Generation unter einer Lesesperre geprüft. Erst danach erhält der Austauschdienst eine Kopie der ausgewählten Datei. Beim Import wird die externe Datei zunächst vollständig gelesen und gehasht. Das allein ist keine Schreibberechtigung: Der bestehende AtlasDOS-Schreibdienst muss einen eigenen gültigen Auftrag erhalten und die importierten Bytes journalisiert in eine neue AtlasFS-Generation überführen.

| Prüfschritt | Nachweis |
|---|---|
| Export | 4.194.304 Byte, bytegenau |
| Import | 515 Byte, SHA-256-verifiziert |
| AtlasFS nach Import | Kanonisches Image, Generation 1 |
| Alte Generation | Unverändert verfügbar |
| Fehler | Veraltete oder falsche Quittung, Lese- und Mountfehler, Ziel bereits belegt |

Im Versuch wurde derselbe C-Quellcode mit GCC 14.2 für x86 und für ARMv7 Cortex-A9 compiliert. QEMU 10.0.13 führt den ARM-Maschinencode aus; der Export, die importierten Bytes und das abschließende AtlasFS-Image haben auf beiden Architekturen exakt dieselben SHA-256-Prüfsummen. Der tatsächliche C-Dateiauftragsdienst wurde für den Import benutzt. Hinzu kommen sechs Integrations-Prüfgruppen und sechs bewusst fehlerhafte C-Varianten.

Der Versuch trennt die ISA (Instruction Set Architecture, Befehlssatzarchitektur) vom Betriebssystem und der physischen Hardware. QEMU übersetzt die ARM-Instruktionen, die Systemaufrufe erreichen aber den Linux-Kernel des Testrechners. Deshalb sind weder ein physischer HPS-Takt noch die Kompatibilität des wirklichen USB-Controllers aus der Messung ableitbar. Der Test verändert keine echten Speichermedien.

**Laborübung.** Vergleichen Sie die SHA-256-Ausgaben von `Tools/test_atlas_vfat_interchange_arm.py` für x86 und ARM. Warum ist die Übereinstimmung ein stärkerer Nachweis als der Vergleich der Dateigrößen? Welche weiteren Nachweise werden benötigt, um den Datenaustausch am DE10-Nano zu qualifizieren?

# Entwicklungsnachtrag: Zwei getrennte Dateidienst-Schnittstellen (DOS2al)

Zwischen der ARM-CPU des HPS und unserer FPGA-Logik gibt es eine sogenannte Lightweight-Brücke. Sie erlaubt dem ARM-Prozessor den Zugriff auf ausgewählte Steuerregister der FPGA-Logik. Beim Dateidienst unterscheiden wir den eigentlichen Datentransport (AFSB) und den getrennten Kanal für die Prüfung der Zugriffsberechtigung (AFGE).

```mermaid
flowchart LR
   H["HPS-LW-Brücke"] --> A["AFSB: Datentransport"]
   H --> G["AFGE: Grant"]
   A --> C["Dateidienst-RTL"]
   G --> C
```

Ein Avalon-MM-Zugriff überträgt unter anderem Adresse, Lese- oder Schreibsignal, die Bytefreigaben (Byteenable), Schreibdaten und Lesedaten. Das Signal Waitrequest erlaubt einem Ziel, den Abschluss eines Zugriffs um einen oder mehrere Takte zu verzögern. Für beide Fenster müssen diese Signale getrennt bleiben, auch wenn sie in demselben Taktbereich liegen.

| Vorgesehenes relatives Fenster | Größe | Adressbits |
|---|---:|---:|
| AFSB, 0x40400 | 1024 Byte | 8 |
| AFGE, 0x40800 | 128 Byte | 5 |

Die Anzahl der Adressbits ergibt sich aus der Wortbreite von vier Bytes. Daraus folgen für AFSB 256 adressierbare Wörter und für AFGE 32 Wörter. Diese Adressangaben sind **relative Entwurfswerte**, noch keine freigegebenen physischen ARM-Adressen.

In der vorläufigen Systembeschreibung für Platform Designer wurden beide Bereiche anhand der vorhandenen Stage-A-Metadaten auf Überschneidungen geprüft. Die RTL-Komponente verbindet beide Signalgruppen ohne zusätzliches Register; während Reset gibt sie keine Lese- oder Schreibanforderungen weiter. Die eigentliche Zugriffsberechtigung wird nicht aus einem dieser Register erzeugt.

**Nachweis.** 4.096 gleichzeitige RTL-Routing- und Reset-Prüfungen; vier bewusst fehlerhafte RTL-Varianten und 15 Fehler in synthetischen generierten Metadaten/HDL wurden erkannt. Eine echte Platform-Designer-Generierung, die Board-Verdrahtung sowie der gehaltene, durch Prüfsumme und unabhängige Berechtigungsprüfung abgesicherte ROM-Start sind noch nicht nachgewiesen.

**Übung.** Warum sind 8 Adressbits bei einer Avalon-Wortadresse ausreichend für 1024 Bytes? Ändern Sie die Testvariante so, dass AFGE die Waitrequest-Leitung von AFSB erhält. Erklären Sie anhand eines verzögerten Lesezugriffs, warum dieser scheinbar kleine Verdrahtungsfehler gefährlich ist.

# Entwicklungsnachtrag: Warum ein korrektes ROM allein noch keine Berechtigung erteilt (DOS2am)

Der Host lädt die ROM-Wörter in den FPGA. Der Hardware-Lader liest die tatsächlich gespeicherten Werte zurück und berechnet aus ihnen SHA-256. Eine Übereinstimmung mit einer vom Host angegebenen Prüfsumme beweist zunächst nur, dass gerade dieses Image konsistent geschrieben wurde. Deshalb besitzt unser Dateidienst zusätzlich den fest eingebauten Hash der unabhängig geprüften nativen ROM-Version.

```mermaid
flowchart LR
   H["ATB2: ROM laden"] --> L["ATO2: Rücklesen"]
   L --> P["Festgelegter SHA-256"]
   P --> R["CPU unter Hold prüfen"]
   R --> F["RUN nach ACK"]
```

Das ROM darf nur freigegeben werden, wenn alle 90.112 Wörter geschrieben und geprüft wurden, alle acht ROM-Bänke publiziert sind und die CPU während der Qualifikation noch angehalten ist. Ein fehlerhaftes ROM darf auch dann nicht laufen, wenn der Host seine eigene richtige Prüfsumme dafür übermittelt hat.

| Getrennte Nachweise | Zweck |
|---|---|
| ROM-Prüfsumme und Hold | Genau die geprüfte Fassung ausführen |
| AFSB und AFGE gestoppt und geleert | Keine alten Dateiaufträge übernehmen |
| Managementberechtigung | Kontroll- und Drainzugriffe durchführen |
| Unabhängige Boot-, Lease- und Owner-Identität | Einen neuen Dateiauftrag zulassen |
| Persistentes Journal | Auch nach Neustart keinen alten Schreibauftrag wiederholen |

Die Simulation benutzt den vollständigen nativen System-Top und den wirklichen ATB2-/ATO2-Lader. Zwei Images mit je 90.112 Wörtern wurden über jeweils 180.228 typisierte Aufträge vollständig geladen und geprüft. Beim richtigen ROM wurden nach dem Start im kurzen Beobachtungsfenster 102 Instruktionen vollständig ausgeführt; das zweite, ebenfalls konsistent geladene ROM durfte keine einzige Instruktion ausführen. Hinzu kommen 42 Prüfungen der unabhängigen Berechtigung, zwölf fehlerhafte RTL-Varianten und 21 bewusst falsche synthetische Qsys-Dateien.

Die neue logische Board-Verdrahtung behält sämtliche äußeren Anschlüsse und bisherigen 99 Qsys-Bindungen bei. Der unabhängige vertrauenswürdige Supervisor ist als separate interne Schnittstelle vorgesehen und fehlt in dieser Entwurfsfassung noch absichtlich. Das ist keine programmierbare Hardware-Freigabe.

**Übung.** Warum genügt eine gültige Prüfsumme, die vom selben Host wie der Programmcode geliefert wird, nicht für die Feststellung der Berechtigung? Verfolgen Sie die beiden voneinander unabhängigen Prüfpfade in `atlas_file_board_authority.sv`.

# Entwicklungsnachtrag: Warum „Speichern“ nicht „sicher auswerfen“ bedeutet (DOS2an)

Bei einem Schreibauftrag können Betriebssystem, Treiber und der Speichercontroller Daten zwischenspeichern. Das Rücklesen einer Datei belegt ihren beobachteten Inhalt, nicht das gefahrlose Abziehen eines USB-Sticks. Vor dem Aushängen müssen außerdem noch laufende Aufträge beendet und ungewisse Ergebnisse geklärt sein.

```mermaid
flowchart LR
   A["Dateiaufträge stoppen"] --> B["Journal und beide Ports prüfen"]
   B --> C["Dateisystem synchronisieren"]
   C --> D["Mount-Nachweis"]
   D --> E["Aushängen separat prüfen"]
```

Atlas hält die interne, journalisierte Dateiverwaltung vom externen FAT-Datenträger getrennt. Der Dateidienst muss zunächst auf beiden HPS-Ports den STOP- und Drain-Zustand feststellen. Das Journal muss frei von ungeklärten Transaktionen sein. Erst dann synchronisiert der externe Dienst den Datenträger, prüft die ursprüngliche Identität nochmals und schließt seine Datenträger-Deskriptoren.

| Prüfung | Begründung |
|---|---|
| Beide Ports tatsächlich geleert | Kein alter Auftrag darf wieder auftauchen |
| Journal frei | Ungewisse Schreibvorgänge nicht verwerfen |
| Mount-ID und Gerät identisch | Nicht versehentlich einen Ersatzdatenträger bearbeiten |
| Kein zweiter Mount derselben Partition | Auch eine andere Einbindung könnte noch benutzt werden |
| Mount danach wirklich entfernt | Erfolgreiches Aushängen nachweisen |

Linux führt in einem Mount-Namensraum eine Tabelle der eingebundenen Dateisysteme. Ein neuer Datenträger kann an demselben Pfad eingebunden sein; dieselbe Partition kann zugleich an mehreren Pfaden erscheinen. Darum wird die Identität nicht lediglich anhand des Namens geprüft. Der erste Entwurf prüft die vollständige Tabelle in demselben festgehaltenen Namensraum. Nicht geprüft sind beispielsweise andere Namensräume oder weitere Partitionen desselben USB-Geräts.

**Nachweis.** 31 Prüfungen der Mount-Tabelle, neun Ablauf-Prüfgruppen mit echten temporären Dateien und 13 bewusst fehlerhafte C-Varianten. Der native C-Dateidienst und das echte CPU-RTL wurden zusätzlich auf unvollständig geleerte Ports, geänderte Statuswerte und nicht mehr gültige Freigaben getestet. Auch die ARM-QEMU-Prüfung des Dateiaustauschs und des Mount-Tabellen-Parsers war erfolgreich.

Das Programm führt momentan weder einen Mount- noch einen Unmount-Systemaufruf auf einem wirklichen Datenträger aus. Es stellt die kontrollierte Vorbereitung und den nachfolgenden Identitätsnachweis bereit. Erst der getrennte privilegierte Auswurf-Dienst und echte Hardware-Prüfungen ermöglichen schließlich die Meldung „Datenträger darf entfernt werden“.

**Übung.** Warum muss die Prüfung nach dem Aushängen nochmals eine neue Mount-Tabelle lesen, anstatt sich auf die zuletzt bekannte Mount-ID zu verlassen? Welche Fälle unterscheidet `atlas_vfat_release.c`?

# Entwicklungsnachtrag: Ein USB-Datenträger kann mehrere Partitionen besitzen (DOS2ao)

Beim Aushängen eines Dateisystems verschwindet lediglich dessen Einbindung aus dem aktuellen Mount-Namensraum. Auf demselben Blockgerät kann aber eine weitere Partition benutzt werden. Ein Dateisystem ist daher von seinem gesamten Datenträger und dessen Hardware-Identität zu unterscheiden.

```mermaid
flowchart LR
   D["Blockgerät: diskseq 555"] --> P["Partition 1: 8:17"]
   D --> Q["Partition 2: 8:18"]
   P --> A["Atlas-Dateiaustausch"]
   Q --> B["Anderes Dateisystem"]
```

Linux stellt in sysfs die Nummern der Blockgeräte und ihre Partitionsgeometrie bereit. Die Haupt- und Nebennummer (major/minor) ordnen ein Gerät zu; die Disk-Sequenznummer hilft zu erkennen, ob dasselbe Gerätenummernpaar inzwischen einem anderen Datenträger gehört. Die Sektorposition und Länge einer Partition sind in Einheiten von 512 Bytes angegeben. Unser Entwurf prüft die ursprüngliche Identität und alle Partitionen mehrfach.

| Beobachtung | Reaktion des Auswurfdienstes |
|---|---|
| Weitere Partition eingebunden | Aushängen verweigern |
| Gerät ersetzt oder Geometrie geändert | Neue Identitätsprüfung nötig |
| Aktiver Swap oder Blockgeräte-Abhängigkeit | Kontrollierte Freigabe nicht möglich |
| Gemeinsamer Mount-Namensraum (Propagation) | Keine isolierte Freigabe |
| Kernel meldet EBUSY | Keine automatische Wiederholung |
| Kernel meldet Erfolg, Mount bleibt sichtbar | Ergebnis ungewiss, nicht entfernen |

Der separate privilegierte Adapter prüft vor dem gewöhnlichen Linux-Systemaufruf `umount2` zusätzlich eine unabhängige Berechtigung und das ursprüngliche Dateisystem. Er verwendet weder erzwungenes noch verzögertes Aushängen. Bei einem unterbrochenen Systemaufruf bleibt der tatsächliche Zustand möglicherweise ungewiss; die alte Freigabe darf nicht erneut verwendet werden.

**Nachweis.** 26 Prüfgruppen für das gesamte Blockgerät, 17 für den Aushänge-Adapter und 22 bewusst fehlerhafte C-Varianten. Sieben Fälle lieferten auf einem PC und einem unter QEMU emulierten ARM Cortex-A9 exakt dieselben Ergebnisse. Die Verzeichnisse und Dateizugriffe waren echt, die Informationen über Datenträger sowie der Aushänge-Systemaufruf waren Testnachbildungen. Es wurde kein realer USB-Stick ausgehängt. Der unabhängige Administrator und die tatsächliche Hardware-Abnahme fehlen noch.

**Übung.** Warum genügt es beim Auswerfen nicht zu prüfen, dass die Partition 8:17 nicht mehr in der Mount-Tabelle steht? Erläutern Sie, welchen zusätzlichen Nachweis der Student bei der zweiten Partition benötigt.

Quellen: [Linux sysfs](https://docs.kernel.org/admin-guide/sysfs-rules.html), [Linux mountinfo](https://man7.org/linux/man-pages/man5/proc_pid_mountinfo.5.html), [umount2](https://man7.org/linux/man-pages/man2/umount.2.html).

# Entwicklungsnachtrag: Exklusive Zuständigkeit für den Auswurfdienst (DOS2ap)

Wenn eine Anwendung einen Datenträger auswerfen möchte, darf nicht gleichzeitig ein weiterer Dateiauftrag beginnen. Ein gelesener Zustand beschreibt lediglich einen Zeitpunkt. Eine explizite, exklusive Zuständigkeit verhindert, dass der normale Dateidienst während des Aushängens eine neue Transaktion annimmt.

```mermaid
flowchart LR
   A["Native Freigabe exklusiv"] --> B["Gesamten Datenträger prüfen"]
   B --> C["Dateien synchronisieren"]
   C --> D["Geschützter Namensraum"]
   D --> E["Ein Aushängeversuch"]
   E --> F["Erneute Zustandsprüfung"]
```

Der HPS-Dateidienst erstellt eine nicht vom Gast beeinflussbare Freigabe nur dann, wenn das dauerhafte Journal frei und beide Hardwareports gestoppt und geleert sind. Er prüft dies vor und nach der Freigabe. Solange sie besteht, kann keine neue native Sitzung zugelassen werden. Wird die Berechtigung auch nur einmal verloren, bleibt der Verlust für diese Freigabe wirksam. Eine spätere scheinbar richtige Antwort hebt den Fehler nicht auf.

Linux kann für einen separaten Administratorprozess einen eigenen Mount-Namensraum erzeugen. Das Systemprogramm stellt sicher, dass ein neuer, vom ursprünglichen verschiedener Namensraum tatsächlich vorliegt, und schaltet die Weitergabe von Mount-Ereignissen an andere Namensräume ab. Anschließend überprüft es diese Eigenschaften anhand der kernelgeführten Mount-Tabelle erneut.

| Beobachtung | Reaktion |
|---|---|
| Zweite native Sitzung während Freigabe | Verweigern |
| Beide Hardwareports nicht mehr geleert | Freigabe ungültig |
| Neuer Namensraum nicht nachweisbar | Prozess nicht weiterverwenden |
| Mount-Weitergabe während Synchronisation | Kein Aushängeversuch |
| Kernel-Erfolg, aber nachfolgende Prüfung gestört | Ungewisses Ergebnis, nicht entfernen |

**Nachweis.** 17 Prüfgruppen des Administratorprogramms, darunter 11 mit dem tatsächlichen C-Dateidienst und der vollständigen nativen CPU-RTL. Vier weitere Prüfgruppen überprüfen die exklusive native Freigabe einschließlich des Verlustes bei der abschließenden Prüfung. Im Fehlerfall vor dem Aushängen wurde der Aufruf nachweislich nicht ausgeführt. Die Testdateien und das Journal waren echt, Namensräume, privilegierte Systemaufrufe und Datenträgermetadaten dagegen kontrollierte Testnachbildungen. Die C-Module wurden für ARMv7 übersetzt. Ein echter HPS-Controller, USB-Datenträger oder FPGA wurde hier nicht verwendet.

**Übung.** Warum muss die Freigabe auch *nach* einem scheinbar erfolgreichen Aushängen nochmals geprüft werden? Welche zusätzlichen Nachweise benötigt ein physischer USB-Auswurfdienst, bevor er „sicher entfernen“ meldet?

# Entwicklungsnachtrag: Eine neue Besitzerfreigabe aus dauerhaften Zustandsdaten (DOS2aq)

Ein Dateiauftrag gehört zu einer bestimmten Sitzung. Nach einem Neustart oder einer unterbrochenen Freigabe darf der neue Auftrag nicht mit einem früheren verwechselt werden. Der verwaltete HPS-Dienst verwendet deshalb eine Neustartnummer (Boot-Epoch) aus dem dauerhaften Journal und eine innerhalb dieses Starts fortlaufende, einmal vergebene Freigabenummer (Lease).

```mermaid
flowchart LR
   A["Journal: Boot, Serial"] --> B["Nächste Lease"]
   D["Aktueller Dateibestand"] --> C["Unveränderlicher Vorschlag"]
   B --> C
   C --> E["Unabhängige Board-Prüfung"]
   E --> F["Native Sitzung"]
```

Die neue Dienstvariante akzeptiert keine vom Aufrufer vorgegebene Boot- oder Lease-Nummer. Stattdessen erzeugt sie einen Vorschlag aus dem echten Journal, der nächsten noch nicht verwendeten Freigabenummer und dem nachgewiesenen aktuellen Abbild des Dateisystems. Ein verworfener Vorschlag verbraucht seine Nummer ebenfalls. Nach einem Neustart erhöht das dauerhafte Journal die Boot-Nummer; die Lease-Zählung kann erneut bei eins beginnen.

Der Vorschlag allein ist keine Berechtigung. Der tatsächlich beobachtete Besitzer an beiden Hardwareports und die ursprüngliche Identität des Dateibestands müssen noch übereinstimmen. Eine neue Sitzung und ein kontrollierter Auswurf können nicht gleichzeitig auf diese Zuständigkeit zugreifen.

| Situation | Reaktion |
|---|---|
| Aufrufer setzt selbst Boot/Lease | Verwalteter Dienst verweigert direkten Bind |
| Älterer Dateibestand im Vorschlag | Neue unabhängige Prüfung nötig |
| Falsche Board-Besitzerkennung | Noch keine native Sitzung |
| Ungewisse Schreibtransaktion im Journal | Kein neuer Vorschlag |
| Nachweise und finaler Drain wieder gültig | Neu erzeugter Vorschlag möglich |

**Nachweis.** Der tatsächlich ausgeführte native Speicherauftrag mit 515 Bytes benötigt im RTL 1.013.783 abgeschlossene Gastinstruktionen; der Störfall einer beschädigten COMMIT-Antwort 1.032.244. Beide Werte entsprechen exakt den zuvor geprüften Abläufen ohne den verwalteten Besitzer-Vorschlag. Die zusätzliche Verwaltung liegt im HPS-C-Dienst, nicht in der Gast-CPU. Auch im Störfall wurde ein neuer Vorschlag erst nach expliziter Journalprüfung und abschließendem Drain zugelassen. Die physische Board-Kommunikation zur unabhängig authentifizierten Besitzerkennung fehlt noch; die Simulation verwendet hierfür eine kontrollierte Testnachbildung.

**Übung.** Warum genügt eine fortlaufende Freigabenummer allein nicht, wenn der Zähler nach jedem Neustart wieder bei eins beginnt? Welche Aufgabe übernimmt die dauerhafte Boot-Nummer, und warum ersetzt sie nicht die unabhängige Board-Berechtigungsprüfung?

# Entwicklungsnachtrag: Der eigene Steuerport des HPS (DOS2ar)

Der Atlas16 trennt Dateiübertragung von der Verwaltung ihrer Berechtigungen. Der Hack+-Prozessor darf nicht durch einen gewöhnlichen Schreibzugriff bestimmen, ob seine Dateiübertragung freigegeben wird. Dafür entwerfen wir einen eigenständigen HPS-Steuerport (AFSM).

```mermaid
flowchart LR
   H["Geschützter HPS-Dienst"] --> A["AFSM: typisierte Befehle"]
   A --> B["ROM-Prüfung / Owner"]
   B --> C["Dateiports AFSB und AFGE"]
   C --> G["Hack+ CPU"]
   C --> A
```

Der Steuerport besitzt eine eigene fortlaufende Befehlsnummer. Ein vollständiger Befehl kann beispielsweise den ROM-Ladevorgang zulassen, den Dateiverwalter starten oder einen zuvor durch den HPS vorbereiteten Besitzer anmelden. Falsche Reihenfolge, halbe Schreibzugriffe und unbekannte Befehle entziehen die Berechtigung. Der bisherige ROM-Prüfer bleibt maßgeblich; ein neuer Befehl kann dessen unabhängigen Hashvergleich nicht umgehen.

Ein Watchdog kontrolliert das Lebenszeichen des HPS. Bei 50 MHz entsprechen 250 Millionen Takte fünf Sekunden. Er benötigt einen Hardwarezähler, aber keine zusätzlichen Hack+-Instruktionen. Bleibt das Lebenszeichen aus, wird die Berechtigung beendet. Eine neue Sitzung muss wieder ausdrücklich eingerichtet werden.

| Getrennte Aufgaben | Zuständigkeit |
|---|---|
| ROM-Inhalt prüfen und CPU freigeben | Unabhängige FPGA-Logik |
| Dauerhafte Boot- und Besitzerkennung | Geschützter HPS-Dienst |
| Dateioperation übertragen | AFSB/AFGE |
| Steuerbefehl und Lebenszeichen | AFSM |

Die Software erhält die tatsächliche Besitzerkennung aus der FPGA-Berechtigungslogik zurück. Ein akzeptierter Steuerbefehl ist noch keine Freigabe für eine Dateioperation. Die zugehörigen Dateidaten und der dauerhafte Journalzustand müssen ebenfalls überprüft sein.

**Nachweis.** 259 RTL-Prüfungen mit dem tatsächlichen Steuerport, seiner Avalon-Verbindung und dem bisherigen ROM-/Besitzerprüfer bestanden. 21 gezielt fehlerhafte, übersetzbare Varianten wurden abgewiesen. Der vollständige native Hardwareentwurf bestand zusätzlich 10.645.164 Prüfungen mit zwei jeweils vollständig geschriebenen und zurückgelesenen ROM-Abbildern. Nur das vorgesehene Abbild durfte die CPU starten. Dabei wurde der ROM-Datenverkehr am geräteseitigen ATB-Port eingespeist; die Freigabe über die echte Taktdomänenbrücke wurde mitgeprüft. Die neue Qsys-Quelle lässt die bisherigen Anschlüsse unverändert. Ein synthetischer Qsys-Anschluss wurde mit dem echten Atlas16-Hardwareentwurf übersetzt; die lokale Quartus-Generierung, der geschützte HPS-Treiber und die physische Abnahme stehen noch aus.

**Übung.** Warum ist ein Lebenszeichen als periodischer Hardwarebefehl sinnvoller als eine Schleife im Gastbetriebssystem? Berechnen Sie die Taktzahl für dasselbe Intervall bei 25 MHz. Warum beweist ein korrektes Lebenszeichen allein keine Berechtigung für einen USB-Schreibzugriff?

# Entwicklungsnachtrag: Der HPS-Treiber spricht mit dem Steuerport (DOS2as)

Ein Befehl, den der HPS abschickt, kann bereits vom FPGA ausgeführt worden sein, selbst wenn dessen Antwort auf dem Rückweg verloren geht. Eine scheinbar einfache Wiederholung kann deshalb eine neue Berechtigung auslösen, obwohl die vorige noch nicht eindeutig beendet ist.

```mermaid
flowchart LR
   P["Verwalteter Vorschlag"] --> T["C-Steuerclient"]
   T --> A["AFSM"]
   A --> R["Echte Besitzerkennung"]
   R --> F["Dateidienst: erneut prüfen"]
   F --> N["Native Dateioperation"]
```

Der HPS-Client führt jeden Verwaltungsbefehl genau einmal aus. Er liest die Befehlsnummer und das Ergebnis beim Steuerport zurück und verwendet für die neue Sitzung ausschließlich den vorher aus dem dauerhaften Journal erzeugten Vorschlag. Die wirkliche Besitzerkennung liest er anschließend zweimal aus der FPGA-Berechtigungslogik. Erst der Dateidienst selbst kann die Sitzung nach weiteren Prüfungen freigeben. Er vergleicht dabei den ursprünglichen Dateibestand und den Journalzustand.

Bei einem abgebrochenen oder ungewissen Zugriff beendet der Client seine weitere Kommunikation. Der FPGA-Watchdog zieht die Berechtigung zurück, wenn das Lebenszeichen ausbleibt. Das bedeutet noch nicht, dass Linux einen Datenträger sicher ausgehängt hat.

| Prüfung | Resultat |
|---|---|
| Unbekannte Steuerportkennung | Keine neue Sitzung |
| Verlorene Antwort nach tatsächlichem Befehl | Keine Wiederholung |
| Besitzerkennung verändert | Keine Übereinstimmung |
| Reguläre Datei speichern | 515 Bytes geprüft |

**Nachweis.** Der C-Client wurde für den Cortex-A9 (ARMv7) übersetzt. In der verbundenen logischen Simulation wurden 262 tatsächliche Besitzerprüfungen am AFSM und 1.029.719 native RTL-Prüfungen vorgenommen. Die 515 Bytes wurden in fünf vollständigen Anfrage-/Antwortpaaren gespeichert. Der Gast benötigte 1.013.783 Instruktionen, genau wie zuvor. Der Dateidienst und AFSM liefen in zwei verbundenen Simulationen; die echte HPS-Treiberanbindung, USB und FPGA-Abnahme stehen noch aus.

**Übung.** Worin liegt der Unterschied zwischen einer verlorenen Antwort und einem nicht ausgeführten Befehl? Warum schützt eine Befehlsnummer zwar vor ungewollter Wiederholung, ersetzt aber nicht die Auswertung des dauerhaften Dateijournals?

# Entwicklungsnachtrag: Prüfung einer erzeugten Taktdomänenbrücke (DOS2at)

Eine FPGA-Entwurfsdatei beschreibt zunächst die beabsichtigte Hardware. Der Platform Designer von Quartus erzeugt daraus die konkreten HDL-Module, Adressdekoder und weitere Verbindungen. Deshalb müssen wir nach der Erzeugung kontrollieren, ob Treiber, Register und Leitungen wirklich den beschriebenen Funktionen entsprechen.

```mermaid
flowchart LR
   H["HPS-Taktdomäne"] --> M["CDC: Anfrage / Antwort"]
   M --> S["FPGA-Systemtakt"]
   S --> R["ROM-Lader"]
   R --> P["Unabhängige ROM-Prüfung"]
   P --> S
```

Der HPS und unser FPGA können unterschiedliche Takte besitzen. Die Taktdomänenbrücke (Clock Domain Crossing, CDC) übernimmt ein vollständiges Datenwort mit einem eindeutigen Übergabeprotokoll. Die Empfangsseite verarbeitet jeden Auftrag einmal und meldet das Ergebnis zurück. Ein direktes Abtasten eines mehrbitigen Worts in einer fremden Taktdomäne wäre hingegen nicht zuverlässig.

**Nachweis.** Der komplette Atlas16-Systementwurf wurde mit zwei unterschiedlichen simulierten Takten geprüft. Der ROM-Lader schrieb alle 90.112 Wörter und las sie anschließend vollständig zurück. Die 180.228 typisierten Kommandos durchliefen tatsächlich die CDC-Logik; 4.522.778 Prüfungen bestanden. Erst nach der unabhängigen Prüfung und dem RUN-Befehl durfte die native CPU Befehle ausführen. In einem weiteren Test wurden korrekte und falsche ROM-Abbilder am geräteseitigen Port überprüft.

Der nächste reale Schritt erzeugt ausschließlich die HPS-Subsystemdateien mit Quartus. Die Prüfung umfasst die Anschlussrichtungen, Adressbereiche, den Reset und die Herkunft der Taktsignale. Die 14 absichtlich veränderten synthetischen Netzlistenbeispiele wurden abgewiesen. Das ist noch keine Prüfung der Signallaufzeiten und keine Freigabe zur Programmierung des physischen FPGA.

**Übung.** Warum genügt es nicht, nur eine einzige Datenleitung durch zwei Flipflops zu synchronisieren, wenn anschließend ein vollständiges 32-Bit-Datenwort ausgewertet werden soll? Zeichnen Sie ein mögliches Anfrage-/Bestätigungssignal für die Übertragung eines stabil gehaltenen Datenworts.

# Entwicklungsnachtrag: Offene Dokumente und Dateiaustausch (WRT1)

Eine Textverarbeitung speichert nicht bloß die Zeichen eines Textes. Sie muss ebenfalls wissen, welcher Absatz links- oder rechtsbündig ist, welche Schrift mit welcher Größe benutzt wird, an welcher Position ein Tabulator steht und wo ein Bild in den Text gehört. Für AtlasWriter definieren wir daher ein kompaktes natives Dokumentmodell (AWD1) und den Austausch mit OpenDocument Text (ODT).

```mermaid
flowchart LR
   W["AtlasWriter: AWD1-Modell"] --> X["ODF-Übersetzung"]
   X --> O[".odt: ZIP/XML + Bilder"]
   O --> D["Geprüfter Dateidienst"]
   D --> F["FAT32-Abbild"]
   F --> P["PC: LibreOffice"]
```

Ein Absatz besteht im nativen Modell aus einer Ausrichtung, einer Liste von Tabulatorpositionen und seinen Text- oder Bildobjekten. Ein Textobjekt besitzt seine Schriftfamilie, Größe sowie die Eigenschaften fett, kursiv und unterstrichen. Ein Bild besitzt eine Größe auf der Seite und seine eigenen Rasterdaten. Die Längen sind ganzzahlig in Hundertstelmillimetern gespeichert; die Schriftgröße in halben Punkten.

| Eigenschaft | Erste Ausführung |
|---|---|
| Seite | A4 mit einstellbaren Rändern |
| Absatz | Links, mittig, rechts, Blocksatz |
| Schrift | FreeSans, FreeMono, FreeSerif |
| Bilder | JPG und PNG; BMP wird verlustfrei in PNG umgewandelt |
| Austausch | Standard-ODT, dokumentierte Teilmenge |

Das OpenDocument-Paket ist ein ZIP-Archiv mit standardisierten XML-Dateien. Der Import prüft Größe, Struktur, Inhalt und unterstützte Formatierungen, bevor er ein neues Dokumentmodell liefert. Makros, externe Bildadressen oder unbekannte Formatierungen werden nicht ausgeführt oder unbemerkt verworfen. Eine inkompatible Datei löst eine verständliche Fehlermeldung aus; die ursprüngliche Datei bleibt unangetastet.

**Nachweis.** 120 zufällig erzeugte Modelle sowie ein bebildertes Dokument bestanden den exakten Modell-/ODT-Rundlauf. 34 fehlerhafte Eingaben und 11 gezielt fehlerhafte Varianten wurden erkannt. Drei Prüfungen gegen das offizielle ODF-1.2-Schema bestanden. LibreOffice öffnete und speicherte das Beispieldokument mit identischen Texten, Schrifteigenschaften und Bilddaten; Größen und Abstände wichen höchstens 0,01 mm ab. Der wirkliche PC-PDF-Ausdruck enthält eine A4-Seite, beide Bilder und die richtigen Schriftfamilien.

Der bestehende C-Dateidienst speicherte das Modell und die ODT-Kopie in zwei überprüften AtlasFS-Generationen. Der Austausch mit einem echten FAT32-*Dateiabbild* wurde zusätzlich mit unabhängigen Linux-Werkzeugen kontrolliert. Die native AtlasWriter-Oberfläche, USB-Mount, HPS- und FPGA-Abnahme sind davon getrennt.

**Übung.** Warum ist ein Dateiformat mit XML und Bildern im ZIP-Archiv für den Austausch zwischen unterschiedlichen Betriebssystemen sinnvoll? Worin liegt der Vorteil eines kompakteren nativen Modells für einen 16-Bit-Prozessor?

# Entwicklungsnachtrag: Ein Dokument ohne großen Speicherbaum lesen (WRT2)

Die Daten des Writer-Dokuments bestehen aus einer Reihe kompakter binärer Datensätze. Statt den gesamten Inhalt nochmals als neuen Baum im Arbeitsspeicher abzulegen, kann der Leser die Datensätze nacheinander prüfen und später über ihre Position im ursprünglichen Speicherblock ansprechen. Dieser Ansatz ist gerade auf einem 16-Bit-System interessant.

```mermaid
flowchart LR
   F["AWD1-Speicherblock"] --> V["Erster Durchlauf: vollständig prüfen"]
   V --> G["Zweiter Durchlauf: Objekte lesen"]
   G --> P["Absatz / Tabulator"]
   G --> T["Text / Schrift"]
   G --> B["Bilddaten / Maße"]
```

Der erste Durchlauf prüft jede Länge, jede Textkodierung, alle Absatzmaße und Bildgrenzen. Erst bei einem vollständig gültigen Dokument darf der Leser die Objekte an die spätere Anzeige weitergeben. Ein Bildobjekt enthält zu diesem Zeitpunkt noch die komprimierten JPG- oder PNG-Daten, nicht die fertigen Bildpunkte.

Die Prüfung eines großen PNG-Bildes benötigt Zeit. Deshalb wird im zweiten Durchlauf nur seine bereits geprüfte Bildgröße übernommen. Die Prüfsumme über alle gespeicherten Bilddaten muss nicht noch einmal berechnet werden, solange derselbe unveränderte Speicherblock benutzt wird.

| Beispiel mit einem PNG-Bild | Verarbeitete Prüfsummenbytes |
|---|---:|
| Bild-Prüfsumme in beiden Durchläufen | 1.846.520 |
| Zweiter Durchlauf nur Bildkopf | 923.277 |

**Nachweis.** 123 Dokumentmodelle mit unabhängigen Objektvergleichen, 20 fehlerhafte Fälle, 1.178 abgeschnittene Dateipräfixe und zehn veränderte C-Varianten wurden geprüft. Sieben Fälle lieferten beim tatsächlichen ARM-Cortex-A9-Programm in QEMU exakt dasselbe Ergebnis wie auf dem PC. Im PC-Referenztest verringerte sich die beobachtete Zeit etwa von 6,29 auf 3,16 Millisekunden. Das ist noch keine Messung realer HPS- oder Hack+-Taktzyklen. Die eigentliche Darstellung der Bildpunkte und die native Writer-Oberfläche sind nächste Schritte.

**Übung.** Warum ist ein unveränderlicher Speicherblock Voraussetzung, wenn der zweite Durchlauf die vollständige Prüfsumme nicht erneut berechnet? Welche zusätzlichen Daten könnte ein Renderer aus einem Textobjekt benötigen, um eine Zeile proportional zu setzen?

# Entwicklungsnachtrag: Prüfsummen aus einem veränderlichen Dokument (DOS2au)

Unser Dateidienst erwartet eine SHA-256-Prüfsumme über die exakten Daten, bevor er eine neue Dateiversion bestätigt. Bisher kann ein Testprogramm die Prüfsumme seines bekannten Beispieltexts beim Bau erhalten. Ein gerade bearbeitetes Dokument benötigt jedoch eine neu berechnete Prüfsumme. Wir untersuchen deshalb einen getrennten Datenstrom-Rechner; der vorhandene Prüfer des ROM-Laders bleibt unverändert.

```mermaid
flowchart LR
   W["16-Bit-Datenwort"] --> B["32 Wortplätze · 64 Byte"]
   B --> P["Block + SHA-Padding"]
   P --> H["64 Prüfrunden + Kettenwert"]
   H --> D["256-Bit-Prüfsumme"]
```

Der Eingabepuffer nimmt jeweils zwei Bytes auf. Ist die deklarierte Dateilänge ungerade, wird am Ende nur das untere Byte übernommen. SHA-256 ergänzt ein Bitmuster und die als 64-Bit-Zahl dargestellte Dateilänge in Bits; anschließend verarbeitet die Schaltung Blöcke von 512 Bits. Das Zwischenergebnis eines Blocks bildet den Kettenwert für den nächsten Block. Erst nach allen Prüfrunden wird das 256-Bit-Ergebnis sichtbar. Ein zu kurzer oder zu langer Datenstrom führt zu einem Fehler, ein Abbruch verwirft den Zwischenzustand.

| Messgröße des isolierten Entwurfs | Ergebnis |
|---|---:|
| 4 KiB Daten | 6.404 Systemtakte |
| 4 MiB Daten | 6.422.660 Systemtakte |
| Variable Pufferauswahl → feste Wortplätze | 5.279 → 3.428 ALUT-Primitiven |

Die feste Auswahl mit lokalen Schreibfreigaben spart etwa 35 Prozent der geschätzten ALUT-Primitiven, ohne die Anzahl der Takte zu erhöhen. Bei angenommenen 50 MHz entsprächen 4 MiB rund 128 ms reiner Rechenzeit. Diese Yosys-Zählung ist keine Quartus-ALM-Belegung und keine geprüfte Taktfrequenz. Der HPS kann den gleichen Algorithmus bereits mit der OpenSSL-Bibliothek ausführen. Welche Variante sich lohnt, hängt vom Speicherort und den Übertragungskosten ab.

**Nachweis.** 106 unabhängig erzeugte Nachrichten, darunter genau 4 MiB, bestanden 8.826.349 logische Prüfungen. Acht gezielt veränderte RTL-Varianten wurden abgewiesen. Der bestehende ROM-Lader durchlief unverändert seine 10.863.535 Prüfungen. Noch fehlt die sichere Bindung an den unveränderlichen Dateipuffer und die physische Abnahme; wir aktivieren den neuen Rechner nicht im Hauptentwurf.

**Übung.** Warum muss die Länge des Datenstroms zusätzlich zur Prüfsumme kontrolliert werden? Berechnen Sie die theoretische Datenrate bei 50 MHz und erklären Sie, warum Kopierkosten und Speicherwartezeiten den Vergleich mit dem ARM-Prozessor verändern können.

# Entwicklungsnachtrag: Vom Qsys-Entwurf zur erzeugten Schaltung (DOS2av)

Der erste reale Plattform-Designer-Lauf für unsere Dateidienste ist gelungen. Quartus erzeugte 45 Module mit 113 gemeldeten Quelldateien. Die Schnittstelle selbst muss anschließend kontrolliert werden: Das Werkzeug darf beispielsweise mehrere logisch identische Reset-Anschlüsse zu einer einzigen Leitung zusammenfassen. Unser ursprüngliches Prüfprogramm erwartete einzelne Anschlussnamen und meldete deshalb zunächst einen Fehler.

```mermaid
flowchart LR
   H["HPS-Reset"] --> R["Synchronisierter gemeinsamer Reset"]
   B["Board-Reset"] --> R
   R --> O["ROM-Übertragung"]
   R --> F["Dateifenster AFSB / AFGE"]
   R --> A["Verwaltung AFSM"]
```

Der Abgleich verfolgt den gemeinsamen Reset aus der erzeugten Qsys-Oberstruktur bis zu den einzelnen Untermodulen im Avalon-Netz. Jeder der vier Endpunkte besitzt dort einen Übersetzer zwischen Busschnittstellen, einen Slave-Agenten und Puffer für Antworten und Lesedaten. Es genügt nicht, nur den Namen der Reset-Leitung zu akzeptieren; alle betreffenden Komponenten müssen nachweislich an dieselbe Takt- und Reset-Quelle angeschlossen sein.

| Geprüfter Bereich | Ergebnis |
|---|---:|
| Anschlüsse im erzeugten Qsys-Modul | 136 |
| Native AXI-Leitungen | 36 |
| Datenbreite zum DDR-Speicher | 256 Bit |
| Referenzierte Quelldateien im QIP | 119 |

Acht eigene RTL-Dateien sind in der erzeugten Version bytegenau dieselben wie im geprüften Quellstand. Der strukturelle Vergleich wies neun Fehler nach, die wir absichtlich in Kopien des tatsächlichen Ergebnisses einfügten. Achtzehn weitere Fehler in synthetischen Reset-Beispielen und acht in der Dateiliste wurden ebenfalls erkannt.

**Nächster Schritt.** Die Analyse und Synthese übersetzen den Gesamtentwurf in FPGA-Logik. Der separate Prüfbau enthält noch keine tatsächliche 720p- oder Audio-PLL und erzeugt kein freigegebenes Programmierabbild. Danach folgen Fitting, Signallaufzeitprüfung und schließlich die Hardware-Abnahme. Die Qsys-Erzeugung allein beweist weder Taktfrequenz noch sichere Speicher- oder Dateizugriffe.

**Übung.** Warum kann ein logisch korrekt angeschlossener Reset in einer fremden Taktdomäne trotzdem zu Problemen führen? Welchen Vorteil hat es, das Ergebnis eines automatischen Werkzeugschritts zusätzlich durch ein unabhängiges Prüfprogramm zu kontrollieren?

# Entwicklungsnachtrag: SystemVerilog-Dialekte in der Synthese (DOS2aw)

Beim ersten realen Analyse- und Syntheselauf meldete Quartus drei Syntaxfehler an den Modulparameterköpfen des Atlas16 und der ROM-Übertragung. Unsere Simulatoren akzeptierten die Deklaration eines `localparam` im Parameterkopf; der eingestellte SystemVerilog-2005-Modus des Quartus-Parsers akzeptierte sie nicht. Ein erfolgreicher simulierter Test garantiert also noch keine erfolgreiche Synthese.

```systemverilog
// Portable Variante für den verwendeten Parser:
module example #(parameter integer WORDS = 8192) (
    input logic [$clog2(WORDS)-1:0] address
);
    localparam integer ADDRESS_BITS = $clog2(WORDS);
    // interne Logik verwendet ADDRESS_BITS
endmodule
```

```mermaid
flowchart LR
   P["Speichergröße"] --> C["clog2"]
   C --> A["Portbreite"]
   C --> L["Lokale Konstante"]
```

Der konfigurierbare Parameter WORDS beschreibt die Größe des Speichers. `$clog2` berechnet die dafür notwendige Anzahl von Adressbits. Der abgeleitete Wert ist innerhalb des Moduls eine lokale Konstante; anders als ein gewöhnlicher Parameter kann er nicht von einer übergeordneten Instanz überschrieben werden. Wir verschoben die lokalen Konstanten aus dem Parameterkopf in den Modulkörper und gaben die unveränderten Ausdrücke direkt an den betroffenen Portbreiten an.

| ROM-Konfiguration | Speicherwörter | Adressbits inkl. Zählgrenze |
|---|---:|---:|
| Vier Bänke | 57.344 | 16 |
| Acht Bänke | 90.112 | 17 |

Die acht Bänke erfordern mehr Adressbits. Auch der Zähler muss die Anzahl aller geschriebenen Wörter darstellen können, weshalb seine Breite die obere Zählgrenze einschließt. Wir änderten weder die Speicherkarte noch die Taktfolge oder das Protokoll des ROM-Laders.

**Nachweis.** Der korrigierte Quellensatz wurde erneut gegen die 136 tatsächlichen Qsys-Anschlüsse elaboriert. Die vier- und achtbankigen ROM-Übertragungen bestanden unverändert 3.342.944 beziehungsweise 10.863.535 Prüfungen, einschließlich der bisherigen exakten Taktbudgets. Der reale erneute Quartus-Lauf steht noch aus.

**Übung.** Warum ist ein überschreibbarer Parameter für die abgeleitete Adressbreite weniger sicher als eine lokale Konstante? Berechnen Sie die zusätzliche Bitbreite, wenn ein Speicherzähler auch die Zahl 65.536 darstellen muss.

# Entwicklungsnachtrag: Was eine erfolgreiche Synthese aussagt (DOS2ax)

Der zweite Lauf auf Quartus Prime 25.1 Standard lieferte erstmals eine erfolgreiche Analyse und Synthese des Atlas16 mit dem geschützten Dateidienst und der ROM-Übertragung. Der Bericht weist null Fehler auf. Er enthält bereits die vom Synthesewerkzeug geschätzte Verwendung der FPGA-Ressourcen, aber noch nicht deren tatsächliche Anordnung im Chip.

| Ressource | Syntheseergebnis |
|---|---:|
| Geschätzte benötigte ALMs | 14.314 |
| Kombinatorische ALUTs | 20.386 |
| Register insgesamt | 19.278 |
| Blockspeicherbits | 1.924.128 |
| DSP-Blöcke | 2 |

Die Logikmodule eines FPGA bestehen aus konfigurierbaren Wahrheitstabellen, Registern und besonderen Recheneinheiten. Der Fitter bestimmt erst im folgenden Schritt, wie diese Elemente in den tatsächlichen ALMs zusammengefasst und miteinander verbunden werden. Schon jetzt können wir feststellen, dass alle acht ROM-Bänke mit insgesamt 90.112 Wörtern in einem abgeleiteten Blockspeicher untergebracht wurden: 1.441.792 Bits, also etwa drei Viertel der in diesem Prüfentwurf verwendeten Speicherbits.

```mermaid
flowchart LR
   H["HDL-Quellcode"] --> S["Synthese"]
   S --> F["Fitter: Packen + Platzieren"]
   F --> T["TimeQuest: Timing"]
   T --> P["Physische Abnahme"]
```

Der reale Bericht enthält auch 205 Warnungen. Insbesondere 34 Dual-Clock-RAM-Warnungen betreffen unsere zwischengespeicherten Sprites und Rasterzeilen. Darf der FPGA gleichzeitig dieselbe Speicherbank lesen und beschreiben? Unser Eigentumsprotokoll erlaubt dies nicht. Deshalb ergänzten wir die RTL-Testumgebung: Sie prüft an den Taktflanken beider Domänen, ob der Produzent und der Leser jemals gleichzeitig dieselbe Bank besitzen.

**Nachweis.** Bei fünf Taktverhältnissen je Baustein wurden 90.026 Eigentumsprüfungen und 19.650 Funktionsprüfungen durchgeführt. 687 parallele Zugriffe auf unterschiedliche Sprite-Bänke zeigen, dass der Test nicht lediglich alle parallelen Zugriffe unterdrückt. Zwei gezielt veränderte Logikvarianten verletzten die Eigentumsregel und wurden erkannt. Dieser logische Nachweis ersetzt nicht die Prüfung der tatsächlichen synchronisierten Signale und ihrer Laufzeiten im FPGA.

**Übung.** Warum lässt sich die Zahl der ALUTs nicht direkt mit der Zahl der ALMs gleichsetzen? Was könnte geschehen, wenn zwei Taktbereiche ohne eine geregelte Freigabe gleichzeitig auf denselben Speicher zugreifen?

# Entwicklungsnachtrag: 50 MHz sind ein Zeitbudget (TimingFix R1)

Beim ersten erfolgreichen Fitter-Lauf passten 13.800 von 41.910 ALMs (33 Prozent), 265 von 553 RAM-Blöcken (48 Prozent) und zwei DSP-Blöcke in den Cyclone V. Die 172 vorgesehenen Pins stimmten. Der Timingbericht zeigte trotzdem negative Setup-Reserven. Ein funktionierender Entwurf in der Simulation ist noch kein zeitlich funktionierender Entwurf im Chip.

| Betriebsbedingung | Kritischer Datenpfad vor Korrektur | Setup-Reserve |
|---|---:|---:|
| Langsames Modell, −40 °C | RTC, 23,789 ns | −4,074 ns |
| Langsames Modell, +100 °C | ROM-Pin bis Dateiübertragung, 22,538 ns | −3,187 ns |

Bei 50 MHz beträgt die Periodendauer 20 ns. Die Zeit für einen Pfad umfasst nicht bloß die Gatterlaufzeit, sondern auch Leitungen, Taktverschiebung und die Setup-Zeit des Zielregisters. Deshalb ist die negative Reserve nicht genau die Differenz zwischen Datenlaufzeit und 20 ns. Das ausgewiesene Fmax für gleich getaktete Register betrug im kalten Modell 41,54 MHz. Es ersetzt keine Prüfung anderer Taktbereiche.

## Schaltjahre ohne Hardware-Division

Die gregorianische Regel lautet: Ein durch vier teilbares Jahr ist ein Schaltjahr, außer es ist durch hundert teilbar, aber nicht durch vierhundert. Ein allgemeines Modulo kann der Synthesizer in eine lange Kette aus Subtrahierern übersetzen. Uns genügt jedoch ein Teilbarkeitstest. Für durch vier teilbare Jahre gilt mit $q=y/4$: Ein Jahrhundert ist erreicht, wenn $q$ durch 25 teilbar ist. Für das vierhundertste Jahr muss zusätzlich $q$ durch vier teilbar sein.

Die 14 Bits von $q$ lassen sich in zwei Sieben-Bit-Hälften aufteilen. Da 128 bei Division durch 25 den Rest 3 hat, genügt es, die Summe aus der unteren Hälfte und der dreifachen oberen Hälfte auf Teilbarkeit durch 25 zu prüfen. Der Zahlenbereich ist nun 0 bis 508; nur 21 konstante Werte kommen als Vielfache von 25 infrage. Die Schaltung benötigt statt der beiden allgemeinen Modulo-Operationen Addierer, parallele Vergleicher und eine UND-Verknüpfung. Das Registerprotokoll und die Kalenderregeln bleiben unverändert.

```mermaid
flowchart LR
   Y["Jahr (16 Bit)"] --> Q["q = Jahr >> 2"]
   Q --> L["q[6:0]"]
   Q --> H["q[13:7] × 3"]
   L --> A["9-Bit-Summe"]
   H --> A
   A --> T["21 konstante Vielfache"]
   T --> G["Schaltjahrregel"]
   Y --> G
```

## Ein registrierter Beweis statt einer langen Vergleichskette

Der zweite Pfad begann beim gesicherten 256-Bit-SHA-Wert des tatsächlich zurückgelesenen ROMs. Die Gleichheitsprüfung einer fest vorgegebenen ROM-Identität war Bestandteil der kombinatorischen Kette bis zu den Datenpfaden der CPU und der Dateiübertragung. Wir verschieben diese Prüfung an den Zeitpunkt, zu dem der SHA-Wert ohnehin in einem Register gespeichert wird. Ein weiteres Flipflop speichert den Wahrheitswert dieses Vergleichs. Wenn der SHA-Wert verworfen wird, wird auch das Beweisbit im gleichen Takt gelöscht. Die Sicherheitsbedingungen für Fehler, Freigabe und Besitzerwechsel bleiben unverändert und wirken weiterhin unmittelbar. Eine vom HPS angebotene Prüfsumme kann das Beweisbit nicht setzen.

```mermaid
flowchart LR
   H["SHA aus tatsächlichem ROM"] --> D["Digest-Register"]
   H --> C["Vergleich mit festem ROM-Pin"]
   C --> R["Beweisbit-Register"]
   R --> A["Autorität: dynamische Bedingungen"]
   E["Fehler / Lease / Status"] --> A
   A --> U["CPU und Dateidienste"]
```

**Nachweis.** Der neue Kalender bestand 165.886 Prüfungen einschließlich sämtlicher 65.536 binärer Jahreswerte des Schaltjahrtests. Die unveränderten ATO1/ATO2-Protokollbudgets bestanden 3.342.944 beziehungsweise 10.863.535 RTL-Prüfungen mit identischen Zykluszahlen. Die Integration auf dem simulierten Gesamtentwurf führte für die richtige und eine abweichende, in sich konsistente ROM-Datei jeweils 180.228 typisierte Transaktionen aus; nur die richtige ROM-Datei durfte tatsächlich CPU-Befehle ausführen. Die erneute Quartus-Timingprüfung bei 50 MHz steht noch aus. Es werden keine Timing-Ausnahmen hinzugefügt, und weder die unvollständigen I/O-Zeitbedingungen noch die offene physische Abnahme werden durch diese Tests aufgehoben.

**Übung.** Warum dürfen wir ein einmal gültiges Beweisbit nicht dauerhaft gespeichert lassen? Berechnen Sie die Periodendauer bei 25 MHz und erklären Sie, warum eine Taktabsenkung zwar Timing-Reserven schaffen kann, aber nicht unsere bevorzugte Lösung ist.

# Entwicklungsnachtrag: Die Prüfsumme eines lebenden Dokuments (DOS2ay)

Ein Text im Editor ändert sich während der Arbeit. Eine zuvor ausgerechnete SHA-256-Prüfsumme ist deshalb für den nächsten Speichervorgang nicht automatisch korrekt. Man könnte versuchen, die Prüfsumme einfach wegzulassen. Damit ginge aber eine wichtige Möglichkeit verloren, eine fehlerhaft übertragene Datei zu erkennen. Stattdessen erfassen wir die zu speichernden Bytes in einem abgegrenzten, unveränderlichen Zwischenspeicher.

Ein experimenteller Baustein in C für den HPS legt eine Kopie der Nutzdaten an. Anfügen ist nur fortlaufend erlaubt; maximal 512 Bytes je Übertragung und 4 MiB je Dokument. Die Bytes werden nach Abschluss der Erfassung versiegelt: Der HPS bildet die SHA-256-Prüfsumme und gibt anschließend nur noch Kopien derselben erfassten Bytes aus. Der Zeiger auf den internen Speicher wird nicht herausgegeben.

```mermaid
flowchart LR
   E["Dokumentversion (festhalten)"] --> C["HPS: begrenzte Kopie"]
   C --> S["Versiegeln + SHA-256"]
   S --> B["BEGIN: Länge + Prüfsumme"]
   S --> K["CHUNK: Kopie derselben Bytes"]
   B --> R["FWR: unabhängige Prüfung"]
   K --> R
   R --> F["COMMIT / Status"]
```

Der Zwischenstand gehört jeweils genau einem bestätigten Besitzer, einer gültigen Sitzung und der beobachteten Dateisystemgeneration. Sobald eine dieser Bedingungen nicht mehr zutrifft, wird der Zwischenstand endgültig verworfen. Ein Prüfwert ist dabei keine Zugriffsberechtigung. Der bisherige Dateidienst überprüft die übertragenen Daten vor dem eigentlichen Speichern weiterhin unabhängig.

| Größe des Dokuments | Erfassung in 512-Byte-Blöcken | Private Nutzdaten |
|---|---:|---:|
| 0 Bytes | 0 | 0 Bytes |
| 515 Bytes | 2 | 515 Bytes |
| 4 MiB | 8.192 | 4 MiB |

Der neue Referenzbaustein wurde auf dem PC und unter QEMU für Cortex-A9 getestet. In 16.450 gezählten Prüfungen wurden unter anderem vier MiB kopiert, versiegelt und vollständig zurückgelesen; die SHA-256-Werte stimmten mit einer unabhängigen Python-Berechnung überein. Ein 515-Byte-Dokument wurde über den vorhandenen FWR-Dateidienst tatsächlich in ein synthetisches Dateisystemabbild geschrieben. Elf gezielte fehlerhafte C-Varianten wurden von den Tests erkannt. Auch Fehler bei Speicherbeschaffung oder Prüfsummenberechnung hinterlassen keinen wiederverwendbaren Zwischenstand.

Noch fehlt die Anbindung an eine auf Atlas16 tatsächlich eingefrorene Dokumentversion. Ohne eine Versionssperre könnte eine Kopie einzelner Abschnitte während einer gleichzeitigen Änderung zwar eine korrekte Prüfsumme, aber eine Mischung verschiedener Dokumentversionen enthalten. Ein erfolgreicher isolierter Test belegt deshalb noch nicht die Speichermöglichkeit von AtlasWriter auf echter Hardware. Die zusätzliche Kopie im HPS hat außerdem einen Speicher- und Zeitpreis; erst anhand der gemessenen Übertragungszeiten entscheiden wir, ob sich eine FPGA-Beschleunigung für diesen konkreten Arbeitsweg lohnt.

**Übung.** Warum genügt es nicht, nur die Prüfsumme zu speichern, wenn der editierbare Text danach unverändert angenommen wird? Welche zwei Sicherungen verhindern, dass der falsche Besitzer oder eine alte Dateisystemgeneration den versiegelten Zwischenstand erneut nutzt?

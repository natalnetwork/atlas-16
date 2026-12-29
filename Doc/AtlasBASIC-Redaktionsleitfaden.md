# Atlas BASIC: redaktionelle Leitlinien

Zielgruppe: Menschen ohne Programmierkenntnisse. Das GFA-BASIC-3.0-Interpreter-Handbuch (GFA Systemtechnik GmbH, Mai 1988, 1. Auflage) ist ein historisches Vorbild für die didaktische Reihenfolge und die Gliederung verwandter Systemdienste; keine Übernahme fremder Formulierungen, Programme, Diagramme oder APIs.

## Jede neue Lektion
- Ein konkretes Alltagsproblem und der dafür nötige Begriff. Keine Definition ohne Anwendung.
- Kurzes, vollständiges, abtippbares Atlas-Programm; erwartete Ausgabe und genaue Startanleitung.
- Erklärung Zeile für Zeile, anschließend ein kleiner Änderungsversuch und eine Lösung.
- Vorhandene Kenntnisse wiederverwenden. Eine durchgängige Werkstatt-App verknüpft Textdarstellung, GUI, Dateisuche, Menüs und Dialoge erst dann, wenn die jeweiligen Dienste freigegeben sind.
- Bei Systemnähe: vom Sprachaufruf über den ABI-Dienst ins ROM, von dort ggf. bis zur CPU, zum Speicher oder Gerät. Datenformat, Parametergrenzen, Fehlerbehandlung und Kosten erläutern. Diagramme und echte Screenshots verwenden.

## Jede neue Sprach- und Systemreferenz
**Aufgabe – Syntax – Parameter (Typ, Einheit, Wertebereich) – Ergebnis – Fehlerfälle – Beispiel – Versuch – Unter der Haube – Profil und Version.**
Bei Systembibliotheken zusätzlich Service-ID nach offizieller Vergabe, Besitz- und Lebensdauerregeln, Ressourcenbegrenzung sowie Auswirkung auf Text- und Grafikmodus. Referenz nach Aufgaben gruppieren, Stichwortregister aktuell halten.

## Freigabe und Quellen
Ein ausführbares Beispiel muss aus dem gedruckten Listing reproduzierbar sein und den dokumentierten Ausführungspfad prüfen. Konsoleninterpreter, App-Crosscompiler und ATX2 getrennt kennzeichnen; Emulator/RTL und physische FPGA-Abnahme getrennt ausweisen. Entwürfe dürfen ausschließlich als Entwürfe erscheinen. Die kumulativen historischen Implementierungskapitel bleiben erhalten.

Die technische Zielarchitektur wird in [AtlasOS-Systembibliotheken](../Spec/atlas_os_gem_libraries_design_v1.md) beschrieben. Beim Ausbau von BASIC und C ist dieser sprachneutrale Vertrag maßgeblich; die konkrete Implementierung und Service-ID werden separat spezifiziert.

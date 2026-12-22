<p align="center"><img src="docs/images/icon.png" width="128" alt="AudioIQ-Symbol"></p>

<h1 align="center">AudioIQ</h1>

<p align="center"><b>Audio-Ausgabe und -Eingabe am Mac mit einem Klick wechseln.</b><br>
Ein kleiner schwebender Punkt auf dem Schreibtisch, ein Klick, Gerät gewählt.</p>

<p align="center">
  <a href="https://github.com/marcokister/AudioIQ/releases/latest/download/AudioIQ.dmg"><b>⬇︎ AudioIQ herunterladen (DMG)</b></a> ·
  <a href="https://www.marcokister.de/AudioIQ/">Webseite</a> ·
  <a href="https://github.com/marcokister/AudioIQ/releases">Alle Versionen</a>
</p>

<p align="center"><img src="docs/images/hero.png" alt="AudioIQ: schwebender Punkt und aufgeklapptes Auswahlfenster" width="800"></p>

## Funktionen

- **Schwebender Punkt** (40 px) über allen Fenstern, auf allen Schreibtischen und über Vollbild-Apps. Klicken öffnet das Auswahlfenster, Ziehen verschiebt ihn, Rechtsklick zeigt ein Schnellmenü.
- **Kompaktes Auswahlfenster** für Ausgabe- und Eingabegerät. Klick auf den Punkt in der Kopfzeile oder `Esc` klappt es wieder zu, an der Kopfzeile lässt es sich verschieben.
- **Save / Reset:** Save merkt sich das aktuelle Ausgabe- und Eingabegerät. Werden diese Geräte wieder verbunden (Einstecken, Neustart), stellt AudioIQ sie automatisch ein. Reset vergisst sie.
- **Transparenz-Schieber** für das Auswahlfenster.
- **Autostart** per Schalter („Beim Anmelden starten“).
- **Menüleisten-Symbol** mit denselben Geräten und allen Einstellungen.
- **Merkt sich die Position pro Bildschirm.** Wird ein externer Monitor abgeschaltet, wartet der Punkt an der gleichen Ecke des anderen Bildschirms und kehrt zurück, sobald der Monitor wieder da ist.
- **Keine spürbare Last:** im Leerlauf 0 % CPU und rund 24 MB Speicher. AudioIQ reagiert nur auf Meldungen von macOS (CoreAudio), es fragt nichts regelmäßig ab.

## Installation

1. [AudioIQ.dmg herunterladen](https://github.com/marcokister/AudioIQ/releases/latest/download/AudioIQ.dmg) und öffnen.
2. **AudioIQ** in den Ordner **Programme** ziehen und starten.

### Beim ersten Start (einmalig)

AudioIQ ist kostenlos und nicht bei Apple registriert (kein kostenpflichtiges Entwicklerkonto). macOS zeigt deshalb beim ersten Start „Apple konnte nicht überprüfen …“.

1. Die Meldung mit **Fertig** schließen.
2. **Systemeinstellungen › Datenschutz & Sicherheit** öffnen und nach unten zum Abschnitt **Sicherheit** scrollen.
3. Bei „AudioIQ wurde blockiert …“ auf **Dennoch öffnen** klicken und mit Passwort oder Touch ID bestätigen.

Seit macOS 15 funktioniert „Rechtsklick › Öffnen“ dafür nicht mehr. Alternativ im Terminal:

```bash
xattr -dr com.apple.quarantine /Applications/AudioIQ.app
```

**Voraussetzungen:** macOS 13 (Ventura) oder neuer, Apple Silicon oder Intel.

## Linux Mint

Eine eigene Version für Linux Mint (Cinnamon, PipeWire/PulseAudio) liegt im Ordner [`linux/`](linux/), installierbar als `.deb`-Paket. Beschreibung und Installation: [linux/README.md](linux/README.md).

## Selbst bauen

Es genügen die Xcode Command Line Tools, Xcode selbst ist nicht nötig.

```bash
xcode-select --install
./build.sh
```

Ergebnis in `build/`: `AudioIQ.app` (Universal Binary, ad-hoc signiert), `AudioIQ-<Version>.dmg` und `AudioIQ-<Version>.zip`.

| Datei | Inhalt |
|---|---|
| `Sources/AudioDevices.swift` | CoreAudio: Geräte auflisten, Standardgeräte lesen/setzen, Änderungen beobachten |
| `Sources/AudioModel.swift` | Zustand für die Oberfläche, Save/Reset und automatisches Wiederherstellen |
| `Sources/PanelView.swift` | SwiftUI-Oberfläche von Punkt und Auswahlfenster |
| `Sources/Windows.swift` | Schwebende Fenster, Klick-vs.-Ziehen-Logik |
| `Sources/Placement.swift` | Position pro Bildschirm |
| `Sources/LoginItem.swift` | Autostart über `SMAppService` |
| `Sources/AppDelegate.swift` | Fenstersteuerung, Menüleiste |
| `Sources/TestDriver.swift` | Nur für automatisierte Tests (aktiv nur mit `AUDIOIQ_TEST_DRIVER`) |
| `Tools/` | Test- und Hilfsprogramme (CoreAudio-CLI, Positions-Test, Symbol- und Screenshot-Erzeugung) |
| `docs/` | Webseite (GitHub Pages) |

Hinweis: Mit nur den Command Line Tools stehen keine SwiftUI-Makros (`@State`) zur Verfügung, daher hält die App ihren Zustand über `ObservableObject`. Mit `AUDIOIQ_DEMO=1` zeigt die App Beispielgeräte statt der echten (für Screenshots).

## English

AudioIQ is a tiny macOS menu bar and floating-dot app to switch the audio output and input device in one click. Download the [DMG](https://github.com/marcokister/AudioIQ/releases/latest/download/AudioIQ.dmg), move AudioIQ to Applications and, on first launch, allow it under *System Settings › Privacy & Security › Open Anyway* (the app is free and not notarized). Requires macOS 13 or later, Apple Silicon or Intel.

## Lizenz

[MIT](LICENSE) © 2026 Marco Kister

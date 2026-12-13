# AudioIQ

Kleine macOS-App, um Audio-Ausgabe und -Eingabe blitzschnell zu wechseln.

- Ein 40 px großer runder Punkt schwebt über allen Fenstern (alle Spaces, auch über Vollbild-Apps).
  Klicken öffnet das kompakte Auswahlfenster, Ziehen verschiebt den Punkt, Rechtsklick zeigt ein Schnellmenü.
- Im Auswahlfenster Ausgabe- und Eingabegerät per Klick wählen. Klick auf den Punkt in der Kopfzeile oder Esc klappt zu,
  Ziehen an der Kopfzeile verschiebt das Fenster (der Punkt wandert mit). Ganz unten regelt ein Schieber
  die Transparenz des Fensters (wird gespeichert), darunter schaltet ein Schalter den Autostart ein/aus.
- **Save** merkt sich Ausgabe- und Eingabegerät; tauchen sie wieder auf (Einstecken, Start), setzt AudioIQ sie
  automatisch (ereignisgesteuert über CoreAudio-Listener, kein Polling). **Reset** vergisst sie.
- Zusätzlich ein Symbol in der Menüleiste: Geräte, Punkt ein-/ausblenden, Beim Anmelden starten,
  Position zurücksetzen, Beenden.
- Positionen werden gespeichert. Liegt eine gespeicherte Position nicht mehr auf einem Bildschirm
  (z. B. externer Monitor abgesteckt), wird der Punkt automatisch zurückgeholt.
- Reagiert live auf neue/entfernte Geräte und auf Änderungen in den Systemeinstellungen.

Voraussetzung: macOS 13 oder neuer, Apple Silicon oder Intel (Universal Binary).

## Bauen

Es reichen die Command Line Tools (`xcode-select --install`), Xcode ist nicht nötig.

```bash
./build.sh
```

Ergebnis in `build/`: `AudioIQ.app`, `AudioIQ-<version>.dmg` (mit Verknüpfung zu „Programme“ und
Anleitung) und `AudioIQ-<version>.zip`. Die App wird ad-hoc signiert (kein Apple-Developer-Konto).
Empfänger müssen sie beim ersten Start einmal über *Systemeinstellungen > Datenschutz & Sicherheit >
Dennoch öffnen* freigeben, siehe `Bitte zuerst lesen.txt`.

## Aufbau

| Datei | Inhalt |
|---|---|
| `Sources/AudioDevices.swift` | CoreAudio: Geräte auflisten, Standardgeräte lesen/setzen, Änderungen beobachten |
| `Sources/AudioModel.swift` | Beobachtbarer Zustand für die Oberfläche |
| `Sources/PanelView.swift` | SwiftUI-Oberfläche des Auswahlfensters und des Punktes |
| `Sources/Windows.swift` | Schwebende Fenster (Punkt, Panel), Klick-vs.-Ziehen-Logik |
| `Sources/AppDelegate.swift` | Fenstersteuerung, Positionen, Menüleiste, Autostart |
| `Sources/TestDriver.swift` | Nur für automatisierte Tests (aktiv nur mit `AUDIOIQ_TEST_DRIVER`) |
| `Tools/devtest` | CLI zum Testen der CoreAudio-Logik |
| `Tools/make_icon` | Erzeugt das App-Symbol |

Hinweis: Mit nur den Command Line Tools stehen keine SwiftUI-Makros (`@State`) zur Verfügung,
daher wird Zustand über `ObservableObject` gehalten.

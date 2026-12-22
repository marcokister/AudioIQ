# AudioIQ für Linux Mint

Audio-Ausgabe und -Eingabe unter Linux Mint mit einem Klick wechseln. Eigenständige Version neben der Mac-App: gleiche Bedienung, eigener Code (Python und GTK statt Swift).

## Funktionen

- **Schwebender Punkt** (40 px) über allen Fenstern und auf allen Arbeitsflächen. Klicken öffnet das Auswahlfenster, Ziehen verschiebt ihn, Rechtsklick zeigt ein Schnellmenü.
- **Kompaktes Auswahlfenster** für Ausgabe- und Eingabegerät. Klick auf den Punkt in der Kopfzeile oder `Esc` klappt es wieder zu, an der Kopfzeile lässt es sich verschieben.
- **Save / Reset:** Save merkt sich das aktuelle Ausgabe- und Eingabegerät. Werden diese Geräte wieder verbunden (Einstecken, Bluetooth, Neustart), stellt AudioIQ sie automatisch ein. Reset vergisst sie. Wählst du bei gespeichertem Profil über AudioIQ ein anderes Gerät, erscheint **Set**: ein Klick stellt die gemerkten Geräte wieder ein.
- **Transparenz-Schieber** für das Auswahlfenster.
- **Autostart** per Schalter („Beim Anmelden starten“), erscheint auch unter *Systemeinstellungen › Startprogramme*.
- **Tray-Symbol** in der Leiste mit denselben Geräten und allen Einstellungen.
- **Merkt sich die Position pro Bildschirm.** Wird ein externer Monitor abgeschaltet, wartet der Punkt an der gleichen Ecke des anderen Bildschirms und kehrt zurück, sobald der Monitor wieder da ist.
- **Keine spürbare Last:** AudioIQ reagiert nur auf Meldungen des Audioservers (`pactl subscribe`), es fragt nichts regelmäßig ab. Im Leerlauf 0 % CPU.

Funktioniert mit PipeWire (Standard ab Linux Mint 22) und PulseAudio (Linux Mint 21).

## Installation

1. `audioiq_<Version>_all.deb` herunterladen.
2. Doppelklick auf die Datei und **Paket installieren** wählen (oder im Terminal: `sudo apt install ./audioiq_*_all.deb`).
3. AudioIQ im Startmenü unter **Multimedia** starten.

Fehlende Pakete (alle aus den Mint-Quellen) installiert die Paketverwaltung automatisch mit.

**Entfernen:** `sudo apt remove audioiq`. Die Einstellungen liegen in `~/.config/audioiq/`.

## Unterschiede zur Mac-Version

- Linux Mint (Cinnamon) läuft standardmäßig unter X11, dort funktioniert alles. In einer Wayland-Sitzung läuft AudioIQ über XWayland; „immer im Vordergrund“ und die gemerkte Position hängen dann vom Fenstermanager ab.
- Über Spielen und Videos im Vollbild kann der Punkt je nach Programm verdeckt sein.
- Das Auswahlfenster nutzt die Farben des aktuellen Mint-Themes (hell oder dunkel) statt des Mac-Glaseffekts.

## Selbst bauen und starten

```bash
# direkt aus dem Quellordner starten
./audioiq-run

# Tests (brauchen weder Bildschirm noch Audioserver)
python3 -m unittest discover -s tests

# Debian-Paket bauen: build/audioiq_<Version>_all.deb
./build-deb.sh
```

Mit `AUDIOIQ_DEMO=1` zeigt die App Beispielgeräte statt der echten (für Screenshots).

| Datei | Inhalt |
|---|---|
| `audioiq/audio.py` | `pactl`: Geräte auflisten, Standardgeräte lesen/setzen, Änderungen beobachten |
| `audioiq/model.py` | Zustand für die Oberfläche, Save/Reset und automatisches Wiederherstellen |
| `audioiq/app.py` | Punkt, Auswahlfenster, Tray-Symbol und Menü (GTK 3) |
| `audioiq/placement.py` | Position pro Bildschirm |
| `audioiq/autostart.py` | Autostart über `~/.config/autostart` |
| `audioiq/dot.py` | Zeichnet den Punkt (auch die Symbole in `data/icons`) |
| `build-deb.sh` | Baut das `.deb`-Paket |

## English

AudioIQ for Linux Mint: switch the audio output and input device in one click from a floating dot or the tray icon. Install the `.deb` by double-clicking it (or `sudo apt install ./audioiq_*_all.deb`). Works with PipeWire and PulseAudio, uses 0 % CPU when idle (event-driven via `pactl subscribe`). Best on Cinnamon under X11.

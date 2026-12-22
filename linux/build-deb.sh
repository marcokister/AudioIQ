#!/bin/sh
# Baut das Debian-Paket für Linux Mint (und Ubuntu/Debian): build/audioiq_<Version>_all.deb
set -eu
cd "$(dirname "$0")"
VERSION=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' audioiq/__init__.py)
ROOT=build/deb
rm -rf "$ROOT"
mkdir -p "$ROOT/DEBIAN" "$ROOT/usr/bin" "$ROOT/usr/share/audioiq/audioiq" "$ROOT/usr/share/audioiq/data/icons" \
         "$ROOT/usr/share/applications" "$ROOT/usr/share/doc/audioiq"

install -m 644 audioiq/*.py "$ROOT/usr/share/audioiq/audioiq/"
install -m 644 data/icons/*.png "$ROOT/usr/share/audioiq/data/icons/"
install -m 644 data/audioiq.desktop "$ROOT/usr/share/applications/"
for s in 16 22 24 32 48 64 128 256 512; do
    mkdir -p "$ROOT/usr/share/icons/hicolor/${s}x${s}/apps"
    install -m 644 "data/icons/$s.png" "$ROOT/usr/share/icons/hicolor/${s}x${s}/apps/audioiq.png"
done
cat > "$ROOT/usr/bin/audioiq" <<'SH'
#!/bin/sh
export PYTHONPATH=/usr/share/audioiq${PYTHONPATH:+:$PYTHONPATH}
exec /usr/bin/python3 -m audioiq "$@"
SH
chmod 755 "$ROOT/usr/bin/audioiq"
install -m 644 ../LICENSE "$ROOT/usr/share/doc/audioiq/copyright"

SIZE=$(du -sk "$ROOT/usr" | cut -f1)
cat > "$ROOT/DEBIAN/control" <<CTRL
Package: audioiq
Version: $VERSION
Section: sound
Priority: optional
Architecture: all
Depends: python3 (>= 3.8), python3-gi, python3-gi-cairo, gir1.2-gtk-3.0, pulseaudio-utils
Recommends: gir1.2-xapp-1.0 | gir1.2-ayatanaappindicator3-0.1
Installed-Size: $SIZE
Maintainer: Marco Kister <hallo@marco-itech.de>
Homepage: https://www.marcokister.de/AudioIQ/
Description: Audio-Ausgabe und -Eingabe mit einem Klick wechseln
 Ein kleiner schwebender Punkt auf dem Schreibtisch und ein Tray-Symbol:
 ein Klick, Ausgabe- und Eingabegerät gewählt. Merkt sich bevorzugte
 Geräte und stellt sie automatisch wieder ein. Funktioniert mit PipeWire
 und PulseAudio, im Leerlauf ohne CPU-Last.
CTRL
cat > "$ROOT/DEBIAN/postinst" <<'SH'
#!/bin/sh
set -e
if [ "$1" = configure ]; then
    command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -f /usr/share/icons/hicolor || true
    command -v update-desktop-database >/dev/null && update-desktop-database -q /usr/share/applications || true
fi
SH
cp "$ROOT/DEBIAN/postinst" "$ROOT/DEBIAN/postrm"
sed -i 's/if \[ "$1" = configure \]; then/if [ "$1" = remove ] || [ "$1" = purge ]; then/' "$ROOT/DEBIAN/postrm"
chmod 755 "$ROOT/DEBIAN/postinst" "$ROOT/DEBIAN/postrm"

dpkg-deb --root-owner-group -Zxz --build "$ROOT" "build/audioiq_${VERSION}_all.deb" >/dev/null
echo "build/audioiq_${VERSION}_all.deb"

import AppKit

// Prüft die Umrechnung "abgelegte Position <-> Platzierung relativ zum Bildschirm".
// Bildschirme wie bei Marco: Ultrawide 5120x1440 (Menüleiste 25 px), MacBook 1512x982.
let size: CGFloat = 40
let ultra = NSRect(x: 0, y: 0, width: 5120, height: 1415)
let macbook = NSRect(x: 0, y: 0, width: 1512, height: 949)
let ultraLeftOfMac = NSRect(x: -5120, y: 300, width: 5120, height: 1415) // MacBook ist Hauptbildschirm
var failures = 0
func check(_ name: String, _ a: NSPoint, _ b: NSPoint) {
    let ok = abs(a.x - b.x) < 0.5 && abs(a.y - b.y) < 0.5
    if !ok { failures += 1 }
    print(ok ? "OK  " : "FAIL", name, a, b)
}
// Rechts oben unter der Menüleiste auf dem Ultrawide abgelegt
let dropped = NSPoint(x: 5060, y: 1355)
let p = PlacementStore.placement(for: dropped, in: ultra, display: "U", size: size)
check("gleicher Bildschirm", PlacementStore.point(for: p, in: ultra, size: size), dropped)
check("Ultrawide jetzt links vom MacBook", PlacementStore.point(for: p, in: ultraLeftOfMac, size: size),
      NSPoint(x: -60, y: 1655))
check("übertragen aufs MacBook: gleiche Ecke", PlacementStore.point(for: p, in: macbook, size: size),
      NSPoint(x: 1452, y: 889))
// Links unten
let p2 = PlacementStore.placement(for: NSPoint(x: 30, y: 50), in: ultra, display: "U", size: size)
check("links unten aufs MacBook", PlacementStore.point(for: p2, in: macbook, size: size), NSPoint(x: 30, y: 50))
print(failures == 0 ? "ALLE TESTS OK" : "\(failures) FEHLER")
exit(failures == 0 ? 0 : 1)

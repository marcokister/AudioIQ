import AppKit

// Zeichnet das App-Symbol (1024x1024 PNG). Aufruf: make_icon <ausgabe.png>
let size: CGFloat = 1024
let image = NSImage(size: NSSize(width: size, height: size))
image.lockFocus()
let inset: CGFloat = 100
let rect = NSRect(x: inset, y: inset, width: size - 2 * inset, height: size - 2 * inset)
let bg = NSBezierPath(roundedRect: rect, xRadius: 185, yRadius: 185)
NSGradient(colors: [NSColor(calibratedRed: 0.20, green: 0.45, blue: 1.0, alpha: 1),
                    NSColor(calibratedRed: 0.45, green: 0.25, blue: 0.90, alpha: 1)])!.draw(in: bg, angle: -60)
// Großer Punkt
let dotRect = NSRect(x: size / 2 - 230, y: size / 2 - 230, width: 460, height: 460)
NSColor.white.withAlphaComponent(0.95).setFill()
NSBezierPath(ovalIn: dotRect).fill()
// Lautsprecher-Symbol
if let symbol = NSImage(systemSymbolName: "speaker.wave.2.fill", accessibilityDescription: nil)?
    .withSymbolConfiguration(.init(pointSize: 220, weight: .bold)) {
    let tinted = NSImage(size: symbol.size, flipped: false) { r in
        symbol.draw(in: r)
        NSColor(calibratedRed: 0.30, green: 0.35, blue: 0.95, alpha: 1).set()
        r.fill(using: .sourceAtop)
        return true
    }
    let s = tinted.size
    tinted.draw(in: NSRect(x: size / 2 - s.width / 2 + 10, y: size / 2 - s.height / 2, width: s.width, height: s.height))
}
image.unlockFocus()
let rep = NSBitmapImageRep(data: image.tiffRepresentation!)!
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[1]))

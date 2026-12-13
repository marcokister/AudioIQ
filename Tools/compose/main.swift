import AppKit

// Baut das Titelbild für Webseite/README aus Panel- und Punkt-Screenshot.
// compose <panel.png> <dot.png> <ausgabe.png>
let a = CommandLine.arguments
let panel = NSImage(contentsOfFile: a[1])!, dot = NSImage(contentsOfFile: a[2])!
let W: CGFloat = 1600, H: CGFloat = 1000
let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(W), pixelsHigh: Int(H), bitsPerSample: 8,
                           samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB,
                           bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
NSGradient(colors: [NSColor(calibratedRed: 0.05, green: 0.07, blue: 0.17, alpha: 1),
                    NSColor(calibratedRed: 0.18, green: 0.09, blue: 0.36, alpha: 1)])!
    .draw(in: NSRect(x: 0, y: 0, width: W, height: H), angle: -35)
// Leichter Lichtschein
NSGradient(colors: [NSColor(calibratedRed: 0.2, green: 0.8, blue: 1, alpha: 0.18), .clear])!
    .draw(fromCenter: NSPoint(x: 1050, y: 560), radius: 0, toCenter: NSPoint(x: 1050, y: 560), radius: 650, options: [])

func drawShadowed(_ img: NSImage, in rect: NSRect, blur: CGFloat) {
    NSGraphicsContext.saveGraphicsState()
    let s = NSShadow(); s.shadowBlurRadius = blur; s.shadowOffset = NSSize(width: 0, height: -blur / 3)
    s.shadowColor = NSColor.black.withAlphaComponent(0.55); s.set()
    img.draw(in: rect)
    NSGraphicsContext.restoreGraphicsState()
}
// Panel (Screenshot ist 2x: 520 px breit) in 1,1-facher Größe der Pixel
let pw: CGFloat = 520 * 1.1, ph = pw * panel.size.height / panel.size.width
drawShadowed(panel, in: NSRect(x: 900, y: (H - ph) / 2, width: pw, height: ph), blur: 40)
// Punkt groß, mit Beschriftung
let ds: CGFloat = 160
drawShadowed(dot, in: NSRect(x: 330, y: H / 2 - ds / 2 + 40, width: ds, height: ds), blur: 30)
let para = NSMutableParagraphStyle(); para.alignment = .center
func text(_ s: String, _ size: CGFloat, _ y: CGFloat, _ alpha: CGFloat, weight: NSFont.Weight) {
    s.draw(in: NSRect(x: 110, y: y, width: 600, height: size * 1.5),
           withAttributes: [.font: NSFont.systemFont(ofSize: size, weight: weight),
                            .foregroundColor: NSColor.white.withAlphaComponent(alpha), .paragraphStyle: para])
}
text("AudioIQ", 64, 290, 1, weight: .bold)
text("Audio-Aus- und -Eingabe mit einem Klick", 28, 240, 0.75, weight: .regular)
// Pfeil vom Punkt zum Panel
let arrow = NSBezierPath(); arrow.move(to: NSPoint(x: 530, y: H / 2 + 40)); arrow.curve(to: NSPoint(x: 860, y: H / 2 + 120),
    controlPoint1: NSPoint(x: 640, y: H / 2 + 160), controlPoint2: NSPoint(x: 760, y: H / 2 + 170))
arrow.lineWidth = 4; arrow.setLineDash([10, 10], count: 2, phase: 0)
NSColor.white.withAlphaComponent(0.35).setStroke(); arrow.stroke()
NSGraphicsContext.current = nil
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[3]))

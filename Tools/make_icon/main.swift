import AppKit

// Zeichnet das App-Symbol (1024x1024 PNG) im Stil des schwebenden Punktes.
// Aufruf: make_icon <ausgabe.png>
let size: CGFloat = 1024
let cyan = NSColor(calibratedRed: 0.20, green: 0.85, blue: 1.00, alpha: 1)
let blue = NSColor(calibratedRed: 0.25, green: 0.45, blue: 1.00, alpha: 1)
let violet = NSColor(calibratedRed: 0.62, green: 0.32, blue: 1.00, alpha: 1)
let pink = NSColor(calibratedRed: 1.00, green: 0.35, blue: 0.70, alpha: 1)

let image = NSImage(size: NSSize(width: size, height: size))
image.lockFocus()
// Dunkler, abgerundeter Hintergrund
let bgRect = NSRect(x: 100, y: 100, width: 824, height: 824)
NSGradient(colors: [NSColor(calibratedRed: 0.13, green: 0.15, blue: 0.28, alpha: 1),
                    NSColor(calibratedRed: 0.03, green: 0.04, blue: 0.09, alpha: 1)])!
    .draw(in: NSBezierPath(roundedRect: bgRect, xRadius: 185, yRadius: 185), angle: -90)
// Farbverlaufs-Ring
let ringRect = NSRect(x: 232, y: 232, width: 560, height: 560)
let ring = NSBezierPath(ovalIn: ringRect)
ring.append(NSBezierPath(ovalIn: ringRect.insetBy(dx: 48, dy: 48)).reversed)
NSGradient(colors: [cyan, blue, violet, pink])!.draw(in: ring, angle: -45)
// Wellenform-Balken
let heights: [CGFloat] = [0.25, 0.55, 0.85, 1.0, 0.7, 0.9, 0.5, 0.3]
let barW: CGFloat = 30, gap: CGFloat = 18, maxH: CGFloat = 300
let total = CGFloat(heights.count) * barW + CGFloat(heights.count - 1) * gap
let bars = NSBezierPath()
for (i, h) in heights.enumerated() {
    let height = maxH * h
    bars.append(NSBezierPath(roundedRect: NSRect(x: size / 2 - total / 2 + CGFloat(i) * (barW + gap),
                                                y: size / 2 - height / 2, width: barW, height: height),
                             xRadius: barW / 2, yRadius: barW / 2))
}
NSGradient(colors: [cyan, violet, pink])!.draw(in: bars, angle: 0)
image.unlockFocus()
let rep = NSBitmapImageRep(data: image.tiffRepresentation!)!
try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: CommandLine.arguments[1]))

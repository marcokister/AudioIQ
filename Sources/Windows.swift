import AppKit
import SwiftUI

/// Verfolgt einen Mausklick: Bewegt sich die Maus mehr als ein paar Pixel, wird das Fenster
/// verschoben (`onMoved`), sonst gilt es als Klick (`onClick` mit Klickposition im Fenster).
func trackClickOrDrag(in window: NSWindow, event: NSEvent,
                      onMoved: () -> Void, onClick: (NSPoint) -> Void) {
    // Echte Mausereignisse: globale Mausposition. Synthetische Ereignisse des Testtreibers
    // tragen ihre Bildschirmposition selbst (Fenster = nil).
    let startMouse = TestDriver.isActive ? window.convertPoint(toScreen: event.locationInWindow) : NSEvent.mouseLocation
    let startOrigin = window.frame.origin
    let clickPoint = event.locationInWindow
    var dragging = false
    while let next = window.nextEvent(matching: [.leftMouseDragged, .leftMouseUp]) {
        if next.type == .leftMouseUp { break }
        let now = (TestDriver.isActive && next.window == nil) ? next.locationInWindow : NSEvent.mouseLocation
        let dx = now.x - startMouse.x, dy = now.y - startMouse.y
        if !dragging && hypot(dx, dy) > 3 { dragging = true }
        if dragging { window.setFrameOrigin(NSPoint(x: startOrigin.x + dx, y: startOrigin.y + dy)) }
    }
    if dragging { onMoved() } else { onClick(clickPoint) }
}

/// Gemeinsame Grundeinstellungen: schwebt über allen Fenstern, auf allen Spaces,
/// auch über Vollbild-Apps, und stiehlt anderen Apps nicht den Fokus.
class FloatingPanel: NSPanel {
    init(size: NSSize) {
        super.init(contentRect: NSRect(origin: .zero, size: size),
                   styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        level = .floating
        collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .ignoresCycle]
        hidesOnDeactivate = false
        isOpaque = false
        backgroundColor = .clear
        hasShadow = true
        isReleasedWhenClosed = false
        isMovable = false // Verschieben machen wir selbst (Klick vs. Ziehen).
    }
}

/// Der kleine runde Punkt.
final class DotWindow: FloatingPanel {
    var onClick: (() -> Void)?
    var onMoved: (() -> Void)?
    var contextMenu: (() -> NSMenu)?

    init() {
        super.init(size: NSSize(width: Layout.dotSize, height: Layout.dotSize))
        let host = FirstMouseHostingView(rootView: DotShape())
        host.frame = NSRect(x: 0, y: 0, width: Layout.dotSize, height: Layout.dotSize)
        contentView = host
        host.toolTip = "AudioIQ – klicken zum Öffnen, ziehen zum Verschieben"
    }

    override var canBecomeKey: Bool { false }

    override func sendEvent(_ event: NSEvent) {
        switch event.type {
        case .leftMouseDown where event.modifierFlags.contains(.control):
            showContextMenu(event)
        case .leftMouseDown:
            trackClickOrDrag(in: self, event: event, onMoved: { onMoved?() }, onClick: { _ in onClick?() })
        case .rightMouseDown:
            showContextMenu(event)
        default:
            super.sendEvent(event)
        }
    }

    private func showContextMenu(_ event: NSEvent) {
        guard let menu = contextMenu?(), let view = contentView else { return }
        NSMenu.popUpContextMenu(menu, with: event, for: view)
    }
}

/// Das kompakte Auswahlfenster.
final class PanelWindow: FloatingPanel {
    var onCollapse: (() -> Void)?
    var onMoved: (() -> Void)?
    private let host: NSView

    init(model: AudioModel, loginItem: LoginItem) {
        let settings = PanelSettings()
        let hosting = FirstMouseHostingView(rootView: PanelView(model: model, hover: HoverModel(), settings: settings, loginItem: loginItem))
        host = hosting
        let size = hosting.fittingSize
        super.init(size: size)

        let effect = NSVisualEffectView(frame: NSRect(origin: .zero, size: size))
        effect.material = .popover
        effect.blendingMode = .behindWindow
        effect.state = .active
        effect.wantsLayer = true
        effect.layer?.cornerRadius = 12
        effect.layer?.masksToBounds = true
        effect.autoresizingMask = [.width, .height]
        hosting.frame = effect.bounds
        hosting.autoresizingMask = [.width, .height]
        effect.addSubview(hosting)
        contentView = effect
        alphaValue = settings.opacity
        settings.onChange = { [weak self] value in self?.alphaValue = value }
    }

    override var canBecomeKey: Bool { true }

    /// Position des Punktes in der Kopfzeile (Bildschirmkoordinaten, linke untere Ecke).
    var headerDotOrigin: NSPoint {
        NSPoint(x: frame.minX + Layout.padding, y: frame.maxY - Layout.padding - Layout.dotSize)
    }

    /// Passt die Höhe an den Inhalt an; die obere linke Ecke bleibt stehen.
    func fitToContent() {
        let size = host.fittingSize
        guard size != frame.size else { return }
        let top = frame.maxY
        setFrame(NSRect(x: frame.minX, y: top - size.height, width: size.width, height: size.height), display: true)
    }

    override func sendEvent(_ event: NSEvent) {
        if event.type == .leftMouseDown { makeKey() } // damit Esc ankommt
        if event.type == .leftMouseDown, event.locationInWindow.y >= frame.height - Layout.headerHeight {
            trackClickOrDrag(in: self, event: event, onMoved: { onMoved?() }, onClick: { point in
                // Klick auf den Punkt (mit etwas Toleranz) klappt zu.
                if point.x <= Layout.padding + Layout.dotSize + 6 { onCollapse?() }
            })
            return
        }
        super.sendEvent(event)
    }

    override func keyDown(with event: NSEvent) {
        if event.keyCode == 53 { onCollapse?() } else { super.keyDown(with: event) } // Esc
    }

    override func cancelOperation(_ sender: Any?) { onCollapse?() } // Esc über die Responder-Kette
}

/// Reagiert schon auf den ersten Klick, auch wenn das Fenster nicht aktiv ist.
final class FirstMouseHostingView<Content: View>: NSHostingView<Content> {
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
}

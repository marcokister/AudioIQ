import AppKit
import CoreAudio
import ServiceManagement

final class AppDelegate: NSObject, NSApplicationDelegate, NSMenuDelegate {
    private let model = AudioModel()
    private var dotWindow: DotWindow!
    private var panelWindow: PanelWindow!
    private var statusItem: NSStatusItem!
    private let defaults = UserDefaults.standard

    private enum Key {
        static let anchorX = "dotX", anchorY = "dotY", isOpen = "panelOpen", floatingVisible = "floatingVisible"
    }

    /// Linke untere Ecke des Punktes in Bildschirmkoordinaten.
    private var anchor = NSPoint.zero
    private var isOpen = false
    private var floatingVisible = true
    private var testDriver: TestDriver?

    func applicationDidFinishLaunching(_ notification: Notification) {
        defaults.register(defaults: [Key.floatingVisible: true, Key.isOpen: false])
        floatingVisible = defaults.bool(forKey: Key.floatingVisible)
        isOpen = defaults.bool(forKey: Key.isOpen)
        if defaults.object(forKey: Key.anchorX) != nil {
            anchor = NSPoint(x: defaults.double(forKey: Key.anchorX), y: defaults.double(forKey: Key.anchorY))
        } else {
            anchor = defaultAnchor()
        }
        anchor = validated(anchor)

        dotWindow = DotWindow()
        dotWindow.onClick = { [weak self] in self?.setOpen(true) }
        dotWindow.onMoved = { [weak self] in
            guard let self else { return }
            self.anchor = self.validated(self.dotWindow.frame.origin)
            self.dotWindow.setFrameOrigin(self.anchor)
            self.save()
        }
        dotWindow.contextMenu = { [weak self] in self?.buildMenu() ?? NSMenu() }

        panelWindow = PanelWindow(model: model)
        panelWindow.onCollapse = { [weak self] in self?.setOpen(false) }
        panelWindow.onMoved = { [weak self] in
            guard let self else { return }
            // Wer das Fenster verschiebt, nimmt den Punkt mit.
            self.anchor = self.panelWindow.headerDotOrigin
            self.save()
        }

        model.onChange = { [weak self] in
            DispatchQueue.main.async { self?.panelWindow?.fitToContent() }
        }

        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        statusItem.button?.image = NSImage(systemSymbolName: "waveform.circle.fill", accessibilityDescription: "AudioIQ")
        statusItem.button?.image?.isTemplate = true
        let menu = NSMenu()
        menu.delegate = self
        statusItem.menu = menu

        NotificationCenter.default.addObserver(forName: NSApplication.didChangeScreenParametersNotification,
                                               object: nil, queue: .main) { [weak self] _ in
            guard let self else { return }
            self.anchor = self.validated(self.anchor)
            self.updateWindows()
        }

        updateWindows()

        testDriver = TestDriver(menu: { [weak self] in self?.buildMenu() ?? NSMenu() }) { [weak self] in
            guard let self else { return "" }
            func r(_ f: NSRect) -> String { "\(Int(f.minX)),\(Int(f.minY)) \(Int(f.width))x\(Int(f.height))" }
            return "open=\(self.isOpen) dotVisible=\(self.dotWindow.isVisible) panelVisible=\(self.panelWindow.isVisible) "
                + "anchor=\(Int(self.anchor.x)),\(Int(self.anchor.y)) dot=\(r(self.dotWindow.frame)) panel=\(r(self.panelWindow.frame)) "
                + "out=\(self.model.currentOutputName) in=\(self.model.currentInputName)"
        }
    }

    // MARK: - Fenster

    private func setOpen(_ open: Bool) {
        isOpen = open
        save()
        updateWindows()
    }

    private func updateWindows() {
        guard floatingVisible else {
            dotWindow.orderOut(nil)
            panelWindow.orderOut(nil)
            return
        }
        if isOpen {
            panelWindow.fitToContent()
            panelWindow.setFrameOrigin(panelOrigin(for: panelWindow.frame.size))
            panelWindow.orderFrontRegardless()
            panelWindow.makeKey() // nicht-aktivierendes Panel: nimmt Tasten (Esc) an, ohne die App zu aktivieren
            dotWindow.orderOut(nil)
        } else {
            panelWindow.orderOut(nil)
            dotWindow.setFrameOrigin(anchor)
            dotWindow.orderFrontRegardless()
        }
    }

    /// Das Fenster öffnet so, dass sein Kopfzeilen-Punkt genau auf dem schwebenden Punkt liegt
    /// (bleibt dabei aber vollständig auf dem Bildschirm).
    private func panelOrigin(for size: NSSize) -> NSPoint {
        var frame = NSRect(x: anchor.x - Layout.padding,
                           y: anchor.y + Layout.dotSize + Layout.padding - size.height,
                           width: size.width, height: size.height)
        let visible = screen(containing: anchor).visibleFrame
        frame.origin.x = min(max(frame.minX, visible.minX), visible.maxX - frame.width)
        frame.origin.y = min(max(frame.minY, visible.minY), visible.maxY - frame.height)
        return frame.origin
    }

    private func screen(containing point: NSPoint) -> NSScreen {
        let rect = NSRect(origin: point, size: NSSize(width: Layout.dotSize, height: Layout.dotSize))
        return NSScreen.screens.first { $0.frame.intersects(rect) } ?? NSScreen.main ?? NSScreen.screens[0]
    }

    private func defaultAnchor() -> NSPoint {
        let visible = (NSScreen.main ?? NSScreen.screens[0]).visibleFrame
        return NSPoint(x: visible.maxX - 60, y: visible.maxY - 60)
    }

    /// Hält den Punkt sichtbar, z. B. wenn ein externer Monitor abgesteckt wurde.
    private func validated(_ point: NSPoint) -> NSPoint {
        let rect = NSRect(origin: point, size: NSSize(width: Layout.dotSize, height: Layout.dotSize))
        guard let screen = NSScreen.screens.first(where: { $0.frame.intersects(rect) }) else { return defaultAnchor() }
        let v = screen.visibleFrame
        return NSPoint(x: min(max(point.x, v.minX), v.maxX - Layout.dotSize),
                       y: min(max(point.y, v.minY), v.maxY - Layout.dotSize))
    }

    private func save() {
        defaults.set(Double(anchor.x), forKey: Key.anchorX)
        defaults.set(Double(anchor.y), forKey: Key.anchorY)
        defaults.set(isOpen, forKey: Key.isOpen)
        defaults.set(floatingVisible, forKey: Key.floatingVisible)
    }

    // MARK: - Menü (Menüleiste und Rechtsklick auf den Punkt)

    func menuNeedsUpdate(_ menu: NSMenu) {
        fill(menu)
    }

    private func buildMenu() -> NSMenu {
        let menu = NSMenu()
        fill(menu)
        return menu
    }

    private func fill(_ menu: NSMenu) {
        model.refresh()
        menu.removeAllItems()
        menu.autoenablesItems = false

        addSection(to: menu, title: "Ausgabe", devices: model.outputs, current: model.currentOutput,
                   action: #selector(selectOutput(_:)))
        menu.addItem(.separator())
        addSection(to: menu, title: "Eingabe", devices: model.inputs, current: model.currentInput,
                   action: #selector(selectInput(_:)))
        menu.addItem(.separator())

        let floating = NSMenuItem(title: "Schwebenden Punkt anzeigen", action: #selector(toggleFloating), keyEquivalent: "")
        floating.target = self
        floating.state = floatingVisible ? .on : .off
        menu.addItem(floating)

        let login = NSMenuItem(title: "Beim Anmelden starten", action: #selector(toggleLogin), keyEquivalent: "")
        login.target = self
        login.state = SMAppService.mainApp.status == .enabled ? .on : .off
        menu.addItem(login)

        let reset = NSMenuItem(title: "Punkt-Position zurücksetzen", action: #selector(resetPosition), keyEquivalent: "")
        reset.target = self
        menu.addItem(reset)

        menu.addItem(.separator())
        let about = NSMenuItem(title: "Über AudioIQ", action: #selector(showAbout), keyEquivalent: "")
        about.target = self
        menu.addItem(about)
        let quit = NSMenuItem(title: "AudioIQ beenden", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        menu.addItem(quit)
    }

    private func addSection(to menu: NSMenu, title: String, devices: [AudioDevice], current: AudioDeviceID, action: Selector) {
        let header = NSMenuItem(title: title, action: nil, keyEquivalent: "")
        header.isEnabled = false
        menu.addItem(header)
        for device in devices {
            let item = NSMenuItem(title: device.name, action: action, keyEquivalent: "")
            item.target = self
            item.tag = Int(device.id)
            item.state = device.id == current ? .on : .off
            item.indentationLevel = 1
            menu.addItem(item)
        }
    }

    @objc private func selectOutput(_ sender: NSMenuItem) {
        if let device = model.outputs.first(where: { Int($0.id) == sender.tag }) { model.select(device, scope: .output) }
    }

    @objc private func selectInput(_ sender: NSMenuItem) {
        if let device = model.inputs.first(where: { Int($0.id) == sender.tag }) { model.select(device, scope: .input) }
    }

    @objc private func toggleFloating() {
        floatingVisible.toggle()
        save()
        updateWindows()
    }

    @objc private func resetPosition() {
        anchor = defaultAnchor()
        floatingVisible = true
        save()
        updateWindows()
    }

    @objc private func toggleLogin() {
        do {
            if SMAppService.mainApp.status == .enabled {
                try SMAppService.mainApp.unregister()
            } else {
                try SMAppService.mainApp.register()
            }
        } catch {
            let alert = NSAlert()
            alert.messageText = "Autostart konnte nicht geändert werden"
            alert.informativeText = "Lege AudioIQ in den Ordner „Programme“ und versuche es erneut.\n\n\(error.localizedDescription)"
            NSApp.activate(ignoringOtherApps: true)
            alert.runModal()
        }
    }

    @objc private func showAbout() {
        NSApp.activate(ignoringOtherApps: true)
        NSApp.orderFrontStandardAboutPanel(options: [
            .credits: NSAttributedString(string: "Audio-Ein- und Ausgabe blitzschnell wechseln.")
        ])
    }
}

import CoreAudio
import Foundation

/// Beobachtbarer Zustand für die Oberfläche: Gerätelisten und aktuelle Standardgeräte.
final class AudioModel: ObservableObject {
    @Published private(set) var outputs: [AudioDevice] = []
    @Published private(set) var inputs: [AudioDevice] = []
    @Published private(set) var currentOutput: AudioDeviceID = 0
    @Published private(set) var currentInput: AudioDeviceID = 0

    /// Mit „Save“ gemerkte Geräte (UID + Name zur Anzeige).
    @Published private(set) var savedOutput: (uid: String, name: String)?
    @Published private(set) var savedInput: (uid: String, name: String)?

    private let defaults = UserDefaults.standard
    /// UIDs beim letzten Abgleich, um neu angeschlossene Geräte zu erkennen.
    private var knownUIDs: Set<String>?

    /// Wird nach jeder Änderung aufgerufen (z. B. um das Menü oder die Fenstergröße anzupassen).
    var onChange: (() -> Void)?

    init() {
        savedOutput = Self.loadSaved(defaults, "Output")
        savedInput = Self.loadSaved(defaults, "Input")
        refresh()
        restoreSaved(onlyNew: nil) // beim Start: gemerkte Geräte setzen, falls vorhanden
        // Ereignisgesteuert (CoreAudio meldet Änderungen), kein Polling.
        CoreAudioHelper.observeChanges { [weak self] in self?.refresh() }
    }

    func refresh() {
        let all = CoreAudioHelper.allDevices()
        let sort: (AudioDevice, AudioDevice) -> Bool = {
            $0.name.localizedStandardCompare($1.name) == .orderedAscending
        }
        outputs = all.filter(\.hasOutput).sorted(by: sort)
        inputs = all.filter(\.hasInput).sorted(by: sort)
        currentOutput = CoreAudioHelper.defaultDevice(.output)
        currentInput = CoreAudioHelper.defaultDevice(.input)

        // Erst als "bekannt" zählen, wenn das Gerät in der jeweiligen Richtung nutzbar ist
        // (manche Geräte melden ihre Kanäle erst kurz nach dem Anstecken).
        let uids = Set(outputs.map { "o:" + $0.uid } + inputs.map { "i:" + $0.uid })
        if let known = knownUIDs {
            let appeared = uids.subtracting(known)
            knownUIDs = uids
            if !appeared.isEmpty { restoreSaved(onlyNew: appeared) }
        } else {
            knownUIDs = uids
        }
        onChange?()
    }

    // MARK: - Save / Reset

    /// Merkt sich das aktuelle Ausgabe- und Eingabegerät.
    func saveCurrent() {
        if let out = outputs.first(where: { $0.id == currentOutput }) { savedOutput = (out.uid, out.name) }
        if let inp = inputs.first(where: { $0.id == currentInput }) { savedInput = (inp.uid, inp.name) }
        Self.store(defaults, "Output", savedOutput)
        Self.store(defaults, "Input", savedInput)
    }

    func resetSaved() {
        savedOutput = nil
        savedInput = nil
        Self.store(defaults, "Output", nil)
        Self.store(defaults, "Input", nil)
    }

    /// Setzt gemerkte Geräte, wenn sie vorhanden sind. Mit `onlyNew` nur für Geräte, die gerade
    /// neu aufgetaucht sind (eine spätere Handauswahl bleibt sonst unangetastet).
    private func restoreSaved(onlyNew appeared: Set<String>?) {
        var changed = false
        if let saved = savedOutput, appeared?.contains("o:" + saved.uid) ?? true,
           let device = outputs.first(where: { $0.uid == saved.uid }), device.id != currentOutput {
            changed = CoreAudioHelper.setDefaultDevice(device.id, scope: .output) || changed
        }
        if let saved = savedInput, appeared?.contains("i:" + saved.uid) ?? true,
           let device = inputs.first(where: { $0.uid == saved.uid }), device.id != currentInput {
            changed = CoreAudioHelper.setDefaultDevice(device.id, scope: .input) || changed
        }
        if changed {
            currentOutput = CoreAudioHelper.defaultDevice(.output)
            currentInput = CoreAudioHelper.defaultDevice(.input)
        }
    }

    private static func loadSaved(_ d: UserDefaults, _ kind: String) -> (uid: String, name: String)? {
        guard let uid = d.string(forKey: "saved\(kind)UID") else { return nil }
        return (uid, d.string(forKey: "saved\(kind)Name") ?? uid)
    }

    private static func store(_ d: UserDefaults, _ kind: String, _ value: (uid: String, name: String)?) {
        if let value {
            d.set(value.uid, forKey: "saved\(kind)UID")
            d.set(value.name, forKey: "saved\(kind)Name")
        } else {
            d.removeObject(forKey: "saved\(kind)UID")
            d.removeObject(forKey: "saved\(kind)Name")
        }
    }

    func select(_ device: AudioDevice, scope: AudioScope) {
        CoreAudioHelper.setDefaultDevice(device.id, scope: scope)
        refresh()
    }

    var currentOutputName: String {
        outputs.first { $0.id == currentOutput }?.name ?? "–"
    }

    var currentInputName: String {
        inputs.first { $0.id == currentInput }?.name ?? "–"
    }
}

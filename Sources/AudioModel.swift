import CoreAudio
import Foundation

/// Beobachtbarer Zustand für die Oberfläche: Gerätelisten und aktuelle Standardgeräte.
final class AudioModel: ObservableObject {
    @Published private(set) var outputs: [AudioDevice] = []
    @Published private(set) var inputs: [AudioDevice] = []
    @Published private(set) var currentOutput: AudioDeviceID = 0
    @Published private(set) var currentInput: AudioDeviceID = 0

    /// Wird nach jeder Änderung aufgerufen (z. B. um das Menü oder die Fenstergröße anzupassen).
    var onChange: (() -> Void)?

    init() {
        refresh()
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
        onChange?()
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

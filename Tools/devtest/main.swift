import CoreAudio
import Foundation

// Kleiner Kommandozeilen-Test für die CoreAudio-Logik.
// list | set <out|in> <deviceID>
let args = CommandLine.arguments
func name(_ id: AudioDeviceID) -> String { CoreAudioHelper.stringProperty(id, kAudioObjectPropertyName) ?? "?" }
if args.count >= 4, args[1] == "set", let id = UInt32(args[3]) {
    let scope: AudioScope = args[2] == "in" ? .input : .output
    print("set", args[2], id, CoreAudioHelper.setDefaultDevice(id, scope: scope))
}
print("Default out:", CoreAudioHelper.defaultDevice(.output), name(CoreAudioHelper.defaultDevice(.output)))
print("Default in: ", CoreAudioHelper.defaultDevice(.input), name(CoreAudioHelper.defaultDevice(.input)))
for d in CoreAudioHelper.allDevices() {
    print(String(format: "%5d", d.id), d.hasOutput ? "OUT" : "   ", d.hasInput ? "IN" : "  ", d.name, "|", d.uid)
}

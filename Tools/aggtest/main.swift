import CoreAudio
import Foundation

// Test-Hilfe: legt ein Aggregatgerät (MacBook-Lautsprecher) an bzw. entfernt es wieder.
// Simuliert damit "Gerät wird angesteckt / abgezogen".  aggtest create | destroy
let uid = "audioiq-test-aggregate"
func find() -> AudioDeviceID? {
    CoreAudioHelper.allDeviceIDs().first { CoreAudioHelper.stringProperty($0, kAudioDevicePropertyDeviceUID) == uid }
}
switch CommandLine.arguments.dropFirst().first {
case "create":
    let desc: [String: Any] = [kAudioAggregateDeviceNameKey: "AudioIQ Testgerät", kAudioAggregateDeviceUIDKey: uid,
                               kAudioAggregateDeviceSubDeviceListKey: [[kAudioSubDeviceUIDKey: "BuiltInSpeakerDevice"]],
                               kAudioAggregateDeviceIsPrivateKey: 0]
    var id = AudioDeviceID(0)
    print("create", AudioHardwareCreateAggregateDevice(desc as CFDictionary, &id), id)
case "destroy":
    if let id = find() { print("destroy", AudioHardwareDestroyAggregateDevice(id)) } else { print("not found") }
default:
    print(find().map { "present \($0)" } ?? "absent")
}

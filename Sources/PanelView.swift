import SwiftUI

enum Layout {
    static let dotSize: CGFloat = 40
    static let padding: CGFloat = 8
    static let headerHeight: CGFloat = dotSize + 2 * padding
    static let panelWidth: CGFloat = 260
}

/// Der runde Punkt, wie er auch als schwebendes Fenster erscheint:
/// Farbverlaufs-Ring, dunkler Glas-Kern und leuchtende Wellenform.
struct DotShape: View {
    var size: CGFloat = Layout.dotSize

    private static let cyan = Color(red: 0.20, green: 0.85, blue: 1.00)
    private static let blue = Color(red: 0.25, green: 0.45, blue: 1.00)
    private static let violet = Color(red: 0.62, green: 0.32, blue: 1.00)
    private static let pink = Color(red: 1.00, green: 0.35, blue: 0.70)

    var body: some View {
        let ring = max(2, size * 0.085)
        ZStack {
            // Leuchtender Ring
            Circle()
                .fill(AngularGradient(colors: [Self.cyan, Self.blue, Self.violet, Self.pink, Self.cyan],
                                      center: .center))
            // Dunkler Glas-Kern
            Circle()
                .inset(by: ring)
                .fill(RadialGradient(colors: [Color(red: 0.17, green: 0.19, blue: 0.34),
                                              Color(red: 0.04, green: 0.05, blue: 0.11)],
                                     center: UnitPoint(x: 0.5, y: 0.3), startRadius: 0, endRadius: size * 0.6))
            // Glanzlicht oben
            Circle()
                .inset(by: ring + 1)
                .fill(LinearGradient(colors: [Color.white.opacity(0.22), Color.clear],
                                     startPoint: .top, endPoint: .center))
            // Wellenform
            Image(systemName: "waveform")
                .font(.system(size: size * 0.42, weight: .bold))
                .foregroundStyle(LinearGradient(colors: [Self.cyan, Self.violet, Self.pink],
                                                startPoint: .leading, endPoint: .trailing))
                .shadow(color: Self.cyan.opacity(0.6), radius: size * 0.08)
        }
        .frame(width: size, height: size)
    }
}

/// Merkt sich die Zeile unter der Maus (ohne @State, damit es auch nur mit den
/// Command Line Tools ohne SwiftUI-Makro-Plugins baut).
final class HoverModel: ObservableObject {
    @Published var key: String?
}

/// Deckkraft des Auswahlfensters (gespeichert in den Einstellungen).
final class PanelSettings: ObservableObject {
    static let minOpacity = 0.25
    @Published var opacity: Double {
        didSet { UserDefaults.standard.set(opacity, forKey: "panelOpacity"); onChange?(opacity) }
    }
    var onChange: ((Double) -> Void)?

    init() {
        let saved = UserDefaults.standard.object(forKey: "panelOpacity") as? Double ?? 1
        opacity = min(1, max(Self.minOpacity, saved))
    }
}

struct PanelView: View {
    @ObservedObject var model: AudioModel
    @ObservedObject var hover: HoverModel
    @ObservedObject var settings: PanelSettings
    @ObservedObject var loginItem: LoginItem

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            // Kopfzeile: Punkt (klicken = zuklappen) und Titel. Ziehen verschiebt das Fenster
            // (wird im PanelWindow behandelt, damit Klick und Ziehen sauber getrennt sind).
            HStack(spacing: 8) {
                DotShape().help("Klicken zum Zuklappen")
                Text("AudioIQ").font(.system(size: 14, weight: .semibold))
                Spacer()
            }
            .frame(height: Layout.headerHeight)
            .padding(.horizontal, Layout.padding)

            DeviceSection(title: "Ausgabe", symbol: "speaker.wave.2", devices: model.outputs,
                          current: model.currentOutput, hover: hover) { model.select($0, scope: .output) }

            Divider().padding(.horizontal, Layout.padding).padding(.vertical, 6)

            DeviceSection(title: "Eingabe", symbol: "mic", devices: model.inputs,
                          current: model.currentInput, hover: hover) { model.select($0, scope: .input) }

            Divider().padding(.horizontal, Layout.padding).padding(.vertical, 6)

            // Transparenz-Schieber
            HStack(spacing: 6) {
                Image(systemName: "circle.lefthalf.filled")
                    .font(.system(size: 11))
                    .foregroundColor(.secondary)
                Slider(value: $settings.opacity, in: PanelSettings.minOpacity...1)
                    .controlSize(.small)
                Text("\(Int((settings.opacity * 100).rounded())) %")
                    .font(.system(size: 10).monospacedDigit())
                    .foregroundColor(.secondary)
                    .frame(width: 34, alignment: .trailing)
            }
            .padding(.horizontal, Layout.padding + 2)
            .help("Transparenz des Fensters")

            // Save / Reset der Audiogeräte
            HStack(spacing: 6) {
                Button("Save") { model.saveCurrent() }
                    .help("Aktuelles Ausgabe- und Eingabegerät merken und künftig automatisch wieder setzen")
                Button("Reset") { model.resetSaved() }
                    .disabled(model.savedOutput == nil && model.savedInput == nil)
                    .help("Gemerkte Geräte vergessen")
                Spacer()
            }
            .controlSize(.small)
            .padding(.horizontal, Layout.padding + 2)
            .padding(.top, 6)
            Group {
                if model.savedOutput == nil && model.savedInput == nil {
                    Text("Nichts gespeichert")
                } else {
                    VStack(alignment: .leading, spacing: 1) {
                        Label(model.savedOutput?.name ?? "–", systemImage: "speaker.wave.2")
                        Label(model.savedInput?.name ?? "–", systemImage: "mic")
                    }
                    .lineLimit(1)
                    .truncationMode(.middle)
                }
            }
            .font(.system(size: 10))
            .foregroundColor(.secondary)
            .padding(.horizontal, Layout.padding + 2)
            .padding(.top, 3)
            .help("Diese Geräte setzt AudioIQ automatisch wieder, sobald sie verbunden werden")

            // Autostart-Schalter
            HStack(spacing: 6) {
                Image(systemName: "power")
                    .font(.system(size: 11))
                    .foregroundColor(.secondary)
                Text(loginItem.needsApproval ? "Autostart (in Einstellungen erlauben)" : "Beim Anmelden starten")
                    .font(.system(size: 12))
                Spacer()
                Toggle("", isOn: Binding(get: { loginItem.enabled }, set: { loginItem.set($0) }))
                    .toggleStyle(.switch)
                    .controlSize(.mini)
                    .labelsHidden()
            }
            .padding(.horizontal, Layout.padding + 2)
            .padding(.top, 6)
            .help("AudioIQ automatisch starten, wenn du dich anmeldest")
        }
        .padding(.bottom, 8)
        .frame(width: Layout.panelWidth, alignment: .leading)
    }
}

struct DeviceSection: View {
    let title: String
    let symbol: String
    let devices: [AudioDevice]
    let current: UInt32
    @ObservedObject var hover: HoverModel
    let select: (AudioDevice) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 1) {
            Label(title, systemImage: symbol)
                .font(.system(size: 10, weight: .semibold))
                .foregroundColor(.secondary)
                .textCase(.uppercase)
                .padding(.horizontal, Layout.padding + 2)
                .padding(.bottom, 3)
            if devices.isEmpty {
                Text("Keine Geräte gefunden")
                    .font(.system(size: 12))
                    .foregroundColor(.secondary)
                    .padding(.horizontal, Layout.padding + 2)
            }
            ForEach(devices) { device in
                DeviceRow(name: device.name, selected: device.id == current,
                          hovering: hover.key == title + device.uid,
                          onHover: { hover.key = $0 ? title + device.uid : (hover.key == title + device.uid ? nil : hover.key) }) {
                    select(device)
                }
            }
        }
    }
}

struct DeviceRow: View {
    let name: String
    let selected: Bool
    let hovering: Bool
    let onHover: (Bool) -> Void
    let action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 6) {
                Image(systemName: "checkmark")
                    .font(.system(size: 10, weight: .bold))
                    .opacity(selected ? 1 : 0)
                    .frame(width: 12)
                Text(name)
                    .font(.system(size: 12, weight: selected ? .semibold : .regular))
                    .lineLimit(1)
                    .truncationMode(.middle)
                Spacer(minLength: 0)
            }
            .padding(.horizontal, 6)
            .padding(.vertical, 4)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(RoundedRectangle(cornerRadius: 5)
                .fill(hovering ? Color.primary.opacity(0.1) : (selected ? Color.accentColor.opacity(0.15) : Color.clear)))
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .padding(.horizontal, Layout.padding - 4)
        .onHover(perform: onHover)
        .help(name)
    }
}

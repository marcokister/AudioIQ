import SwiftUI

enum Layout {
    static let dotSize: CGFloat = 20
    static let padding: CGFloat = 10
    static let headerHeight: CGFloat = dotSize + 2 * padding
    static let panelWidth: CGFloat = 260
}

/// Der runde Punkt, wie er auch als schwebendes Fenster erscheint.
struct DotShape: View {
    var body: some View {
        ZStack {
            Circle()
                .fill(LinearGradient(colors: [Color.accentColor.opacity(0.95), Color.accentColor.opacity(0.75)],
                                     startPoint: .top, endPoint: .bottom))
            Circle().strokeBorder(Color.white.opacity(0.35), lineWidth: 1)
            Image(systemName: "speaker.wave.2.fill")
                .font(.system(size: 8, weight: .bold))
                .foregroundColor(.white)
        }
        .frame(width: Layout.dotSize, height: Layout.dotSize)
    }
}

/// Merkt sich die Zeile unter der Maus (ohne @State, damit es auch nur mit den
/// Command Line Tools ohne SwiftUI-Makro-Plugins baut).
final class HoverModel: ObservableObject {
    @Published var key: String?
}

struct PanelView: View {
    @ObservedObject var model: AudioModel
    @ObservedObject var hover: HoverModel

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            // Kopfzeile: Punkt (klicken = zuklappen) und Titel. Ziehen verschiebt das Fenster
            // (wird im PanelWindow behandelt, damit Klick und Ziehen sauber getrennt sind).
            HStack(spacing: 8) {
                DotShape().help("Klicken zum Zuklappen")
                Text("AudioIQ").font(.system(size: 12, weight: .semibold))
                Spacer()
            }
            .frame(height: Layout.headerHeight)
            .padding(.horizontal, Layout.padding)

            DeviceSection(title: "Ausgabe", symbol: "speaker.wave.2", devices: model.outputs,
                          current: model.currentOutput, hover: hover) { model.select($0, scope: .output) }

            Divider().padding(.horizontal, Layout.padding).padding(.vertical, 6)

            DeviceSection(title: "Eingabe", symbol: "mic", devices: model.inputs,
                          current: model.currentInput, hover: hover) { model.select($0, scope: .input) }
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

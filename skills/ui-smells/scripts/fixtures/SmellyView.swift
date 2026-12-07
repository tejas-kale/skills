import SwiftUI

struct SmellyView: View {
    var body: some View {
        ZStack {
            LinearGradient(colors: [.purple, .indigo], startPoint: .topLeading, endPoint: .bottomTrailing)
            Circle().fill(Color.purple).blur(radius: 80)
            VStack(alignment: .leading) {
                Text("// Module 02")
                    .textCase(.uppercase)
                    .tracking(2)
                    .font(.caption.monospaced())
                Text("✨ Unleash your productivity")
                HStack {
                    Circle().frame(width: 8).opacity(0.5)
                        .animation(.easeInOut.repeatForever(), value: true)
                    Text("Active")
                }
                Image(systemName: "wifi").symbolEffect(.pulse)
            }
            .padding()
            .background(.ultraThinMaterial, in: RoundedRectangle(cornerRadius: 16))
        }
    }
}

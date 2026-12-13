import SwiftUI

struct CleanView: View {
    @State private var syncing = false
    var body: some View {
        List {
            Section("Accounts") {
                Label("Checking", systemImage: "banknote")
                Label("Savings", systemImage: "building.columns")
            }
            if syncing {
                ProgressView("Syncing 3 transactions")
            }
        }
        .tint(.accentColor)
        .toolbar { Button("New Transaction") {} }
    }
}

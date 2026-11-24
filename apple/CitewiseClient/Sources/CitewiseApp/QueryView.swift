#if canImport(SwiftUI)
import CitewiseCore
import SwiftUI

struct QueryView: View {
    @State private var model = QueryViewModel()
    @AppStorage(SettingsKey.baseURL) private var baseURL = Defaults.baseURL
    @AppStorage(SettingsKey.useCustomK) private var useCustomK = false
    @AppStorage(SettingsKey.k) private var k = Defaults.k

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    DisclosureGroup("Server settings") { SettingsView() }
                    askBar
                    result
                }
                .padding()
            }
            .onChange(of: model.selectedCitationID) { _, id in
                guard let id else { return }
                withAnimation { proxy.scrollTo(id, anchor: .center) }
            }
        }
    }

    private var askBar: some View {
        HStack {
            TextField("Ask about your documents", text: $model.question)
                .textFieldStyle(.roundedBorder)
                .onSubmit(ask)
            Button("Ask", action: ask)
                .buttonStyle(.borderedProminent)
                .disabled(!model.canAsk)
        }
    }

    @ViewBuilder
    private var result: some View {
        switch model.state {
        case .idle:
            Text("Answers cite the passages they come from.")
                .foregroundStyle(.secondary)
        case .loading:
            ProgressView("Thinking…")
                .frame(maxWidth: .infinity)
        case .answered(let response):
            AnswerView(answer: response.answer, onSelect: { model.selectedCitationID = $0 })
            CitationListView(citations: response.citations, selectedID: $model.selectedCitationID)
        case .refused(let message):
            Label(message, systemImage: "questionmark.circle")
                .padding()
                .frame(maxWidth: .infinity, alignment: .leading)
                .background(.yellow.opacity(0.15), in: RoundedRectangle(cornerRadius: 8))
        case .failed(let message):
            VStack(alignment: .leading, spacing: 8) {
                Label(message, systemImage: "exclamationmark.triangle")
                    .foregroundStyle(.red)
                Button("Retry", action: ask)
            }
        }
    }

    private func ask() {
        Task { await model.ask(baseURL: baseURL, k: useCustomK ? k : nil) }
    }
}
#endif

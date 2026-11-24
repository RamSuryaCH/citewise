#if canImport(SwiftUI)
import CitewiseCore
import SwiftUI

struct CitationListView: View {
    let citations: [Citation]
    @Binding var selectedID: Int?

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Citations").font(.headline)
            ForEach(citations) { citation in
                CitationRow(citation: citation, isSelected: selectedID == citation.id)
                    .id(citation.id)
                    .onTapGesture { selectedID = selectedID == citation.id ? nil : citation.id }
            }
        }
    }
}

/// One citation. Selecting it expands the snippet and shows the full source path and chunk.
struct CitationRow: View {
    let citation: Citation
    let isSelected: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack {
                Text("[\(citation.id)]").bold().foregroundStyle(Color.accentColor)
                Text(citation.sourceFilename).lineLimit(1)
                Spacer()
                Text(citation.locationLabel).foregroundStyle(.secondary)
                Text(citation.scoreLabel).monospacedDigit().foregroundStyle(.secondary)
            }
            Text(citation.snippet)
                .font(.callout)
                .lineLimit(isSelected ? nil : 3)
            if isSelected {
                Text("\(citation.source) · chars \(citation.start)–\(citation.end) · \(citation.chunkId)")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                    .textSelection(.enabled)
            }
        }
        .padding(10)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(
            RoundedRectangle(cornerRadius: 8)
                .fill(isSelected ? Color.accentColor.opacity(0.12) : Color.secondary.opacity(0.08))
        )
        .contentShape(Rectangle())
    }
}
#endif

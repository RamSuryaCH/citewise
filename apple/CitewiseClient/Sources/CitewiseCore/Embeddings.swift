// ROADMAP ONLY. NOT IMPLEMENTED.
//
// This file declares an interface and nothing else. No type in this package conforms to it,
// and no app code calls it. It marks where on-device embedding would plug in.

/// Turns text into embedding vectors on the device. **Not implemented.**
///
/// Planned approaches:
/// - **Core ML:** convert a small sentence-embedding model (a MiniLM-class model, for example)
///   with `coremltools`, bundle the `.mlpackage`, tokenize in Swift, and run it on the
///   Neural Engine or GPU.
/// - **MLX Swift:** load the same class of model with `mlx-swift` and run it on Apple silicon.
///
/// Intended use: embed the question on the device and send the vector to the server, which
/// keeps the index. This needs two things that do not exist today: a server endpoint that
/// accepts a query vector (`POST /query` takes text only), and an on-device model that
/// produces vectors in the same space as the server's embedder (the default is Ollama
/// `nomic-embed-text`). Until both exist, the server embeds the question.
public protocol OnDeviceEmbedder {
    /// Returns one vector per input text, in the same order.
    func embed(_ texts: [String]) async throws -> [[Float]]
}

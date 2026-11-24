# CitewiseClient

A small Swift Package that talks to the citewise API: a platform-neutral library (`CitewiseCore`) and a SwiftUI app (`CitewiseApp`) that asks questions and shows answers with clickable `[n]` citations.

**Status:** Not yet tested on a Mac: the SwiftUI app has not been built or run. CitewiseCore (models, API client, answer parsing) is compile-checked and unit-tested on Linux with Swift 6.1.2 (swift.org Linux toolchain): `swift build` succeeds and all 24 `swift test` cases pass. The SwiftUI views are compiled out on Linux, so they have not been type-checked.

## Layout

| Target | Platforms | Contents |
| --- | --- | --- |
| `CitewiseCore` | macOS 14, iOS 17, Linux | Codable models for `/query` and `/health`, `CitewiseClient` (async API client over an injectable `HTTPTransport`), `CitewiseError`, `AnswerFormatter` (splits `[1]`, `[2][3]`, `[1, 2]` out of answer text). No SwiftUI, Combine or OSLog. |
| `CitewiseApp` | macOS 14, iOS 17 | SwiftUI app: server URL and optional `k` (persisted with `@AppStorage`), question field, answer with tappable citation markers, citation list, refusal, error and retry states. On platforms without SwiftUI it builds to a stub that prints `CitewiseApp requires macOS or iOS`. |
| `CitewiseCoreTests` | any | XCTest suite. Decodes captured real API responses from `Tests/CitewiseCoreTests/Fixtures/` and exercises the client through a stub transport, so no network is needed. |

## Run it

Start the server from the repository root (needs Ollama running with the models pulled, see the main README):

```bash
make run          # http://127.0.0.1:8000
# or, with no models:
make run-mock
```

### macOS

1. Open `apple/CitewiseClient/Package.swift` in Xcode 15 or later.
2. Pick the `CitewiseApp` scheme and "My Mac" as the destination, then Run.
3. Leave the server URL at `http://127.0.0.1:8000`, or change it under "Server settings".

Command line: `swift run CitewiseApp` should also launch it on macOS (untested).

### iOS

Running the `CitewiseApp` executable target on iOS is not supported as is. A Swift Package executable has no app bundle, no `Info.plist` and no signing setup. To run on iOS:

1. In Xcode, create a new iOS App project (SwiftUI, iOS 17 or later).
2. Add this folder as a local package (File > Add Package Dependencies > Add Local) and link `CitewiseCore` to the app target.
3. Copy the files from `Sources/CitewiseApp/` into the app target. Delete the `@main` stub in the `#else` branch of `CitewiseApp.swift` (or the whole file, if the new project already generated an `@main` app).
4. Make the server reachable and allow cleartext HTTP (below).

**Server address.** `127.0.0.1` on the simulator is the Mac, so `http://127.0.0.1:8000` works there. On a physical device it is the phone itself. Start the server with `--host 0.0.0.0` (`.venv/bin/citewise serve --host 0.0.0.0`; `make run` binds to 127.0.0.1 only) and enter the Mac's LAN address in the app, e.g. `http://192.168.1.20:8000`.

**App Transport Security.** iOS blocks cleartext `http://` by default. For local development add this to the app target's Info.plist (target > Info > Custom iOS Target Properties):

```xml
<key>NSAppTransportSecurity</key>
<dict>
    <key>NSAllowsLocalNetworking</key>
    <true/>
</dict>
```

`NSAllowsLocalNetworking` covers local addresses and `.local` hosts without disabling ATS for the internet. For a device on the LAN, also add `NSLocalNetworkUsageDescription` with a short reason string. Use HTTPS for anything beyond local development. On macOS, the sandbox needs the "Outgoing Connections (Client)" capability if you enable App Sandbox in an Xcode app project.

## Test

```bash
cd apple/CitewiseClient
swift build
swift test
```

## On-device embeddings (roadmap, not implemented)

`Sources/CitewiseCore/Embeddings.swift` declares an `OnDeviceEmbedder` protocol and nothing else. There is no implementation and no code calls it.

The plan is to embed questions on the device with a small sentence-embedding model, converted to Core ML with `coremltools` or run with MLX Swift on Apple silicon. The index stays on the server.

Why it is not built:

- `POST /query` accepts question text only. The server embeds the question itself. A vector-in endpoint would have to be added first.
- Query vectors must come from the same model, with the same normalization, as the vectors in the index. The server uses Ollama `nomic-embed-text` by default, so the on-device model would have to be a faithful conversion of it, or the index would be rebuilt with the on-device model.
- Neither piece can be verified without a Mac, which this work has not had.

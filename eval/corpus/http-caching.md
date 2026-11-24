# HTTP caching

HTTP caching lets a browser or a shared proxy reuse a previous response instead of downloading it again. The server controls this with response headers.

## Cache-Control

The `Cache-Control` header is the main tool. `max-age=3600` says the response is fresh for one hour after it was generated. `no-store` forbids caching the response anywhere, which is the right choice for pages with personal data. `no-cache` is often misunderstood: it allows storing the response, but the cache must revalidate with the origin server before every reuse. `private` limits storage to the user's own browser, while `public` also allows shared caches such as CDNs.

## Validators and revalidation

When a cached response becomes stale, the client can revalidate instead of downloading the full body again. The server sends a validator with the original response: an `ETag`, which is an opaque version identifier, or a `Last-Modified` date. On revalidation the client sends `If-None-Match` with the ETag (or `If-Modified-Since` with the date). If nothing changed, the server answers `304 Not Modified` with no body, which saves bandwidth.

## Cache busting

Static assets such as JavaScript bundles are usually served with a very long `max-age` and a content hash in the file name, for example `app.3f9a1c.js`. When the file changes, its name changes, so clients fetch the new version immediately while old copies simply expire.

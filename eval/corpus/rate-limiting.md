# Rate limiting algorithms

Rate limiting protects an API from overload and abuse by capping how many requests a client may make in a period.

## Fixed window

The fixed window counter keeps one counter per client per time window, for example per minute, and rejects requests once the counter passes the limit. It is simple and cheap, but it allows bursts at window edges: a client can send the full limit at 12:00:59 and again at 12:01:00, doubling the effective rate for a moment.

## Sliding window

A sliding window log stores the timestamp of each request and counts only those within the last N seconds. It is accurate but uses memory per request. The sliding window counter approximates it by weighting the previous window's count by how much of it still overlaps the current moment.

## Token bucket

The token bucket refills tokens at a steady rate up to a maximum capacity. Each request spends one token; when the bucket is empty, requests are rejected or delayed. The capacity sets how large a burst is allowed, and the refill rate sets the long-term average. The leaky bucket is the mirror image: requests enter a queue that drains at a constant rate, which smooths traffic.

## Responses

A rejected request should get HTTP 429 Too Many Requests, ideally with a `Retry-After` header telling the client when to try again. In a multi-server deployment the counters usually live in a shared store such as Redis so that every server enforces the same limit.

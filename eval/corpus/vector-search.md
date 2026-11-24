# Vector search

Vector search finds items whose embeddings are close to a query embedding. An embedding model maps text to a list of numbers, a dense vector, so that texts with similar meaning end up near each other.

## Similarity measures

Cosine similarity compares the angle between two vectors and ignores their length. It ranges from -1 to 1, and many text embedding models produce scores that sit mostly between 0 and 1. Dot product is equal to cosine similarity when vectors are normalised to unit length. Euclidean (L2) distance measures straight-line distance; smaller means closer.

## Approximate nearest neighbours

Comparing a query with every stored vector is exact but slow for millions of items. Approximate nearest neighbour (ANN) indexes trade a little recall for speed. HNSW, Hierarchical Navigable Small World, builds a layered graph: searches start in a sparse top layer and greedily move toward the query, then descend to denser layers. Its `ef` parameters control the speed and recall trade-off. IVF indexes cluster vectors first and only search the closest clusters.

## Hybrid search

Keyword search such as BM25 is strong on exact terms, names and codes, while vector search is strong on paraphrases. Hybrid search runs both and merges the rankings, often with reciprocal rank fusion.

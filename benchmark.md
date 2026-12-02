# Day 9 Retrieval Benchmark (10 Mixed Tamil / Tanglish / English Queries)

| Stage | Hit-Rate@3 | Hit-Rate@5 | Notes |
| :--- | ---: | ---: | :--- |
| Baseline (Dense) | 9/10 (90.0%) | 10/10 (100.0%) | Dense cosine top-k |
| Hybrid (BM25 + Dense via RRF) | 9/10 (90.0%) | 9/10 (90.0%) | RRF k=60 over top-20 |
| Hybrid + Rerank | 9/10 (90.0%) | 9/10 (90.0%) | Rerank top-20 -> top-5 |

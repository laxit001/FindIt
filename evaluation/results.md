# FindIt AI Evaluation Results (Measured)

Dataset: 10 lost items x 12 found items = 120 pairs (10 true matches).

| Experiment | P@1 | R@1 | R@3 | F1 | FPR | TP/FP/FN/TN | Latency (ms) |
|---|---:|---:|---:|---:|---:|---|---:|
| Experiment 1: TF-IDF Text Matching | 0.80 | 0.80 | 0.90 | 0.00 | 0.0000 | 0/0/10/110 | 15.3 |
| Experiment 2: Sentence Transformer (all-MiniLM-L6-v2) | 0.90 | 0.90 | 1.00 | 0.71 | 0.0727 | 10/8/0/102 | 202.3 |
| Experiment 3: Multimodal (SBERT + CLIP + Metadata) | 0.90 | 0.90 | 1.00 | 0.59 | 0.1273 | 10/14/0/96 | 1228.2 |

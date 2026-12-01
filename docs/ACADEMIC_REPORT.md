# FindIt: AI-Powered Lost and Found Matching System Using Multimodal Similarity Learning
**Academic Project Documentation (Aligned with UG Project Semester Progress Report)**

---

## 1. Abstract

Traditional lost-and-found workflows rely on manual browsing through notice boards, messaging groups, and unindexed spreadsheets, making it difficult to reconcile differently phrased descriptions or mismatched photographs of the same item. **FindIt** is a full-stack web application that automates lost-and-found matching using multimodal similarity learning. Built with Streamlit, SQLite, Sentence Transformers (`all-MiniLM-L6-v2`), and CLIP (`openai/clip-vit-base-patch32`), FindIt combines semantic text embeddings, visual image embeddings, category alignment, lexical/fuzzy location proximity, and a 30-day temporal decay score into an explainable weighted ranking engine. When photographs are absent, weights automatically re-normalize across available modalities. Private contact details are protected behind salted `PBKDF2-HMAC-SHA256` authentication and an approval-based contact request workflow. Evaluated on a labelled benchmark of 10 lost and 12 found reports (120 candidate pairs), Sentence Transformers improved `Recall@1` from `0.80` (TF-IDF) to `0.90` and achieved `1.00` `Recall@3`, while multimodal fusion demonstrated how score shifts affect thresholded false-positive rates (`0.1273` at threshold `0.50`), motivating threshold calibration for production deployment.

---

## 2. Problem Statement & Motivation

- **Background:** Campuses, transit hubs, and public venues handle hundreds of lost and found items each semester. Current processes depend on manual keyword search or fragmented social media posts.
- **Problem Statement:** Users who lose an item and users who find it rarely use identical wording (e.g., *"dark blue backpack near the cafeteria"* vs. *"navy school bag outside the canteen"*), and photographs vary in lighting, angle, and background. As a result, valid matches go unnoticed while private contact details are often exposed publicly.
- **Motivation:** Automating candidate discovery with semantic NLP, vision-language embeddings, and privacy-preserving workflows reduces manual search effort and increases item recovery rates.

---

## 3. Four Measurable Project Objectives

1. **Build a Full-Stack Web Platform:** Develop a modular Streamlit + SQLite/PostgreSQL web application supporting lost/found reporting, search filtering, user authentication, and protected contact requests.
2. **Implement Multimodal AI Matching:** Combine Sentence Transformer (`all-MiniLM-L6-v2`) text embeddings, CLIP (`openai/clip-vit-base-patch32`) image embeddings, and structured metadata (category, location, date) with graceful fallback when photos are missing.
3. **Provide Explainable & Tunable Ranking:** Generate human-readable match explanations and per-modality score breakdowns so users can manually verify candidates before sharing contact details.
4. **Benchmark Against Baselines:** Quantitatively compare TF-IDF, Sentence Transformer, and Multimodal matching using `Precision@K`, `Recall@K`, `F1-score`, `False-Positive Rate`, `Confusion Matrix`, and `Matching Latency`.

---

## 4. Literature Review & Research Gap

| No. | Author(s), Year | Method / Approach | Key Findings | Limitation / Gap |
|---:|---|---|---|---|
| 1 | Salton & Buckley, 1988 | TF-IDF term-weighting for vector-space retrieval | Established lexical term frequency–inverse document frequency weighting as a fast, interpretable baseline for text matching. | Fails on synonyms and paraphrases with zero lexical overlap (e.g., *backpack* vs. *school bag*). |
| 2 | Devlin et al., 2019 | BERT deep bidirectional Transformer pre-training | Showed bidirectional self-attention captures rich contextual semantics across NLP tasks. | Cross-encoder pair scoring is computationally expensive ($O(N^2)$) for large-scale similarity search. |
| 3 | Reimers & Gurevych, 2019 | Sentence-BERT (SBERT) Siamese/Triplet networks | Derived fixed-length sentence embeddings enabling fast cosine similarity retrieval (~5s vs. 65h for 10k sentences). | Text-only; cannot compare visual appearance when item descriptions are brief or ambiguous. |
| 4 | Wang et al., 2020 | MiniLM deep self-attention distillation | Compressed Transformer teachers by 50% while retaining >99% accuracy on GLUE/SQuAD, enabling CPU-friendly inference. | Requires task-appropriate pooling/training (as in `all-MiniLM-L6-v2`) for semantic retrieval. |
| 5 | Dosovitskiy et al., 2021 | Vision Transformer (ViT) on 16×16 image patches | Demonstrated pure Transformers rival CNNs for visual representation when pre-trained at scale. | Standard ViTs are supervised on fixed label sets rather than open-world object descriptions. |
| 6 | Radford et al., 2021 | CLIP contrastive language–image pre-training | Jointly trained image and text encoders on 400M pairs, enabling strong zero-shot visual similarity across domains. | Visual embeddings alone ignore structured metadata (location, date, category) critical to lost-and-found. |
| 7 | Radenović et al., 2018 | Fine-tuned CNN image retrieval with GeM pooling | Improved instance-level image retrieval under viewpoint and lighting changes without manual annotation. | Does not incorporate free-text descriptions or temporal/spatial context. |
| 8 | Baltrušaitis et al., 2019 | Multimodal Machine Learning taxonomy | Categorized representation, alignment, and fusion strategies for combining heterogeneous modalities. | Highlights the challenge of missing modalities and uncalibrated fusion scores in real-world systems. |

### Evidence-Based Research Gap

Existing retrieval systems typically operate on a **single modality** (lexical TF-IDF/keyword search or pure image retrieval) and rarely address **missing-modality handling**, **spatio-temporal metadata fusion**, **human-readable match explanations**, or **privacy-preserving contact verification** tailored to lost-and-found workflows. **FindIt** bridges this gap by unifying SBERT, CLIP, and structured metadata with automatic missing-image weight re-normalization and approval-gated contact sharing.

---

## 5. System Architecture

```mermaid
flowchart TD
    U["User (Lost or Found Reporter)"] --> UI["Streamlit SaaS UI (pages/ & components/)"]
    UI --> AUTH["PBKDF2 Auth & Validators (utils/)"]
    UI --> DB["SQLite / PostgreSQL (database/)"]
    UI --> IMG["Image Processor (Pillow EXIF & Resize)"]
    IMG --> STORE["Local / Cloud Media Storage"]
    DB --> ENGINE["Multimodal Matching Engine (ai_engine/)"]
    STORE --> ENGINE
    ENGINE --> SBERT["Text Matcher (all-MiniLM-L6-v2 / TF-IDF)"]
    ENGINE --> CLIP["Image Matcher (CLIP ViT-B/32)"]
    ENGINE --> META["Metadata Features (Category, Location, Date)"]
    SBERT --> RANK["Weighted Fusion + Explanation Generator"]
    CLIP --> RANK
    META --> RANK
    RANK --> DB
    RANK --> MATCHUI["AI Matches UI + Protected Contact Request"]
```

---

## 6. Methodology, Dataset & Model Selection

### Methodology
1. **Preprocessing:** Uploaded images are EXIF-transposed, converted to RGB, and resized to a maximum of `1024×1024` pixels. Text fields combine `title` and `description`.
2. **Feature Extraction:**
   - **Text:** L2-normalized 384-d embeddings via `sentence-transformers/all-MiniLM-L6-v2` (or TF-IDF vectors for baseline comparison).
   - **Image:** L2-normalized 512-d embeddings via `openai/clip-vit-base-patch32`.
   - **Metadata:** Exact category match (`0.0`/`1.0`), hybrid token-Jaccard + SequenceMatcher location proximity (`[0, 1]`), and 30-day linear temporal decay (`[0, 1]`).
3. **Weighted Fusion & Missing-Modality Handling:**
   $$\text{Score} = 0.40\,S_{\text{text}} + 0.35\,S_{\text{image}} + 0.15\,S_{\text{category}} + 0.05\,S_{\text{location}} + 0.05\,S_{\text{date}}$$
   When either item lacks a photograph, the remaining weights `(0.40, 0.15, 0.05, 0.05)` are re-normalized to sum to `1.0` so text-only reports are not penalized.

### Dataset Description (`evaluation/dataset.py`)
A curated, labelled evaluation benchmark comprising **10 lost reports** and **12 found reports** (`120` candidate pairs, `10` ground-truth matches), including semantic paraphrases (low keyword overlap), missing-image pairs, and hard negatives (same category and location, different color/item), paired with synthetic Pillow test images.

### Model Selection Justification
- **`all-MiniLM-L6-v2`:** Compact, fast on CPU (`202.3 ms` for 120 pairs), and captures semantic paraphrases that TF-IDF misses.
- **`openai/clip-vit-base-patch32`:** Strong zero-shot visual similarity across lighting and framing variations without requiring domain-specific fine-tuning.

---

## 7. Experimental Results & Analysis

All experiments were executed locally via `python evaluation\benchmark.py` (`evaluation/results.json`):

| Experiment | P@1 | R@1 | R@3 | F1 | FPR | TP/FP/FN/TN | Latency (ms) |
|---|---:|---:|---:|---:|---:|---|---:|
| **Exp 1: TF-IDF Text Matching** (`threshold=0.35`) | 0.80 | 0.80 | 0.90 | 0.00 | 0.0000 | 0/0/10/110 | 15.3 |
| **Exp 2: Sentence Transformer (`all-MiniLM-L6-v2`)** (`threshold=0.50`) | 0.90 | 0.90 | 1.00 | 0.71 | 0.0727 | 10/8/0/102 | 202.3 |
| **Exp 3: Multimodal (`SBERT + CLIP + Metadata`)** (`threshold=0.50`) | 0.90 | 0.90 | 1.00 | 0.59 | 0.1273 | 10/14/0/96 | 1228.2 |

**Interpretation:**
- Semantic embeddings (`all-MiniLM-L6-v2`) improved `Recall@1` by `+0.10` (`0.80 → 0.90`) and reached `1.00` `Recall@3` compared to TF-IDF.
- TF-IDF cosine scores on short descriptions remained below `0.35` (`TP=0` at threshold `0.35`), illustrating why raw cosine thresholds cannot be treated as calibrated probabilities.
- Multimodal fusion raised baseline similarity scores across hard negatives (same category/location + synthetic shapes), increasing `FP` from `8` to `14` at a fixed `0.50` threshold. Raising the multimodal decision threshold (e.g., `0.60–0.65`) or tuning weights on real-world photographs is recommended.

---

## 8. Limitations & Future Scope

- **Limitations:** Evaluation used 120 pairs with synthetic images rather than a large-scale real-world campus photo dataset; similarity scores are uncalibrated ranking signals; CPU inference latency scales linearly with open reports without an approximate nearest-neighbor (ANN) index.
- **Future Scope:** Collect real-world lost-and-found image datasets to empirically tune fusion weights, integrate FAISS/pgvector for sub-linear embedding search, add automated email notifications on contact approval, and support multi-image uploads per report.

---

## 9. References (IEEE Style)

1. G. Salton and C. Buckley, "Term-weighting approaches in automatic text retrieval," *Information Processing & Management*, vol. 24, no. 5, pp. 513–523, 1988, doi: [10.1016/0306-4573(88)90021-0](https://doi.org/10.1016/0306-4573(88)90021-0).
2. J. Devlin, M.-W. Chang, K. Lee, and K. Toutanova, "BERT: Pre-training of deep bidirectional transformers for language understanding," in *Proc. NAACL-HLT*, 2019, pp. 4171–4186, doi: [10.18653/v1/N19-1423](https://doi.org/10.18653/v1/N19-1423).
3. N. Reimers and I. Gurevych, "Sentence-BERT: Sentence embeddings using Siamese BERT-networks," in *Proc. EMNLP-IJCNLP*, 2019, pp. 3982–3992, doi: [10.18653/v1/D19-1410](https://doi.org/10.18653/v1/D19-1410).
4. W. Wang, F. Wei, L. Dong, H. Bao, N. Yang, and M. Zhou, "MiniLM: Deep self-attention distillation for task-agnostic compression of pre-trained transformers," in *Proc. NeurIPS*, 2020, arXiv: [2002.10957](https://arxiv.org/abs/2002.10957).
5. A. Dosovitskiy et al., "An image is worth 16x16 words: Transformers for image recognition at scale," in *Proc. ICLR*, 2021, arXiv: [2010.11929](https://arxiv.org/abs/2010.11929).
6. A. Radford et al., "Learning transferable visual models from natural language supervision," in *Proc. ICML*, PMLR 139, 2021, pp. 8748–8763, arXiv: [2103.00020](https://arxiv.org/abs/2103.00020).
7. F. Radenović, G. Tolias, and O. Chum, "Fine-tuning CNN image retrieval with no human annotation," *IEEE Trans. Pattern Anal. Mach. Intell.*, vol. 41, no. 7, pp. 1655–1668, 2019, doi: [10.1109/TPAMI.2018.2846566](https://doi.org/10.1109/TPAMI.2018.2846566).
8. T. Baltrušaitis, C. Ahuja, and L.-P. Morency, "Multimodal machine learning: A survey and taxonomy," *IEEE Trans. Pattern Anal. Mach. Intell.*, vol. 41, no. 2, pp. 423–443, 2019, doi: [10.1109/TPAMI.2018.2798607](https://doi.org/10.1109/TPAMI.2018.2798607).

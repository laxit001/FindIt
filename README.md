# FindIt — AI-Powered Lost & Found Matching System

> **Lost something? Found something? Let's bring it back.**

FindIt is a multimodal AI-powered lost-and-found web application built with **Streamlit**, **Sentence Transformers**, **CLIP**, and **SQLite / PostgreSQL**. It automatically ranks potential matches between lost and found reports using semantic text similarity, visual image similarity, category alignment, location proximity, and temporal distance.

---

## Features

- **User Dashboard:** Live KPIs (lost, found, potential matches, returned), category analytics chart, and recent activity.
- **Report Lost / Found Items:** Validated submission forms with safe image upload, EXIF normalization, and private contact details.
- **Multimodal AI Matching Engine:**
  - **Semantic Text Matching:** `sentence-transformers/all-MiniLM-L6-v2`
  - **Visual Image Matching:** `openai/clip-vit-base-patch32` (with automatic weight re-normalization when photos are absent)
  - **Structured Metadata:** Category, lexical/fuzzy location proximity, and 30-day date decay
  - **Explainable Ranking:** Score breakdown and human-readable match explanations
- **Search & Filtering:** Filter by keyword, type (`lost`/`found`), category, location, status, and date range.
- **Authentication & Privacy:** Salted `PBKDF2-HMAC-SHA256` authentication, user-owned report management, and protected contact requests (emails are never exposed in public listings).
- **Evaluation Suite:** Reproducible benchmark comparing TF-IDF, Sentence Transformer, and Multimodal matching (`evaluation/benchmark.py`).

---

## Project Structure

```text
FindIt/
├── app.py                      # Streamlit entry point & st.navigation
├── requirements.txt            # Python dependencies
├── .streamlit/config.toml      # High-contrast light theme configuration
├── .env.example                # Cloud DB / Supabase environment template
├── pages/                      # Dashboard, Report Lost/Found, AI Matches, Search, Profile
├── components/                 # Reusable UI components & CSS styling
├── ai_engine/                  # Text, Image, Feature Extraction & Multimodal Engine
├── database/                   # SQLite connection, schema, and CRUD operations
├── utils/                      # Validators, image processing, PBKDF2 auth
├── evaluation/                 # Labelled dataset, metrics, and benchmark runner
├── docs/                       # Academic project report & architecture documentation
└── tests/                      # Unit tests (database, matching, evaluation)
```

---

## Local Setup (Windows 11 / VS Code)

```powershell
cd C:\Users\Laxit\.gemini\antigravity\scratch\FindIt
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

### Run Tests & AI Benchmark

```powershell
python -m unittest discover -s tests -v
python evaluation\benchmark.py
```

---

## Deploying to Streamlit Community Cloud

1. Push this repository to **GitHub** (ensure `.gitignore` excludes `data/*.db`, `data/uploads/`, `.venv/`, and `.env`).
2. Go to [share.streamlit.io](https://share.streamlit.io) and click **New app**.
3. Select your GitHub repository, branch (`main`), and main file path: `app.py`.
4. (Optional) Under **Advanced settings → Secrets**, add your Supabase/PostgreSQL credentials if using a cloud database.
5. Click **Deploy**.

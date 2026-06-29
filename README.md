# 🤖 AI File Assistant Agent

A production-ready autonomous **AI File Assistant Agent** engineered to ingest, parse, analyze, and answer complex queries across multi-format documents including **PDF, DOCX, TXT, CSV, and Excel (.xlsx, .xls)** files.

Built with **FastAPI**, **Google Gemini AI**, and a modern glassmorphic web dashboard.

---

## ✨ Features

- **📄 Multi-Format Document Ingestion**: Seamlessly upload and analyze PDF, DOCX, TXT, Markdown, CSV, and Excel spreadsheets.
- **📊 Structured Tabular Extraction**: Automatically parses sheet layouts, column definitions, data shape, sample previews, and statistical metrics.
- **🧠 Gemini AI Intelligence**: Integration with Google Gemini API (`gemini-2.5-flash`) for multi-turn contextual reasoning, summaries, and analytical synthesis across single or multiple active files.
- **⚡ Autonomous Fallback Engine**: Built-in heuristic analytical engine that delivers document insights even without an API key configured.
- **🎨 Glassmorphic Web Dashboard**: Sleek dark-mode user interface featuring drag-and-drop multi-file uploading, interactive file inspection drawers, quick query suggestions, and syntax-highlighted Markdown chat streaming.

---

## 🛠️ Tech Stack & Architecture

- **Backend Framework**: Python FastAPI + Uvicorn
- **AI Intelligence**: Google Gemini API (`google-genai` SDK)
- **Document Parsers**: `pypdf`, `python-docx`, `openpyxl`, native `csv` engine
- **Frontend UI**: HTML5, Vanilla CSS3 (Glassmorphic Design System), JavaScript (ES6+), Marked.js, Highlight.js, FontAwesome

---

## 🚀 Quick Start Guide

### 1. Clone the Repository
```bash
git clone https://github.com/digitexaai-hash/File_Assistant_Agent.git
cd File_Assistant_Agent
```

### 2. Set Up Virtual Environment & Install Dependencies
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and add your Google Gemini API key:
```bash
cp .env.example .env
```
In `.env`:
```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
PORT=8000
```

### 4. Run the Application
```bash
uvicorn app.main:app --reload --port 8000
```
Open your browser and navigate to: **`http://localhost:8000`**

---

## 📂 Project Directory Structure

```text
File_Assistant_Agent/
├── app/
│   ├── core/
│   │   ├── __init__.py
│   │   └── agent.py              # Gemini AI & Context Query Engine
│   ├── parsers/
│   │   ├── __init__.py
│   │   └── file_parser.py        # Unified PDF/DOCX/TXT/CSV/Excel Parser
│   ├── static/
│   │   ├── css/styles.css        # Glassmorphic Dark Mode Styling
│   │   ├── js/app.js             # UI Interactivity & API Client
│   │   └── index.html            # Main Web App Dashboard
│   └── main.py                   # FastAPI Application Server
├── tests/                        # Synthetic sample files for testing
├── .env.example                  # Environment configuration template
├── .gitignore                    # Git ignore specifications
├── README.md                     # Documentation
└── requirements.txt              # Dependency specifications
```

---

## 🛰️ API Endpoint Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the interactive web application dashboard |
| `POST` | `/api/upload` | Uploads and parses multi-format documents (`multipart/form-data`) |
| `GET` | `/api/files` | Retrieves metadata for all currently loaded documents |
| `DELETE`| `/api/files/{file_id}` | Removes a document from active context memory |
| `POST` | `/api/query` | Executes AI query over loaded document knowledge bases |

---

## 📝 License

Distributed under the MIT License. See `LICENSE` for more information.

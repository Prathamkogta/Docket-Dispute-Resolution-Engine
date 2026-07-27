# Docket — Frictionless Dispute & Chargeback Resolution Engine

An AI-assisted dispute and chargeback resolution engine built for credit card member dispute flows (e.g., American Express chargebacks). Docket auto-gathers transaction evidence, ingests multi-format evidence files (PDF, DOCX, JPG, PNG, TXT) via an OCR pipeline, fairly weighs both card member and merchant perspectives using a deterministic scoring engine, and provides transparent plain-English reasoning powered by Gemini / Claude LLMs.

---

## 🌟 Key Features & Innovations

1. **Multi-Format Evidence Ingestion & OCR:**
   - Supports **PDF**, **DOCX**, **JPG/PNG/BMP/TIFF/WEBP**, and **TXT** evidence files.
   - Powered by a pure-Python OCR stack: **EasyOCR** for scanned documents/images, **PyMuPDF** for PDF rendering, **pdfminer.six** for native digital PDFs, and **python-docx** for Word documents.
   - Includes custom **"Other"** evidence category where users specify custom evidence labels along with supporting attachments.

2. **Deterministic, Auditable Scoring Engine:**
   - Prevents "black-box" LLM bias by calculating outcome splits arithmetically based on structured evidence attributes:
     - `base_weight`: How decisive an evidence type is for a specific Amex reason code.
     - `confidence`: Heuristic score reflecting data density (dates, tracking numbers, invoice references).
     - `contradiction_penalty`: Penalizes conflicting statements or invalid dates.
   - Automatically defers ambiguous or low-evidence disputes to `needs_human_review`.

3. **Transparent Reasoning Layer (LLM + Zero-Dependency Fallback):**
   - Generates natural, human-readable decision summaries using **Google Gemini** (e.g. `gemini-2.5-flash`, `gemini-3.5-flash-lite`) or **Anthropic Claude**.
   - Includes a deterministic, offline template fallback when no LLM API key is present—ensuring zero runtime failures during offline demos or network outages.

4. **Amex Chargeback Guide Alignment:**
   - Implements 22 American Express Merchant Chargeback Reason Codes with rules paraphrased directly from official challenge guidelines.

---

## 🏗️ Architecture

```
dispute-resolution-ai/
├── backend/
│   ├── main.py              # FastAPI application entry & CORS middleware
│   ├── models.py            # SQLAlchemy ORM & Pydantic schemas (Dispute, Evidence)
│   ├── database.py          # SQLite database connection & session setup
│   ├── file_parser.py       # OCR & text extraction (EasyOCR, PyMuPDF, pdfminer, docx)
│   ├── evidence_parser.py   # Rule/NLP fact extractor & confidence scorer
│   ├── scoring_engine.py    # Fair-weighing evidence arithmetic & verdict logic
│   ├── reasoning_engine.py  # Gemini & Claude LLM explanation generator + fallback
│   ├── chargeback_codes.py  # Amex chargeback reason codes & base weight definitions
│   ├── seed_data.py         # Seed dataset populating sample disputes
│   └── routers/
│       └── disputes.py      # REST API endpoints for dispute lifecycle & file uploads
│
└── frontend/
    ├── src/
    │   ├── App.jsx          # Primary UI view routing (Dashboard, New, CaseDetail)
    │   ├── api.js           # Fetch API client (handles JSON & multipart uploads)
    │   ├── styles.css       # Custom design tokens, drop zone UI, & ledger layout
    │   └── components/
    │       ├── Dashboard.jsx   # Active dispute tracker & status overview
    │       ├── NewDispute.jsx  # New dispute filing interface
    │       ├── CaseDetail.jsx  # Case ledger, drag-and-drop file uploader & scale bar
    │       └── StatusBadge.jsx # Color-coded status indicator pills
```

---

## ⚡ Quick Start

### 1. Prerequisites
- Python 3.10+
- Node.js 18+ and `npm`

---

### 2. Backend Setup

Navigate to the `backend` directory, create your environment configuration, and install dependencies:

```bash
cd backend
pip install -r requirements.txt
```

Create a `.env` file in the root project directory (or inside `backend/`):

```env
GEMINI_API_KEY="your_gemini_api_key_here"
GEMINI_MODEL="gemini-2.5-flash"  # Options: gemini-2.5-flash, gemini-3.5-flash-lite, etc.
LLM_TEMPERATURE=0.0
```
*(Note: If no API key is provided, Docket gracefully falls back to structured template explanations).*

Run seed data (optional):
```bash
python seed_data.py
```

Start the FastAPI server:
```bash
uvicorn main:app --reload --port 8000
```
The API will be available at `http://localhost:8000`.

---

### 3. Frontend Setup

In a separate terminal, navigate to the `frontend` directory:

```bash
cd frontend
npm install
npm run dev
```

Open your browser at **`http://localhost:5173`**.

---

## 📡 REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/disputes` | File a new dispute (auto-attaches system transaction record) |
| `GET` | `/disputes` | List all filed disputes and their current status |
| `GET` | `/disputes/{id}` | Get detailed dispute ledger, scores, and reasoning trace |
| `POST` | `/disputes/{id}/evidence` | Submit text-based evidence |
| `POST` | `/disputes/{id}/evidence/upload` | Submit evidence with attached file (PDF, DOCX, JPG, PNG, TXT) |
| `POST` | `/disputes/{id}/resolve` | Run scoring engine and generate decision summary |
| `GET` | `/disputes/reason-codes` | Retrieve Amex reason code reference table |

---

## 🧪 Testing File Uploads & OCR

1. Open a dispute case in the UI (`http://localhost:5173`).
2. Under **Submit Evidence**, choose an evidence type (e.g., *Receipt or invoice*, *Delivery tracking*, or *Other*).
3. Drag & drop a PDF invoice, Word document, or screenshot/photo into the drop zone.
4. If **Other** is selected, enter a descriptive label (e.g., *Signed Rental Agreement*).
5. Click **Add evidence**. The OCR engine extracts text, computes confidence scores, and updates the evidence ledger.
6. Click **Run resolution** to execute the fair-weighing model and generate the final LLM decision summary.

---

## 🛡️ License

Built for American Express AI Dispute Resolution Challenge.

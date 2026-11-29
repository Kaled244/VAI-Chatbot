# VERDICT

VERDICT is a Streamlit-based legal information assistant focused on Philippine law.
It combines a conversational interface with local legal-source retrieval and Google
Gemini responses.

> **Important:** VERDICT provides legal information, not legal advice. It is not a
> substitute for a licensed Philippine lawyer.

## Features

- Philippine-law-aware Gemini conversations
- Seven assistance modes:
  - Legal Chat
  - Situation Analysis
  - Law Search
  - Know Your Rights
  - Document Guide
  - Debate Analysis
  - Lawyer Prep
- Local RAG retrieval from `VERDICT/rag_data/philippine_laws.json`
- Automatic citation extraction for G.R. numbers, Republic Acts, Presidential
  Decrees, Batas Pambansa, and legal articles
- PDF, DOCX, and TXT document uploads
- Case File analysis with category and both-sides controls
- Plain-text and Word (`.docx`) conversation exports
- Model selection and automatic fallback between Gemini models

## Project Structure

```text
VAI-Chatbot/
├── README.md
├── requirements.txt
└── VERDICT/
    ├── app.py                 # Streamlit entry point
    ├── requirements.txt      # Application dependencies
    ├── ai/
    │   ├── client.py          # Gemini client and fallback handling
    │   └── prompts/           # System prompts
    ├── services/
    │   ├── chat.py            # Conversation and prompt assembly
    │   ├── rag.py             # Local legal document retrieval
    │   ├── documents.py       # PDF/DOCX/TXT extraction
    │   ├── citations.py       # Citation detection and links
    │   └── export.py          # TXT/DOCX exports
    ├── ui/
    │   ├── components.py      # Streamlit interface components
    │   └── styles.py          # Application theme
    └── rag_data/
        └── philippine_laws.json
```

## Requirements

- Windows, macOS, or Linux
- Python 3.10 or newer
- A Google Gemini API key
- Internet access

## Setup

From the repository root:

```powershell
cd VERDICT
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create `VERDICT/.env`:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
```

Do not commit API keys or `.env` files.

## Run

With the virtual environment active:

```powershell
streamlit run app.py
```

Streamlit normally opens the app at `http://localhost:8501`.

For activation or command execution from a system shell instead of PowerShell:

```bat
.venv\Scripts\activate.bat
streamlit run app.py
```

## Usage

1. Start the app and enter a question in the chat box.
2. Select a proceeding mode from the left panel.
3. Narrow the context by enabling the relevant jurisdiction categories.
4. Use **Case File** to provide facts and optionally attach a PDF, DOCX, or TXT
   file.
5. Select **Analyze** for a fact-based analysis or **Lawyer Prep** to prepare
   questions for a lawyer.
6. Open Settings to change the Gemini model name.
7. Download the conversation as a plain-text or Word record.

## API Model Behavior

The default model is configured in `VERDICT/ai/client.py`. If the selected model
is unavailable or rate limited, the app tries the configured fallback models.
The model setting is stored only in the current Streamlit session.

## Document Limits

- Supported uploads: PDF, DOCX, and TXT
- Uploaded text is limited to 10,000 characters
- Scanned or image-only PDFs require OCR before text extraction
- Password-protected PDF files are not supported

## Troubleshooting

### `GEMINI_API_KEY not found`

Confirm that `VERDICT/.env` exists and contains a valid key:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
```

Restart Streamlit after changing the `.env` file.

### Gemini API key rejected or rate limited

Verify the key in Google AI Studio, confirm billing/quota settings, wait for the
current limit to reset, or provide a key with access to the selected model.

### Streamlit cannot start

Reinstall dependencies inside the project virtual environment:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
streamlit run app.py
```

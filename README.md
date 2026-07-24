# Universal Bureaucracy Agent 🏛️

A production-style autonomous AI agent that helps citizens navigate government procedures such as passport, driving license, PAN, Aadhaar, certificates, pensions, property registration, and government schemes.

## Architecture

```
Citizen → FastAPI → UniversalBureaucracyAgent
                         ├── Brain (OpenAI Responses API)
                         ├── Planner (task decomposition)
                         ├── Reasoner (continue/retry/stop/replan)
                         ├── Memory (SQLite conversation + profile)
                         ├── AgentState (goal, tasks, results)
                         └── ToolManager
                               ├── EligibilityTool
                               ├── GovernmentSearchTool (DuckDuckGo)
                               ├── FormTool (JSON form drafts)
                               ├── PDFGeneratorTool (ReportLab)
                               ├── RAGTool (ChromaDB + OpenAI embeddings)
                               ├── OCRTool (EasyOCR + pypdf)
                               ├── CalculatorTool
                               └── GovernmentAPITool (placeholder)
```

## Installation

```powershell
cd D:\AGENT_VERSE\universal-bureaucracy-agent
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Add your `OPENAI_API_KEY` in `.env` to enable LLM-powered replies and ChromaDB embeddings.  
Without a key the agent runs with deterministic local fallbacks — fully functional for demos.

## Running

### Console Demo

```powershell
python agent.py "I want to apply for a passport"
```

### FastAPI Backend

```powershell
python app.py
```

- API root: `http://127.0.0.1:8000`
- Swagger docs: `http://127.0.0.1:8000/docs`

### Streamlit Frontend

Start FastAPI first, then in a second terminal:

```powershell
venv\Scripts\activate
streamlit run frontend\streamlit_app.py
```

## Folder Structure

```
universal-bureaucracy-agent/
├── app.py                  FastAPI application
├── agent.py                UniversalBureaucracyAgent orchestrator
├── brain.py                LLM boundary (OpenAI Responses API)
├── config.py               Settings (pydantic + dotenv)
├── memory.py               Conversation, profile, session memory
├── models.py               Pydantic request/response models
├── planner.py              Task plan builder for all 10 procedures
├── prompts.py              System, planning, and summary prompts
├── reasoner.py             Post-tool decision engine
├── state.py                AgentState dataclass
├── task.py                 TaskFactory
├── tool_manager.py         Tool routing and execution
├── requirements.txt
├── README.md
├── .env.example
├── database/
│   ├── database.py         SQLite repository
│   └── memory.db
├── tools/
│   ├── api_tool.py         Government API placeholder
│   ├── calculator_tool.py  Safe AST arithmetic
│   ├── document_tool.py    OCR alias
│   ├── eligibility_tool.py Rule-based eligibility for 10 procedures
│   ├── form_tool.py        JSON form drafts for 10 procedures
│   ├── ocr_tool.py         EasyOCR + pypdf extraction
│   ├── pdf_tool.py         ReportLab PDF generator
│   ├── rag_tool.py         ChromaDB RAG with lexical fallback
│   └── search_tool.py      DuckDuckGo government search
├── utils/
│   ├── helpers.py          slugify, merge_profile, safe_output_path
│   └── logger.py           Structured file + stream logger
├── frontend/
│   └── streamlit_app.py    5-tab Streamlit dashboard
├── data/                   Place PDF/TXT files here for RAG
├── uploads/                Uploaded documents
├── outputs/                Generated PDFs
└── vectorstore/            ChromaDB persistent store
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Health check |
| POST | `/chat` | Main agent conversation |
| POST | `/upload` | Upload document + OCR extraction |
| POST | `/eligibility` | Rule-based eligibility check |
| POST | `/generate-pdf` | Generate checklist/summary PDF |
| POST | `/search` | DuckDuckGo government search |
| POST | `/rag` | Answer from local documents |
| POST | `/form` | Generate JSON form draft |
| GET | `/history` | List conversation sessions |

## Example Requests

```powershell
# Chat
Invoke-RestMethod -Method Post http://127.0.0.1:8000/chat `
  -ContentType "application/json" `
  -Body '{"message":"I want to apply for a passport","user_id":"demo-user"}'

# Eligibility check
Invoke-RestMethod -Method Post http://127.0.0.1:8000/eligibility `
  -ContentType "application/json" `
  -Body '{"procedure":"passport","country":"India","age":30,"documents":["identity proof","address proof"]}'

# Search
Invoke-RestMethod -Method Post http://127.0.0.1:8000/search `
  -ContentType "application/json" `
  -Body '{"query":"passport application India","max_results":5}'
```

## Supported Procedures

| Procedure | Eligibility Rules | Form Fields | RAG Docs |
|-----------|------------------|-------------|----------|
| Passport | ✅ | ✅ | ✅ |
| Driving License | ✅ (min age 18) | ✅ | ✅ |
| PAN Card | ✅ | ✅ | ✅ |
| Aadhaar | ✅ | ✅ | ✅ |
| Birth Certificate | ✅ | ✅ | ✅ |
| Income Certificate | ✅ (min age 18) | ✅ | ✅ |
| Community Certificate | ✅ (min age 18) | ✅ | ✅ |
| Pension | ✅ (min age 60) | ✅ | ✅ |
| Property Registration | ✅ (min age 18) | ✅ | ✅ |
| Government Scheme | ✅ | ✅ | ✅ |

## Screenshots Placeholder

Add screenshots here after running the Streamlit dashboard:

- `docs/screenshot_chat.png` — Chat workflow
- `docs/screenshot_eligibility.png` — Eligibility checker
- `docs/screenshot_upload.png` — Document upload
- `docs/screenshot_pdf.png` — Generated PDF download

## Future Improvements

- Integrate official government APIs (passportindia.gov.in, sarathi.parivahan.gov.in, etc.)
- Add jurisdiction-specific rules per state and district
- Add multilingual support (Hindi, Tamil, Telugu, etc.)
- Add human-in-the-loop approval before final submission
- Add authenticated user accounts with JWT
- Add richer document verification and fraud detection
- Add appointment scheduling integration
- Add WhatsApp/SMS notification for status updates

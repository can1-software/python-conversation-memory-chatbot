# Conversation Memory Chatbot

A memory-enabled conversational AI application built with Python, FastAPI, LangChain, Groq, and SQLite.

The application combines persistent conversation history, sliding window memory, incremental conversation summarization, and real-time response streaming within a modular service-oriented architecture.

## Features

- Persistent conversation memory using SQLite
- Sliding window context management
- Incremental conversation summarization
- Real-time LLM response streaming
- Server-Sent Events (SSE)
- Conversation creation, listing, and deletion
- Cookie-based anonymous session isolation
- Session ownership validation
- Per-visitor and global rate limiting
- Automatic Turkish and English localization
- Secure Markdown rendering
- Interactive API documentation with Swagger
- Responsive web interface

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI |
| AI Framework | LangChain, LCEL |
| LLM Provider | Groq |
| Language Model | GPT-OSS 20B |
| Database | SQLite |
| Database Access | SQLAlchemy |
| Streaming | Server-Sent Events (SSE) |
| Frontend | HTML, Tailwind CSS, Vanilla JavaScript |
| Markdown Rendering | Marked, DOMPurify |
| Configuration | Environment Variables, Python-dotenv |

## System Architecture

```mermaid
flowchart TD
    A[Web Interface] --> B[FastAPI REST API]
    B --> C[Session Ownership Validation]
    C --> D[Rate Limiter]
    D --> E[Chat Service]
    E --> F[Chat Repository]
    E --> G[Summarization Service]
    E --> H[LangChain LCEL Pipeline]
    F --> I[(SQLite Database)]
    G --> H
    H --> J[Groq LLM API]
    J --> H
    H --> E
    E -->|SSE Streaming| A
```

The application separates HTTP handling, business logic, database operations, and LLM communication into independent components.

## Conversation Memory Strategy

The application implements a hybrid conversation memory strategy.

### Sliding Window Memory

Only the latest eight historical messages are included in the active conversation context, reducing unnecessary token consumption.

### Incremental Summarization

Older messages are summarized to preserve important information while reducing the amount of historical content sent to the language model.

Previously summarized messages are tracked to avoid repeatedly processing the same conversation history.

### Persistent Memory

Conversation messages and summaries are stored in SQLite, allowing conversations to survive local application restarts.

## Engineering Decisions

- Implemented custom conversation memory management to replace deprecated LangChain history components.
- Applied Repository and Service patterns to separate application responsibilities.
- Used dependency injection to reduce coupling between components.
- Implemented incremental summarization to reduce redundant processing.
- Used SSE to deliver partial LLM responses without waiting for complete generation.
- Implemented anonymous cookie-based session ownership without requiring user registration.
- Added request limits to reduce excessive LLM API usage.
- Implemented deterministic UI localization without external translation services.

## Project Structure

```text
conversation-memory-chatbot/
├── static/
│   ├── index.html
│   └── script.js
├── main.py
├── chat_repository.py
├── chat_service.py
├── summary_service.py
├── summary_store.py
├── rate_limiter.py
├── langchain_demo.py
├── summary_demo.py
├── sse_demo.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Web interface |
| GET | /health | Application health check |
| POST | /sessions | Create a conversation |
| GET | /sessions | List visitor conversations |
| GET | /sessions/{session_id}/messages | Retrieve conversation history |
| DELETE | /sessions/{session_id} | Delete a conversation |
| POST | /chat/stream | Stream an AI response |

## Getting Started

### 1. Create a virtual environment

```bash
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file using `.env.example` as a template
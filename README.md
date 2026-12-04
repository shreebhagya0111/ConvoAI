# ConvoAI

An AI-powered customer support conversation API built with Python and FastAPI, focused on asynchronous request processing, persistent conversation history, and reliable handling of duplicate requests.

## Overview

ConvoAI accepts customer messages, classifies their intent, generates a contextual support reply, and stores both messages in SQLite. It supports a real LLM through Groq and a deterministic, rule-based mock mode for local development and demonstrations without an API key.

This is a backend prototype, not a live order management or payment system.

## Features

- REST APIs for creating conversations, sending messages and retrieving history.
- Context-aware LLM responses using the latest ten stored messages in Groq mode.
- Structured intent classification and response validation with Pydantic.
- Asynchronous AI requests using asyncio and HTTPX.
- Synchronous database operations offloaded to a thread pool.
- Optional idempotency keys, persistent cached responses and duplicate request protection.
- Atomic conditional updates for concurrent retries after failure.
- Transactional storage of customer and assistant messages.
- AI timeout handling, failure recovery and application logging.
- Interactive API documentation through Swagger UI.
- Automated unit, integration and concurrency tests.

## Technology stack

| Technology | Purpose |
| --- | --- |
| Python 3.14 | Application development (local development version) |
| FastAPI | REST API framework and request validation integration |
| Uvicorn | ASGI server |
| SQLite | Persistent local database |
| SQLAlchemy | ORM, queries and transactions |
| Pydantic / pydantic-settings | Data validation and environment configuration |
| Groq / GPT-OSS 20B | LLM-based intent classification and support replies |
| HTTPX | Asynchronous HTTP requests to Groq |
| asyncio | Non-blocking AI operations and timeout handling |
| Pytest | Automated testing |
| Git | Version control |

## Component architecture

```mermaid
flowchart TD
    C[Client / Swagger UI] --> M[FastAPI application]
    M --> CR[Conversation router]
    M --> MR[Message router]
    MR --> V[Pydantic validation]
    V --> H[Load conversation history]
    H --> K{Idempotency key supplied?}
    K -->|Yes| I[Idempotency service]
    I -->|Completed| R[Cached response]
    I -->|Conflict or processing| E[HTTP 409]
    I -->|Claimed| A[AI service]
    K -->|No| A
    A --> MODE{AI mode}
    MODE -->|mock| MOCK[Rule-based response]
    MODE -->|groq| G[Groq LLM API]
    MOCK --> P[Validated AI response]
    G --> P
    P --> S[Save messages / complete request]
    A -->|Failure| F[Mark claimed request failed / HTTP 503]
    CR --> DB[(SQLite via SQLAlchemy)]
    H --> DB
    I --> DB
    S --> DB
    F --> DB
    S --> R2[HTTP 201 response]
```

## Project structure

```text
ConvoAI/
├── app/
│   ├── main.py                  # Application entry point and routers
│   ├── config.py                # Environment settings
│   ├── database.py              # Engine and session management
│   ├── models.py                # SQLAlchemy database models
│   ├── schemas.py               # Pydantic request and response models
│   ├── logging_config.py        # Centralized logging configuration
│   ├── api/
│   │   ├── conversations.py     # Conversation endpoints
│   │   └── messages.py          # Message processing and history
│   ├── services/
│   │   ├── ai_service.py        # Mock and Groq response generation
│   │   └── idempotency_service.py # Claim, replay, retry and completion
│   └── utils/
│       └── idempotency.py       # SHA-256 request hashing
├── experiments/                # Concurrency and persistence experiments
├── tests/
│   ├── conftest.py
│   ├── test_utils.py
│   ├── test_conversations.py
│   ├── test_messages.py
│   └── test_idempotency.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

Package initialization files and generated local files are omitted from this overview.

## Getting started

Prerequisites: Python (developed using 3.14), Git and a terminal. A Groq API key is optional. No separate database server or frontend is required.

From the project root, using Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

Copy the environment template only on a fresh setup; do not overwrite an existing configured `.env` file. If PowerShell blocks activation, use ` .\venv\Scripts\python.exe ` directly instead of `python` for the install and server commands.

Open [Swagger UI](http://127.0.0.1:8000/docs) or [health endpoint](http://127.0.0.1:8000/health). The SQLite tables are initialized during application startup. Stop the development server with `Ctrl+C`.

### Environment configuration

```dotenv
AI_MODE=mock
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-20b
GROQ_API_URL=https://api.groq.com/openai/v1/chat/completions
```

- `mock`: rule-based responses; no external API calls or contextual reasoning.
- `groq`: real LLM responses using recent conversation history. Set a valid Groq API key and restart the server.

Keep the actual `.env` private. Never commit API keys or local customer databases.

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/` | Application root |
| GET | `/health` | Health check |
| POST | `/conversations` | Create a conversation |
| GET | `/conversations` | List conversations |
| POST | `/conversations/{conversation_id}/messages` | Process a customer message |
| GET | `/conversations/{conversation_id}/messages` | Retrieve conversation history |

### Example workflow

1. In Swagger UI, execute `POST /conversations` with:

```json
{"customer_name": "Demo Customer"}
```

2. Copy the returned conversation ID. Execute `POST /conversations/{conversation_id}/messages` with header `Idempotency-Key: demo-order-001` and body:

```json
{"content": "Where is my order?"}
```

The expected status is `201 Created`. The response contains `customer_message` and `assistant_message`; the assistant message contains the intent `order_status` and a support reply asking for order details. Exact reply text and IDs may vary.

3. Repeat the same request with the same key. The stored response is returned without creating additional messages.
4. Execute `GET /conversations/{conversation_id}/messages`. For this new conversation, exactly two messages should exist.

### Supported intents

`order_status`, `refund_request`, `payment_issue`, `cancellation`, `technical_issue`, `general_support`.

### Response status codes

| Status | Meaning |
| --- | --- |
| 200 | Successful retrieval |
| 201 | Created message pair or replayed successful response |
| 400 | Whitespace-only idempotency key |
| 404 | Conversation not found |
| 409 | Key reused with different content or request already processing |
| 422 | Request validation failure |
| 500 | Message persistence or internal state failure |
| 503 | AI service temporarily unavailable |

## Database design

```mermaid
erDiagram
    CONVERSATIONS ||--o{ MESSAGES : contains
    CONVERSATIONS ||--o{ IDEMPOTENCY_REQUESTS : scopes
    CONVERSATIONS {
        int id PK
        string customer_name
        string status
        datetime created_at
    }
    MESSAGES {
        int id PK
        int conversation_id FK
        string role
        string content
        string intent
        datetime created_at
    }
    IDEMPOTENCY_REQUESTS {
        int id PK
        int conversation_id FK
        string idempotency_key
        string request_hash
        string status
        string response_json
    }
```

The diagram shows the core fields. The combination of conversation ID and idempotency key is unique. The stored request hash detects reuse of a key with different content.

## Concurrency and idempotency

Async AI calls allow other requests to progress while the application waits for network I/O. Blocking SQLAlchemy operations run in a thread pool, and no database session is held open during the AI request.

```mermaid
stateDiagram-v2
    [*] --> processing: Claim new key
    processing --> completed: Commit messages and response
    processing --> failed: Handled failure
    failed --> processing: Atomic conditional retry
    completed --> completed: Replay cached response
```

- New key: claim the request using a database uniqueness constraint.
- Same key and content while processing: return HTTP 409 with a retry hint.
- Same key and content after completion: replay the persisted response.
- Same key with different content: return HTTP 409.
- Failed request: allow the same key and content to retry; an atomic conditional update ensures only one competing retry claims the failed record.
- Successful completion: save both messages and the completed idempotency record in one transaction.

Without an idempotency key, repeated submissions are independent requests. The design prevents duplicate successful message persistence for the tested same-key scenarios; it does not guarantee exactly-once external LLM execution across arbitrary crashes.

## Testing

```powershell
python -m pytest tests -v
```

The local development test suite has reported **29 passing tests**. Tests cover hashing, API validation, conversation and message persistence, idempotency, concurrent retries, and recovery after simulated AI failures and timeouts. Tests use an isolated SQLite database and mocked AI responses rather than requiring live Groq access.

Run the concurrent failure recovery test separately:

```powershell
python -m pytest tests/test_idempotency.py -k concurrent_retries -v -s
```

This test simulates one failed AI call followed by five concurrent retries and verifies that only one retry invokes the AI service and only one customer/assistant message pair is stored.

## Limitations and future improvements

- Add authentication and conversation-level authorization before public deployment.
- Use PostgreSQL for higher concurrent write workloads; SQLite is appropriate for this local prototype.
- Add stale-processing recovery and stronger crash handling.
- Add per-conversation ordering or serialization where required; different keys may be processed concurrently using overlapping history.
- Add rate limiting, monitoring, database migrations and deployment automation.
- Integrate real order and payment systems; the LLM cannot currently verify order status or perform refunds.
- Improve safeguards against misleading AI replies and prompt injection.
- Introduce a frontend if needed; Swagger UI is the current demonstration interface.


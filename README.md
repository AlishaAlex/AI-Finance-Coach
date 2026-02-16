# 💰 AI Personal Finance Decision Coach

An intelligent, full-stack web application that combines a context-aware AI chatbot with a structured financial data backend to deliver personalized finance coaching — powered by the **Claude API**, built on **FastAPI + React**, and deployed on **AWS**.

---

## 🏗️ Architecture Overview

```
┌────────────────────────────────────────────────────────────────┐
│                         React Frontend                         │
│          (Chat UI · Dashboard · Budget Tracker)                │
└──────────────────────┬─────────────────────────────────────────┘
                       │ REST (HTTPS)
┌──────────────────────▼─────────────────────────────────────────┐
│                     FastAPI Backend (EC2)                       │
│         Auth · Chat Endpoints · Finance Analytics              │
└──────────┬───────────────────────────────┬──────────────────────┘
           │                               │
┌──────────▼──────────┐     ┌──────────────▼─────────────────────┐
│   PostgreSQL (RDS)  │     │         Claude API (Anthropic)      │
│  11 Normalized      │     │   Context-aware coaching chatbot    │
│  Tables · 4 Views   │     │   with dynamic prompt injection     │
└──────────┬──────────┘     └─────────────────────────────────────┘
           │
┌──────────▼──────────────────────────────────────────────────────┐
│                     dbt (Staging → Marts)                       │
│    S3-triggered Lambda (< 10s pipeline latency)                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## ✨ Features

- 🤖 **AI Coaching Chatbot** — Claude-powered assistant with dynamic context injection (spending data, goals, account balances) for personalized advice
- 📊 **Real-time Dashboard** — Visualize income, expenses, savings rate, and budget progress
- 🗄️ **Robust Data Model** — 11 normalized PostgreSQL tables + 4 analytics views built for query performance
- ⚡ **Automated Ingestion Pipeline** — S3-triggered AWS Lambda reduces pipeline trigger latency to under 10 seconds
- 🔄 **dbt Transformations** — Staging → Mart layer architecture cuts data prep time by 70%
- 🔐 **Secure Auth** — JWT-based authentication with hashed credentials

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, Recharts |
| Backend | Python 3.11, FastAPI |
| AI | Claude API (Anthropic), Prompt Engineering |
| Database | PostgreSQL (AWS RDS) |
| Data Transformation | dbt, Pandas |
| Cloud | AWS EC2, RDS, S3, Lambda |
| CI/CD | GitHub Actions |
| Containerization | Docker |

---

## 📁 Project Structure

```
ai-finance-coach/
├── app/
│   ├── api/                    # FastAPI route handlers
│   │   ├── chat.py             # /chat endpoint — Claude API integration
│   │   ├── finance.py          # /finance endpoints — analytics & budgets
│   │   └── auth.py             # /auth endpoints — JWT login/register
│   ├── core/
│   │   ├── config.py           # Environment config
│   │   └── database.py         # SQLAlchemy session management
│   ├── models/
│   │   └── schema.py           # SQLAlchemy ORM models (11 tables)
│   └── services/
│       ├── claude_service.py   # Claude API client + prompt builder
│       └── ingestion.py        # Pandas ingestion pipeline
├── dbt/
│   ├── models/
│   │   ├── staging/            # Raw → cleaned layer
│   │   └── marts/              # Business-ready analytics layer
│   └── macros/                 # Reusable dbt macros
├── infra/
│   └── lambda_trigger.py       # S3-triggered Lambda function
├── tests/
│   ├── test_chat.py
│   └── test_finance.py
├── .github/
│   └── workflows/
│       └── ci.yml              # GitHub Actions CI pipeline
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15+
- AWS account (for S3/Lambda/EC2/RDS)
- Anthropic API key

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/ai-finance-coach.git
cd ai-finance-coach
```

### 2. Set Up Environment Variables

```bash
cp .env.example .env
# Fill in your values:
# ANTHROPIC_API_KEY, DATABASE_URL, AWS_ACCESS_KEY_ID, etc.
```

### 3. Run with Docker Compose (Recommended)

```bash
docker-compose up --build
```

App will be available at `http://localhost:8000`

### 4. Manual Setup (Local Dev)

```bash
# Backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload

# Run dbt transformations
cd dbt && dbt run
```

---

## 🗃️ Database Schema

The PostgreSQL schema consists of **11 normalized tables** and **4 analytics views**:

**Core Tables:** `users`, `accounts`, `transactions`, `categories`, `budgets`, `goals`, `income_sources`, `recurring_expenses`, `chat_sessions`, `chat_messages`, `financial_snapshots`

**Analytics Views:** `v_monthly_spending_summary`, `v_budget_vs_actual`, `v_savings_rate`, `v_goal_progress`

---

## 🤖 Claude API Integration

The chatbot uses **dynamic prompt injection** — pulling live financial context from the database before each Claude API call:

```python
# Simplified example — see app/services/claude_service.py
context = build_financial_context(user_id)  # fetches balances, goals, recent spend
prompt = inject_context_into_prompt(user_message, context)
response = claude_client.messages.create(model="claude-opus-4-5-20251101", ...)
```

---

## ⚡ AWS Lambda Pipeline

An S3-triggered Lambda function listens for new CSV uploads and kicks off the ingestion pipeline:

- Upload CSV to S3 → Lambda triggers automatically
- Pandas validates and loads data into PostgreSQL
- dbt runs staging → mart transformations
- End-to-end latency: **< 10 seconds**

---

## 📈 Key Metrics

| Metric | Result |
|---|---|
| Data prep time reduction | 70% (via dbt staging/mart layers) |
| Pipeline trigger latency | < 10 seconds (S3 Lambda) |
| Database tables | 11 normalized + 4 analytics views |

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

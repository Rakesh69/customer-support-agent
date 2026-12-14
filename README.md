# 04. AI Customer Support Agent Using RAG

> Context-aware support bot with policy retrieval, order lookup, guardrails and human handoff.

![Level](https://img.shields.io/badge/level-Intermediate-blue) ![Estimated time](https://img.shields.io/badge/estimated%20time-7--10%20days-orange) ![Status](https://img.shields.io/badge/status-not%20started-lightgrey)

**Project 4 of 10** in the *RAG Learning Roadmap* — a series of practical Retrieval-Augmented Generation projects built on one consistent architecture, going from beginner to expert.

## Overview

An intelligent customer support assistant that retrieves information from company FAQs, product documentation, refund policies, and previous support tickets, answers customer questions, and recommends solutions based on company policy.

## Features

- [ ] Customer support chatbot
- [ ] FAQ and policy knowledge base
- [ ] Ticket context retrieval
- [ ] Order information integration
- [ ] Refund and cancellation policy retrieval
- [ ] Human agent handoff
- [ ] Conversation history

## What you will learn

Context-aware RAG, metadata filtering, hybrid search, API integrations, guardrails.

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 15/16, React, TypeScript |
| UI | Tailwind CSS, shadcn/ui |
| Backend | Python, FastAPI |
| LLM | OpenAI API, Gemini |
| Database | PostgreSQL |
| Auth | NextAuth / Auth.js |
| Deployment | Docker, AWS EC2 |
| Vector DB | Qdrant (dense + sparse hybrid) |
| RAG | LangChain |
| Extras | Tool/function calling, guardrails |

## Architecture

```
Next.js Frontend (React · TypeScript · Tailwind · shadcn/ui)
        │  REST / SSE
        ▼
FastAPI Backend (Auth · REST APIs · background jobs)
        │
        ▼
RAG Pipeline:  Document Loader → Chunking → Embeddings → Retrieval → Reranking → LLM
        │                                         │
        ▼                                         ▼
PostgreSQL (app data)              Qdrant (vector storage)
                                   LLM providers: OpenAI · Gemini
```

Primary RAG framework for this project: **LangChain**.

## Suggested API endpoints

- POST /api/support/chat — customer message → answer
- GET /api/support/conversations/{id}
- POST /api/support/conversations/{id}/handoff — escalate to human
- GET /api/orders/{id} — order lookup (mock/real integration)
- POST /api/kb/articles — manage KB
- POST /api/tickets/import — index past tickets
- WS /ws/agent — human agent live console

## Suggested database tables

- customers
- orders
- tickets
- kb_articles (type: faq/policy/doc)
- conversations (status: bot/human/closed)
- messages
- handoffs

## Suggested folder structure

```
rag-04-customer-support-agent/
├── frontend/                # Next.js app
│   ├── app/
│   ├── components/
│   └── lib/
├── backend/                 # FastAPI app
│   ├── app/
│   │   ├── api/             # routers
│   │   ├── core/            # config, security
│   │   ├── models/          # SQLAlchemy models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # business logic
│   │   └── rag/             # loaders, chunkers, embeddings, retrievers, prompts
│   ├── tests/
│   └── requirements.txt
├── docker-compose.yml
├── .env.example
└── README.md
```

## Implementation milestones

1. [ ] KB ingestion: FAQs, policies, past tickets with metadata (type, product, date)
2. [ ] Hybrid search (BM25/sparse + dense) with metadata filters
3. [ ] Tool calling: order status, refund eligibility
4. [ ] Guardrails: scope, PII redaction, no-hallucinated-policy, confidence threshold
5. [ ] Human handoff + agent console
6. [ ] Conversation memory and analytics

## Stretch goals

- [ ] Intent classification and routing
- [ ] Suggested replies for human agents
- [ ] Sentiment-triggered escalation

## Getting started

```bash
# 1. Clone
git clone https://github.com/Rakesh69/rag-04-customer-support-agent.git
cd rag-04-customer-support-agent

# 2. Configure environment
cp .env.example .env     # add OPENAI_API_KEY, GEMINI_API_KEY, DATABASE_URL, AUTH_SECRET

# 3. Run everything
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API docs: http://localhost:8000/docs

## Environment variables

| Variable | Description |
| --- | --- |
| `OPENAI_API_KEY` | OpenAI API key |
| `GEMINI_API_KEY` | Google Gemini API key |
| `DATABASE_URL` | PostgreSQL connection string |
| `AUTH_SECRET` | Auth.js secret |
| `NEXTAUTH_URL` | Frontend URL |

## Deployment (Docker + AWS EC2)

1. Launch an EC2 instance (Ubuntu) and install Docker + Docker Compose.
2. Clone the repo and create a production `.env`.
3. Run `docker compose -f docker-compose.prod.yml up -d --build`.
4. Put Nginx/Caddy in front for HTTPS and open ports 80/443 in the security group.

## Definition of done

- [ ] All features above are implemented and working end to end
- [ ] Authentication in place
- [ ] Dockerized (`docker compose up` works from a clean clone)
- [ ] Basic tests for the RAG pipeline and API
- [ ] README updated with screenshots/GIF demo and architecture notes
- [ ] Deployed (optional but recommended)

## RAG Learning Roadmap

| # | Project | Level | Estimated time | Link |
| --- | --- | --- | --- | --- |
| 1 | AI PDF Chat Application | Beginner | 4–5 days | [repo](https://github.com/Rakesh69/rag-01-pdf-chat) |
| 2 | AI Knowledge Base & Documentation Assistant | Beginner | 4–5 days | [repo](https://github.com/Rakesh69/rag-02-knowledge-base-assistant) |
| 3 | AI Website Chatbot Using RAG | Beginner | 5–6 days | [repo](https://github.com/Rakesh69/rag-03-website-chatbot) |
| 4 | **AI Customer Support Agent Using RAG** | Intermediate | 7–10 days | [repo](https://github.com/Rakesh69/rag-04-customer-support-agent) |
| 5 | AI SQL Database Assistant Using RAG | Intermediate | 7–8 days | [repo](https://github.com/Rakesh69/rag-05-sql-database-assistant) |
| 6 | AI Research Paper Assistant | Intermediate | 7–10 days | [repo](https://github.com/Rakesh69/rag-06-research-paper-assistant) |
| 7 | Multi-Tenant Enterprise RAG Platform | Advanced | 10–14 days | [repo](https://github.com/Rakesh69/rag-07-multi-tenant-enterprise-platform) |
| 8 | Agentic RAG Research Assistant | Advanced | 10–14 days | [repo](https://github.com/Rakesh69/rag-08-agentic-research-assistant) |
| 9 | Advanced RAG Evaluation & Optimization Platform | Advanced | 7–10 days | [repo](https://github.com/Rakesh69/rag-09-evaluation-optimization-platform) |
| 10 | Enterprise Multimodal RAG Platform | Expert | 15–20 days | [repo](https://github.com/Rakesh69/rag-10-multimodal-enterprise-platform) |

**Total estimated duration:** 76–102 days at ~2–3 hours/day.

⬅️ Previous: [03. AI Website Chatbot Using RAG](https://github.com/Rakesh69/rag-03-website-chatbot)  |  Next: [05. AI SQL Database Assistant Using RAG](https://github.com/Rakesh69/rag-05-sql-database-assistant) ➡️

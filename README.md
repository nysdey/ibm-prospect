# IBM Prospect Intelligence

IBM seller intelligence platform — conversational agent + territory dashboard.

## Quick start

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # fill in your API keys
uvicorn app.main:app --reload
# → http://localhost:8000
# → http://localhost:8000/docs  (Swagger UI)
```

### Frontend
```bash
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

## Required API keys (minimum for Phase 1)
| Key | Where to get it | Used for |
|-----|----------------|---------|
| `ANTHROPIC_API_KEY` | console.anthropic.com | All LLM calls |
| `NEWS_API_KEY` | newsapi.org (free tier) | Company news in meeting prep |
| `SALESFORCE_*` | Your SF org → Settings → API | Account data, opportunities |

Salesforce credentials are optional for local dev — the connectors return realistic mock data when not configured.

## Project structure
```
backend/
  app/
    agent/
      graph.py              # LangGraph orchestrator
      workflows/
        system_prompt.py    # All workflow prompt templates
    api/
      routes/
        agent.py            # POST /api/agent/chat
        accounts.py         # GET/POST /api/accounts/
    connectors/
      salesforce_connector.py
      news_connector.py
    models/
      account.py            # SQLAlchemy models
    services/
      scoring_service.py    # 0-100 account scoring
      import_service.py     # CSV normalization pipeline

frontend/
  src/
    components/
      agent/      AgentPanel      — chat interface
      territory/  TerritoryPanel  — dashboard + scoring
      catalog/    CatalogPanel    — workflow launcher
      shared/     TopNav, Sidebar, TabBar
    api/client.ts             # All API calls
    types/index.ts            # Shared TypeScript types
```

## Phase roadmap
| Phase | What | Status |
|-------|------|--------|
| 1 | Agent + Meeting Prep + News + Salesforce | ✅ Scaffolded |
| 2 | ZoomInfo enrichment + territory scoring | 🔜 |
| 3 | Seismic + full workflow breadth | 🔜 |
| 4 | SalesLoft enrollment + write-back | 🔜 |
| 5 | Intent data + ML scoring | 🔜 |

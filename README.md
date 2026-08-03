# 🌍 VoyageAI

An Agentic AI Multi-Agent Travel Planning System — built to learn agent orchestration,
tool calling, and state management by implementing a real multi-agent workflow.

## Status: 🚧 In progress (Phase 1 — Environment Setup)

## Architecture

```
                    User
                      │
                      ▼
             🎯 Orchestrator Agent
          (Workflow Coordinator)
                      │
      ┌───────────────┼────────────────┐
      │               │                │
      ▼               ▼                ▼
🗺 Destination   🌦 Weather       💰 Budget
    Agent          Agent           Agent
      │               │                │
      └───────────────┼────────────────┘
                      │
                      ▼
             📅 Itinerary Agent
                      │
                      ▼
             ✅ Reviewer Agent
                      │
          ┌───────────┴────────────┐
          │                        │
          ▼                        ▼
     Final Output         Request Revision (loops back)
```

## Tech Stack

- **Language:** Python 3.11+
- **Agent framework:** LangGraph
- **LLM:** Google Gemini (Flash) — provider-swappable by design
- **External data:** Open-Meteo (weather), OpenTripMap (attractions) — free/public APIs only

## Local Setup

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your Gemini API key
   (get one free at https://aistudio.google.com/apikey)
4. Verify setup:
   ```bash
   python app.py
   ```

## Project Structure

```
VoyageAI/
├── agents/        # One file per agent (orchestrator, destination, weather, budget, itinerary, reviewer)
├── tools/         # External API wrappers (weather, attractions) exposed as LangGraph/LangChain tools
├── workflows/     # The LangGraph graph definition — how agents connect and hand off state
├── services/       # Shared business logic used by tools/agents
├── prompts/       # System prompts per agent, kept separate from code for easy iteration
├── models/        # Pydantic schemas — the structured JSON contracts between agents
├── utils/         # Logging, helpers
├── config/        # Settings loader (reads .env)
├── tests/         # Unit tests per agent/tool
└── docs/          # Design notes, decision log
```

## Roadmap

- [x] Phase 0: Concepts (agentic vs. chatbot, LangGraph vs. CrewAI)
- [x] Phase 1: Environment scaffold
- [ ] Phase 1b: First "hello world" LLM call working end-to-end
- [ ] Phase 2: Destination Agent
- [ ] Phase 2: Weather Agent
- [ ] Phase 2: Budget Agent
- [ ] Phase 3: Orchestrator + graph wiring
- [ ] Phase 4: Itinerary Agent
- [ ] Phase 4: Reviewer Agent + revision loop
- [ ] Phase 5: Tests, logging polish, docs, LinkedIn writeup

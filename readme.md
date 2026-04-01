## Q1 — WebSocket + Redis Pub/Sub

Real-time chat backend. User sends a message via WebSocket → published to Redis → background worker streams response back in chunks.

```bash
cd q1_websocket_redis
PIPENV_IGNORE_VIRTUALENVS=1 pipenv install
PIPENV_IGNORE_VIRTUALENVS=1 pipenv run uvicorn main:app
# open http://localhost:8000
```

> Requires Redis running locally: `redis-server`

---

## Q2 — LangGraph Multi-Agent Trip Planner

3 agents (Planner → Budget → Weather) collaborate using LangGraph. Each agent calls a tool and streams its result to the UI as it completes.

```bash
cd q2_langgraph
PIPENV_IGNORE_VIRTUALENVS=1 pipenv install
echo "OPENAI_API_KEY=your_key" > .env
PIPENV_IGNORE_VIRTUALENVS=1 pipenv run uvicorn server:app
# open http://localhost:8000
```

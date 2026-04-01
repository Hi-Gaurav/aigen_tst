import json
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from main import build_graph

load_dotenv()

app = FastAPI()
graph = build_graph()


class PlanRequest(BaseModel):
    message: str


@app.get("/")
def index():
    return FileResponse("index.html")


@app.post("/plan/stream")
def plan_stream(req: PlanRequest):
    def event_stream():
        for update in graph.stream(
            {
                "user_message": req.message,
                "destinations": [],
                "itinerary": "",
                "budget": {},
                "weather": {},
                "current_agent": "planner",
                "need_more_info": False,
            },
            stream_mode="updates",
        ):
            for agent, state in update.items():
                if agent == "planner":
                    payload = {"agent": "planner", "itinerary": state.get("itinerary", "")}
                elif agent == "budget":
                    payload = {"agent": "budget", "budget_summary": state.get("budget", {}).get("summary", "")}
                elif agent == "weather":
                    payload = {"agent": "weather", "weather_advice": state.get("weather", {}).get("advice", "")}
                else:
                    continue
                yield f"data: {json.dumps(payload)}\n\n"

        yield "data: {\"agent\": \"done\"}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")

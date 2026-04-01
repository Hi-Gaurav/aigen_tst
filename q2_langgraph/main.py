import json
from datetime import date
from dotenv import load_dotenv
from typing import TypedDict, Literal
from langgraph.graph import StateGraph
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

TODAY = date.today().strftime("%B %d, %Y")
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


def search_destinations(query: str) -> list[str]:
    response = llm.invoke([
        SystemMessage(content=f"Today is {TODAY}. You are a travel expert. Return exactly 3 destination city names as a comma-separated list. No extra text."),
        HumanMessage(content=f"Suggest 3 destinations for: {query}"),
    ])
    return [d.strip() for d in response.content.split(",")]

def get_prices(destination: str, dates: str) -> dict:
    response = llm.invoke([
        SystemMessage(content=(
            f"Today is {TODAY}. You are a travel pricing expert. "
            "Extract travel dates from the user request if present, otherwise assume a typical travel period soon. "
            "Return a JSON object with keys: "
            "flight (int, USD), hotel_per_night (int, USD), total_estimate (int, USD for 5 nights). "
            "Return only valid JSON, no extra text."
        )),
        HumanMessage(content=f"Estimate travel costs to {destination}. User request: {dates}"),
    ])
    try:
        return json.loads(response.content)
    except Exception:
        return {"flight": 0, "hotel_per_night": 0, "total_estimate": 0}

def get_forecast(destination: str, dates: str) -> dict:
    response = llm.invoke([
        SystemMessage(content=(
            f"Today is {TODAY}. You are a weather expert. "
            "Extract travel dates from the user request if present, otherwise assume a typical travel period soon. "
            "Return a JSON object with keys: "
            "avg_temp (string), conditions (string), rain_chance (string as percentage). "
            "Return only valid JSON, no extra text."
        )),
        HumanMessage(content=f"What is the weather like in {destination}? User request: {dates}"),
    ])
    try:
        return json.loads(response.content)
    except Exception:
        return {"avg_temp": "N/A", "conditions": "N/A", "rain_chance": "N/A"}


class TripState(TypedDict):
    user_message: str
    destinations: list[str]
    itinerary: str
    budget: dict
    weather: dict
    current_agent: str
    need_more_info: bool


def planner_agent(state: TripState) -> dict:
    destinations = search_destinations(state["user_message"])

    response = llm.invoke([
        SystemMessage(content=(
            f"Today is {TODAY}. You are a travel planner. First pick the best destination from the given options "
            "based on the user's request, then create a concise day-by-day itinerary for it. "
            "Start your response with 'Destination: <chosen city>' on the first line."
        )),
        HumanMessage(content=(
            f"User request: {state['user_message']}\n"
            f"Available destinations: {', '.join(destinations)}"
        )),
    ])

    lines = response.content.strip().splitlines()
    chosen = destinations[0]
    if lines and lines[0].lower().startswith("destination:"):
        chosen = lines[0].split(":", 1)[1].strip()

    return {
        "destinations": [chosen],
        "itinerary": "\n".join(lines[1:]).strip(),
        "current_agent": "budget",
        "need_more_info": False,
    }

def budget_agent(state: TripState) -> dict:
    destination = state["destinations"][0] if state["destinations"] else "Unknown"
    prices = get_prices(destination, dates=state["user_message"])

    response = llm.invoke([
        SystemMessage(content="You are a budget analyst for travel. Summarize the cost breakdown clearly."),
        HumanMessage(content=f"Destination: {destination}\nPrices: {prices}\nItinerary: {state['itinerary']}"),
    ])

    return {
        "budget": {**prices, "summary": response.content},
        "current_agent": "weather",
    }

def weather_agent(state: TripState) -> dict:
    destination = state["destinations"][0] if state["destinations"] else "Unknown"
    forecast = get_forecast(destination, dates=state["user_message"])

    response = llm.invoke([
        SystemMessage(content="You are a weather advisor for travelers. Give practical packing and activity tips."),
        HumanMessage(content=f"Destination: {destination}\nForecast: {forecast}\nItinerary: {state['itinerary']}"),
    ])

    return {
        "weather": {**forecast, "advice": response.content},
        "current_agent": "end",
    }


def route_next(state: TripState) -> Literal["planner", "budget", "weather", "__end__"]:
    if state.get("need_more_info"):
        return "planner"
    agent = state["current_agent"]
    if agent == "budget":
        return "budget"
    if agent == "weather":
        return "weather"
    return "__end__"


def build_graph():
    graph = StateGraph(TripState)

    graph.add_node("planner", planner_agent)
    graph.add_node("budget", budget_agent)
    graph.add_node("weather", weather_agent)

    graph.set_entry_point("planner")

    graph.add_conditional_edges("planner", route_next)
    graph.add_conditional_edges("budget", route_next)
    graph.add_conditional_edges("weather", route_next)

    return graph.compile()


if __name__ == "__main__":
    app = build_graph()
    result = app.invoke({
        "user_message": "Plan a 5-day trip to somewhere warm, budget under $2000",
        "destinations": [],
        "itinerary": "",
        "budget": {},
        "weather": {},
        "current_agent": "planner",
        "need_more_info": False,
    })

    print("\n=== ITINERARY ===")
    print(result["itinerary"])
    print("\n=== BUDGET ===")
    print(result["budget"])
    print("\n=== WEATHER ===")
    print(result["weather"])

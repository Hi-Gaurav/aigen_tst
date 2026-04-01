import asyncio
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
import redis.asyncio as aioredis

redis_client = aioredis.from_url("redis://localhost:6379")

message_store: dict[str, list] = {}


async def handle_message(message: dict):
    user_id = message["user_id"]
    thread_id = message["thread_id"]
    channel = f"chat:{user_id}"

    chunks = [
        "Processing your request...",
        "Generating response...",
        "Here is the result.",
    ]

    for chunk in chunks:
        await asyncio.sleep(0.5)
        await redis_client.publish(channel, json.dumps({
            "type": "chunk",
            "thread_id": thread_id,
            "content": chunk,
        }))

    await redis_client.publish(channel, json.dumps({
        "type": "done",
        "thread_id": thread_id,
    }))


async def process_messages():
    pubsub = redis_client.pubsub()
    await pubsub.subscribe("processing")

    async for redis_message in pubsub.listen():
        if redis_message["type"] != "message":
            continue

        try:
            message = json.loads(redis_message["data"])
        except json.JSONDecodeError:
            continue

        asyncio.create_task(handle_message(message))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(process_messages())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan)


@app.get("/")
def index():
    return FileResponse("index.html")


@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await websocket.accept()

    pubsub = redis_client.pubsub()
    await pubsub.subscribe(f"chat:{user_id}")

    async def receive_from_client():
        async for data in websocket.iter_text():
            try:
                message = json.loads(data)
            except json.JSONDecodeError:
                continue

            thread_id = message.get("thread_id", "default")

            message_store.setdefault(thread_id, []).append(message)

            await redis_client.publish("processing", json.dumps({
                "user_id": user_id,
                "thread_id": thread_id,
                "content": message.get("content", ""),
            }))

    async def listen_from_redis():
        async for redis_message in pubsub.listen():
            if redis_message["type"] == "message":
                await websocket.send_text(redis_message["data"].decode())

    try:
        await asyncio.wait(
            [
                asyncio.create_task(receive_from_client()),
                asyncio.create_task(listen_from_redis()),
            ],
            return_when=asyncio.FIRST_EXCEPTION,
        )
    except WebSocketDisconnect:
        pass
    finally:
        await pubsub.unsubscribe(f"chat:{user_id}")
        await pubsub.aclose()

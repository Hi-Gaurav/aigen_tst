import asyncio
import json
import websockets

USER_ID = "user123"
THREAD_ID = "thread_abc"
WS_URL = f"ws://localhost:8000/ws/{USER_ID}"


async def main():
    async with websockets.connect(WS_URL) as ws:
        print(f"Connected as {USER_ID}")

        message = {"user_id": USER_ID, "thread_id": THREAD_ID, "content": "Hello, world!"}
        await ws.send(json.dumps(message))
        print(f"Sent: {message['content']}")

        async for raw in ws:
            data = json.loads(raw)
            if data["type"] == "chunk":
                print(f"  CHUNK: {data['content']}")
            elif data["type"] == "done":
                print("  DONE")
                break


asyncio.run(main())

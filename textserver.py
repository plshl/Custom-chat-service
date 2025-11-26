import asyncio
import json
import websockets

HOST = "127.0.0.1"
PORT = 8765

clients = set()

async def handler(ws):
    print("Client connected")
    clients.add(ws)
    try:
        async for message in ws:
            try:
                data = json.loads(message)
            except Exception:
                continue

            # Broadcast to all clients safely
            out = json.dumps(data)
            disconnected = set()
            for c in clients:
                try:
                    await c.send(out)
                except Exception:
                    disconnected.add(c)
            # Remove disconnected clients
            clients.difference_update(disconnected)
    finally:
        clients.remove(ws)
        print("Client disconnected")

async def main():
    print(f"Server running on ws://{HOST}:{PORT}")
    async with websockets.serve(handler, HOST, PORT):
        await asyncio.Future()  # run forever

asyncio.run(main())

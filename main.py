from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI()

# Stores currently online users: {"alice": websocket_connection, ...}
active_users: dict[str, WebSocket] = {}


@app.get("/")
def home():
    return {"status": "WhatsApp server is running!"}


@app.websocket("/ws/{username}")
async def chat_endpoint(websocket: WebSocket, username: str):
    # 1. Accept the incoming connection and save the user in our dict
    await websocket.accept()
    active_users[username] = websocket
    print(f"{username} connected. Online: {list(active_users.keys())}")

    try:
        # 2. Keep listening for messages from this user forever
        while True:
            data = await websocket.receive_json()
            recipient = data["to"]
            text = data["text"]

            # 3. If the recipient is online, forward the message to them
            if recipient in active_users:
                await active_users[recipient].send_json({
                    "from": username,
                    "text": text,
                })
            else:
                await websocket.send_json({
                    "from": "System",
                    "text": f"{recipient} is offline right now.",
                })

    except WebSocketDisconnect:
        # 4. Clean up when the user closes the tab
        del active_users[username]
        print(f"{username} disconnected.")
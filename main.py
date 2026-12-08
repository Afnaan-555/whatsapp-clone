import sqlite3
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

app = FastAPI()
active_users: dict[str, WebSocket] = {}
DB_FILE = "chat.db"

@app.get("/")
def home():
    return FileResponse("index.html")

def init_db():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT NOT NULL,
            receiver TEXT NOT NULL,
            text TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def save_message(sender: str, receiver: str, text: str):
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        "INSERT INTO messages (sender, receiver, text) VALUES (?, ?, ?)",
        (sender, receiver, text),
    )
    conn.commit()
    conn.close()


init_db()


@app.get("/")
def home():
    return {"status": "WhatsApp server is running!"}


@app.get("/messages/{user1}/{user2}")
def get_messages(user1: str, user2: str):
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute(
        """
        SELECT sender, receiver, text, timestamp
        FROM messages
        WHERE (sender = ? AND receiver = ?) OR (sender = ? AND receiver = ?)
        ORDER BY id ASC
        """,
        (user1, user2, user2, user1),
    ).fetchall()
    conn.close()

    return [
        {"from": r[0], "to": r[1], "text": r[2], "timestamp": r[3]}
        for r in rows
    ]


@app.websocket("/ws/{username}")
async def chat_endpoint(websocket: WebSocket, username: str):
    await websocket.accept()
    active_users[username] = websocket
    print(f"{username} connected. Online: {list(active_users.keys())}")

    try:
        while True:
            data = await websocket.receive_json()
            recipient = data["to"]
            text = data["text"]

            # Save every message to SQLite first (even if recipient is offline)
            save_message(username, recipient, text)

            if recipient in active_users:
                await active_users[recipient].send_json({
                    "from": username,
                    "text": text,
                })
            else:
                await websocket.send_json({
                    "from": "System",
                    "text": f"{recipient} is offline, but your message was saved.",
                })

    except WebSocketDisconnect:
        del active_users[username]
        print(f"{username} disconnected.")
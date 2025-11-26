# client.py
# Tkinter GUI chat client using websocket-client
#1111 Requirements: websocket-client
#
# Usage:
#  - Edit SERVER variable to point to your Replit websocket URL or local server.
#    Example local: ws://127.0.0.1:8765
#    Example repl (no SSL): ws://your-repl-name.username.repl.co
#    If your Replit uses wss, use wss://...
#
# Build with:
#   python -m PyInstaller --onefile client.py

import tkinter as tk
from tkinter.scrolledtext import ScrolledText
import threading
import queue
import json
import time
from websocket import WebSocketApp

# ----- CONFIG -----
SERVER = "ws://127.0.0.1:8765"
RECONNECT_DELAY = 3  # seconds
# ------------------

class ChatClient:
    def __init__(self, master):
        self.master = master
        master.title("Chat (made by Dante)")

        # Name entry
        top = tk.Frame(master)
        top.pack(fill="x", padx=6, pady=4)
        tk.Label(top, text="Name:").pack(side="left")
        self.name_var = tk.StringVar(value="Anonymous")
        self.name_entry = tk.Entry(top, textvariable=self.name_var, width=20)
        self.name_entry.pack(side="left", padx=(4,12))

        # Connect/Disconnect
        self.conn_btn = tk.Button(top, text="Connect", command=self.toggle_connection)
        self.conn_btn.pack(side="left")

        # Messages area
        self.chat = ScrolledText(master, state="disabled", height=18, width=60)
        self.chat.pack(padx=6, pady=(4,0))

        # Bottom send area
        bottom = tk.Frame(master)
        bottom.pack(fill="x", padx=6, pady=6)
        self.msg_entry = tk.Entry(bottom)
        self.msg_entry.pack(side="left", fill="x", expand=True)
        self.msg_entry.bind("<Return>", lambda e: self.send_message())
        send_btn = tk.Button(bottom, text="Send", command=self.send_message)
        send_btn.pack(side="left", padx=(6,0))

        # Threading / websocket
        self.ws_app = None
        self.ws_thread = None
        self.incoming = queue.Queue()
        self.connected = False
        self.should_run = False

        # Periodically flush incoming queue to UI
        self.master.after(100, self.flush_incoming)

    # UI helpers
    def log(self, text):
        self.chat.configure(state="normal")
        self.chat.insert("end", text + "\n")
        self.chat.configure(state="disabled")
        self.chat.yview("end")

    # WebSocket callbacks
    def on_open(self, ws):
        self.incoming.put("[connected]")
        self.connected = True

    def on_close(self, ws, close_status_code, close_msg):
        self.incoming.put("[disconnected]")
        self.connected = False

    def on_message(self, ws, message):
        # Expect message to be JSON
        try:
            data = json.loads(message)
            name = data.get("name", "Anon")
            msg = data.get("message", "")
            stamp = data.get("time", "")
            if stamp:
                line = f"{name} | {msg} | {stamp}"
            else:
                line = f"{name} | {msg}"
        except Exception:
            line = message
        self.incoming.put(line)

    def on_error(self, ws, error):
        self.incoming.put(f"[error] {error}")

    # Start websocket in background thread
    def start_ws(self):
        while self.should_run:
            try:
                self.ws_app = WebSocketApp(
                    SERVER,
                    on_open=self.on_open,
                    on_message=self.on_message,
                    on_close=self.on_close,
                    on_error=self.on_error,
                )
                # run_forever blocks, so we run it inside this thread
                self.ws_app.run_forever()
            except Exception as e:
                self.incoming.put(f"[ws exception] {e}")
            if self.should_run:
                time.sleep(RECONNECT_DELAY)

    def connect(self):
        if self.connected:
            return
        self.should_run = True
        self.ws_thread = threading.Thread(target=self.start_ws, daemon=True)
        self.ws_thread.start()
        self.conn_btn.config(text="Disconnect")

    def disconnect(self):
        self.should_run = False
        try:
            if self.ws_app:
                self.ws_app.close()
        except Exception:
            pass
        self.conn_btn.config(text="Connect")
        self.connected = False

    def toggle_connection(self):
        if self.should_run:
            self.disconnect()
        else:
            self.connect()

    def send_message(self):
        text = self.msg_entry.get().strip()
        if not text:
            return
        payload = {"name": self.name_var.get() or "Anonymous", "message": text, "time": time.strftime("%H:%M:%S")}
        try:
            if self.ws_app and self.connected:
                self.ws_app.send(json.dumps(payload))
            else:
                self.incoming.put("[not connected]")
        except Exception as e:
            self.incoming.put(f"[send error] {e}")
        self.msg_entry.delete(0, "end")

    def flush_incoming(self):
        try:
            while True:
                line = self.incoming.get_nowait()
                self.log(line)
        except queue.Empty:
            pass
        self.master.after(100, self.flush_incoming)


if __name__ == "__main__":
    root = tk.Tk()
    app = ChatClient(root)
    root.mainloop()

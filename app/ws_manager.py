
import asyncio
from fastapi import WebSocket
from typing import Any, Dict, List

class WSManager:
    def __init__(self):
        self._clients: List[WebSocket] = []
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        async with self._lock:
            self._clients.append(ws)

    async def disconnect(self, ws: WebSocket):
        async with self._lock:
            if ws in self._clients:
                self._clients.remove(ws)

    async def broadcast(self, msg: Dict[str, Any]):
        async with self._lock:
            clients = list(self._clients)
        for ws in clients:
            try:
                await ws.send_json(msg)
            except Exception:
                pass

def threadsafe_broadcast(loop: asyncio.AbstractEventLoop, ws_manager: WSManager, msg: Dict[str, Any]):
    async def _send():
        await ws_manager.broadcast(msg)
    loop.call_soon_threadsafe(asyncio.create_task, _send())

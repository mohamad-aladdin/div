import threading
import queue
from typing import Dict, Optional

import paramiko

from .database import SessionLocal
from .db_ops import add_event
from .ws_manager import WSManager, threadsafe_broadcast

class DeviceWorker:
    def __init__(self, loop, ws_manager: WSManager, device_row: Dict):
        self.loop = loop
        self.ws_manager = ws_manager
        self.device = device_row

        self._q: "queue.Queue[Dict]" = queue.Queue()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._client: Optional[paramiko.SSHClient] = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def enqueue_command(self, command_id: str, command: str):
        self._q.put({"type": "cmd", "command_id": command_id, "command": command})

    def _connect(self):
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        if self.device.get("use_key_auth", True):
            key_path = r"/home/mohamad/.ssh/ubnt_rsa"
            client.connect(
                hostname=self.device["ip"],
                port=self.device["port"],
                username=self.device["username"],
                timeout=10,
                banner_timeout=10,
                auth_timeout=10,
                key_filename=key_path,
                look_for_keys=False,
                allow_agent=False,
                disabled_algorithms={"pubkeys": ["rsa-sha2-256", "rsa-sha2-512"]}
            )

        else:
            # 🔑 اتصال باستخدام كلمة المرور
            client.connect(
                hostname=self.device["ip"],
                port=self.device["port"],
                username=self.device["username"],
                password=self.device["password"],
                timeout=10,
                banner_timeout=10,
                auth_timeout=10,
            )
        return client

    def _run(self):
        device_id = self.device["id"]
        try:
            threadsafe_broadcast(self.loop, self.ws_manager, {"type": "device_status", "device_id": device_id, "status": "connecting"})
            self._client = self._connect()
            threadsafe_broadcast(self.loop, self.ws_manager, {"type": "device_status", "device_id": device_id, "status": "connected"})
            db = SessionLocal()
            try:
                add_event(db, device_id=device_id, event_type="connect", response=f"connected (key_auth={self.device.get('use_key_auth')})")
            finally:
                db.close()
        except Exception as e:
            raise e
            threadsafe_broadcast(self.loop, self.ws_manager, {"type": "device_status", "device_id": device_id, "status": "error", "error": str(e)})
            return

        while not self._stop.is_set():
            item = self._q.get()
            if item.get("type") == "cmd":
                stdin, stdout, stderr = self._client.exec_command(item["command"])
                out = stdout.read().decode(errors="ignore")
                err = stderr.read().decode(errors="ignore")

                db = SessionLocal()
                try:
                    add_event(db, device_id=device_id, event_type="output", response=out or err)
                finally:
                    db.close()

                threadsafe_broadcast(self.loop, self.ws_manager, {
                    "type": "command_output",
                    "device_id": device_id,
                    "data": out or err,
                })

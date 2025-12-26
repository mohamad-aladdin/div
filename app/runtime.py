import threading
from typing import Dict
import asyncio
import uuid

from .database import SessionLocal
from .db_models import Device
from .ssh_worker import DeviceWorker
from .ws_manager import WSManager

_workers: Dict[int, DeviceWorker] = {}
_lock = threading.Lock()

def get_or_create_worker(loop: asyncio.AbstractEventLoop, ws_manager: WSManager, device_id: int) -> DeviceWorker:
    with _lock:
        if device_id in _workers:
            return _workers[device_id]

        db = SessionLocal()
        try:
            d = db.query(Device).filter(Device.id == device_id).first()
            if not d:
                raise ValueError("device not found")

            worker = DeviceWorker(
                loop=loop,
                ws_manager=ws_manager,
                device_row={
                    "id": d.id,
                    "name": d.name,
                    "mac": d.mac,
                    "ip": d.ip,
                    "port": d.port,
                    "username": d.username,
                    "password": d.password,
                    "use_key_auth": d.use_key_auth,
                    "status": d.status,
                },
            )
            worker.start()
            _workers[device_id] = worker
            return worker
        finally:
            db.close()

def generate_command_id() -> str:
    return str(uuid.uuid4())

import threading
import asyncio
from typing import Dict, Any

from app.database import SessionLocal
from app.db_ops import upsert_device_from_discovery, add_event
from app.ws_manager import WSManager, threadsafe_broadcast
from app.discovery import discovery_device


class DiscoveryThread(threading.Thread):
    daemon = True

    def __init__(self, loop: asyncio.AbstractEventLoop, ws_manager: WSManager):
        super().__init__()
        self.loop = loop
        self.ws_manager = ws_manager
        self._stop = threading.Event()

    def run(self):
        gen = discovery_device.discover_forever()
        while not self._stop.is_set():
            try:
                dev: Dict[str, Any] = next(gen)
            except StopIteration:
                break
            except Exception:
                continue

            mac = dev.get("mac")
            if not mac:
                continue

            ip = dev.get("ip") or dev.get("host")
            if not ip:
                continue

            db = SessionLocal()
            try:
                device, created = upsert_device_from_discovery(
                    db,
                    name=dev.get("name", "Unknown"),
                    mac=mac,
                    ip=ip,
                    port=int(dev.get("port", 22)),
                    username=dev.get("username", "root"),
                    password=dev.get("password", "password"),
                    use_key_auth=dev.get("use_key_auth", True),
                )

                add_event(
                    db,
                    device_id=device.id,
                    event_type="discovery_seen",
                    response=f"discovery saw device mac={mac} -> key_auth={device.use_key_auth}",
                )

                threadsafe_broadcast(self.loop, self.ws_manager, {
                    "type": "device_discovered",
                    "device": {
                        "id": device.id,
                        "name": device.name,
                        "mac": device.mac,
                        "ip": device.ip,
                        "port": device.port,
                        "username": device.username,
                        "use_key_auth": device.use_key_auth,
                        "status": device.status,
                    },
                    "created": created,
                })
            finally:
                db.close()

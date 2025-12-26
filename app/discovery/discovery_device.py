import time
from typing import Dict, Generator
from app.discovery.discover import Discovery

c = Discovery()

def discover_forever() -> Generator[Dict, None, None]:
    while True:
        for dev in c.discover():
            mac = dev.get("mac", "").strip().lower()
            model = dev.get("model", "").strip().lower()

            if not mac:
                continue
            if model == "litebeam m5":
                yield dev
        time.sleep(20)

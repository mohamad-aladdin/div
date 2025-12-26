from fastapi import FastAPI
import asyncio

from starlette.middleware.cors import CORSMiddleware

from .database import Base, engine, SessionLocal
from .ws_manager import WSManager
from .routes import router
from app.discovery.discovery_thread import DiscoveryThread
from .db_ops import set_all_devices_stored

app = FastAPI(title="SSH Manager API", version="3.0.0")

app.state.ws_manager = WSManager()
app.state.loop = None
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# إنشاء الجداول
Base.metadata.create_all(bind=engine)

@app.on_event("startup")
async def startup():
    # احفظ loop للبث من داخل Threads
    app.state.loop = asyncio.get_running_loop()

    # ✅ عند بدء التطبيق: اجعل كل الأجهزة "مخزن"
    db = SessionLocal()
    try:
        set_all_devices_stored(db)
    finally:
        db.close()

    # شغّل Thread الاكتشاف الدائم
    DiscoveryThread(loop=app.state.loop, ws_manager=app.state.ws_manager).start()

app.include_router(router)

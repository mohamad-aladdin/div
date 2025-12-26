import asyncio
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, Request
from sqlalchemy.orm import Session

from .database import SessionLocal
from .db_models import Device, EventLog
from .schemas import DeviceCreate, CommandCreate
from .ws_manager import WSManager
from .runtime import get_or_create_worker, generate_command_id
from .db_ops import upsert_device_from_db, add_event

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_ws_manager(request: Request) -> WSManager:
    return request.app.state.ws_manager

@router.get("/devices")
def list_devices(db: Session = Depends(get_db)):
    return [{
        "id": d.id,
        "name": d.name,
        "mac": d.mac,
        "ip": d.ip,
        "port": d.port,
        "username": d.username,
        "use_key_auth": d.use_key_auth,
        "status": d.status,
        "created_at": d.created_at.isoformat(),
    } for d in db.query(Device).order_by(Device.id.desc()).all()]

@router.post("/devices")
def add_device(payload: DeviceCreate, db: Session = Depends(get_db)):
    d, created = upsert_device_from_db(
        db,
        name=payload.name,
        mac=payload.mac,
        ip=payload.ip,
        port=payload.port,
        username=payload.username,
        password=payload.password,
        use_key_auth=payload.use_key_auth,
    )
    if created:
        add_event(db, device_id=d.id, event_type="device_added", response="manual add (stored)")
    return {"id": d.id, "created": created}

@router.post("/devices/{device_id}/connect")
def connect_device(device_id: int, request: Request, ws_manager: WSManager = Depends(get_ws_manager)):
    loop = request.app.state.loop
    try:
        get_or_create_worker(loop, ws_manager, device_id)
    except ValueError:
        raise HTTPException(404, "device not found")
    return {"ok": True}

@router.post("/devices/{device_id}/commands")
def send_command(device_id: int, payload: CommandCreate, request: Request, ws_manager: WSManager = Depends(get_ws_manager)):
    loop = request.app.state.loop
    worker = get_or_create_worker(loop, ws_manager, device_id)
    command_id = generate_command_id()
    worker.enqueue_command(command_id, payload.command)
    return {"command_id": command_id}

@router.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    ws_manager: WSManager = ws.app.state.ws_manager
    await ws_manager.connect(ws)
    try:
        db = SessionLocal()
        try:
            devices = db.query(Device).order_by(Device.id.desc()).all()
            await ws.send_json({
                "type": "snapshot",
                "devices": [{
                    "id": d.id,
                    "name": d.name,
                    "mac": d.mac,
                    "ip": d.ip,
                    "port": d.port,
                    "username": d.username,
                    "use_key_auth": d.use_key_auth,
                    "status": d.status,
                } for d in devices],
            })
        finally:
            db.close()

        await asyncio.Event().wait()
    except WebSocketDisconnect:
        pass
    finally:
        await ws_manager.disconnect(ws)

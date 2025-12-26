from sqlalchemy.orm import Session
from .db_models import Device, EventLog
from .constants import STATUS_STORED, STATUS_DISCOVERED_NEW

def add_event(db: Session, *, device_id: int, event_type: str,
              command: str | None = None, response: str | None = None, stream: str | None = None):
    ev = EventLog(
        device_id=device_id,
        event_type=event_type,
        command=command,
        response=response,
        stream=stream,
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev

def upsert_device_from_db(
    db: Session,
    *,
    name: str,
    mac: str,
    ip: str,
    port: int,
    username: str,
    password: str,
    use_key_auth: bool,
):
    existing = db.query(Device).filter(Device.mac == mac).first()
    if existing:
        changed = False
        if existing.name != name:
            existing.name = name; changed = True
        if existing.ip != ip:
            existing.ip = ip; changed = True
        if existing.port != port:
            existing.port = port; changed = True
        if existing.username != username:
            existing.username = username; changed = True
        if existing.password != password:
            existing.password = password; changed = True
        if existing.use_key_auth != use_key_auth:
            existing.use_key_auth = use_key_auth; changed = True
        if existing.status != STATUS_STORED:
            existing.status = STATUS_STORED; changed = True
        if changed:
            db.commit()
            db.refresh(existing)
        return existing, False

    dev = Device(
        name=name,
        mac=mac,
        ip=ip,
        port=port,
        username=username,
        password=password,
        use_key_auth=use_key_auth,
        status=STATUS_STORED,
    )
    db.add(dev)
    db.commit()
    db.refresh(dev)
    return dev, True

def upsert_device_from_discovery(
    db: Session,
    *,
    name: str,
    mac: str,
    ip: str,
    port: int,
    username: str,
    password: str,
    use_key_auth: bool = True,
):
    existing = db.query(Device).filter(Device.mac == mac).first()
    if existing:
        changed = False
        if existing.name != name:
            existing.name = name; changed = True
        if existing.ip != ip:
            existing.ip = ip; changed = True
        if existing.port != port:
            existing.port = port; changed = True
        if existing.username != username:
            existing.username = username; changed = True
        if password and existing.password != password:
            existing.password = password; changed = True
        if existing.use_key_auth != use_key_auth:
            existing.use_key_auth = use_key_auth; changed = True
        if existing.status != STATUS_DISCOVERED_NEW:
            existing.status = STATUS_DISCOVERED_NEW; changed = True
        if changed:
            db.commit()
            db.refresh(existing)
        return existing, False

    dev = Device(
        name=name,
        mac=mac,
        ip=ip,
        port=port,
        username=username,
        password=password,
        use_key_auth=use_key_auth,
        status=STATUS_DISCOVERED_NEW,
    )
    db.add(dev)
    db.commit()
    db.refresh(dev)
    return dev, True

def set_all_devices_stored(db: Session):
    db.query(Device).update({Device.status: STATUS_STORED})
    db.commit()

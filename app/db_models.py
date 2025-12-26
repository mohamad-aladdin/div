from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Index, Boolean
from datetime import datetime
from .database import Base

class Device(Base):
    """جدول الأجهزة."""
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True)
    name = Column(String(120), nullable=False)

    # MAC فريد لكل جهاز (مفتاح التطابق)
    mac = Column(String(64), nullable=False, unique=True, index=True)

    # IP قد يتغير
    ip = Column(String(255), nullable=False, index=True)

    port = Column(Integer, nullable=False, default=22)
    username = Column(String(120), nullable=False)

    password = Column(String(255), nullable=False)

    # ✅ جديد: الاتصال باستخدام المفتاح العام (افتراضي: True)
    use_key_auth = Column(Boolean, nullable=False, default=True)

    # الحالة: "مخزن" أو "مكتشف جديد"
    status = Column(String(120), nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

class EventLog(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)
    command = Column(Text, nullable=True)
    response = Column(Text, nullable=True)
    stream = Column(String(10), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

Index("idx_events_device_time", EventLog.device_id, EventLog.created_at)

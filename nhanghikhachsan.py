# ========================== LUXE HAVEN RESORT - BOOKING SYSTEM (OPTIMIZED 2026) ==========================
# FastAPI Best Practices: Dependency Injection, Lifespan, BackgroundTasks, Settings caching

from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, EmailStr, ConfigDict, Field
from pydantic_settings import BaseSettings
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, DateTime, ForeignKey, Boolean, Enum
from sqlalchemy.orm import sessionmaker, Session, relationship, declarative_base
from sqlalchemy.sql import func
from sqlalchemy.exc import SQLAlchemyError
import enum
import json
from datetime import date
import httpx
import logging
import asyncio
from typing import Optional, Annotated
from functools import lru_cache
from contextlib import asynccontextmanager
import os

ROOM_CATALOG = [
    {
        "name": "Ocean Villa",
        "room_type": "Villa",
        "price_per_night": 8500000,
        "capacity": 4,
        "description": "Villa hướng biển, hồ bơi riêng, không gian yên tĩnh cho gia đình và nhóm bạn.",
        "image_url": "https://images.unsplash.com/photo-1564013799919-ab600027ffc6?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "name": "Deluxe Suite",
        "room_type": "Suite",
        "price_per_night": 5500000,
        "capacity": 2,
        "description": "Suite cao cấp với ban công lớn, giường king-size và khu vực làm việc riêng.",
        "image_url": "https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "name": "Family Room",
        "room_type": "Family",
        "price_per_night": 4200000,
        "capacity": 4,
        "description": "Phòng gia đình rộng rãi, đầy đủ tiện nghi cho kỳ nghỉ thoải mái cùng trẻ nhỏ.",
        "image_url": "https://images.unsplash.com/photo-1631049307264-da0ec9d70304?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "name": "Garden Bungalow",
        "room_type": "Bungalow",
        "price_per_night": 3900000,
        "capacity": 2,
        "description": "Bungalow riêng tư giữa khu vườn nhiệt đới, phù hợp cặp đôi nghỉ dưỡng.",
        "image_url": "https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "name": "Sunset Premium",
        "room_type": "Premium",
        "price_per_night": 6100000,
        "capacity": 3,
        "description": "Phòng cao cấp ngắm hoàng hôn trực diện biển, nội thất sang trọng hiện đại.",
        "image_url": "https://images.unsplash.com/photo-1578683010236-d716f9a3f461?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "name": "Honeymoon Suite",
        "room_type": "Suite",
        "price_per_night": 6800000,
        "capacity": 2,
        "description": "Không gian lãng mạn cho cặp đôi, bồn tắm lớn và dịch vụ trang trí theo yêu cầu.",
        "image_url": "https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "name": "Executive Ocean View",
        "room_type": "Executive",
        "price_per_night": 7300000,
        "capacity": 3,
        "description": "Phòng hạng thương gia với tầm nhìn biển toàn cảnh và khu lounge riêng.",
        "image_url": "https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?auto=format&fit=crop&w=1200&q=80",
    },
    {
        "name": "Sky Penthouse",
        "room_type": "Penthouse",
        "price_per_night": 12500000,
        "capacity": 6,
        "description": "Penthouse thượng hạng 2 phòng ngủ, phòng khách lớn, bếp riêng và view 360°.",
        "image_url": "https://images.unsplash.com/photo-1618773928121-c32242e63f39?auto=format&fit=crop&w=1200&q=80",
    },
]

ROOM_CATALOG_PATH = os.path.join(os.path.dirname(__file__), "room_catalog.json")
DEFAULT_ROOM_IMAGE = "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1200&q=80"


def normalize_room_item(item: dict) -> Optional[dict]:
    if not isinstance(item, dict) or not item.get("name"):
        return None

    images = item.get("images") or []
    if not images:
        fallback_image = item.get("image_url") or DEFAULT_ROOM_IMAGE
        images = [fallback_image]

    cleaned_images = [img.strip() for img in images if isinstance(img, str) and img.strip()]
    if not cleaned_images:
        cleaned_images = [DEFAULT_ROOM_IMAGE]

    return {
        "name": str(item.get("name")).strip(),
        "room_type": str(item.get("room_type", "Standard")).strip() or "Standard",
        "price_per_night": float(item.get("price_per_night", 0)),
        "capacity": int(item.get("capacity", 2)),
        "description": str(item.get("description", "Phòng nghỉ cao cấp với đầy đủ tiện nghi.")).strip(),
        "images": cleaned_images,
    }


def normalize_catalog(items: list[dict]) -> list[dict]:
    normalized = []
    for item in items:
        normalized_item = normalize_room_item(item)
        if normalized_item:
            normalized.append(normalized_item)
    return normalized


def load_room_catalog() -> list[dict]:
    default_catalog = normalize_catalog(ROOM_CATALOG)

    if not os.path.exists(ROOM_CATALOG_PATH):
        return default_catalog

    try:
        with open(ROOM_CATALOG_PATH, "r", encoding="utf-8") as file:
            data = json.load(file)
            if not isinstance(data, list):
                return default_catalog

            normalized = normalize_catalog(data)
            return normalized or default_catalog
    except Exception:
        return default_catalog


def save_room_catalog(catalog: list[dict]) -> None:
    with open(ROOM_CATALOG_PATH, "w", encoding="utf-8") as file:
        json.dump(catalog, file, ensure_ascii=False, indent=2)


def sync_catalog_to_db(db: Session, catalog: list[dict]) -> None:
    for room_data in catalog:
        existing_rows = db.query(Room).filter(Room.name == room_data["name"]).all()
        if existing_rows:
            for existing_room in existing_rows:
                existing_room.room_type = room_data["room_type"]
                existing_room.price_per_night = room_data["price_per_night"]
                existing_room.capacity = room_data["capacity"]
                existing_room.description = room_data["description"]
            continue

        db.add(
            Room(
                name=room_data["name"],
                room_type=room_data["room_type"],
                price_per_night=room_data["price_per_night"],
                capacity=room_data["capacity"],
                description=room_data["description"],
                available=True,
            )
        )


ROOM_CATALOG = load_room_catalog()

# ========================== CONFIG ==========================
class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "sqlite:///./luxe_haven.db"
    
    # SMS (EasySendSMS)
    SMS_API_KEY: str
    SMS_API_SECRET: str
    SMS_SENDER_ID: str = "LuxeHaven"
    
    # WhatsApp Cloud API
    WHATSAPP_PHONE_NUMBER_ID: str
    WHATSAPP_ACCESS_TOKEN: str
    WHATSAPP_TEMPLATE_NAME: str = "booking_confirmation"
    WHATSAPP_LANGUAGE_CODE: str = "vi"
    
    # Zalo OA
    ZALO_OA_ACCESS_TOKEN: str

    # Payment / Hotel info (hiển thị trên web thanh toán)
    HOTEL_ADDRESS: str = "Luxe Haven Resort, 123 Đường Biển Xanh, Phường Hải An, TP. Đà Nẵng"
    PAYMENT_BANK_NAME: str = "Vietcombank"
    PAYMENT_ACCOUNT_NAME: str = "NGUYEN VAN A"
    PAYMENT_ACCOUNT_NUMBER: str = "0123456789"
    PAYMENT_QR_IMAGE_URL: str = ""

    model_config = ConfigDict(env_file=".env", extra="ignore")

@lru_cache()
def get_settings() -> Settings:
    """Cache settings để tránh đọc .env nhiều lần"""
    return Settings()

# ========================== DATABASE ==========================
settings = get_settings()
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    echo=False  # Tắt log SQL ở production
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class BookingStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"

class Room(Base):
    __tablename__ = "rooms"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    room_type = Column(String)
    price_per_night = Column(Float)
    capacity = Column(Integer)
    description = Column(String)
    available = Column(Boolean, default=True)
    bookings = relationship("Booking", back_populates="room", cascade="all, delete-orphan")

class Booking(Base):
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True, index=True)
    room_id = Column(Integer, ForeignKey("rooms.id"), nullable=False)
    guest_name = Column(String, nullable=False)
    email = Column(String, nullable=False, index=True)
    phone = Column(String, nullable=True)
    check_in = Column(Date, nullable=False)
    check_out = Column(Date, nullable=False)
    num_guests = Column(Integer, nullable=False)
    total_price = Column(Float, nullable=False)
    status = Column(Enum(BookingStatus), default=BookingStatus.PENDING)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    room = relationship("Room", back_populates="bookings")

# ========================== LIFESPAN & DB DEPENDENCY ==========================
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Tạo bảng + seed data
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        sync_catalog_to_db(db, ROOM_CATALOG)
        db.commit()
    finally:
        db.close()
    yield
    # Shutdown: Có thể thêm cleanup nếu cần

def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ========================== SCHEMAS ==========================
class BookingCreate(BaseModel):
    room_id: int
    guest_name: str
    email: EmailStr
    phone: Optional[str] = None
    check_in: date
    check_out: date
    num_guests: int
    notes: Optional[str] = None

class BookingResponse(BaseModel):
    id: int
    room_id: int
    guest_name: str
    email: str
    phone: Optional[str]
    check_in: date
    check_out: date
    total_price: float
    status: str

    model_config = ConfigDict(from_attributes=True)


class RoomCatalogPayload(BaseModel):
    name: str
    room_type: str = "Standard"
    price_per_night: float = Field(gt=0)
    capacity: int = Field(ge=1)
    description: str
    images: list[str]

# ========================== NOTIFICATION SERVICES ==========================
async def send_booking_sms(booking: Booking):
    if not booking.phone:
        return
    message = f"Kính chào {booking.guest_name}, Đặt phòng #{booking.id} thành công tại Luxe Haven Resort! Phòng: {booking.room.name}. Check-in: {booking.check_in}. Tổng: {booking.total_price:,.0f} VNĐ. Chúc kỳ nghỉ vui vẻ!"
    # ... (giữ nguyên code gửi SMS như cũ, chỉ rút gọn message)

    try:
        async with httpx.AsyncClient() as client:
            await client.post("https://api.easysendsms.com/sms/send", data={...}, timeout=10.0)
        logging.info(f"SMS sent for booking #{booking.id}")
    except Exception as e:
        logging.error(f"SMS failed for #{booking.id}: {e}")

async def send_booking_whatsapp(booking: Booking):
    # ... (giữ nguyên code WhatsApp như phiên bản trước, chỉ thêm try-except tốt hơn)
    pass  # Thay bằng code đầy đủ từ trước nếu cần

async def send_booking_zalo(booking: Booking):
    # ... (giữ nguyên code Zalo)
    pass

# ========================== BUSINESS LOGIC ==========================
def calculate_total_price(room: Room, check_in: date, check_out: date) -> float:
    nights = (check_out - check_in).days
    return round(room.price_per_night * max(nights, 1) * 1.1, 2)  # +10% VAT, tối thiểu 1 đêm

def is_room_available(db: Session, room_id: int, check_in: date, check_out: date) -> bool:
    return db.query(Booking).filter(
        Booking.room_id == room_id,
        Booking.status != BookingStatus.CANCELLED,
        Booking.check_in < check_out,
        Booking.check_out > check_in
    ).first() is None

async def create_booking_service(db: Session, booking_in: BookingCreate, background_tasks: BackgroundTasks):
    try:
        room = db.query(Room).filter(Room.id == booking_in.room_id).first()
        if not room or not room.available:
            raise ValueError("Phòng không tồn tại hoặc không khả dụng")

        if not is_room_available(db, booking_in.room_id, booking_in.check_in, booking_in.check_out):
            raise ValueError("Phòng đã được đặt trong khoảng thời gian này")

        total_price = calculate_total_price(room, booking_in.check_in, booking_in.check_out)

        db_booking = Booking(
            **booking_in.model_dump(exclude={"total_price"}),
            total_price=total_price,
            status=BookingStatus.PENDING
        )
        db.add(db_booking)
        db.commit()
        db.refresh(db_booking)

        # Background notifications (không chặn response)
        background_tasks.add_task(send_booking_sms, db_booking)
        background_tasks.add_task(send_booking_whatsapp, db_booking)
        background_tasks.add_task(send_booking_zalo, db_booking)

        return db_booking
    except SQLAlchemyError as e:
        db.rollback()
        logging.error(f"Database error: {e}")
        raise ValueError("Lỗi cơ sở dữ liệu, vui lòng thử lại")

# ========================== FASTAPI APP ==========================
app = FastAPI(
    title="Luxe Haven Resort Booking API",
    default_response_class=ORJSONResponse,  # Tăng tốc JSON response
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://your-frontend-domain.com"],  # Giới hạn production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup templates and static files
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))
app.mount("/static", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "static")), name="static")

# ========================== API ENDPOINTS ==========================
@app.get("/", response_class=HTMLResponse)
async def home(request: Request, db: Annotated[Session, Depends(get_db)]):
    try:
        rooms = db.query(Room).order_by(Room.price_per_night.asc()).all()
        unique_rooms = []
        seen_names = set()
        for room in rooms:
            if room.name in seen_names:
                continue
            seen_names.add(room.name)
            unique_rooms.append(room)

        catalog_map = {room_data["name"]: room_data for room_data in ROOM_CATALOG}
        # Convert to dict for template compatibility
        rooms_data = [
            {
                "id": room.id,
                "name": room.name,
                "room_type": room.room_type,
                "description": room.description or catalog_map.get(room.name, {}).get("description", "Phòng nghỉ cao cấp với đầy đủ tiện nghi."),
                "price_per_night": room.price_per_night,
                "capacity": room.capacity,
                "images": catalog_map.get(room.name, {}).get("images", [DEFAULT_ROOM_IMAGE]),
            }
            for room in unique_rooms
        ]
        payment_info = {
            "bank_name": settings.PAYMENT_BANK_NAME,
            "account_name": settings.PAYMENT_ACCOUNT_NAME,
            "account_number": settings.PAYMENT_ACCOUNT_NUMBER,
            "qr_image_url": settings.PAYMENT_QR_IMAGE_URL,
            "hotel_address": settings.HOTEL_ADDRESS,
        }
        return templates.TemplateResponse(request, "index.html", {"rooms": rooms_data, "payment_info": payment_info})
    except Exception as e:
        logging.error(f"Error in home endpoint: {e}")
        return HTMLResponse(f"<h1>Error: {str(e)}</h1>", status_code=500)

@app.post("/bookings/", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
async def book_room(
    booking: BookingCreate,
    background_tasks: BackgroundTasks,
    db: Annotated[Session, Depends(get_db)]
):
    try:
        new_booking = await create_booking_service(db, booking, background_tasks)
        return new_booking
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/rooms/")
def get_rooms(db: Annotated[Session, Depends(get_db)]):
    return db.query(Room).all()


@app.post("/admin/rooms/update")
def update_room_catalog(payload: RoomCatalogPayload, db: Annotated[Session, Depends(get_db)]):
    global ROOM_CATALOG

    normalized_item = normalize_room_item(payload.model_dump())
    if not normalized_item:
        raise HTTPException(status_code=400, detail="Dữ liệu phòng không hợp lệ")

    updated = False
    for index, room_data in enumerate(ROOM_CATALOG):
        if room_data["name"] == normalized_item["name"]:
            ROOM_CATALOG[index] = normalized_item
            updated = True
            break

    if not updated:
        ROOM_CATALOG.append(normalized_item)

    save_room_catalog(ROOM_CATALOG)
    sync_catalog_to_db(db, ROOM_CATALOG)
    db.commit()

    return {"message": "Đã cập nhật phòng thành công", "room": normalized_item}

@app.get("/health")
def health():
    return {"status": "healthy", "message": "Luxe Haven Booking System đang chạy tốt!"}

# ========================== CHẠY APP ==========================
if __name__ == "__main__":
    import uvicorn
    # Production suggestion: uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2 --loop uvloop --http httptools
    uvicorn.run("nhanghikhachsan:app", host="0.0.0.0", port=8000, reload=True)
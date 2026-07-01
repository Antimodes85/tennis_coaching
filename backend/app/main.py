from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime, timedelta, timezone
from typing import Optional
from passlib.context import CryptContext
from jose import jwt, JWTError
from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./app.db")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

app = FastAPI(title="Antimodez Coaching")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    is_verified = Column(Boolean, default=False)
    verification_token = Column(String, nullable=True)
    verification_expires_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class SessionBooking(Base):
    __tablename__ = "session_bookings"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    session_type = Column(String, nullable=False)
    preferred_time = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    status = Column(String, default="pending")
    payment_status = Column(String, default="unpaid")
    reminder_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_access_token(data: dict):
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)


def verify_token(token: str):
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_verification_token() -> str:
    import secrets
    return secrets.token_urlsafe(16)


class SignupRequest(BaseModel):
    email: EmailStr
    password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class BookingRequest(BaseModel):
    session_type: str
    preferred_time: Optional[str] = None
    notes: Optional[str] = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/signup")
def signup(payload: SignupRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == str(payload.email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    token = create_verification_token()
    user = User(
        email=str(payload.email),
        password_hash=get_password_hash(payload.password),
        verification_token=token,
        verification_expires_at=datetime.utcnow() + timedelta(hours=24),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return {
        "message": "Account created. Please verify your email.",
        "verification_token": token,
        "user_id": user.id,
    }


@app.post("/auth/verify")
def verify(payload: dict, db: Session = Depends(get_db)):
    token = payload.get("token")
    user = db.query(User).filter(User.verification_token == token).first()
    if not user:
        raise HTTPException(status_code=404, detail="Invalid verification token")
    if user.verification_expires_at and user.verification_expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Verification token expired")
    user.is_verified = True
    user.verification_token = None
    db.commit()
    return {"message": "Email verified successfully"}


@app.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == str(payload.email)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Email not verified")

    token = create_access_token({"sub": str(user.id), "email": user.email})
    return {"access_token": token, "token_type": "bearer", "user": {"email": user.email}}


@app.post("/bookings")
def create_booking(payload: BookingRequest, db: Session = Depends(get_db)):
    booking = SessionBooking(
        user_id=1,
        session_type=payload.session_type,
        preferred_time=payload.preferred_time,
        notes=payload.notes,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return {"message": "Booking submitted", "booking": {
        "id": booking.id,
        "session_type": booking.session_type,
        "status": booking.status,
        "payment_status": booking.payment_status,
    }}


@app.get("/bookings")
def list_bookings(db: Session = Depends(get_db)):
    bookings = db.query(SessionBooking).all()
    return [{
        "id": booking.id,
        "session_type": booking.session_type,
        "preferred_time": booking.preferred_time,
        "notes": booking.notes,
        "status": booking.status,
        "payment_status": booking.payment_status,
        "reminder_sent": booking.reminder_sent,
    } for booking in bookings]


@app.post("/bookings/{booking_id}/mark-paid")
def mark_paid(booking_id: int, db: Session = Depends(get_db)):
    booking = db.query(SessionBooking).filter(SessionBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    booking.payment_status = "paid"
    db.commit()
    return {"message": "Booking marked as paid"}


@app.post("/reminders/send")
def send_reminders(db: Session = Depends(get_db)):
    pending = db.query(SessionBooking).filter(SessionBooking.payment_status == "unpaid").all()
    for booking in pending:
        booking.reminder_sent = True
    db.commit()
    return {"message": f"Sent reminders for {len(pending)} booking(s)"}

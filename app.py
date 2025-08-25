from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, validator
from sqlalchemy import create_engine, Column, String, DateTime, Boolean, Integer, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime, timedelta
import requests
import secrets
import jwt
import re
import os
from typing import Optional
import hashlib
from twilio.rest import Client

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./chatbot.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Models
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    phone_number = Column(String, unique=True, index=True)
    phone_hash = Column(String, unique=True, index=True)
    name = Column(String)
    personal_info = Column(Text)  # JSON string of personal data
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)

class VerificationCode(Base):
    __tablename__ = "verification_codes"
    
    id = Column(Integer, primary_key=True, index=True)
    phone_hash = Column(String, index=True)
    code = Column(String)
    expires_at = Column(DateTime)
    used = Column(Boolean, default=False)
    attempts = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class ChatSession(Base):
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, index=True)
    phone_hash = Column(String, index=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)

Base.metadata.create_all(bind=engine)

# Pydantic models
class PhoneRequest(BaseModel):
    phone_number: str
    
    @validator('phone_number')
    def validate_phone(cls, v):
        # Remove all non-digits
        phone = re.sub(r'\D', '', v)
        if len(phone) < 10 or len(phone) > 15:
            raise ValueError('Invalid phone number format')
        return phone

class VerificationRequest(BaseModel):
    phone_number: str
    verification_code: str

class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    session_id: str
    is_verified: bool

# Configuration
class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "your-super-secret-key-change-this")
    TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
    TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
    JWT_ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_HOURS = 24
    VERIFICATION_CODE_EXPIRE_MINUTES = 5
    MAX_VERIFICATION_ATTEMPTS = 3

config = Config()

# Initialize FastAPI
app = FastAPI(title="SMS Verification Chatbot", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Security
security = HTTPBearer()

def hash_phone(phone_number: str) -> str:
    """Hash phone number for privacy"""
    return hashlib.sha256(f"{phone_number}{config.SECRET_KEY}".encode()).hexdigest()

def generate_verification_code() -> str:
    """Generate 6-digit verification code"""
    return f"{secrets.randbelow(900000) + 100000}"

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=config.ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, config.SECRET_KEY, algorithm=config.JWT_ALGORITHM)

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, config.SECRET_KEY, algorithms=[config.JWT_ALGORITHM])
        return payload
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Twilio SMS service
def send_sms(phone_number: str, message: str) -> bool:
    """Send SMS using Twilio"""
    try:
        if not all([config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN, config.TWILIO_PHONE_NUMBER]):
            print(f"SMS would be sent to {phone_number}: {message}")
            return True  # For development without Twilio
            
        client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
        message = client.messages.create(
            body=message,
            from_=config.TWILIO_PHONE_NUMBER,
            to=f"+{phone_number}"
        )
        return True
    except Exception as e:
        print(f"SMS sending failed: {e}")
        return False

# Ollama integration
def chat_with_llama(message: str, context: dict = None) -> str:
    """Chat with local Llama2 model via Ollama"""
    try:
        # Build context-aware prompt
        system_prompt = """You are a helpful assistant that provides personalized information to verified users. 
        You have access to the user's personal information and can provide it when requested.
        Be conversational, friendly, and secure. If user is not verified, guide them through verification process."""
        
        if context and context.get('is_verified'):
            user_info = context.get('personal_info', {})
            system_prompt += f"\n\nUser's personal information: {user_info}"
        
        prompt = f"{system_prompt}\n\nUser: {message}\nAssistant:"
        
        response = requests.post(
            f"{config.OLLAMA_URL}/api/generate",
            json={
                "model": "llama2:7b",
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7,
                    "max_tokens": 500
                }
            },
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()["response"].strip()
        else:
            return "I'm having trouble connecting to my language model. Please try again."
            
    except Exception as e:
        print(f"Ollama error: {e}")
        return "I'm currently experiencing technical difficulties. Please try again later."

# API Routes
@app.post("/api/request-verification", response_model=dict)
async def request_verification(phone_req: PhoneRequest, db: Session = Depends(get_db)):
    """Step 1: Request SMS verification code"""
    phone_number = phone_req.phone_number
    phone_hash = hash_phone(phone_number)
    
    # Check rate limiting (optional: implement Redis for distributed rate limiting)
    recent_codes = db.query(VerificationCode).filter(
        VerificationCode.phone_hash == phone_hash,
        VerificationCode.created_at > datetime.utcnow() - timedelta(minutes=1)
    ).count()
    
    if recent_codes > 0:
        raise HTTPException(status_code=429, detail="Please wait before requesting a new code")
    
    # Generate and store verification code
    code = generate_verification_code()
    expires_at = datetime.utcnow() + timedelta(minutes=config.VERIFICATION_CODE_EXPIRE_MINUTES)
    
    verification = VerificationCode(
        phone_hash=phone_hash,
        code=code,
        expires_at=expires_at
    )
    db.add(verification)
    db.commit()
    
    # Send SMS
    sms_message = f"Your verification code is: {code}. Valid for {config.VERIFICATION_CODE_EXPIRE_MINUTES} minutes."
    sms_sent = send_sms(phone_number, sms_message)
    
    if not sms_sent:
        raise HTTPException(status_code=500, detail="Failed to send SMS")
    
    return {
        "message": "Verification code sent successfully",
        "expires_in_minutes": config.VERIFICATION_CODE_EXPIRE_MINUTES
    }

@app.post("/api/verify-code", response_model=dict)
async def verify_code(verify_req: VerificationRequest, db: Session = Depends(get_db)):
    """Step 2: Verify the SMS code"""
    phone_number = verify_req.phone_number
    code = verify_req.verification_code
    phone_hash = hash_phone(phone_number)
    
    # Find the verification code
    verification = db.query(VerificationCode).filter(
        VerificationCode.phone_hash == phone_hash,
        VerificationCode.code == code,
        VerificationCode.used == False,
        VerificationCode.expires_at > datetime.utcnow()
    ).first()
    
    if not verification:
        # Increment attempts
        db.query(VerificationCode).filter(
            VerificationCode.phone_hash == phone_hash,
            VerificationCode.used == False
        ).update({"attempts": VerificationCode.attempts + 1})
        db.commit()
        
        raise HTTPException(status_code=400, detail="Invalid or expired verification code")
    
    # Mark code as used
    verification.used = True
    db.commit()
    
    # Create or update user
    user = db.query(User).filter(User.phone_hash == phone_hash).first()
    if not user:
        # Create new user with sample personal info
        personal_info = {
            "name": "John Doe",  # In real app, this would be collected separately
            "email": "john@example.com",
            "preferences": ["technology", "sports"],
            "location": "New York"
        }
        
        user = User(
            phone_number=phone_number[-4:] + "****",  # Store only last 4 digits
            phone_hash=phone_hash,
            personal_info=str(personal_info),
            is_verified=True,
            last_login=datetime.utcnow()
        )
        db.add(user)
    else:
        user.is_verified = True
        user.last_login = datetime.utcnow()
    
    db.commit()
    
    # Create JWT token
    access_token = create_access_token({"phone_hash": phone_hash})
    
    # Create chat session
    session_id = secrets.token_urlsafe(32)
    chat_session = ChatSession(
        session_id=session_id,
        phone_hash=phone_hash,
        expires_at=datetime.utcnow() + timedelta(hours=config.ACCESS_TOKEN_EXPIRE_HOURS)
    )
    db.add(chat_session)
    db.commit()
    
    return {
        "message": "Verification successful",
        "access_token": access_token,
        "session_id": session_id,
        "token_type": "bearer"
    }

@app.post("/api/chat", response_model=ChatResponse)
async def chat(chat_msg: ChatMessage, db: Session = Depends(get_db)):
    """Step 3: Chat with the verified user"""
    session_id = chat_msg.session_id
    
    if not session_id:
        # Unverified user
        context = {"is_verified": False}
        response = chat_with_llama(chat_msg.message, context)
        return ChatResponse(
            response=response + "\n\nPlease provide your phone number to verify your identity and access your personal information.",
            session_id="",
            is_verified=False
        )
    
    # Check session
    session = db.query(ChatSession).filter(
        ChatSession.session_id == session_id,
        ChatSession.is_active == True,
        ChatSession.expires_at > datetime.utcnow()
    ).first()
    
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    
    # Get user info
    user = db.query(User).filter(User.phone_hash == session.phone_hash).first()
    if not user or not user.is_verified:
        raise HTTPException(status_code=401, detail="User not verified")
    
    # Build context for Llama
    try:
        personal_info = eval(user.personal_info) if user.personal_info else {}
    except:
        personal_info = {}
    
    context = {
        "is_verified": True,
        "personal_info": personal_info,
        "phone_number": user.phone_number
    }
    
    # Chat with Llama
    response = chat_with_llama(chat_msg.message, context)
    
    return ChatResponse(
        response=response,
        session_id=session_id,
        is_verified=True
    )

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
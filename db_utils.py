"""
Database utilities for managing users and personal information
"""

import json
import hashlib
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app import User, VerificationCode, ChatSession, Base

SQLALCHEMY_DATABASE_URL = "sqlite:///./chatbot.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_database():
    """Initialize the database with tables"""
    Base.metadata.create_all(bind=engine)
    print("✅ Database initialized successfully!")

def hash_phone(phone_number: str, secret_key: str = "your-super-secret-key-change-this") -> str:
    """Hash phone number for privacy"""
    return hashlib.sha256(f"{phone_number}{secret_key}".encode()).hexdigest()

def add_sample_user(phone_number: str, name: str, email: str, preferences: list, location: str):
    """Add a sample user with personal information"""
    db = SessionLocal()
    try:
        phone_hash = hash_phone(phone_number)
        
        # Check if user already exists
        existing_user = db.query(User).filter(User.phone_hash == phone_hash).first()
        if existing_user:
            print(f"❌ User with phone {phone_number} already exists!")
            return False
        
        # Create personal info
        personal_info = {
            "name": name,
            "email": email,
            "preferences": preferences,
            "location": location,
            "joined_date": datetime.utcnow().isoformat(),
            "account_type": "premium",
            "last_activity": "chatbot_interaction"
        }
        
        # Create user
        user = User(
            phone_number=phone_number[-4:] + "****",  # Store only last 4 digits for display
            phone_hash=phone_hash,
            name=name,
            personal_info=json.dumps(personal_info),
            is_verified=True,
            created_at=datetime.utcnow()
        )
        
        db.add(user)
        db.commit()
        print(f"✅ User {name} added successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error adding user: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def list_users():
    """List all users in the database"""
    db = SessionLocal()
    try:
        users = db.query(User).all()
        if not users:
            print("No users found in database.")
            return
        
        print("\n📋 Users in database:")
        print("-" * 80)
        for user in users:
            print(f"Name: {user.name or 'N/A'}")
            print(f"Phone: {user.phone_number}")
            print(f"Verified: {'✅' if user.is_verified else '❌'}")
            print(f"Created: {user.created_at}")
            print(f"Last Login: {user.last_login or 'Never'}")
            
            if user.personal_info:
                try:
                    info = json.loads(user.personal_info)
                    print(f"Email: {info.get('email', 'N/A')}")
                    print(f"Location: {info.get('location', 'N/A')}")
                    print(f"Preferences: {', '.join(info.get('preferences', []))}")
                except:
                    print("Personal info: [Invalid JSON]")
            print("-" * 80)
            
    except Exception as e:
        print(f"❌ Error listing users: {e}")
    finally:
        db.close()

def update_user_info(phone_number: str, **kwargs):
    """Update user personal information"""
    db = SessionLocal()
    try:
        phone_hash = hash_phone(phone_number)
        user = db.query(User).filter(User.phone_hash == phone_hash).first()
        
        if not user:
            print(f"❌ User with phone {phone_number} not found!")
            return False
        
        # Parse existing personal info
        try:
            personal_info = json.loads(user.personal_info) if user.personal_info else {}
        except:
            personal_info = {}
        
        # Update with new information
        for key, value in kwargs.items():
            personal_info[key] = value
        
        user.personal_info = json.dumps(personal_info)
        db.commit()
        print(f"✅ User information updated successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error updating user: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def cleanup_expired_codes():
    """Clean up expired verification codes"""
    db = SessionLocal()
    try:
        expired_codes = db.query(VerificationCode).filter(
            VerificationCode.expires_at < datetime.utcnow()
        ).delete()
        
        expired_sessions = db.query(ChatSession).filter(
            ChatSession.expires_at < datetime.utcnow()
        ).delete()
        
        db.commit()
        print(f"✅ Cleaned up {expired_codes} expired codes and {expired_sessions} expired sessions")
        
    except Exception as e:
        print(f"❌ Error during cleanup: {e}")
        db.rollback()
    finally:
        db.close()

def reset_database():
    """Reset the database (WARNING: This will delete all data!)"""
    response = input("⚠️  This will delete ALL data! Are you sure? (type 'yes' to confirm): ")
    if response.lower() != 'yes':
        print("❌ Operation cancelled.")
        return
    
    try:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        print("✅ Database reset successfully!")
    except Exception as e:
        print(f"❌ Error resetting database: {e}")

# CLI interface
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("""
🔧 Database Utilities Usage:

python db_utils.py init                     - Initialize database
python db_utils.py list                     - List all users
python db_utils.py cleanup                  - Clean expired codes
python db_utils.py reset                    - Reset database (WARNING!)
python db_utils.py add_user                 - Add sample user (interactive)
python db_utils.py update_user <phone>      - Update user info (interactive)

Examples:
  python db_utils.py init
  python db_utils.py list
  python db_utils.py add_user
        """)
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == "init":
        init_database()
    
    elif command == "list":
        list_users()
    
    elif command == "cleanup":
        cleanup_expired_codes()
    
    elif command == "reset":
        reset_database()
    
    elif command == "add_user":
        print("📝 Adding new user...")
        phone = input("Phone number: ")
        name = input("Name: ")
        email = input("Email: ")
        location = input("Location: ")
        preferences_str = input("Preferences (comma-separated): ")
        preferences = [p.strip() for p in preferences_str.split(",") if p.strip()]
        
        add_sample_user(phone, name, email, preferences, location)
    
    elif command == "update_user":
        if len(sys.argv) < 3:
            print("❌ Please provide phone number")
            sys.exit(1)
        
        phone = sys.argv[2]
        print(f"📝 Updating user {phone}...")
        
        updates = {}
        name = input("New name (or press Enter to skip): ")
        if name: updates["name"] = name
        
        email = input("New email (or press Enter to skip): ")
        if email: updates["email"] = email
        
        location = input("New location (or press Enter to skip): ")
        if location: updates["location"] = location
        
        preferences_str = input("New preferences (comma-separated, or press Enter to skip): ")
        if preferences_str:
            updates["preferences"] = [p.strip() for p in preferences_str.split(",")]
        
        if updates:
            update_user_info(phone, **updates)
        else:
            print("No updates provided.")
    
    else:
        print(f"❌ Unknown command: {command}")
        sys.exit(1)
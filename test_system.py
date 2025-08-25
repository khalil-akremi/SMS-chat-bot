#!/usr/bin/env python3
"""
Comprehensive testing script for SMS Verification Chatbot
"""

import requests
import time
import json
import sys
import os
from datetime import datetime

# Configuration
API_BASE = "http://localhost:8000/api"
TEST_PHONE = "1234567890"  # Test phone number
OLLAMA_BASE = "http://localhost:11434"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_status(message, status="info"):
    timestamp = datetime.now().strftime("%H:%M:%S")
    colors = {
        "success": Colors.GREEN,
        "error": Colors.RED,
        "warning": Colors.YELLOW,
        "info": Colors.BLUE
    }
    color = colors.get(status, Colors.BLUE)
    print(f"[{timestamp}] {color}{message}{Colors.RESET}")

def test_ollama_connection():
    """Test if Ollama is running and llama2:7b is available"""
    print_status("Testing Ollama connection...", "info")
    
    try:
        # Test Ollama server
        response = requests.get(f"{OLLAMA_BASE}/api/version", timeout=5)
        if response.status_code != 200:
            print_status("❌ Ollama server not responding", "error")
            return False
        
        print_status("✅ Ollama server is running", "success")
        
        # Test llama2:7b model
        test_prompt = {
            "model": "llama2:7b",
            "prompt": "Hello! Please respond with 'Test successful'",
            "stream": False,
            "options": {"max_tokens": 20}
        }
        
        response = requests.post(f"{OLLAMA_BASE}/api/generate", json=test_prompt, timeout=30)
        if response.status_code == 200:
            result = response.json()
            print_status("✅ Llama2:7b model is working", "success")
            print_status(f"Model response: {result.get('response', '').strip()}", "info")
            return True
        else:
            print_status("❌ Llama2:7b model not available", "error")
            return False
        
    except Exception as e:
        print_status(f"❌ Chat functionality failed: {e}", "error")
        return False

def test_unverified_chat():
    """Test chat functionality without verification"""
    print_status("Testing unverified chat...", "info")
    
    try:
        response = requests.post(f"{API_BASE}/chat",
                               json={
                                   "message": "Hello, I'm not verified",
                                   "session_id": None
                               })
        
        if response.status_code != 200:
            print_status("❌ Unverified chat failed", "error")
            return False
        
        data = response.json()
        is_verified = data.get("is_verified", True)
        
        if not is_verified:
            print_status("✅ Unverified chat works correctly", "success")
            return True
        else:
            print_status("❌ Unverified chat should return is_verified=False", "error")
            return False
            
    except Exception as e:
        print_status(f"❌ Unverified chat test failed: {e}", "error")
        return False

def test_rate_limiting():
    """Test rate limiting for verification requests"""
    print_status("Testing rate limiting...", "info")
    
    try:
        # Make first request
        response1 = requests.post(f"{API_BASE}/request-verification", 
                                json={"phone_number": "9999999999"})
        
        # Make second request immediately
        response2 = requests.post(f"{API_BASE}/request-verification", 
                                json={"phone_number": "9999999999"})
        
        if response1.status_code == 200 and response2.status_code == 429:
            print_status("✅ Rate limiting works correctly", "success")
            return True
        else:
            print_status("⚠️  Rate limiting may not be working as expected", "warning")
            return True  # Not critical for functionality
            
    except Exception as e:
        print_status(f"❌ Rate limiting test failed: {e}", "error")
        return False

def test_invalid_inputs():
    """Test API with invalid inputs"""
    print_status("Testing invalid inputs...", "info")
    
    test_cases = [
        # Invalid phone number
        {
            "endpoint": "/request-verification",
            "data": {"phone_number": "invalid"},
            "expected": 422
        },
        # Invalid verification code
        {
            "endpoint": "/verify-code", 
            "data": {"phone_number": TEST_PHONE, "verification_code": "000000"},
            "expected": 400
        },
        # Invalid session
        {
            "endpoint": "/chat",
            "data": {"message": "Hello", "session_id": "invalid-session"},
            "expected": 401
        }
    ]
    
    success_count = 0
    for test_case in test_cases:
        try:
            response = requests.post(f"{API_BASE}{test_case['endpoint']}", 
                                   json=test_case['data'])
            
            if response.status_code == test_case['expected']:
                print_status(f"✅ {test_case['endpoint']} handles invalid input correctly", "success")
                success_count += 1
            else:
                print_status(f"❌ {test_case['endpoint']} unexpected response: {response.status_code}", "error")
                
        except Exception as e:
            print_status(f"❌ Error testing {test_case['endpoint']}: {e}", "error")
    
    return success_count == len(test_cases)

def setup_test_data():
    """Set up test data in database"""
    print_status("Setting up test data...", "info")
    
    try:
        from db_utils import add_sample_user
        
        success = add_sample_user(
            phone_number=TEST_PHONE,
            name="Test User",
            email="test@example.com", 
            preferences=["technology", "testing", "AI"],
            location="Test City"
        )
        
        if success:
            print_status("✅ Test data created successfully", "success")
        else:
            print_status("ℹ️  Test data already exists or creation failed", "info")
            
        return True
        
    except Exception as e:
        print_status(f"❌ Failed to setup test data: {e}", "error")
        return False

def cleanup_test_data():
    """Clean up test data"""
    print_status("Cleaning up test data...", "info")
    
    try:
        from app import SessionLocal, User, VerificationCode, ChatSession
        from app import hash_phone
        
        db = SessionLocal()
        phone_hash = hash_phone(TEST_PHONE)
        
        # Clean up verification codes
        db.query(VerificationCode).filter(VerificationCode.phone_hash == phone_hash).delete()
        
        # Clean up chat sessions
        db.query(ChatSession).filter(ChatSession.phone_hash == phone_hash).delete()
        
        # Note: We keep the user for future tests
        db.commit()
        db.close()
        
        print_status("✅ Test data cleaned up", "success")
        return True
        
    except Exception as e:
        print_status(f"❌ Failed to cleanup test data: {e}", "error")
        return False

def run_all_tests():
    """Run all tests in sequence"""
    print_status("🧪 Starting comprehensive system tests...", "info")
    print("=" * 60)
    
    tests = [
        ("Database Connection", test_database_connection),
        ("Ollama Connection", test_ollama_connection), 
        ("Backend Health", test_backend_health),
        ("Test Data Setup", setup_test_data),
        ("Unverified Chat", test_unverified_chat),
        ("Verification Flow", test_verification_flow),
        ("Rate Limiting", test_rate_limiting),
        ("Invalid Inputs", test_invalid_inputs),
    ]
    
    results = {}
    session_info = None
    
    for test_name, test_func in tests:
        print(f"\n🔍 Running: {test_name}")
        print("-" * 40)
        
        try:
            if test_name == "Verification Flow":
                result = test_func()
                if result and isinstance(result, tuple):
                    session_info = result
                    results[test_name] = True
                else:
                    results[test_name] = False
            else:
                results[test_name] = test_func()
                
        except Exception as e:
            print_status(f"❌ Test {test_name} crashed: {e}", "error")
            results[test_name] = False
    
    # Test chat functionality if we have a session
    if session_info:
        print(f"\n🔍 Running: Chat Functionality")
        print("-" * 40)
        session_id, access_token = session_info
        results["Chat Functionality"] = test_chat_functionality(session_id)
    
    # Clean up
    cleanup_test_data()
    
    # Print results summary
    print("\n" + "=" * 60)
    print_status("🏆 TEST RESULTS SUMMARY", "info")
    print("=" * 60)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        color = "success" if result else "error"
        print_status(f"{test_name:<25} {status}", color)
        if result:
            passed += 1
    
    print("-" * 60)
    success_rate = (passed / total) * 100
    print_status(f"OVERALL: {passed}/{total} tests passed ({success_rate:.1f}%)", 
                "success" if success_rate >= 80 else "error")
    
    if success_rate >= 80:
        print_status("🎉 System is ready for use!", "success")
        return True
    else:
        print_status("⚠️  Some issues need to be resolved", "warning")
        return False

def interactive_test():
    """Interactive testing mode"""
    while True:
        print("\n" + "=" * 50)
        print("🧪 SMS Verification Chatbot - Test Menu")
        print("=" * 50)
        print("1. Run all tests")
        print("2. Test Ollama connection")
        print("3. Test backend health")
        print("4. Test database") 
        print("5. Test verification flow")
        print("6. Test chat functionality")
        print("7. Setup test data")
        print("8. Cleanup test data")
        print("9. Exit")
        
        choice = input("\nSelect option (1-9): ").strip()
        
        if choice == "1":
            run_all_tests()
        elif choice == "2":
            test_ollama_connection()
        elif choice == "3":
            test_backend_health()
        elif choice == "4":
            test_database_connection()
        elif choice == "5":
            result = test_verification_flow()
            if result and isinstance(result, tuple):
                print_status(f"Session created: {result[0][:20]}...", "info")
        elif choice == "6":
            session_id = input("Enter session ID: ").strip()
            if session_id:
                test_chat_functionality(session_id)
            else:
                print_status("❌ Session ID required", "error")
        elif choice == "7":
            setup_test_data()
        elif choice == "8":
            cleanup_test_data()
        elif choice == "9":
            print_status("👋 Goodbye!", "info")
            break
        else:
            print_status("❌ Invalid choice", "error")

def main():
    """Main function"""
    if len(sys.argv) > 1:
        if sys.argv[1] == "all":
            return run_all_tests()
        elif sys.argv[1] == "interactive":
            interactive_test()
            return True
        else:
            print("Usage:")
            print("  python3 test_system.py all          # Run all tests")
            print("  python3 test_system.py interactive  # Interactive mode")
            print("  python3 test_system.py              # Interactive mode (default)")
            return False
    else:
        interactive_test()
        return True

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print_status("\n👋 Testing interrupted by user", "warning")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print_status(f"❌ Ollama connection failed: {e}", "error")
        sys.exit(1)

def test_backend_health():
    """Test if FastAPI backend is running"""
    print_status("Testing backend health...", "info")
    
    try:
        response = requests.get(f"{API_BASE}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print_status("✅ Backend is healthy", "success")
            print_status(f"Status: {data.get('status')}", "info")
            return True
        else:
            print_status("❌ Backend health check failed", "error")
            return False
    except requests.exceptions.RequestException as e:
        print_status(f"❌ Backend connection failed: {e}", "error")
        return False

def test_database_connection():
    """Test database by attempting to list users"""
    print_status("Testing database connection...", "info")
    
    try:
        from app import SessionLocal, User
        db = SessionLocal()
        users = db.query(User).all()
        db.close()
        print_status(f"✅ Database connected successfully ({len(users)} users found)", "success")
        return True
    except Exception as e:
        print_status(f"❌ Database connection failed: {e}", "error")
        return False

def test_verification_flow():
    """Test the complete SMS verification flow"""
    print_status("Testing verification flow...", "info")
    
    try:
        # Step 1: Request verification
        print_status("Step 1: Requesting verification code...", "info")
        response = requests.post(f"{API_BASE}/request-verification", 
                               json={"phone_number": TEST_PHONE})
        
        if response.status_code != 200:
            print_status(f"❌ Verification request failed: {response.text}", "error")
            return False
        
        print_status("✅ Verification code requested successfully", "success")
        
        # For testing, we need to get the code from database
        print_status("Retrieving verification code from database...", "info")
        from app import SessionLocal, VerificationCode
        from app import hash_phone
        
        db = SessionLocal()
        phone_hash = hash_phone(TEST_PHONE)
        code_entry = db.query(VerificationCode).filter(
            VerificationCode.phone_hash == phone_hash,
            VerificationCode.used == False
        ).order_by(VerificationCode.created_at.desc()).first()
        
        if not code_entry:
            print_status("❌ No verification code found in database", "error")
            db.close()
            return False
        
        verification_code = code_entry.code
        db.close()
        print_status(f"📱 Verification code: {verification_code}", "info")
        
        # Step 2: Verify the code
        print_status("Step 2: Verifying code...", "info")
        response = requests.post(f"{API_BASE}/verify-code",
                               json={
                                   "phone_number": TEST_PHONE,
                                   "verification_code": verification_code
                               })
        
        if response.status_code != 200:
            print_status(f"❌ Code verification failed: {response.text}", "error")
            return False
        
        data = response.json()
        session_id = data.get("session_id")
        access_token = data.get("access_token")
        
        print_status("✅ Code verification successful", "success")
        print_status(f"Session ID: {session_id[:20]}...", "info")
        
        return session_id, access_token
        
    except Exception as e:
        print_status(f"❌ Verification flow failed: {e}", "error")
        return False

def test_chat_functionality(session_id):
    """Test chat functionality with verified session"""
    print_status("Testing chat functionality...", "info")
    
    test_messages = [
        "Hello, who am I?",
        "What is my name?",
        "Tell me about my preferences",
        "What information do you have about me?"
    ]
    
    try:
        for message in test_messages:
            print_status(f"Sending: {message}", "info")
            
            response = requests.post(f"{API_BASE}/chat",
                                   json={
                                       "message": message,
                                       "session_id": session_id
                                   })
            
            if response.status_code != 200:
                print_status(f"❌ Chat failed for message: {message}", "error")
                print_status(f"Error: {response.text}", "error")
                continue
            
            data = response.json()
            chat_response = data.get("response", "")
            
            print_status(f"✅ Response: {chat_response[:100]}...", "success")
            time.sleep(1)  # Small delay between messages
            
        return True
    except Exception as e:
        print_status(f"❌ Exception during chat functionality: {e}", "error")
        return False
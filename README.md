# 🔒 SMS Verification Chatbot with Llama2

A secure chatbot system that uses SMS verification to authenticate users before providing access to personalized information. Built with FastAPI, Ollama (Llama2:7b), and Twilio SMS.

## 🏗️ Architecture Overview

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Frontend      │    │   FastAPI        │    │   Database      │
│   (HTML/JS)     │◄──►│   Backend        │◄──►│   (SQLite)      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌──────────────────┐
                       │   Ollama         │
                       │   (Llama2:7b)    │
                       └──────────────────┘
                                │
                                ▼
                       ┌──────────────────┐
                       │   Twilio SMS     │
                       │   Service        │
                       └──────────────────┘
```

## 🚀 Features

- **📱 SMS Verification**: Secure phone number verification using Twilio
- **🤖 AI Chatbot**: Powered by Llama2:7b running locally via Ollama
- **🔐 Secure Sessions**: JWT-based authentication and session management
- **📊 Personal Data**: Stores and retrieves personalized user information
- **⚡ Real-time Chat**: Interactive web interface for seamless conversation
- **🛡️ Rate Limiting**: Protection against spam and abuse
- **📱 Responsive UI**: Clean, modern interface that works on all devices

## 📋 Prerequisites

1. **Python 3.8+**
2. **Ollama** installed and running
3. **Llama2:7b model** downloaded in Ollama
4. **Twilio Account** (for SMS functionality)

## 🛠️ Installation & Setup

### Step 1: Clone and Setup Environment

```bash
# Clone the project files
# (Copy all the provided files to your project directory)

# Make setup script executable
chmod +x setup.sh

# Run setup script
./setup.sh
```

### Step 2: Configure Ollama

```bash
# Install Ollama (if not already installed)
curl -fsSL https://ollama.ai/install.sh | sh

# Start Ollama service
ollama serve

# Pull Llama2:7b model (in another terminal)
ollama pull llama2:7b

# Test the model
ollama run llama2:7b "Hello, how are you?"
```

### Step 3: Configure Twilio (Optional for Production)

1. **Create Twilio Account**: Sign up at [twilio.com](https://twilio.com)
2. **Get Credentials**: 
   - Account SID
   - Auth Token  
   - Twilio Phone Number

3. **Update .env file**:
```bash
SECRET_KEY=your-super-secret-key-here
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_PHONE_NUMBER=+1234567890
OLLAMA_URL=http://localhost:11434
DATABASE_URL=sqlite:///./chatbot.db
```

### Step 4: Initialize Database

```bash
# Initialize database
python3 db_utils.py init

# Add sample users (optional)
python3 db_utils.py add_user
```

## 🚀 Running the Application

### Method 1: Using Run Script
```bash
chmod +x run.sh
./run.sh
```

### Method 2: Manual Start
```bash
# Activate virtual environment
source venv/bin/activate

# Start the backend server
python3 app.py
```

The server will start on `http://localhost:8000`

### Step 5: Open Frontend

Open `index.html` in your web browser or serve it locally:

```bash
# Simple HTTP server (Python)
python3 -m http.server 8080

# Then open: http://localhost:8080
```

## 📱 How to Use

### For Users:
1. **Open** the chat interface in your browser
2. **Enter** your phone number
3. **Receive** SMS verification code
4. **Enter** the 6-digit code
5. **Start chatting** with your personalized AI assistant!

### For Development (Without Twilio):
- Leave Twilio credentials empty in `.env`
- Verification codes will be printed to the console
- Use those codes in the frontend

## 🔧 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/request-verification` | Request SMS verification code |
| `POST` | `/api/verify-code` | Verify the SMS code |
| `POST` | `/api/chat` | Chat with the AI assistant |
| `GET` | `/api/health` | Health check endpoint |

### Example API Usage:

```bash
# Request verification
curl -X POST "http://localhost:8000/api/request-verification" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "1234567890"}'

# Verify code
curl -X POST "http://localhost:8000/api/verify-code" \
  -H "Content-Type: application/json" \
  -d '{"phone_number": "1234567890", "verification_code": "123456"}'

# Chat (with session)
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "What is my name?", "session_id": "your-session-id"}'
```

## 🗄️ Database Management

```bash
# List all users
python3 db_utils.py list

# Add a new user
python3 db_utils.py add_user

# Update user information
python3 db_utils.py update_user 1234567890

# Clean up expired codes
python3 db_utils.py cleanup

# Reset database (WARNING: Deletes all data!)
python3 db_utils.py reset
```

## 📁 Project Structure

```
sms-chatbot/
├── app.py                 # Main FastAPI application
├── db_utils.py           # Database utilities
├── index.html            # Frontend interface
├── requirements.txt      # Python dependencies
├── setup.sh             # Setup script
├── run.sh               # Run script
├── .env                 # Environment variables
├── .env.example         # Environment template
├── chatbot.db           # SQLite database (created automatically)
└── README.md            # This file
```

## 🔒 Security Features

- **Phone Number Hashing**: Phone numbers are hashed before storage
- **JWT Authentication**: Secure session tokens
- **Code Expiration**: Verification codes expire after 5 minutes
- **Rate Limiting**: Prevents spam verification requests
- **Attempt Limiting**: Max 3 verification attempts per code
- **Secure Sessions**: Session tokens with configurable expiration

## 🎯 Customization

### Adding Personal Information Fields:
```python
# In db_utils.py, modify add_sample_user function
personal_info = {
    "name": name,
    "email": email,
    "preferences": preferences,
    "location": location,
    "age": age,                    # Add new fields
    "occupation": occupation,      # Add new fields
    "favorite_color": color,       # Add new fields
    # ... more fields
}
```

### Customizing AI Responses:
```python
# In app.py, modify chat_with_llama function
system_prompt = """You are a helpful personal assistant with access to user data.
Be friendly, conversational, and provide relevant personalized information.
Custom instructions: [Add your specific instructions here]
"""
```

### Adding New API Endpoints:
```python
@app.post("/api/custom-endpoint")
async def custom_endpoint(request: CustomRequest, db: Session = Depends(get_db)):
    # Your custom logic here
    return {"message": "Custom response"}
```

## 🧪 Testing

### Test Ollama Connection:
```bash
curl -X POST http://localhost:11434/api/generate \
  -d '{"model": "llama2:7b", "prompt": "Hello, world!", "stream": false}'
```

### Test Backend Health:
```bash
curl http://localhost:8000/api/health
```

### Test Without SMS:
Set up development mode by leaving Twilio credentials empty in `.env`. Verification codes will be logged to console.

## 🚨 Troubleshooting

### Common Issues:

**1. "Ollama not running"**
```bash
ollama serve
# In another terminal:
ollama pull llama2:7b
```

**2. "SMS not sending"**
- Check Twilio credentials in `.env`
- Verify phone number format
- Check Twilio account balance

**3. "Database errors"**
```bash
python3 db_utils.py reset  # Reset database
python3 db_utils.py init   # Reinitialize
```

**4. "Import errors"**
```bash
pip install -r requirements.txt  # Reinstall dependencies
```

**5. "CORS errors"**
- Serve frontend through HTTP server, don't open file directly
- Or update CORS settings in `app.py`

## 📈 Production Deployment

### Environment Setup:
1. Use PostgreSQL instead of SQLite
2. Set up Redis for rate limiting
3. Use environment variables for all secrets
4. Enable HTTPS
5. Set up proper logging
6. Use a process manager (PM2, systemd)

### Security Checklist:
- [ ] Change default SECRET_KEY
- [ ] Use strong database passwords
- [ ] Enable HTTPS
- [ ] Set up proper firewall rules
- [ ] Regular security updates
- [ ] Monitor for suspicious activity

## 📝 License

This project is open source and available under the MIT License.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 💬 Support

For questions or issues:
1. Check this README
2. Review the troubleshooting section
3. Check Ollama and Twilio documentation
4. Create an issue in the repository

---

**Happy Chatting! 🤖💬**
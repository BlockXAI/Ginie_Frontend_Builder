# 🚀 Local Backend Testing Guide

Quick guide to run and test the game builder backend locally.

---

## 📋 Prerequisites

- Python 3.12+
- PostgreSQL running locally
- Environment variables configured

---

## 🔧 Step 1: Setup Environment

### 1.1 Install Dependencies
```bash
cd /Users/satyamsinghal/Downloads/webbuilder-main
pip install -r requirements.txt
```

### 1.2 Configure Environment Variables

Create `.env` file in the root directory:
```bash
# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/webbuilder

# JWT Secret
SECRET_KEY=your-secret-key-here

# E2B API Key (for sandbox)
E2B_API_KEY=your-e2b-api-key

# Google API Key (for Gemini)
GOOGLE_API_KEY=your-google-api-key

# EVI API Key (for smart contracts)
EVI_API_KEY=your-evi-api-key
```

**Quick Setup (Use existing keys)**:
```bash
# Copy from your Railway environment
railway variables | grep -E "DATABASE_URL|SECRET_KEY|E2B_API_KEY|GOOGLE_API_KEY|EVI_API_KEY"
```

### 1.3 Setup Local PostgreSQL Database

```bash
# Install PostgreSQL (if not installed)
brew install postgresql@14

# Start PostgreSQL
brew services start postgresql@14

# Create database
createdb webbuilder

# Your DATABASE_URL will be:
# postgresql+asyncpg://YOUR_USERNAME@localhost:5432/webbuilder
```

### 1.4 Run Database Migrations

```bash
# Initialize Alembic (if not done)
alembic revision --autogenerate -m "Initial migration"

# Run migrations
alembic upgrade head
```

---

## ▶️ Step 2: Run the Backend

### Option A: Using Uvicorn Directly
```bash
cd /Users/satyamsinghal/Downloads/webbuilder-main
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

**Output should show**:
```
INFO:     Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
INFO:     Started reloader process [12345] using StatReload
INFO:     Started server process [12346]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### Option B: Using the Start Script
```bash
./start.sh
```

### Test API is Running
```bash
curl http://localhost:8080/
# Should return: {"message": "Welome", "status": "Healthy"}
```

---

## 🧪 Step 3: Run Tests Against Local API

### 3.1 Test Scripts are Already Configured

The test scripts are now set to use `http://localhost:8080` by default.

### 3.2 Run Quick Test
```bash
python3 tests/quick_test.py "Create a Flappy Bird game"
```

**Expected Output**:
```
🚀 Quick Test - Game Builder API
============================================================
Prompt: Create a Flappy Bird game
API: http://localhost:8080
============================================================

🔑 Authenticating...
⚠️  Login failed (404), attempting registration...
✅ Registration successful

💬 Creating chat...
✅ Chat ID: 8f3e4b2a-1c9d-4e5f-b6a7-0d8e9f1a2b3c
   Tokens: 1

📡 Connecting to WebSocket...
✅ Connected

📊 Monitoring agent execution:
------------------------------------------------------------
  🔧 Tool: deploy_game_contract
  📜 Contract: 0x1234567890...
  🔧 Tool: create_game_engine_layer
  🎮 Engine Layer: 5 files
  ...
```

### 3.3 Run Complete Test Suite
```bash
python3 tests/test_game_builder_api.py
```

---

## 🔍 Step 4: Monitor Backend Logs

### Terminal 1: Run Backend
```bash
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

### Terminal 2: Run Tests
```bash
python3 tests/quick_test.py "Create a game"
```

### Terminal 3: Watch Logs (optional)
```bash
tail -f logs/app.log  # if you have logging configured
```

---

## 🐛 Common Issues & Solutions

### Issue 1: Port Already in Use
```
ERROR: [Errno 48] Address already in use
```

**Solution**:
```bash
# Find process using port 8080
lsof -ti:8080

# Kill the process
kill -9 $(lsof -ti:8080)

# Or use different port
uvicorn main:app --port 8081
# Update test script: API_BASE_URL = "http://localhost:8081"
```

### Issue 2: Database Connection Failed
```
sqlalchemy.exc.OperationalError: could not connect to server
```

**Solution**:
```bash
# Check PostgreSQL is running
brew services list | grep postgresql

# Start PostgreSQL
brew services start postgresql@14

# Check connection manually
psql -d webbuilder -c "SELECT 1;"
```

### Issue 3: Missing Environment Variables
```
KeyError: 'GOOGLE_API_KEY'
```

**Solution**:
```bash
# Export variables directly
export GOOGLE_API_KEY="your-key-here"
export E2B_API_KEY="your-key-here"
export EVI_API_KEY="your-key-here"

# Or load from .env
python3 -c "from dotenv import load_dotenv; load_dotenv(); import os; print(os.getenv('GOOGLE_API_KEY'))"
```

### Issue 4: Authentication 404
```
❌ Login failed: 404
```

**Solution**: This is now fixed! The test script will automatically register a new user if login fails.

### Issue 5: WebSocket Connection Refused
```
❌ WebSocket error: Connection refused
```

**Solution**:
```bash
# Make sure backend is running
curl http://localhost:8080/

# Check WebSocket endpoint
wscat -c ws://localhost:8080/ws/test-chat-id
# Should connect (may disconnect immediately, but should connect)
```

---

## 📊 Validate Game Builder is Working

### Minimal Test (Health + Auth)
```bash
# 1. Health check
curl http://localhost:8080/
# {"message": "Welome", "status": "Healthy"}

# 2. Register user
curl -X POST http://localhost:8080/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","password":"test123","name":"Test"}'
# Should return: {"access_token":"...", "user":{...}}
```

### Full Game Generation Test
```bash
python3 tests/quick_test.py "Create a simple Flappy Bird game"
```

**Success Indicators**:
- ✅ Backend starts without errors
- ✅ Health check returns 200
- ✅ Registration/login succeeds
- ✅ Chat creation returns chat_id
- ✅ WebSocket connects
- ✅ Tools are called (deploy_game_contract, create_game_engine_layer)
- ✅ Files are created
- ✅ Test completes with "TEST PASSED"

---

## 🎯 Next Steps After Successful Local Test

### 1. Test Different Game Types
```bash
python3 tests/quick_test.py "Create a 3D racing game"
python3 tests/quick_test.py "Build a puzzle game"
python3 tests/quick_test.py "Make a platformer"
```

### 2. Debug Specific Components
```python
# Edit tests/quick_test.py
# Add more detailed logging for specific events
if event == "tool_call":
    tool = data.get("tool_name", "?")
    args = data.get("args", {})
    print(f"  🔧 Tool: {tool}")
    print(f"      Args: {args}")  # See what's being passed
```

### 3. Test Engine Layer Generation
```bash
# After test completes, check generated files
ls -la /tmp/e2b-*/src/engine/
# Should see: wallet.ts, antiCheat.ts, submitResult.ts, config.ts, index.ts
```

### 4. Validate Contract Deployment
Check that contracts are being deployed via EVI:
- Monitor WebSocket events for "contract_deployed"
- Check contract addresses are valid (0x...)
- Verify contracts on block explorer

---

## 🔄 Hot Reload Development

With `--reload` flag, the backend will automatically restart when you modify code:

```bash
# Terminal 1: Run backend with reload
uvicorn main:app --reload --port 8080

# Terminal 2: Modify code
# Edit /Users/satyamsinghal/Downloads/webbuilder-main/agent/tools.py
# Backend automatically restarts

# Terminal 3: Run test
python3 tests/quick_test.py "test prompt"
```

---

## 📈 Performance Testing

### Test Multiple Games Sequentially
```bash
#!/bin/bash
for game in "Flappy Bird" "Racing game" "Puzzle game"; do
  echo "Testing: $game"
  python3 tests/quick_test.py "Create a $game"
  sleep 10
done
```

### Measure Average Time
```bash
time python3 tests/quick_test.py "Create a game"
# Should complete in 2-5 minutes
```

---

## 🎉 Success Checklist

- [ ] Backend starts on http://localhost:8080
- [ ] Health check returns OK
- [ ] User registration works
- [ ] User login works
- [ ] Chat creation succeeds
- [ ] WebSocket connects
- [ ] `deploy_game_contract` tool is called
- [ ] `create_game_engine_layer` tool is called
- [ ] Engine layer files are generated (5 files)
- [ ] Game files are created (Phaser/Three.js)
- [ ] No errors in WebSocket stream
- [ ] Test completes successfully

**If all checked**, your game builder is working perfectly! 🚀

---

## 📞 Quick Reference Commands

```bash
# Start backend
uvicorn main:app --port 8080 --reload

# Test quickly
python3 tests/quick_test.py

# Complete test suite
python3 tests/test_game_builder_api.py

# Health check
curl http://localhost:8080/

# Kill backend
kill -9 $(lsof -ti:8080)

# View logs (if configured)
tail -f logs/app.log

# Database check
psql -d webbuilder -c "SELECT email FROM users;"
```

---

## 🐞 Enable Debug Mode

Add to `main.py` for verbose logging:

```python
import logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

Or run with debug flag:
```bash
uvicorn main:app --port 8080 --log-level debug
```

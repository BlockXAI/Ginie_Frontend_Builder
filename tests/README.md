# 🧪 Backend API Testing Suite

Complete Python-based testing for the Game Builder API without needing the frontend.

## 📋 Overview

These test scripts validate the entire game generation pipeline:
- ✅ API health and authentication
- ✅ Game generation requests
- ✅ WebSocket streaming
- ✅ Engine layer generation
- ✅ Tool execution (contracts, files)
- ✅ Error handling

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
cd tests
pip install -r requirements.txt
```

Dependencies:
- `aiohttp` - HTTP client
- `websockets` - WebSocket client
- `python-dotenv` - Environment variables (optional)

### 2. Configure API URL and Credentials

Edit the test files and update these variables:

```python
API_BASE_URL = "https://your-railway-url.railway.app"
TEST_EMAIL = "your-test-email@example.com"
TEST_PASSWORD = "your-test-password"
```

Or use environment variables:

```bash
export API_BASE_URL="https://your-url.railway.app"
export TEST_EMAIL="test@example.com"
export TEST_PASSWORD="password123"
```

### 3. Run Tests

**Option A: Quick Test (Fast, Single Game)**
```bash
python tests/quick_test.py "Create a flappy bird game"
```

**Option B: Complete Test Suite (Comprehensive)**
```bash
python tests/test_game_builder_api.py
```

---

## 📖 Test Scripts

### 1. `quick_test.py` - Fast Single Test

**Purpose**: Quick validation that game generation works

**Features**:
- ✅ Single game generation
- ✅ Minimal output
- ✅ ~2-5 minute execution
- ✅ Pass/fail result

**Usage**:
```bash
# Default test (Flappy Bird)
python tests/quick_test.py

# Custom prompt
python tests/quick_test.py "Create a racing game"

# Check exit code
python tests/quick_test.py && echo "SUCCESS" || echo "FAILED"
```

**Output Example**:
```
🚀 Quick Test - Game Builder API
============================================================
Prompt: Create a flappy bird game on Avalanche Fuji
API: https://webbuilder-production-c0f7.up.railway.app
============================================================

🔑 Authenticating...
✅ Authenticated

💬 Creating chat...
✅ Chat ID: 123e4567-e89b-12d3-a456-426614174000
   Tokens: 1

📡 Connecting to WebSocket...
✅ Connected

📊 Monitoring agent execution:
------------------------------------------------------------
  🔧 Tool: deploy_game_contract
  📜 Contract: 0x1234567890...
  🔧 Tool: create_game_engine_layer
  🎮 Engine Layer: 5 files
  📄 File: src/engine/wallet.ts
  📄 File: src/engine/antiCheat.ts
  📄 File: src/game/FlappyBird.js
  🏁 Agent Finished
------------------------------------------------------------

📊 Summary:
   Time: 142.3s
   Events: 45
   Files: 12
   Tools: 5
   Errors: 0

🔍 Validation:
   Engine Layer: ✅
   Game Files: ✅
   Contract Deploy: ✅

✅ TEST PASSED - Game generation successful!
```

---

### 2. `test_game_builder_api.py` - Complete Suite

**Purpose**: Comprehensive validation with detailed reports

**Features**:
- ✅ 6 separate test cases
- ✅ Detailed event logging
- ✅ JSON test report
- ✅ Color-coded output
- ✅ ~5-10 minute execution

**Usage**:
```bash
python tests/test_game_builder_api.py
```

**Test Cases**:
1. **Health Check** - API reachability
2. **Authentication** - Login/register
3. **Game Generation Request** - Chat creation
4. **WebSocket Stream** - Real-time monitoring
5. **Engine Layer Validation** - TypeScript files
6. **Tool Execution** - Critical tools called

**Output Files**:
- `test_results.json` - Detailed results in JSON format

**Output Example**:
```
╔════════════════════════════════════════════════════════╗
║     GAME BUILDER API - COMPLETE TEST SUITE            ║
╚════════════════════════════════════════════════════════╝

============================================================
[15:30:42] [HEADER] TEST 1: API Health Check
============================================================
[15:30:43] [SUCCESS] ✅ API is healthy: {'status': 'ok'}

============================================================
[15:30:43] [HEADER] TEST 2: User Authentication
============================================================
[15:30:44] [SUCCESS] ✅ Authentication successful
[15:30:44] [INFO]    Token: eyJhbGciOiJIUzI1NiIs...

============================================================
[15:30:44] [HEADER] TEST 3: Game Generation Request
============================================================
[15:30:44] [INFO] Prompt: Create a Flappy Bird game on Avalanche Fuji
[15:30:44] [INFO] Model: Gemini 2.5-pro
[15:30:45] [SUCCESS] ✅ Chat created successfully
[15:30:45] [INFO]    Chat ID: 8f3e4b2a-1c9d-4e5f-b6a7-0d8e9f1a2b3c

============================================================
[15:30:45] [HEADER] TEST 4: WebSocket Stream Monitoring
============================================================
[15:30:45] [INFO] Timeout: 300 seconds
[15:30:46] [SUCCESS] ✅ WebSocket connected
[15:30:50] [INFO] 🔧 Tool called: deploy_game_contract
[15:30:55] [SUCCESS] 📜 Contract deployed: 0x123456789...
[15:31:00] [INFO] 🔧 Tool called: create_game_engine_layer
[15:31:02] [SUCCESS] 🎮 Engine layer created: 5 files
[15:31:02] [INFO]    └─ src/engine/wallet.ts
[15:31:02] [INFO]    └─ src/engine/antiCheat.ts
[15:31:02] [INFO]    └─ src/engine/submitResult.ts
[15:31:02] [INFO]    └─ src/engine/config.ts
[15:31:02] [INFO]    └─ src/engine/index.ts
[15:33:30] [SUCCESS] 🏁 Agent finished!

📊 WebSocket Stream Results:
   Elapsed: 165.4s
   Events: 52
   Files: 15
   Tools: 7
   Errors: 0

============================================================
[15:33:30] [HEADER] TEST 5: Engine Layer Validation
============================================================
[15:33:30] [INFO] Expected engine files: 5
[15:33:30] [INFO] Found engine files: 5
[15:33:30] [SUCCESS] ✅ src/engine/wallet.ts
[15:33:30] [SUCCESS] ✅ src/engine/antiCheat.ts
[15:33:30] [SUCCESS] ✅ src/engine/submitResult.ts
[15:33:30] [SUCCESS] ✅ src/engine/config.ts
[15:33:30] [SUCCESS] ✅ src/engine/index.ts

============================================================
[15:33:30] [HEADER] TEST 6: Tool Execution Validation
============================================================
[15:33:30] [INFO] Tools called: 7
[15:33:30] [INFO]    └─ deploy_game_contract
[15:33:30] [INFO]    └─ create_game_engine_layer
[15:33:30] [INFO]    └─ create_file
[15:33:30] [INFO]    └─ write_multiple_files

📋 Critical Tool Check:
   Contract deployment: ✅
   Engine layer generation: ✅
   File creation: ✅

============================================================
[15:33:30] [HEADER] TEST SUMMARY
============================================================

Total Tests: 6
Passed: 6
Failed: 0
Success Rate: 100.0%

✅ PASS - health_check
        {'status': 'ok', 'version': '1.0.0'}
✅ PASS - authentication
        Login successful
✅ PASS - game_generation_request
        Chat ID: 8f3e4b2a-1c9d-4e5f-b6a7-0d8e9f1a2b3c
✅ PASS - websocket_stream
        Events: 52, Files: 15
✅ PASS - engine_layer_validation
        Found 5/5 files
✅ PASS - tool_execution
        Tools: deploy_game_contract, create_game_engine_layer, ...

💾 Results saved to: test_results.json
```

---

## 🔍 Debugging Failed Tests

### Common Issues

#### 1. Authentication Failed
```
❌ Login failed: 401
```

**Solution**:
- Check credentials in test file
- Try registering first: `POST /register`
- Verify API is running

#### 2. No Tokens Remaining
```
❌ No tokens remaining
```

**Solution**:
- Wait 24 hours for token reset
- Create new test account
- Check token limits in database

#### 3. WebSocket Connection Failed
```
❌ WebSocket error: Connection refused
```

**Solution**:
- Verify Railway deployment is live
- Check WebSocket URL (wss:// not https://)
- Ensure chat_id is valid

#### 4. Missing Engine Layer
```
❌ Missing: src/engine/wallet.ts
```

**Solution**:
- Check tool execution logs
- Verify `create_game_engine_layer` was called
- Check for errors in WebSocket stream

#### 5. Contract Deployment Failed
```
⚠️  Error: Contract deployment timeout
```

**Solution**:
- Check EVI API key is set
- Verify network connectivity
- Try different blockchain network

---

## 📊 Understanding Test Results

### `test_results.json` Structure

```json
{
  "summary": {
    "total": 6,
    "passed": 6,
    "failed": 0,
    "success_rate": 100.0
  },
  "tests": [
    {
      "test": "health_check",
      "passed": true,
      "details": "{'status': 'ok'}",
      "timestamp": "2026-02-08T11:45:23.123456"
    },
    {
      "test": "websocket_stream",
      "passed": true,
      "details": "Events: 52, Files: 15",
      "timestamp": "2026-02-08T11:48:15.654321"
    }
  ]
}
```

### Success Criteria

**Minimum for PASS**:
- ✅ Health check responds (200 OK)
- ✅ Authentication succeeds (token received)
- ✅ Chat created (chat_id returned)
- ✅ WebSocket connects and receives events
- ✅ At least 1 tool executed
- ✅ At least 1 file created
- ✅ No critical errors

**Ideal for 100% PASS**:
- ✅ All 5 engine files created
- ✅ Contract deployed successfully
- ✅ Game files created (Phaser/Three.js)
- ✅ Web3 bridge created
- ✅ React components created
- ✅ package.json updated
- ✅ Agent completes without errors

---

## 🎯 Testing Different Game Types

### 2D Arcade Game
```bash
python tests/quick_test.py "Create a Flappy Bird game on Avalanche Fuji"
```

**Expected**:
- Phaser 3 dependency
- Game physics
- src/game/FlappyBird.js

### 3D Game
```bash
python tests/quick_test.py "Create a 3D racing game with Web3 leaderboards"
```

**Expected**:
- Three.js + Cannon-es dependencies
- src/game/Game3D.js
- 3D rendering code

### Puzzle Game
```bash
python tests/quick_test.py "Build a 2048 puzzle game"
```

**Expected**:
- HTML5 Canvas
- Simpler game logic
- React UI focus

---

## 🔧 Advanced Usage

### Custom Timeout
```python
# In quick_test.py, line ~90
async with websockets.connect(ws_url) as websocket:
    # Change timeout from 5.0 to 10.0 seconds
    message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
```

### Parallel Testing
```bash
# Run multiple tests simultaneously
python tests/quick_test.py "Flappy bird" &
python tests/quick_test.py "Racing game" &
wait
```

### CI/CD Integration
```yaml
# GitHub Actions example
- name: Test Game Builder API
  run: |
    pip install -r tests/requirements.txt
    python tests/test_game_builder_api.py
  env:
    API_BASE_URL: ${{ secrets.API_URL }}
    TEST_EMAIL: ${{ secrets.TEST_EMAIL }}
    TEST_PASSWORD: ${{ secrets.TEST_PASSWORD }}
```

---

## 📈 Performance Benchmarks

**Typical Execution Times**:
- Health check: ~0.5s
- Authentication: ~1s
- Chat creation: ~1s
- Complete game generation: 120-180s
  - Contract deployment: 30-60s
  - Engine layer: 5-10s
  - Game files: 20-40s
  - UI components: 10-20s
  - Dependencies: 30-60s

**Resource Usage**:
- Memory: ~50MB
- Network: ~2-5MB total
- CPU: Minimal (mostly I/O bound)

---

## 🐛 Troubleshooting

### Enable Debug Logging
```python
# Add at top of test file
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Increase Timeout
```python
# In test_game_builder_api.py, line ~155
result = await tester.test_websocket_stream(timeout=600)  # 10 minutes
```

### Save WebSocket Messages
```python
# In quick_test.py, add after line ~70
with open("ws_messages.json", "a") as f:
    f.write(message + "\n")
```

---

## 📞 Support

**If tests fail consistently**:
1. Check Railway logs: `railway logs`
2. Verify environment variables are set
3. Test API manually with curl
4. Check database migrations
5. Review test_results.json for patterns

**API Health Check**:
```bash
curl https://your-url.railway.app/
# Should return: {"status": "ok"}
```

---

## ✅ Success Indicators

Your game builder is working correctly if:
- ✅ All 6 tests pass
- ✅ Engine layer generates 5 TypeScript files
- ✅ Contracts deploy successfully
- ✅ Game files use Phaser 3 or Three.js
- ✅ No errors in WebSocket stream
- ✅ Execution completes in <5 minutes

**Ready for production when**:
- ✅ Success rate > 95% over 10 runs
- ✅ Average execution time < 3 minutes
- ✅ No critical errors
- ✅ Engine layer always generates correctly

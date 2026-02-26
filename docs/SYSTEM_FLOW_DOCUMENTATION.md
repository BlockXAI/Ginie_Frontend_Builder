# 🚀 Complete Application Flow Documentation

## Table of Contents
1. [System Overview](#system-overview)
2. [Flow Diagram](#flow-diagram)
3. [Detailed Step-by-Step Flow](#detailed-step-by-step-flow)
4. [Prompt Engineering System](#prompt-engineering-system)
5. [Agent Graph Workflow](#agent-graph-workflow)
6. [Web3/Contract Deployment](#web3-contract-deployment)
7. [Database Schema](#database-schema)

---

## System Overview

**EVI Web Builder** is an AI-powered full-stack React application generator with Web3 smart contract deployment capabilities. It transforms natural language prompts into production-ready React applications with optional blockchain integration.

**Tech Stack:**
- **Backend**: FastAPI + SQLAlchemy + PostgreSQL
- **AI**: LangGraph multi-agent system (Gemini Pro)
- **Sandbox**: E2B Code Interpreter
- **Frontend Generation**: React + Vite + Tailwind CSS
- **Web3**: EVI API (Avalanche Fuji testnet)
- **Deployment**: Vercel automatic deployment

---

## Flow Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          USER INTERACTION LAYER                          │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    User types: "Build a coin flip game"
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (React/Vercel)                           │
│  - User authentication (JWT)                                             │
│  - Project creation request                                              │
│  - WebSocket connection established                                      │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    POST /api/projects (with JWT token)
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         FASTAPI BACKEND (main.py)                        │
│                                                                           │
│  1. Verify JWT token (24hr expiration)                                   │
│  2. Check user tokens/rate limits (10 tokens/day)                        │
│  3. Create Chat entry in PostgreSQL                                      │
│  4. Return chat_id + WebSocket URL                                       │
│  5. Deduct 1 token from user                                             │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    WebSocket: /ws/{chat_id}?token={jwt}
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                      WEBSOCKET CONNECTION (main.py)                      │
│                                                                           │
│  1. Authenticate JWT token                                               │
│  2. Verify chat ownership                                                │
│  3. Send message history (if reconnecting)                               │
│  4. Listen for user messages                                             │
│  5. Create heartbeat task (30s pings)                                    │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    User sends message via WebSocket
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                     AGENT SERVICE (agent/service.py)                     │
│                                                                           │
│  1. Get/Create E2B Sandbox (30min timeout)                               │
│  2. Initialize React app directory                                       │
│  3. Restore files from database (if exists)                              │
│  4. Launch LangGraph workflow                                            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    LANGGRAPH WORKFLOW (Multi-Agent)                      │
│                                                                           │
│  NODE 1: PROMPT ENHANCER                                                 │
│  ├─ Input: Raw user prompt                                               │
│  ├─ Model: Gemini Pro                                                    │
│  ├─ Task: Transform vague prompt → detailed spec                         │
│  ├─ Detects: Web3 games, complexity, features                            │
│  └─ Output: Enhanced prompt with UI/UX details                           │
│           ↓                                                               │
│  NODE 2: PLANNER                                                          │
│  ├─ Input: Enhanced prompt                                               │
│  ├─ Model: Gemini Pro                                                    │
│  ├─ Task: Create step-by-step plan                                       │
│  └─ Output: Execution plan (file creation order)                         │
│           ↓                                                               │
│  NODE 3: BUILDER (MAIN EXECUTOR)                                          │
│  ├─ Input: Enhanced prompt + Plan                                        │
│  ├─ Model: Gemini Flash 2.0 (React Agent)                                │
│  ├─ Tools Available:                                                     │
│  │   • list_directory()                                                  │
│  │   • create_file()                                                     │
│  │   • write_multiple_files()                                            │
│  │   • read_file()                                                       │
│  │   • execute_command() [npm install, build]                            │
│  │   • deploy_smart_contract()    ← Web3 tool                            │
│  │   • deploy_game_contract()     ← Web3 tool                            │
│  │   • verify_contract()          ← Web3 tool                            │
│  │   • audit_contract()           ← Web3 tool                            │
│  │   • save_contract_info()                                              │
│  │   • get_contracts()                                                   │
│  └─ Output: Complete React app files                                     │
│           ↓                                                               │
│  NODE 4: CODE VALIDATOR                                                   │
│  ├─ Input: Generated files                                               │
│  ├─ Model: Gemini Pro                                                    │
│  ├─ Checks: Syntax, imports, structure                                   │
│  └─ Decision: Pass → Continue | Fail → Retry Builder                     │
│           ↓                                                               │
│  NODE 5: APPLICATION CHECKER                                              │
│  ├─ Input: Validated files                                               │
│  ├─ Task: Run dev server, check build                                    │
│  ├─ Runs: npm install && npm run build                                   │
│  └─ Decision: Success → Deploy | Fail → Retry Builder                    │
│           ↓                                                               │
│  NODE 6: VERCEL DEPLOYER                                                  │
│  ├─ Input: Built React app                                               │
│  ├─ Task: Deploy to Vercel                                               │
│  ├─ Creates: Production URL                                              │
│  └─ Output: Deployed app URL                                             │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    Parallel execution during build
                                    │
                ┌───────────────────┴───────────────────┐
                ▼                                       ▼
    ┌──────────────────────┐              ┌──────────────────────┐
    │   WEB3 FLOW          │              │   FILE STORAGE       │
    │   (if detected)      │              │                      │
    ├──────────────────────┤              ├──────────────────────┤
    │ 1. Detect Web3 game  │              │ 1. Save to Database  │
    │    in prompt         │              │    (project_files)   │
    │                      │              │                      │
    │ 2. Call EVI API      │              │ 2. Store in E2B      │
    │    deploy_game_      │              │    sandbox           │
    │    contract()        │              │                      │
    │                      │              │ 3. Real-time sync    │
    │ 3. Network: fuji     │              │    for viewer        │
    │    (Avalanche)       │              │                      │
    │                      │              │ 4. ZIP download      │
    │ 4. Get job_id        │              │    generation        │
    │                      │              └──────────────────────┘
    │ 5. Poll status       │
    │    (max 3 min)       │
    │                      │
    │ 6. Get contract:     │
    │    - Address         │
    │    - ABI             │
    │    - Explorer URL    │
    │                      │
    │ 7. Auto-verify on    │
    │    Fuji explorer     │
    │                      │
    │ 8. Save to DB        │
    │    (contracts table) │
    │                      │
    │ 9. Generate React    │
    │    frontend with     │
    │    wagmi/RainbowKit  │
    └──────────────────────┘
                │
                │
                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          DATABASE UPDATES                                │
│                                                                           │
│  Tables Updated:                                                          │
│  • messages (user + assistant messages)                                  │
│  • chats (build_status, app_url, vercel_url)                             │
│  • contracts (address, network, verified status)                         │
│  • project_files (all generated files)                                   │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                          FINAL OUTPUTS                                   │
│                                                                           │
│  1. ✅ Deployed Vercel URL (e.g., https://coin-flip.vercel.app)         │
│  2. 📜 Smart Contract (if Web3):                                         │
│     - Address: 0x...                                                     │
│     - Explorer: https://testnet.snowtrace.io/address/0x...               │
│     - Verified: ✅                                                        │
│  3. 📁 Downloadable ZIP of source code                                   │
│  4. 💬 Full conversation history saved                                   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Detailed Step-by-Step Flow

### Phase 1: User Authentication & Project Creation

**Frontend → Backend**

```
USER ACTION:
1. User logs in with email/password
2. Frontend sends POST /api/auth/login
3. Backend validates credentials
4. Backend returns JWT token (24hr expiration)
5. Frontend stores token in localStorage

BACKEND (auth/router.py):
- Password verification: pbkdf2_sha256
- Token generation: JWT with HS256
- Token payload: {sub: user_id, exp: now + 24h}

DATABASE:
- Query: SELECT * FROM users WHERE email = ?
- Update: last_query_at, tokens_remaining
```

### Phase 2: Project Initialization

```
USER ACTION:
1. User clicks "New Project"
2. Frontend sends POST /api/projects with JWT

BACKEND (main.py:create_project):
1. Decode JWT → get user_id
2. Check tokens_remaining > 0
3. Generate chat_id (UUID v4)
4. INSERT INTO chats (id, user_id, title, created_at)
5. Return {chat_id, ws_url, tokens_remaining}

RESPONSE:
{
  "chat_id": "cc4403f5-fa45-4168-897a-87d40749aaba",
  "ws_url": "wss://api.domain.com/ws/cc4403f5...",
  "tokens_remaining": 9
}
```

### Phase 3: WebSocket Connection

```
FRONTEND:
const ws = new WebSocket(ws_url + "?token=" + jwt)

BACKEND (main.py:ws_listener):
1. Validate JWT token
2. Verify chat belongs to user
3. Check for duplicate connection
4. Accept WebSocket
5. Send message history (if exists)
6. Start heartbeat (ping every 30s)

WS MESSAGE FORMAT:
{
  "e": "event_type",  // message, builder_started, etc.
  "message": "content",
  "role": "user" | "assistant"
}
```

### Phase 4: User Sends Prompt

```
USER ACTION:
User types: "Build a coin flip betting game on Avalanche"

FRONTEND → WEBSOCKET:
{
  "content": "Build a coin flip betting game on Avalanche",
  "role": "user"
}

BACKEND RECEIVES:
1. Save to database: INSERT INTO messages (chat_id, role, content)
2. Update chat: build_status = 'building'
3. Call agent_service.run(prompt, sandbox, websocket, chat_id)
```

### Phase 5: Prompt Enhancement (Node 1)

**Location**: `agent/graph_nodes.py:prompt_enhancer_node`

```python
INPUT (Raw):
"Build a coin flip betting game on Avalanche"

PROMPT ENHANCER SYSTEM (agent/prompts.py):
- Model: Gemini Pro
- Role: Transform vague → detailed specs
- Detects: Web3 keywords (coin flip, betting, game)
- Adds: UI/UX details, technical requirements

ENHANCED OUTPUT:
"Create a professional Web3 Coin Flip betting game with the following specifications:

🎮 CORE FEATURES:
- Connect wallet (RainbowKit integration)
- Place bets in AVAX (0.01 - 1.0 range)
- Choose heads/tails
- On-chain randomness using VRF
- Win 2x bet amount
- Loss tracking and statistics

🎨 UI/UX REQUIREMENTS:
- Dark theme with purple gradient accents
- Glassmorphism card design
- Animated coin flip (Framer Motion)
- Confetti effect on wins
- Toast notifications for transactions
- Responsive mobile design

🔧 TECHNICAL STACK:
- React + Vite + Tailwind CSS
- wagmi + viem for Web3
- @web3modal/wagmi for wallet connection
- Framer Motion for animations
- Lucide React for icons
- Sonner for toast notifications

📜 SMART CONTRACT:
- Deploy using deploy_game_contract('coin-flip', 'fuji')
- Network: Avalanche Fuji testnet
- Verify contract on explorer
- ABI integration in React hooks

🏗️ ARCHITECTURE:
- src/components/game/ (game logic)
- src/components/web3/ (wallet, providers)
- src/hooks/useGameContract.js (contract interaction)
- src/lib/wagmi.js (Web3 config)

✅ VERIFICATION:
- Contract must be verified on Snowtrace
- Frontend must successfully call contract methods
- Wallet connection must work on Fuji testnet"
```

### Phase 6: Planning (Node 2)

**Location**: `agent/graph_nodes.py:planner_node`

```python
INPUT: Enhanced prompt

PLANNER SYSTEM:
- Model: Gemini Pro
- Task: Create execution plan

OUTPUT (Execution Plan):
{
  "steps": [
    "1. Deploy coin-flip smart contract to Avalanche Fuji",
    "2. Wait for contract verification",
    "3. Create package.json with dependencies",
    "4. Set up Vite config with path aliases",
    "5. Create Tailwind CSS configuration",
    "6. Build wagmi config with Fuji network",
    "7. Create Web3Providers wrapper",
    "8. Build WalletConnectButton component",
    "9. Create useGameContract hook",
    "10. Build CoinAnimation component",
    "11. Create BettingControls component",
    "12. Build GameArea main component",
    "13. Set up App.jsx with routing",
    "14. Create index.html and main.jsx",
    "15. Run npm install",
    "16. Test build with npm run build"
  ]
}
```

### Phase 7: Builder Execution (Node 3)

**Location**: `agent/graph_nodes.py:builder_node`

```python
MODEL: Gemini Flash 2.0 (React Agent with tool calling)

INITIAL PROMPT (agent/prompts.py:INITPROMPT):
"""
You are an expert AI developer specializing in React.

🚨 CRITICAL FILES YOU MUST CREATE:
1. index.html
2. vite.config.js
3. package.json
4. src/main.jsx
5. src/App.jsx
6. src/index.css

WORKFLOW:
1. FIRST: list_directory() to check structure
2. SECOND: read_file("package.json") to check dependencies
3. Deploy smart contract if Web3 game
4. Create all necessary files
5. Install dependencies: npm install
6. Build app: npm run build
"""

TOOL EXECUTION SEQUENCE:
┌─────────────────────────────────────────┐
│ Tool 1: deploy_game_contract            │
│ ├─ game_type: "coin-flip"               │
│ ├─ network: "fuji"                       │
│ └─ Returns: {job_id, contract_address}  │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ Tool 2: save_contract_info               │
│ ├─ Saves ABI to src/contracts/          │
│ └─ Updates contract_config.js            │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ Tool 3: write_multiple_files             │
│ ├─ Creates 10-20 files at once          │
│ └─ Components, hooks, configs            │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ Tool 4: execute_command                  │
│ ├─ npm install wagmi viem ...           │
│ └─ Installs 50+ packages                 │
└─────────────────────────────────────────┘
         ↓
┌─────────────────────────────────────────┐
│ Tool 5: execute_command                  │
│ ├─ npm run build                         │
│ └─ Vite builds production bundle         │
└─────────────────────────────────────────┘
```

### Phase 8: Web3 Contract Deployment

**Location**: `agent/tools.py:deploy_game_contract`

```python
FLOW:
1. User prompt contains "coin flip" → Detected as Web3 game
2. Builder calls: deploy_game_contract("coin-flip", "fuji")

EVI API CALL (integrations/evi_client.py):
POST https://api.academicchain.io/api/v1/game-templates/deploy
{
  "game_type": "coin-flip",
  "network": "fuji",
  "constructor_args": []
}

RESPONSE:
{
  "job_id": "ai_pipeline_63805e63-3b4e-...",
  "status": "pending"
}

POLLING (every 5s, max 3 min):
GET /jobs/{job_id}/status

FINAL STATUS:
{
  "status": "completed",
  "data": {
    "contract_address": "0xdEfbbAFEfa3D194f7Ed96176b659bd4Bb9F8C853",
    "network": "fuji",
    "chain_id": 43113,
    "explorer_url": "https://testnet.snowtrace.io/address/0xdEf...",
    "abi": [...],
    "verified": true  ← Auto-verified on Snowtrace
  }
}

DATABASE INSERT:
INSERT INTO contracts (
  id, chat_id, contract_name, contract_address,
  network, chain_id, abi, verified, explorer_url,
  job_id, deployment_status
) VALUES (...)

FILE GENERATION:
src/contracts/CoinFlip.json → Contains ABI + metadata
src/lib/contract-config.js → Contract address + ABI import
```

### Phase 9: Code Validation (Node 4)

**Location**: `agent/graph_nodes.py:code_validator_node`

```python
MODEL: Gemini Pro

CHECKS:
1. All imports are valid
2. No syntax errors
3. All required files exist
4. Package.json has correct dependencies
5. Component structure is valid

IF FAIL:
- Retry builder with error context
- Max 2 retries

IF PASS:
- Continue to application_checker
```

### Phase 10: Application Testing (Node 5)

**Location**: `agent/graph_nodes.py:application_checker_node`

```python
STEPS:
1. Run: npm install (if not done)
2. Run: npm run build
3. Check exit code
4. Verify dist/ folder exists
5. Check for build errors

E2B SANDBOX EXECUTION:
await sandbox.process.start_and_wait(
  cmd="cd /home/user/react-app && npm run build"
)

SUCCESS CRITERIA:
- Exit code: 0
- dist/index.html exists
- No error in output

IF FAIL:
- Extract error messages
- Retry builder with fixes
- Max 2 retries

IF PASS:
- Continue to deployer
```

### Phase 11: Vercel Deployment (Node 6)

**Location**: `agent/graph_nodes.py:vercel_deployer_node`

```python
PROCESS:
1. Check if Vercel token exists
2. Create ZIP of dist/ folder
3. Deploy to Vercel via API
4. Poll deployment status
5. Get production URL

WEBSOCKET EVENTS:
{ "e": "deployment_started", "message": "🚀 Deploying..." }
{ "e": "deployment_progress", "message": "Building..." }
{ "e": "deployment_complete", "url": "https://..." }

DATABASE UPDATE:
UPDATE chats SET
  vercel_url = 'https://coin-flip-abc123.vercel.app',
  deployment_status = 'deployed',
  build_status = 'completed',
  app_url = 'https://coin-flip-abc123.vercel.app'
WHERE id = chat_id
```

### Phase 12: Final Response

```
WEBSOCKET → FRONTEND:
{
  "e": "builder_complete",
  "message": "✅ Application built successfully!",
  "data": {
    "app_url": "https://coin-flip-abc123.vercel.app",
    "contracts": [{
      "name": "CoinFlip",
      "address": "0xdEfbbAFEfa3D194f7Ed96176b659bd4Bb9F8C853",
      "network": "fuji",
      "explorer": "https://testnet.snowtrace.io/address/0xdEf...",
      "verified": true
    }],
    "build_time": "3m 45s"
  }
}

FRONTEND DISPLAYS:
┌──────────────────────────────────────┐
│ ✅ Your app is live!                 │
│                                      │
│ 🌐 https://coin-flip-abc123.vercel   │
│                                      │
│ 📜 Smart Contract:                   │
│ 0xdEfbbAFEfa3D194f7Ed96176b659bd...  │
│ Network: Avalanche Fuji              │
│ ✅ Verified on Snowtrace             │
│                                      │
│ [View App] [Download Code]           │
└──────────────────────────────────────┘
```

---

## Prompt Engineering System

### Base Prompts

**1. PROMPT_ENHANCER_SYSTEM** (`agent/prompts.py`)
```
Role: Transform vague user requests → detailed specs

Input: "Build a coin flip game"

Output: Detailed specification with:
- Core features list
- UI/UX requirements (colors, animations, layout)
- Technical stack (React, Tailwind, Framer Motion, Lucide)
- Web3 detection (deploy smart contract)
- Network specification (fuji)
- Component architecture
- Animation specifications
```

**2. INITPROMPT** (`agent/prompts.py`)
```
Role: Main builder instructions

Key Rules:
- ALWAYS create: index.html, vite.config.js, package.json, src/main.jsx, src/App.jsx, src/index.css
- MUST call list_directory() first
- MUST read package.json before installing
- For Web3 games: deploy contract first
- Use standard libraries: React, Tailwind, Framer Motion, Lucide React
- NO custom libraries without necessity
```

### Prompt Flow

```
Raw Prompt
    ↓
[PROMPT_ENHANCER_SYSTEM]
    ↓
Enhanced Prompt (detailed)
    ↓
[PLANNER_SYSTEM]
    ↓
Execution Plan
    ↓
[INITPROMPT + Enhanced Prompt + Plan]
    ↓
Builder Agent (Gemini Flash 2.0)
    ↓
Tool Calls (create files, deploy contracts)
```

---

## Database Schema

```sql
-- Users table
CREATE TABLE users (
  id SERIAL PRIMARY KEY,
  email VARCHAR(255) UNIQUE NOT NULL,
  hashed_password VARCHAR(255) NOT NULL,
  name VARCHAR(255) NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE,
  tokens_remaining INT DEFAULT 10,
  tokens_reset_at TIMESTAMP WITH TIME ZONE,
  last_query_at TIMESTAMP WITH TIME ZONE
);

-- Chats/Projects table
CREATE TABLE chats (
  id VARCHAR(36) PRIMARY KEY,
  user_id INT REFERENCES users(id) ON DELETE CASCADE,
  title VARCHAR(255) NOT NULL,
  app_url VARCHAR(1024),
  vercel_url VARCHAR(1024),
  deployment_status VARCHAR(50),
  github_repo_url VARCHAR(1024),
  build_status VARCHAR(50),  -- 'building', 'completed', 'failed'
  build_started_at TIMESTAMP WITH TIME ZONE,
  last_build_event TEXT,
  created_at TIMESTAMP WITH TIME ZONE
);

-- Messages table
CREATE TABLE messages (
  id VARCHAR(36) PRIMARY KEY,
  chat_id VARCHAR(36) REFERENCES chats(id) ON DELETE CASCADE,
  role VARCHAR(50),  -- 'user' or 'assistant'
  content TEXT,
  event_type VARCHAR(100),  -- 'builder_started', 'contract_deployed'
  tool_calls JSON,
  created_at TIMESTAMP WITH TIME ZONE
);

-- Contracts table
CREATE TABLE contracts (
  id VARCHAR(36) PRIMARY KEY,
  chat_id VARCHAR(36) REFERENCES chats(id) ON DELETE CASCADE,
  contract_name VARCHAR(255) NOT NULL,
  contract_address VARCHAR(42) NOT NULL,
  network VARCHAR(50) NOT NULL,  -- 'fuji', 'mainnet'
  chain_id INT NOT NULL,
  abi JSON NOT NULL,
  source_code TEXT,
  job_id VARCHAR(100),
  deploy_tx_hash VARCHAR(66),
  verified BOOLEAN DEFAULT FALSE,
  explorer_url VARCHAR(512),
  deployment_status VARCHAR(50) DEFAULT 'pending',
  created_at TIMESTAMP WITH TIME ZONE
);

-- Project Files table
CREATE TABLE project_files (
  id VARCHAR(36) PRIMARY KEY,
  project_id VARCHAR(36) REFERENCES chats(id) ON DELETE CASCADE,
  file_path VARCHAR(512) NOT NULL,
  content TEXT NOT NULL,
  size INT NOT NULL,
  created_at TIMESTAMP WITH TIME ZONE,
  updated_at TIMESTAMP WITH TIME ZONE
);
```

---

## Configuration Changes (Latest)

### Default Network: Avalanche Fuji

All Web3 deployments now default to **Avalanche Fuji testnet**:

```python
# agent/tools.py
@tool
async def deploy_smart_contract(
    prompt: str,
    network: str = "fuji",  # Changed from "basecamp"
    ...
)

@tool
async def deploy_game_contract(
    game_type: str,
    network: str = "fuji"  # Changed from "basecamp"
)
```

### JWT Token Lifetime: 24 Hours

Prevents 403 errors during long builds:

```python
# auth/utils.py
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours (was 30 min)
```

### Auto-Verification Enabled

All contracts deployed to Fuji are automatically verified on Snowtrace explorer.

---

## Key Features

### 1. **Resilient WebSocket**
- Heartbeat every 30s
- Auto-reconnect on disconnect
- Task persistence (continues even if WS drops)

### 2. **Agent Task Decoupling**
- Tasks run independently of WebSocket
- Stored in `agent_tasks` dictionary
- Polling endpoint: `/chats/{id}/build-status`

### 3. **File Persistence**
- All files saved to PostgreSQL
- Real-time sync to E2B sandbox
- ZIP download available
- File viewer in frontend

### 4. **Rate Limiting**
- 10 tokens per user per day
- Special unlimited user: grabhaymishra@gmail.com
- Token reset after 24 hours

### 5. **Web3 Integration**
- Auto-detects game keywords
- Deploys to Avalanche Fuji
- Auto-verification on Snowtrace
- React frontend with wagmi hooks
- RainbowKit wallet connection

---

## Example: Complete Flow for "Coin Flip Game"

```
1. User types: "Build a coin flip betting game"
2. JWT validated → tokens: 10 → 9
3. Chat created: cc4403f5-fa45-4168-897a-87d40749aaba
4. WebSocket connected
5. Prompt enhanced → Detects Web3 game
6. Plan created (16 steps)
7. Builder executes:
   ├─ deploy_game_contract("coin-flip", "fuji")
   │  └─ EVI API: Job ai_pipeline_63805e63...
   │     └─ Contract: 0xdEfbbAFEfa3D194f7Ed96176b659bd4Bb9F8C853
   │        └─ Verified ✅ on Snowtrace
   ├─ save_contract_info → src/contracts/CoinFlip.json
   ├─ write_multiple_files (20 files)
   │  ├─ package.json (wagmi, viem, framer-motion, tailwind)
   │  ├─ src/lib/wagmi.js (Fuji network config)
   │  ├─ src/hooks/useGameContract.js
   │  ├─ src/components/game/BettingControls.jsx
   │  └─ ... more components
   ├─ execute_command: npm install
   └─ execute_command: npm run build ✅
8. Code validated ✅
9. Application tested ✅
10. Deployed to Vercel → https://coin-flip-abc123.vercel.app
11. Database updated:
    ├─ chats.vercel_url = "https://coin-flip..."
    ├─ chats.build_status = "completed"
    ├─ contracts.verified = true
    └─ 355 messages saved
12. User receives:
    ✅ Live app URL
    ✅ Verified contract address
    ✅ Downloadable source code
```

**Total time: 3-4 minutes**

---

## WebSocket Event Types

```javascript
// Events sent from backend → frontend
{
  "e": "builder_started",
  "e": "contract_deploy_started",
  "e": "contract_deployed",
  "e": "contract_verified",
  "e": "file_created",
  "e": "command_output",
  "e": "build_complete",
  "e": "deployment_started",
  "e": "deployment_complete",
  "e": "builder_error",
  "e": "message"  // General assistant message
}
```

---

## Error Handling

### Retry Logic
- Code validation fails → Retry builder (max 2 times)
- Build fails → Retry with error context
- Contract deployment fails → Attempt fix with EVI API

### Timeout Protection
- E2B sandbox: 30 minutes
- WebSocket: Infinite (with heartbeat)
- Contract deployment: 3 minutes
- JWT token: 24 hours

---

This documentation covers the complete flow from user input to deployed application with smart contracts.

#!/usr/bin/env python3
"""
Quick Test Script - Tests single game generation (including on-chain)
With detailed debugging output

Usage:
    python tests/quick_test.py "Create a tic tac toe game"
    python tests/quick_test.py "Create a flappy bird game" --verbose
    python tests/quick_test.py "Create a flappy bird game" --raw
    python tests/quick_test.py "Create a flappy bird game" --local   # test against localhost
"""

import asyncio
import json
import sys
import aiohttp
import websockets
import traceback
from datetime import datetime

# Parse command line flags
VERBOSE = "--verbose" in sys.argv or "-v" in sys.argv
RAW_MODE = "--raw" in sys.argv or "-r" in sys.argv
LOCAL_MODE = "--local" in sys.argv or "-l" in sys.argv
# Remove flags from argv
sys.argv = [arg for arg in sys.argv if arg not in ["--verbose", "-v", "--raw", "-r", "--local", "-l"]]

# Configuration - CHANGE THIS FOR YOUR SETUP
API_BASE_URL = "http://localhost:8000" if LOCAL_MODE else "https://evi-web-production.up.railway.app"
TEST_EMAIL = "test@example.com"
TEST_PASSWORD = "testpassword123"

async def quick_test(game_prompt: str):
    """Quick test of game generation with detailed debugging"""
    
    print(f"\n🚀 Quick Test - Game Builder API")
    print(f"=" * 60)
    print(f"Prompt: {game_prompt}")
    print(f"API: {API_BASE_URL}")
    print(f"Verbose: {VERBOSE} | Raw: {RAW_MODE}")
    print(f"=" * 60 + "\n")
    
    # Step 1: Login
    print("🔑 Authenticating...")
    async with aiohttp.ClientSession() as session:
        # Try login first
        async with session.post(
            f"{API_BASE_URL}/auth/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD}
        ) as response:
            if response.status != 200:
                # Try registration
                print(f"⚠️  Login failed ({response.status}), attempting registration...")
                async with session.post(
                    f"{API_BASE_URL}/auth/register",
                    json={"email": TEST_EMAIL, "password": TEST_PASSWORD, "name": "Test User"}
                ) as reg_response:
                    if reg_response.status not in [200, 201]:
                        text = await reg_response.text()
                        print(f"❌ Registration failed: {text}")
                        return False
                    reg_data = await reg_response.json()
                    token = reg_data["access_token"]
                    print(f"✅ Registration successful\n")
            else:
                data = await response.json()
                token = data["access_token"]
                print(f"✅ Authenticated\n")
        
        # Step 2: Create chat
        print("💬 Creating chat...")
        headers = {"Authorization": f"Bearer {token}"}
        payload = {"prompt": game_prompt, "model": "gpt-5"}
        
        async with session.post(
            f"{API_BASE_URL}/chat",
            headers=headers,
            json=payload
        ) as response:
            if response.status != 200:
                text = await response.text()
                print(f"❌ Chat creation failed: {text}")
                return False
            
            data = await response.json()
            chat_id = data["chat_id"]
            print(f"✅ Chat ID: {chat_id}")
            print(f"   Tokens: {data['tokens_remaining']}\n")
    
    # Step 3: Monitor WebSocket
    print("📡 Connecting to WebSocket...")
    ws_url = API_BASE_URL.replace("https://", "wss://").replace("http://", "ws://")
    ws_url = f"{ws_url}/ws/{chat_id}?token={token}"
    
    if VERBOSE:
        print(f"   URL: {ws_url[:80]}...")
    
    events = []
    files = []
    tools = []
    errors = []
    vercel_url = None
    app_url = None
    workflow_success = None
    all_messages = []  # Store all raw messages for debugging
    event_types = {}   # Count event types
    contracts = []     # Track deployed contracts
    deployment_status = None  # Track deployment phase
    
    try:
        async with websockets.connect(ws_url, ping_interval=20, ping_timeout=120) as websocket:
            print(f"✅ Connected\n")
            print("📊 Monitoring agent execution:")
            print("-" * 60)
            
            start = datetime.now()
            last_event_time = datetime.now()
            message_count = 0
            
            while True:
                try:
                    message = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    message_count += 1
                    last_event_time = datetime.now()
                    
                    # Store raw message
                    all_messages.append(message)
                    
                    # Show raw message in raw mode
                    if RAW_MODE:
                        print(f"  [RAW {message_count}] {message[:200]}{'...' if len(message) > 200 else ''}")
                    
                    try:
                        data = json.loads(message)
                    except json.JSONDecodeError as e:
                        print(f"  ⚠️  JSON Parse Error: {e}")
                        print(f"      Raw: {message[:100]}")
                        continue
                    
                    # Handle different event formats - backend uses 'event_type'
                    event = data.get("event_type") or data.get("e") or data.get("event") or data.get("type") or "unknown"
                    content_raw = data.get("content") or data.get("message") or ""
                    # Ensure content is always a string (some events send dicts/lists)
                    content = str(content_raw) if not isinstance(content_raw, str) else content_raw
                    tool_calls = data.get("tool_calls") or []
                    tool_name = data.get("tool_name")
                    tool_input = data.get("tool_input")
                    
                    event_types[event] = event_types.get(event, 0) + 1
                    events.append(event)
                    
                    # Verbose: show all data keys
                    if VERBOSE:
                        keys = list(data.keys())
                        print(f"  [{event}] keys: {keys}")
                    
                    if not tool_name and tool_calls and isinstance(tool_calls, list) and len(tool_calls) > 0:
                        tc = tool_calls[0]
                        if isinstance(tc, dict):
                            tool_name = tc.get("name")

                    if event in ("file_created", "file_updated"):
                        path = data.get("file_path")
                        if path:
                            if path not in files:
                                files.append(path)
                            if event == "file_created":
                                print(f"  ✅ Created: {path}")
                            elif VERBOSE:
                                print(f"  ✏️  Updated: {path}")
                            continue

                    if event == "files_created" and content:
                        if ":" in content:
                            tail = content.split(":", 1)[1].strip()
                            if tail:
                                for part in tail.split(","):
                                    p = part.strip()
                                    if p and p not in files:
                                        files.append(p)
                        if VERBOSE:
                            print(f"  📁 {content[:120]}")
                        continue
                    
                    # Tool started events - parse from content or tool_calls
                    if event == "tool_started":
                        # Extract tool name from content like "Using tool: create_file"
                        if "Using tool:" in content:
                            tool_name = content.replace("Using tool:", "").strip()
                        tool_name = tool_name or "?"
                        tools.append(tool_name)
                        
                        # Check if this is a file creation tool
                        if tool_name in ("create_file", "write_file") and tool_input:
                            if "file_path" in str(tool_input):
                                import re
                                match = re.search(r"'file_path':\s*'([^']+)'", str(tool_input))
                                if match:
                                    path = match.group(1)
                                    if path not in files:
                                        files.append(path)
                                    print(f"  📄 Creating: {path}")
                                    continue
                        print(f"  🔧 Tool: {tool_name}")
                    
                    # Tool completed events
                    elif event == "tool_completed":
                        # Extract info from content like "Completed: create_file\nFile src/x.jsx created"
                        if "File " in content and " created" in content:
                            import re
                            match = re.search(r"File ([^\s]+) created", content)
                            if match:
                                path = match.group(1)
                                if path not in files:
                                    files.append(path)
                                print(f"  ✅ Created: {path}")
                                continue
                        if VERBOSE:
                            print(f"  ✓ {content[:80]}")
                    
                    # ── Pipeline / contract events (on-chain flow) ──
                    elif event == "pipeline_started":
                        pipeline_type = data.get("type", "unknown")
                        network = data.get("network", "")
                        print(f"  🔗 Pipeline started: {pipeline_type} on {network}")
                    
                    elif event == "pipeline_stage":
                        stage = data.get("stage", "?")
                        status = data.get("status", "?")
                        print(f"  ⚙️  Pipeline stage: {stage} → {status}")
                    
                    elif event == "pipeline_complete":
                        addr = data.get("contract_address", "")
                        game = data.get("game_type", "")
                        if addr:
                            contracts.append({"address": addr, "game_type": game, "network": data.get("network", "")})
                        print(f"  ✅ Pipeline complete: {game} @ {addr or '(no address)'}")
                    
                    elif event == "contract_deployed" or event.startswith("contract_"):
                        addr = data.get("address") or data.get("contract_address")
                        if not addr and "0x" in content:
                            import re
                            match = re.search(r"(0x[a-fA-F0-9]{40})", content)
                            if match:
                                addr = match.group(1)
                        explorer = data.get("explorer_url", "")
                        if addr:
                            contracts.append({"address": addr, "explorer": explorer, "network": data.get("network", "")})
                        print(f"  📜 Contract {event}: {addr or content[:60]}")
                        if explorer:
                            print(f"     Explorer: {explorer}")
                    
                    # ── Vercel deployment events ──
                    elif event == "deployment_success":
                        vercel_url = data.get("vercel_url") or vercel_url
                        deployment_status = "success"
                        if vercel_url:
                            print(f"  🚀 Deployed: {vercel_url}")
                        elif content:
                            print(f"  🚀 {content[:100]}")
                    
                    elif event == "deployment_started":
                        deployment_status = "deploying"
                        print(f"  🚀 {content or 'Starting Vercel deployment...'}")
                    
                    elif event in ("deployment_skipped", "deployment_failed", "deployment_error"):
                        deployment_status = event
                        errors.append(f"DEPLOY: {content or event}")
                        print(f"  ❌ {event}: {content or '(no detail)'}")
                    
                    # ── Completed event (CRITICAL: also carries vercel_url + url) ──
                    elif event == "completed":
                        if isinstance(data.get("success"), bool):
                            workflow_success = data.get("success")
                        # BUG FIX: service.py sends vercel_url and url in the completed event
                        vercel_url = data.get("vercel_url") or vercel_url
                        app_url = data.get("url") or app_url
                        fc = data.get("files_created", [])
                        if fc:
                            for f_path in fc:
                                if f_path not in files:
                                    files.append(f_path)
                        print(f"  🏁 Agent Finished (success={workflow_success})")
                        if vercel_url:
                            print(f"     Vercel URL: {vercel_url}")
                        elif app_url:
                            print(f"     App URL: {app_url}")
                        break
                    
                    # Status messages
                    elif event == "status":
                        print(f"  📋 {content[:80]}")
                    
                    # Error events
                    elif "error" in event.lower():
                        err_msg = content
                        if not err_msg:
                            try:
                                err_msg = json.dumps(data)[:500]
                            except Exception:
                                err_msg = str(data)[:500]
                        errors.append(err_msg)
                        print(f"  ⚠️  Error: {err_msg[:120]}")
                    
                    # Other events - show in verbose mode
                    else:
                        if VERBOSE:
                            print(f"  [{event}] {content[:60] if content else str(data)[:60]}")
                
                except asyncio.TimeoutError:
                    elapsed_since_last = (datetime.now() - last_event_time).total_seconds()
                    if elapsed_since_last > 600:  # 10 minutes without events
                        print(f"\n  ⚠️  No events for {elapsed_since_last:.0f}s - connection may be stale")
                        break
                    if VERBOSE:
                        print(f"  ... waiting ({elapsed_since_last:.0f}s since last event)")
                    continue
                except websockets.exceptions.ConnectionClosed as e:
                    print(f"\n  📡 WebSocket closed: code={e.code}, reason={e.reason}")
                    break
                except Exception as e:
                    print(f"\n  ❌ Error processing message: {e}")
                    if VERBOSE:
                        traceback.print_exc()
                    continue
            
            elapsed = (datetime.now() - start).total_seconds()

            # ── Fallback: fetch vercel_url from REST API if WebSocket missed it ──
            if not vercel_url and chat_id and token:
                print("\n🔍 Vercel URL not seen via WebSocket — checking REST API...")
                try:
                    async with aiohttp.ClientSession() as session:
                        headers = {"Authorization": f"Bearer {token}"}
                        async with session.get(
                            f"{API_BASE_URL}/chats/{chat_id}/messages",
                            headers=headers,
                        ) as resp:
                            if resp.status == 200:
                                payload = await resp.json()
                                chat_data = payload.get("chat") or {}
                                vercel_url = chat_data.get("vercel_url") or vercel_url
                                app_url = chat_data.get("app_url") or app_url
                                db_deploy_status = chat_data.get("deployment_status")
                                if vercel_url:
                                    print(f"   ✅ Found vercel_url in DB: {vercel_url}")
                                elif db_deploy_status:
                                    print(f"   ⚠️  DB deployment_status = {db_deploy_status}")
                                else:
                                    print(f"   ❌ No vercel_url in DB either")
                                    if VERBOSE:
                                        print(f"   Chat data: {json.dumps(chat_data, indent=2, default=str)}")
                            else:
                                print(f"   ⚠️  REST API returned {resp.status}")
                except Exception as fallback_err:
                    print(f"   ⚠️  REST fallback failed: {fallback_err}")
            
            live_url = vercel_url or app_url

            # Summary
            print("-" * 60)
            print(f"\n📊 Summary:")
            print(f"   Time: {elapsed:.1f}s")
            print(f"   Messages received: {message_count}")
            print(f"   Unique events: {len(event_types)}")
            print(f"   Files created: {len(files)}")
            print(f"   Tools called: {len(tools)} ({len(set(tools))} unique)")
            print(f"   Contracts deployed: {len(contracts)}")
            print(f"   Errors: {len(errors)}")
            print(f"   Deploy status: {deployment_status or 'unknown'}")
            if live_url:
                print(f"   🔗 LIVE URL: {live_url}")
            else:
                print(f"   ⚠️  NO LIVE URL CAPTURED")
            
            # Event breakdown
            print(f"\n📈 Event Types:")
            for evt, count in sorted(event_types.items(), key=lambda x: -x[1]):
                print(f"   {evt}: {count}")
            
            if contracts:
                print(f"\n📜 Contracts Deployed:")
                for c in contracts:
                    print(f"   - {c.get('address', '?')} on {c.get('network', '?')} {c.get('game_type', '')}")
                    if c.get('explorer'):
                        print(f"     {c['explorer']}")

            if errors:
                print(f"\n❌ Errors encountered:")
                for err in errors[:10]:
                    print(f"   - {err[:150]}")
                if len(errors) > 10:
                    print(f"   ... and {len(errors) - 10} more")
            
            if files:
                print(f"\n📁 Files Created:")
                for f in files[:20]:
                    print(f"   - {f}")
                if len(files) > 20:
                    print(f"   ... and {len(files) - 20} more")
            
            # Validation
            print(f"\n🔍 Validation:")
            has_app = any("App.jsx" in f or "App.tsx" in f for f in files)
            has_main = any("main.jsx" in f or "main.tsx" in f for f in files)
            has_components = any("components/" in f for f in files)
            has_screens = any("screens/" in f or "pages/" in f or "layout/" in f or "game/" in f for f in files)
            has_game = any("game/" in f.lower() or "Game.js" in f for f in files)
            has_contract_file = any("contract" in f.lower() or "abi" in f.lower() for f in files)
            has_contract_deployed = len(contracts) > 0
            has_wagmi = any("wagmi" in f.lower() or "useContract" in f or "useGameContract" in f for f in files)
            deployed = deployment_status == "success" or bool(vercel_url)
            completed = "completed" in event_types
            
            print(f"   App/Main: {'✅' if (has_app or has_main) else '❌'}")
            print(f"   Components: {'✅' if has_components else '❌'}")
            print(f"   Screens/Pages: {'✅' if has_screens else '⚠️  (optional)'}")
            print(f"   Game Logic: {'✅' if has_game else '⚠️  (optional)'}")
            print(f"   Contract File: {'✅' if has_contract_file else '⚠️  (optional)'}")
            print(f"   Contract On-Chain: {'✅ ' + contracts[0].get('address', '') if has_contract_deployed else '⚠️  (none)'}")
            print(f"   Web3 Hooks: {'✅' if has_wagmi else '⚠️  (optional)'}")
            print(f"   Vercel Deploy: {'✅' if deployed else '❌ NOT DEPLOYED'}")
            print(f"   Workflow Done: {'✅' if completed else '⏳'}")
            print(f"   Live URL: {'✅ ' + live_url if live_url else '❌ MISSING'}")
            
            # Determine overall success
            if workflow_success is not None:
                success = bool(workflow_success)
            elif live_url:
                success = True
            else:
                success = (has_app or has_main or has_components) and completed
            
            if success and live_url:
                print(f"\n✅ TEST PASSED - Game live at {live_url}")
            elif success:
                print(f"\n⚠️  TEST PARTIAL - Workflow succeeded but NO LIVE URL")
            elif completed and len(errors) == 0:
                print(f"\n⚠️  TEST PARTIAL - Completed without errors but success=False")
            else:
                print(f"\n❌ TEST FAILED - Check errors above")
            
            # Diagnostic hints
            if not live_url:
                print(f"\n💡 Why no live link?")
                if deployment_status == "deployment_skipped":
                    print(f"   → Build FAILED so Vercel deployment was skipped")
                    print(f"   → Check build errors above (npm install / npm run build)")
                elif deployment_status == "deployment_failed":
                    print(f"   → Vercel deployment API call failed")
                    print(f"   → Check VERCEL_TOKEN env var on the server")
                elif deployment_status == "deployment_error":
                    print(f"   → Exception during Vercel deployment")
                elif not completed:
                    print(f"   → Workflow never sent 'completed' event")
                    print(f"   → Likely timed out or crashed mid-execution")
                    print(f"   → Run with --verbose to see all events")
                elif workflow_success is False:
                    print(f"   → Workflow completed but success=False")
                    print(f"   → Build likely failed; deployer skips on failure")
                else:
                    print(f"   → Unknown cause. Run with --raw --verbose for full diagnostics")
                if not files:
                    print(f"   → No files detected at all! Agent may have crashed early")
                    print(f"   → Run with --raw to see raw WebSocket messages")
            
            return success and bool(live_url)
            
    except websockets.exceptions.InvalidStatusCode as e:
        print(f"\n❌ WebSocket connection rejected: {e.status_code}")
        print(f"   This usually means authentication failed")
        return False
    except Exception as e:
        print(f"\n❌ WebSocket error: {e}")
        if VERBOSE:
            traceback.print_exc()
        return False

if __name__ == "__main__":
    if len(sys.argv) > 1:
        prompt = " ".join(sys.argv[1:])
    else:
        prompt = "Create a tic tac toe game on chain"
    
    print(f"\n{'='*60}")
    print(f"  WebBuilder Quick Test")
    print(f"  Mode: {'LOCAL' if LOCAL_MODE else 'PRODUCTION'}")
    print(f"  API:  {API_BASE_URL}")
    print(f"{'='*60}")
    
    try:
        result = asyncio.run(quick_test(prompt))
        sys.exit(0 if result else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted")
        sys.exit(1)

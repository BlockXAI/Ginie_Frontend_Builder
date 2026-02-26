#!/usr/bin/env python3
"""
Backend API Testing Suite for Game Builder
Tests the deployed Railway API without frontend interaction

Usage:
    python tests/test_game_builder_api.py
    
Environment Variables:
    API_BASE_URL: Your Railway API URL (default: http://localhost:8080)
    TEST_EMAIL: Test user email
    TEST_PASSWORD: Test user password
"""

import asyncio
import json
import time
import sys
from typing import Dict, List, Optional
import aiohttp
import websockets
from datetime import datetime

# Configuration - CHANGE THIS FOR YOUR SETUP
API_BASE_URL = "https://evi-web-production.up.railway.app"  # Railway deployment
TEST_EMAIL = "test@example.com"  # Replace with test credentials
TEST_PASSWORD = "testpassword123"

class Color:
    """ANSI color codes for terminal output"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

class GameBuilderTester:
    """Test suite for Game Builder API"""
    
    def __init__(self, base_url: str, email: str, password: str):
        self.base_url = base_url.rstrip('/')
        self.email = email
        self.password = password
        self.token: Optional[str] = None
        self.chat_id: Optional[str] = None
        self.test_results: List[Dict] = []
        
    def log(self, message: str, level: str = "INFO"):
        """Colored logging"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        colors = {
            "INFO": Color.OKBLUE,
            "SUCCESS": Color.OKGREEN,
            "WARNING": Color.WARNING,
            "ERROR": Color.FAIL,
            "HEADER": Color.HEADER
        }
        color = colors.get(level, "")
        print(f"{color}[{timestamp}] [{level}] {message}{Color.ENDC}")
    
    def record_test(self, test_name: str, passed: bool, details: str = ""):
        """Record test result"""
        self.test_results.append({
            "test": test_name,
            "passed": passed,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })
        
    async def test_health_check(self) -> bool:
        """Test 1: API Health Check"""
        self.log("=" * 60, "HEADER")
        self.log("TEST 1: API Health Check", "HEADER")
        self.log("=" * 60, "HEADER")
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/") as response:
                    if response.status == 200:
                        data = await response.json()
                        self.log(f"✅ API is healthy: {data}", "SUCCESS")
                        self.record_test("health_check", True, str(data))
                        return True
                    else:
                        self.log(f"❌ Health check failed: {response.status}", "ERROR")
                        self.record_test("health_check", False, f"Status {response.status}")
                        return False
        except Exception as e:
            self.log(f"❌ Health check error: {e}", "ERROR")
            self.record_test("health_check", False, str(e))
            return False
    
    async def test_authentication(self) -> bool:
        """Test 2: User Authentication"""
        self.log("\n" + "=" * 60, "HEADER")
        self.log("TEST 2: User Authentication", "HEADER")
        self.log("=" * 60, "HEADER")
        
        try:
            async with aiohttp.ClientSession() as session:
                # Try login
                login_data = {
                    "email": self.email,
                    "password": self.password
                }
                
                async with session.post(
                    f"{self.base_url}/auth/login",
                    json=login_data
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        self.token = data.get("access_token")
                        self.log(f"✅ Authentication successful", "SUCCESS")
                        self.log(f"   Token: {self.token[:20]}...", "INFO")
                        self.record_test("authentication", True, "Login successful")
                        return True
                    else:
                        # Try registration if login fails
                        self.log("⚠️  Login failed, attempting registration...", "WARNING")
                        return await self._try_registration(session)
        except Exception as e:
            self.log(f"❌ Authentication error: {e}", "ERROR")
            self.record_test("authentication", False, str(e))
            return False
    
    async def _try_registration(self, session: aiohttp.ClientSession) -> bool:
        """Try to register a new test user"""
        try:
            register_data = {
                "email": self.email,
                "password": self.password
            }
            
            async with session.post(
                f"{self.base_url}/register",
                json=register_data
            ) as response:
                if response.status in [200, 201]:
                    self.log("✅ Registration successful, logging in...", "SUCCESS")
                    # Now try login again
                    return await self.test_authentication()
                else:
                    text = await response.text()
                    self.log(f"❌ Registration failed: {text}", "ERROR")
                    self.record_test("authentication", False, text)
                    return False
        except Exception as e:
            self.log(f"❌ Registration error: {e}", "ERROR")
            return False
    
    async def test_game_generation(self, game_prompt: str, model: str = "Gemini 2.5-pro") -> bool:
        """Test 3: Game Generation via /chat endpoint"""
        self.log("\n" + "=" * 60, "HEADER")
        self.log("TEST 3: Game Generation Request", "HEADER")
        self.log("=" * 60, "HEADER")
        self.log(f"Prompt: {game_prompt}", "INFO")
        self.log(f"Model: {model}", "INFO")
        
        try:
            async with aiohttp.ClientSession() as session:
                headers = {
                    "Authorization": f"Bearer {self.token}",
                    "Content-Type": "application/json"
                }
                
                payload = {
                    "prompt": game_prompt,
                    "model": model
                }
                
                async with session.post(
                    f"{self.base_url}/chat",
                    headers=headers,
                    json=payload
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        self.chat_id = data.get("chat_id")
                        self.log(f"✅ Chat created successfully", "SUCCESS")
                        self.log(f"   Chat ID: {self.chat_id}", "INFO")
                        self.log(f"   Status: {data.get('status')}", "INFO")
                        self.log(f"   Tokens remaining: {data.get('tokens_remaining')}", "INFO")
                        self.record_test("game_generation_request", True, f"Chat ID: {self.chat_id}")
                        return True
                    else:
                        text = await response.text()
                        self.log(f"❌ Game generation failed: {text}", "ERROR")
                        self.record_test("game_generation_request", False, text)
                        return False
        except Exception as e:
            self.log(f"❌ Game generation error: {e}", "ERROR")
            self.record_test("game_generation_request", False, str(e))
            return False
    
    async def test_websocket_stream(self, timeout: int = 300) -> Dict:
        """Test 4: WebSocket Streaming Connection"""
        self.log("\n" + "=" * 60, "HEADER")
        self.log("TEST 4: WebSocket Stream Monitoring", "HEADER")
        self.log("=" * 60, "HEADER")
        self.log(f"Timeout: {timeout} seconds", "INFO")
        
        if not self.chat_id:
            self.log("❌ No chat_id available", "ERROR")
            return {"success": False, "error": "No chat_id"}
        
        # Connect to WebSocket with authentication token
        ws_url = self.base_url.replace("https://", "wss://").replace("http://", "ws://")
        ws_url = f"{ws_url}/ws/{self.chat_id}?token={self.token}"
        
        events_received = []
        files_created = []
        tools_called = []
        errors = []
        
        try:
            self.log(f"Connecting to: {ws_url}", "INFO")
            
            async with websockets.connect(ws_url) as websocket:
                self.log("✅ WebSocket connected", "SUCCESS")
                start_time = time.time()
                
                while time.time() - start_time < timeout:
                    try:
                        message = await asyncio.wait_for(
                            websocket.recv(),
                            timeout=5.0
                        )
                        
                        data = json.loads(message)
                        event_type = data.get("e", "unknown")
                        events_received.append(event_type)
                        
                        # Log important events
                        if event_type == "file_created":
                            file_path = data.get("path", "unknown")
                            files_created.append(file_path)
                            self.log(f"📄 File created: {file_path}", "SUCCESS")
                        
                        elif event_type == "tool_call":
                            tool_name = data.get("tool_name", "unknown")
                            tools_called.append(tool_name)
                            self.log(f"🔧 Tool called: {tool_name}", "INFO")
                        
                        elif event_type == "engine_layer_created":
                            files = data.get("files", [])
                            self.log(f"🎮 Engine layer created: {len(files)} files", "SUCCESS")
                            for f in files:
                                self.log(f"   └─ {f}", "INFO")
                        
                        elif event_type == "contract_deployed":
                            address = data.get("address", "unknown")
                            self.log(f"📜 Contract deployed: {address}", "SUCCESS")
                        
                        elif event_type == "error":
                            error_msg = data.get("message", "Unknown error")
                            errors.append(error_msg)
                            self.log(f"⚠️  Error: {error_msg}", "WARNING")
                        
                        elif event_type == "agent_finished":
                            self.log("🏁 Agent finished!", "SUCCESS")
                            break
                        
                        elif event_type == "message":
                            msg = data.get("message", "")
                            if msg:
                                self.log(f"💬 {msg[:100]}...", "INFO")
                    
                    except asyncio.TimeoutError:
                        continue
                    except websockets.exceptions.ConnectionClosed:
                        self.log("WebSocket connection closed", "WARNING")
                        break
                
                elapsed = time.time() - start_time
                
                # Analyze results
                result = {
                    "success": len(errors) == 0,
                    "elapsed_time": elapsed,
                    "events_received": len(events_received),
                    "files_created": len(files_created),
                    "tools_called": len(tools_called),
                    "errors": len(errors),
                    "event_types": list(set(events_received)),
                    "files": files_created,
                    "tools": list(set(tools_called)),
                    "error_messages": errors
                }
                
                self.log("\n📊 WebSocket Stream Results:", "HEADER")
                self.log(f"   Elapsed: {elapsed:.1f}s", "INFO")
                self.log(f"   Events: {len(events_received)}", "INFO")
                self.log(f"   Files: {len(files_created)}", "INFO")
                self.log(f"   Tools: {len(tools_called)}", "INFO")
                self.log(f"   Errors: {len(errors)}", "WARNING" if errors else "INFO")
                
                if errors:
                    for err in errors:
                        self.log(f"   ❌ {err}", "ERROR")
                
                self.record_test(
                    "websocket_stream",
                    len(errors) == 0,
                    f"Events: {len(events_received)}, Files: {len(files_created)}"
                )
                
                return result
                
        except Exception as e:
            self.log(f"❌ WebSocket error: {e}", "ERROR")
            self.record_test("websocket_stream", False, str(e))
            return {"success": False, "error": str(e)}
    
    async def test_engine_layer_generation(self, result: Dict) -> bool:
        """Test 5: Validate Engine Layer Files"""
        self.log("\n" + "=" * 60, "HEADER")
        self.log("TEST 5: Engine Layer Validation", "HEADER")
        self.log("=" * 60, "HEADER")
        
        expected_files = [
            "src/engine/wallet.ts",
            "src/engine/antiCheat.ts",
            "src/engine/submitResult.ts",
            "src/engine/config.ts",
            "src/engine/index.ts"
        ]
        
        files_created = result.get("files", [])
        engine_files_found = [f for f in files_created if "engine/" in f]
        
        self.log(f"Expected engine files: {len(expected_files)}", "INFO")
        self.log(f"Found engine files: {len(engine_files_found)}", "INFO")
        
        for expected in expected_files:
            found = any(expected in f for f in engine_files_found)
            if found:
                self.log(f"✅ {expected}", "SUCCESS")
            else:
                self.log(f"❌ Missing: {expected}", "ERROR")
        
        all_found = all(any(exp in f for f in engine_files_found) for exp in expected_files)
        
        self.record_test(
            "engine_layer_validation",
            all_found,
            f"Found {len(engine_files_found)}/{len(expected_files)} files"
        )
        
        return all_found
    
    async def test_tool_execution(self, result: Dict) -> bool:
        """Test 6: Validate Tool Execution"""
        self.log("\n" + "=" * 60, "HEADER")
        self.log("TEST 6: Tool Execution Validation", "HEADER")
        self.log("=" * 60, "HEADER")
        
        expected_tools = [
            "deploy_game_contract",  # or deploy_smart_contract
            "create_game_engine_layer",
            "create_file",
            "write_multiple_files"
        ]
        
        tools_called = result.get("tools", [])
        
        self.log(f"Tools called: {len(tools_called)}", "INFO")
        for tool in tools_called:
            self.log(f"   └─ {tool}", "INFO")
        
        # Check if critical tools were called
        has_contract_deploy = any("contract" in t.lower() for t in tools_called)
        has_engine_layer = "create_game_engine_layer" in tools_called
        has_file_creation = any(t in tools_called for t in ["create_file", "write_multiple_files"])
        
        self.log(f"\n📋 Critical Tool Check:", "HEADER")
        self.log(f"   Contract deployment: {'✅' if has_contract_deploy else '❌'}", 
                "SUCCESS" if has_contract_deploy else "ERROR")
        self.log(f"   Engine layer generation: {'✅' if has_engine_layer else '❌'}", 
                "SUCCESS" if has_engine_layer else "ERROR")
        self.log(f"   File creation: {'✅' if has_file_creation else '❌'}", 
                "SUCCESS" if has_file_creation else "ERROR")
        
        passed = has_contract_deploy and has_engine_layer and has_file_creation
        
        self.record_test(
            "tool_execution",
            passed,
            f"Tools: {', '.join(tools_called)}"
        )
        
        return passed
    
    def print_summary(self):
        """Print final test summary"""
        self.log("\n" + "=" * 60, "HEADER")
        self.log("TEST SUMMARY", "HEADER")
        self.log("=" * 60, "HEADER")
        
        total = len(self.test_results)
        passed = sum(1 for t in self.test_results if t["passed"])
        failed = total - passed
        
        self.log(f"\nTotal Tests: {total}", "INFO")
        self.log(f"Passed: {passed}", "SUCCESS")
        self.log(f"Failed: {failed}", "ERROR" if failed > 0 else "INFO")
        self.log(f"Success Rate: {(passed/total*100):.1f}%\n", "SUCCESS" if failed == 0 else "WARNING")
        
        for test in self.test_results:
            status = "✅ PASS" if test["passed"] else "❌ FAIL"
            color = "SUCCESS" if test["passed"] else "ERROR"
            self.log(f"{status} - {test['test']}", color)
            if test["details"]:
                self.log(f"        {test['details']}", "INFO")
        
        # Save to JSON
        with open("test_results.json", "w") as f:
            json.dump({
                "summary": {
                    "total": total,
                    "passed": passed,
                    "failed": failed,
                    "success_rate": passed/total*100
                },
                "tests": self.test_results
            }, f, indent=2)
        
        self.log(f"\n💾 Results saved to: test_results.json", "INFO")


async def run_complete_test_suite():
    """Run all tests"""
    print(f"\n{Color.BOLD}{Color.HEADER}")
    print("╔════════════════════════════════════════════════════════╗")
    print("║     GAME BUILDER API - COMPLETE TEST SUITE            ║")
    print("╚════════════════════════════════════════════════════════╝")
    print(f"{Color.ENDC}\n")
    
    tester = GameBuilderTester(API_BASE_URL, TEST_EMAIL, TEST_PASSWORD)
    
    # Test 1: Health Check
    if not await tester.test_health_check():
        tester.log("⛔ API is not reachable. Aborting tests.", "ERROR")
        tester.print_summary()
        return
    
    # Test 2: Authentication
    if not await tester.test_authentication():
        tester.log("⛔ Authentication failed. Aborting tests.", "ERROR")
        tester.print_summary()
        return
    
    # Test 3: Game Generation Request
    game_prompt = "Create a Flappy Bird game on Avalanche Fuji with Phaser 3"
    if not await tester.test_game_generation(game_prompt):
        tester.log("⛔ Game generation request failed. Aborting tests.", "ERROR")
        tester.print_summary()
        return
    
    # Test 4: WebSocket Stream (this is the main test)
    tester.log("\n⏳ Monitoring agent execution (this may take a few minutes)...", "WARNING")
    result = await tester.test_websocket_stream(timeout=300)
    
    if not result.get("success"):
        tester.log("⚠️  WebSocket stream had errors", "WARNING")
    
    # Test 5: Engine Layer Validation
    await tester.test_engine_layer_generation(result)
    
    # Test 6: Tool Execution Validation
    await tester.test_tool_execution(result)
    
    # Print Summary
    tester.print_summary()


if __name__ == "__main__":
    print(f"\n{Color.OKCYAN}Configuration:{Color.ENDC}")
    print(f"  API URL: {API_BASE_URL}")
    print(f"  Email: {TEST_EMAIL}")
    print(f"\n{Color.WARNING}Make sure to update API_BASE_URL, TEST_EMAIL, and TEST_PASSWORD!{Color.ENDC}\n")
    
    try:
        asyncio.run(run_complete_test_suite())
    except KeyboardInterrupt:
        print(f"\n\n{Color.WARNING}Tests interrupted by user{Color.ENDC}")
        sys.exit(1)

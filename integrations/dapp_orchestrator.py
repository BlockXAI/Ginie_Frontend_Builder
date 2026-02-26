"""
DApp Orchestration Service
Coordinates smart contract deployment (EVI Client) with frontend generation (WebBuilder)
"""
import asyncio
import uuid
import json
from typing import Dict, Any, Optional
from fastapi import WebSocket
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from .evi_client import get_explorer_url, get_network_info, GAME_TEMPLATES
from .userapi_client import UserAPIClient
from agent.service import Service as WebBuilderService
from db.models import Chat, Contract, Message
from utils.socket_registry import safe_send_to_project


class DAppOrchestrator:
    """
    Orchestrates full DApp creation:
    1. Generate & deploy smart contract (via user-api service endpoints)
    2. Generate React frontend with Web3 integration (WebBuilder)
    """

    def __init__(self):
        self.userapi_client = UserAPIClient()
        self.webbuilder = WebBuilderService()

    async def close(self):
        """Clean up resources"""
        await self.userapi_client.close()

    async def create_full_dapp(
        self,
        db: AsyncSession,
        chat_id: str,
        prompt: str,
        network: str = "avalanche-fuji",
        socket: Optional[WebSocket] = None,
        user_id: Optional[int] = None,
        contract_only: bool = False,
        game_mode: bool = False
    ) -> Dict[str, Any]:
        """
        End-to-end DApp creation from a single prompt

        Args:
            db: Database session
            chat_id: Chat/Project ID
            prompt: Natural language description of the DApp
            network: Target blockchain network
            socket: WebSocket for real-time updates
            user_id: User ID for authentication
            contract_only: If True, only deploy contract (skip frontend)
            game_mode: If True, generate interactive game UI; if False, generate creative website

        Returns:
            {
                "success": bool,
                "contract_address": str,
                "contract_abi": list,
                "network": str,
                "explorer_url": str,
                "frontend_url": str (if contract_only=False),
                "job_id": str,
                "error": str (if failed)
            }
        """
        try:
            print(f"[DAppOrchestrator] Starting create_full_dapp for chat_id={chat_id}, game_mode={game_mode}")

            # Send initial status
            await self._send_status(chat_id, socket, "starting", "Starting DApp creation pipeline...")

            # ========== PHASE 1: Smart Contract Deployment ==========
            print(f"[DAppOrchestrator] PHASE 1: Starting contract deployment...")
            await self._send_status(chat_id, socket, "contract_generating", "Generating smart contract with AI...")

            # Set user context for service-to-service auth
            if user_id:
                self.userapi_client.set_user_id(str(user_id))

            # Start contract pipeline via user-api
            print(f"[DAppOrchestrator] Calling start_pipeline with network={network}")
            pipeline_result = await self.userapi_client.start_pipeline(
                prompt=prompt,
                network=network,
                max_iters=5
            )
            print(f"[DAppOrchestrator] Pipeline result: {pipeline_result}")

            job_id = pipeline_result.get("job", {}).get("id")
            if not job_id:
                error_msg = "No job ID returned from pipeline"
                await self._send_status(chat_id, socket, "contract_failed", error_msg)
                return {"success": False, "error": error_msg}

            await self._send_status(
                chat_id,
                socket,
                "contract_deploying",
                f"Contract pipeline started (Job: {job_id}). Compiling and deploying..."
            )

            # Poll pipeline with detailed log relay to WebSocket
            last_stage = ""
            last_progress = 0

            def on_pipeline_status(status_data: Dict[str, Any]):
                """Callback to relay pipeline progress to WebSocket."""
                nonlocal last_stage, last_progress
                data = status_data.get("data", {})
                stage = data.get("stage", "")
                progress = data.get("progress", 0)
                state_val = data.get("state", "")

                # Only send if something changed
                if stage != last_stage or progress != last_progress:
                    last_stage = stage
                    last_progress = progress
                    import asyncio as _asyncio
                    _asyncio.ensure_future(self._send_pipeline_progress(
                        chat_id, socket, job_id, stage, progress, state_val, data
                    ))

            print(f"[DAppOrchestrator] Waiting for job {job_id} to complete...")
            final_status = await self.userapi_client.wait_for_job_completion(
                job_id=job_id,
                poll_interval=3.0,
                timeout=300.0,
                on_status=on_pipeline_status
            )
            print(f"[DAppOrchestrator] Job completed. Final status: {final_status}")

            # Check state from data.state (not top-level status)
            state = final_status.get("data", {}).get("state")
            if state != "completed":
                error_msg = final_status.get("data", {}).get("error", "Contract deployment failed")
                await self._send_status(chat_id, socket, "contract_failed", error_msg)
                return {"success": False, "error": error_msg, "job_id": job_id}

            # Get deployment artifacts via user-api
            artifacts = await self.userapi_client.download_artifacts(job_id)

            # Extract contract info from data.result
            deployment_data = final_status.get("data", {}).get("result", {})

            contract_address = deployment_data.get("address")
            if not contract_address:
                error_msg = "Contract address not found in deployment result"
                await self._send_status(chat_id, socket, "contract_failed", error_msg)
                return {"success": False, "error": error_msg, "job_id": job_id}

            # Get ABI from artifacts
            abis = artifacts.get("abis", [])
            contract_abi = abis[0].get("abi") if abis else []

            # Get source code from artifacts
            sources = artifacts.get("sources", [])
            source_code = sources[0].get("content", "") if sources else ""

            # Determine contract name
            contract_name = deployment_data.get("name", "DAppContract")

            # Get network info (already imported at top)
            network_info = get_network_info(network)
            chain_id = network_info.get("chain_id", 0)

            explorer_url = get_explorer_url(network, contract_address)

            await self._send_status(
                chat_id,
                socket,
                "contract_deployed",
                f"Contract deployed at {contract_address}",
                extra={
                    "contract_address": contract_address,
                    "contract_name": contract_name,
                    "network": network,
                    "chain_id": chain_id,
                    "explorer_url": explorer_url,
                    "tx_hash": deployment_data.get("transactionHash", ""),
                }
            )

            # Save contract to database
            contract = Contract(
                id=str(uuid.uuid4()),
                chat_id=chat_id,
                contract_name=contract_name,
                contract_address=contract_address,
                network=network,
                chain_id=chain_id,
                abi=contract_abi,
                source_code=source_code,
                job_id=job_id,
                deploy_tx_hash=deployment_data.get("transactionHash"),
                verified=False,
                explorer_url=explorer_url,
                deployment_status="deployed"
            )

            db.add(contract)
            await db.commit()

            # ========== PHASE 1.5: Smart Contract Verification ==========
            await self._send_status(chat_id, socket, "contract_verifying", "Verifying contract on block explorer...")

            try:
                fq_name = deployment_data.get("fullyQualifiedName", "")
                verify_result = await self.userapi_client.verify_by_job(
                    job_id=job_id,
                    network=network,
                    fully_qualified_name=fq_name if fq_name else None
                )
                verified_ok = verify_result.get("ok") or verify_result.get("verified")
                if verified_ok:
                    contract.verified = True
                    await db.commit()
                    await self._send_status(
                        chat_id,
                        socket,
                        "contract_verified",
                        "Contract verified on block explorer!",
                        extra={
                            "contract_address": contract_address,
                            "explorer_url": explorer_url,
                            "verified": True,
                        }
                    )
                else:
                    print(f"Verification returned non-ok: {verify_result}")
                    await self._send_status(chat_id, socket, "contract_verify_skipped", "Contract verification pending — may take a few minutes.")
            except Exception as ve:
                print(f"Contract verification failed (non-fatal): {ve}")
                await self._send_status(chat_id, socket, "contract_verify_skipped", f"Verification skipped: {str(ve)[:120]}")

            # Store contract info in message history
            contract_message = Message(
                id=str(uuid.uuid4()),
                chat_id=chat_id,
                role="assistant",
                content=f"Smart contract deployed successfully!\n\nAddress: {contract_address}\nNetwork: {network}\nExplorer: {explorer_url}",
                event_type="contract_deployed"
            )
            db.add(contract_message)
            await db.commit()

            # If contract-only mode, return here
            if contract_only:
                return {
                    "success": True,
                    "contract_address": contract_address,
                    "contract_abi": contract_abi,
                    "network": network,
                    "chain_id": chain_id,
                    "explorer_url": explorer_url,
                    "job_id": job_id
                }

            # ========== PHASE 2: Frontend Generation ==========
            print(f"[DAppOrchestrator] PHASE 2: Starting frontend generation with contract_address={contract_address}")
            await self._send_status(
                chat_id,
                socket,
                "frontend_generating",
                "Generating React frontend with Web3 integration..."
            )

            # Create enhanced prompt for frontend with contract details
            # Use game_mode to determine which prompt generator to use
            frontend_prompt = self._create_frontend_prompt(
                original_prompt=prompt,
                contract_address=contract_address,
                contract_name=contract_name,
                abi=contract_abi,
                network=network,
                chain_id=chain_id,
                game_mode=game_mode,
                source_code=source_code
            )

            # Run WebBuilder agent
            # Note: This uses the existing run_agent_stream which expects WebSocket
            # The agent will automatically use the new tools (save_contract_info, create_web3_boilerplate)

            # We need to pass contract info to the agent through the enhanced prompt
            # The agent's prompt already instructs it to handle Web3 setup when it sees contract info

            await self._send_status(chat_id, socket, "frontend_building", "Building UI components...")

            # Get sandbox and run agent
            sandbox = await self.webbuilder.get_e2b_sandbox(chat_id)

            # Run the agent workflow (this will generate the frontend)
            # The socket messages from the agent will stream to the user automatically
            await self.webbuilder.run_agent_stream(
                id=chat_id,
                prompt=frontend_prompt,
                socket=socket
            )

            # Get the app URL (should be set by the agent service)
            from db.base import AsyncSessionLocal
            async with AsyncSessionLocal() as fresh_db:
                result = await fresh_db.execute(select(Chat).where(Chat.id == chat_id))
                chat = result.scalar_one_or_none()
            frontend_url = chat.app_url if chat else f"https://{chat_id}.e2b.dev"

            await self._send_status(
                chat_id,
                socket,
                "completed",
                f"🎉 DApp created successfully!\n\nFrontend: {frontend_url}\nContract: {contract_address}"
            )

            return {
                "success": True,
                "contract_address": contract_address,
                "contract_abi": contract_abi,
                "network": network,
                "chain_id": chain_id,
                "explorer_url": explorer_url,
                "frontend_url": frontend_url,
                "job_id": job_id
            }

        except Exception as e:
            error_msg = f"DApp creation failed: {str(e)}"
            await self._send_status(chat_id, socket, "failed", error_msg)

            return {
                "success": False,
                "error": error_msg
            }

    async def create_frontend_for_existing_contract(
        self,
        db: AsyncSession,
        chat_id: str,
        contract_address: str,
        abi: list,
        network: str,
        prompt: str,
        socket: Optional[WebSocket] = None
    ) -> Dict[str, Any]:
        """
        Generate frontend for an already deployed contract

        Args:
            db: Database session
            chat_id: Project ID
            contract_address: Deployed contract address
            abi: Contract ABI
            network: Network name
            prompt: Description of desired UI
            socket: WebSocket for updates

        Returns:
            {"success": bool, "frontend_url": str, "error": str}
        """
        try:
            await self._send_status(chat_id, socket, "starting", "Creating frontend for existing contract...")

            # Get network info
            network_info = get_network_info(network)
            chain_id = network_info.get("chain_id", 0)

            # Create frontend prompt with contract details
            frontend_prompt = self._create_frontend_prompt(
                original_prompt=prompt,
                contract_address=contract_address,
                contract_name="Contract",
                abi=abi,
                network=network,
                chain_id=chain_id
            )

            # Save contract to database
            contract = Contract(
                id=str(uuid.uuid4()),
                chat_id=chat_id,
                contract_name="ImportedContract",
                contract_address=contract_address,
                network=network,
                chain_id=chain_id,
                abi=abi,
                source_code=None,
                job_id=None,
                verified=False,
                explorer_url=get_explorer_url(network, contract_address),
                deployment_status="imported"
            )

            db.add(contract)
            await db.commit()

            # Run WebBuilder
            sandbox = await self.webbuilder.get_e2b_sandbox(chat_id)

            await self.webbuilder.run_agent_stream(
                id=chat_id,
                prompt=frontend_prompt,
                socket=socket
            )

            # Get frontend URL
            from db.base import AsyncSessionLocal
            async with AsyncSessionLocal() as fresh_db:
                result = await fresh_db.execute(select(Chat).where(Chat.id == chat_id))
                chat = result.scalar_one_or_none()
            frontend_url = chat.app_url if chat else f"https://{chat_id}.e2b.dev"

            return {
                "success": True,
                "frontend_url": frontend_url,
                "contract_address": contract_address
            }

        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def _analyze_contract_abi(self, abi: list) -> Dict[str, Any]:
        """
        Deep analysis of contract ABI to extract function categories and game mechanics
        """
        analysis = {
            "read_functions": [],
            "write_functions": [],
            "payable_functions": [],
            "events": [],
            "game_functions": [],
            "admin_functions": [],
            "state_getters": [],
            "has_positions": False,
            "has_dice": False,
            "has_board": False,
            "has_multiplayer": False,
            "has_staking": False,
            "game_type": None
        }

        game_keywords = {
            "position": ["position", "positions", "getposition", "playerposition"],
            "dice": ["roll", "dice", "die", "rolldie", "getdieroll"],
            "board": ["board", "square", "cell", "grid", "tile"],
            "multiplayer": ["player", "opponent", "turn", "currentplayer", "joingame", "creategame"],
            "staking": ["stake", "bet", "wager", "prize", "pot", "withdraw"]
        }

        for item in abi:
            if item.get("type") == "function":
                name = item.get("name", "").lower()
                state_mut = item.get("stateMutability", "")

                func_info = {
                    "name": item.get("name"),
                    "inputs": item.get("inputs", []),
                    "outputs": item.get("outputs", []),
                    "stateMutability": state_mut
                }

                # Categorize by state mutability
                if state_mut in ["view", "pure"]:
                    analysis["read_functions"].append(func_info)
                    if any(kw in name for kw in ["get", "is", "has", "check", "view"]):
                        analysis["state_getters"].append(func_info)
                else:
                    analysis["write_functions"].append(func_info)
                    if state_mut == "payable":
                        analysis["payable_functions"].append(func_info)

                # Check for admin functions
                if any(kw in name for kw in ["admin", "owner", "set", "update", "pause", "unpause", "grant", "revoke"]):
                    analysis["admin_functions"].append(func_info)

                # Check for game-related functions
                for category, keywords in game_keywords.items():
                    if any(kw in name for kw in keywords):
                        analysis["game_functions"].append(func_info)
                        if category == "position":
                            analysis["has_positions"] = True
                        elif category == "dice":
                            analysis["has_dice"] = True
                        elif category == "board":
                            analysis["has_board"] = True
                        elif category == "multiplayer":
                            analysis["has_multiplayer"] = True
                        elif category == "staking":
                            analysis["has_staking"] = True
                        break

            elif item.get("type") == "event":
                analysis["events"].append({
                    "name": item.get("name"),
                    "inputs": item.get("inputs", [])
                })

        # Determine game type
        if analysis["has_positions"] and analysis["has_dice"]:
            analysis["game_type"] = "board_game"  # Snake & Ladder, Ludo, etc.
        elif analysis["has_dice"] and analysis["has_staking"]:
            analysis["game_type"] = "dice_betting"  # Dice roll betting
        elif analysis["has_multiplayer"] and not analysis["has_dice"]:
            analysis["game_type"] = "strategy_game"  # Tic-tac-toe, Chess
        elif analysis["has_staking"]:
            analysis["game_type"] = "betting_game"  # Coin flip, etc.

        return analysis

    def _create_frontend_prompt(
        self,
        original_prompt: str,
        contract_address: str,
        contract_name: str,
        abi: list,
        network: str,
        chain_id: int,
        game_mode: bool = False,
        source_code: str = ""
    ) -> str:
        """
        Create enhanced prompt for frontend generation with contract details.

        Two distinct paths:
        1. game_mode=True: Interactive game UI with visual boards, animations, gameplay
        2. game_mode=False: Creative, attractive Web3 website with modern UI/UX
        """
        # Analyze contract ABI for deep understanding
        abi_analysis = self._analyze_contract_abi(abi)

        if game_mode:
            return self._create_interactive_game_prompt(
                original_prompt, contract_address, contract_name, abi,
                network, chain_id, abi_analysis, source_code
            )
        else:
            return self._create_creative_website_prompt(
                original_prompt, contract_address, contract_name, abi,
                network, chain_id, abi_analysis
            )

    def _create_creative_website_prompt(
        self,
        original_prompt: str,
        contract_address: str,
        contract_name: str,
        abi: list,
        network: str,
        chain_id: int,
        abi_analysis: Dict[str, Any]
    ) -> str:
        """
        Create prompt for attractive, creative Web3 website frontends
        """
        # Build function summaries
        read_funcs = ", ".join([f["name"] for f in abi_analysis["read_functions"][:10]]) or "None"
        write_funcs = ", ".join([f["name"] for f in abi_analysis["write_functions"][:10]]) or "None"
        payable_funcs = ", ".join([f["name"] for f in abi_analysis["payable_functions"][:5]]) or "None"
        events = ", ".join([e["name"] for e in abi_analysis["events"][:5]]) or "None"

        return f"""
🎨 BUILD A STUNNING, CREATIVE WEB3 FRONTEND

You are building a modern, visually impressive Web3 application. Focus on:
- **Beautiful UI/UX** with smooth animations and micro-interactions
- **Professional design** that rivals top Web3 projects
- **Intuitive user experience** for both crypto natives and newcomers

═══════════════════════════════════════════════════════════════════════════════
                              CONTRACT DETAILS
═══════════════════════════════════════════════════════════════════════════════

📋 **Contract Information:**
- Name: {contract_name}
- Address: {contract_address}
- Network: {network} (Chain ID: {chain_id})

📖 **Read Functions:** {read_funcs}
✏️ **Write Functions:** {write_funcs}
💰 **Payable Functions:** {payable_funcs}
📡 **Events:** {events}

📜 **Full ABI:**
{json.dumps(abi, indent=2)}

═══════════════════════════════════════════════════════════════════════════════
                              USER REQUEST
═══════════════════════════════════════════════════════════════════════════════

{original_prompt}

═══════════════════════════════════════════════════════════════════════════════
                         CREATIVE WEBSITE REQUIREMENTS
═══════════════════════════════════════════════════════════════════════════════

🎨 **VISUAL DESIGN (MANDATORY):**

1. **Hero Section:**
   - Stunning gradient background or animated mesh gradient
   - Large, bold headline with typing animation or reveal effect
   - Clear call-to-action button with hover effects
   - Floating 3D elements or particle effects (optional but impressive)

2. **Color Scheme:**
   - Modern Web3 palette (deep purples, electric blues, neon accents)
   - Dark mode by default with high contrast
   - Consistent color tokens throughout

3. **Typography:**
   - Modern sans-serif fonts (Inter, Outfit, or similar)
   - Clear visual hierarchy
   - Responsive font sizes

4. **Animations (use Framer Motion):**
   - Fade-in on scroll for sections
   - Hover effects on all interactive elements
   - Loading skeletons during data fetches
   - Success/error toast notifications with animations

🔗 **WEB3 INTEGRATION:**

1. **Wallet Connection:**
   - Use create_web3_boilerplate() FIRST to set up wagmi + RainbowKit
   - Prominent "Connect Wallet" button in header
   - Show connected address with truncation (0x1234...5678)
   - Network indicator with auto-switch prompt

2. **Contract Interactions:**
   - Use save_contract_info() to save contract details
   - Display read function results in beautiful cards
   - Write functions with intuitive forms
   - Show transaction pending/success/error states
   - Link to block explorer for transactions

3. **For Payable Functions:**
   - Clear ETH/token amount input
   - Show gas estimate
   - Confirmation modal before sending

📱 **RESPONSIVE DESIGN:**
- Mobile-first approach
- Smooth breakpoint transitions
- Touch-friendly buttons (min 44px)

🏗️ **ARCHITECTURE:**
1. src/App.jsx - Main app with providers
2. src/components/Header.jsx - Navigation + wallet connect
3. src/components/Hero.jsx - Landing section
4. src/components/ContractInteraction.jsx - Read/Write functions
5. src/components/TransactionHistory.jsx - Recent transactions
6. src/config/wagmi.js - Web3 configuration

⚠️ **CRITICAL STEPS:**
1. FIRST call create_web3_boilerplate()
2. THEN call save_contract_info() with contract details
3. Build beautiful, functional UI components
4. Test all contract interactions work

Make this website look like a $10M funded Web3 startup built it! 🚀
"""

    def _get_chain_import(self, network: str) -> str:
        """Get the wagmi/chains import name for a given network."""
        chain_map = {
            "avalanche-fuji": "avalancheFuji",
            "fuji": "avalancheFuji",
            "avalanche": "avalanche",
            "sepolia": "sepolia",
            "mainnet": "mainnet",
            "ethereum": "mainnet",
            "polygon": "polygon",
            "polygon-mumbai": "polygonMumbai",
            "mumbai": "polygonMumbai",
            "arbitrum": "arbitrum",
            "arbitrum-sepolia": "arbitrumSepolia",
            "optimism": "optimism",
            "optimism-sepolia": "optimismSepolia",
            "base": "base",
            "base-sepolia": "baseSepolia",
            "bsc": "bsc",
            "bsc-testnet": "bscTestnet",
        }
        return chain_map.get(network.lower(), "sepolia")

    def _generate_function_ui_mapping(self, abi: list, abi_analysis: Dict[str, Any], source_code: str = "") -> str:
        """
        Generates precise function→UI action mapping from the ABI so the AI
        knows exactly which contract call corresponds to which user interaction.
        """
        lines = []
        prompt_lower = source_code.lower() if source_code else ""

        for item in abi:
            if item.get("type") != "function":
                continue
            name = item.get("name", "")
            inputs = item.get("inputs", [])
            outputs = item.get("outputs", [])
            mut = item.get("stateMutability", "")
            name_lower = name.lower()

            input_desc = ", ".join([f"{i.get('name')}:{i.get('type')}" for i in inputs]) or "none"
            output_desc = ", ".join([f"{o.get('type')}" for o in outputs]) or "void"

            # Determine UI action
            ui_action = ""
            if any(kw in name_lower for kw in ["play", "makemove", "move"]):
                if any(i.get("name", "").lower() in ["position", "pos", "cell", "square", "index"] for i in inputs):
                    ui_action = "→ UI: User CLICKS a cell/square on the game board. Pass the cell index as the position argument."
                else:
                    ui_action = "→ UI: User clicks to make their game move."
            elif any(kw in name_lower for kw in ["creategame", "createpublicgame", "newgame"]):
                ui_action = "→ UI: 'Create Game' button. If payable, show stake input."
            elif any(kw in name_lower for kw in ["joingame", "joinpublicgame", "join"]):
                ui_action = "→ UI: 'Join Game' button on a game card. Must send matching stake."
            elif any(kw in name_lower for kw in ["roll", "rolldie", "rolldice"]):
                ui_action = "→ UI: Animated 'Roll Dice' button with dice animation."
            elif any(kw in name_lower for kw in ["withdraw", "claim"]):
                ui_action = "→ UI: 'Withdraw Winnings' / 'Claim' button."
            elif any(kw in name_lower for kw in ["claimtimeout"]):
                ui_action = "→ UI: 'Claim Timeout' button shown when opponent is inactive."
            elif mut in ["view", "pure"]:
                if any(kw in name_lower for kw in ["games", "getgame", "gamestate"]):
                    ui_action = "→ UI: Read this to display game state (board, players, turns, status)."
                elif any(kw in name_lower for kw in ["queue", "publicgame", "opengame", "getpublic"]):
                    ui_action = "→ UI: Read this to list open/available games in the lobby."
                elif any(kw in name_lower for kw in ["pending", "balance", "withdrawal"]):
                    ui_action = "→ UI: Show user's claimable balance."
                else:
                    ui_action = "→ UI: Display this data in the interface."

            line = f"  {name}({input_desc}) {'payable ' if mut == 'payable' else ''}-> {output_desc}"
            if ui_action:
                line += f"\n    {ui_action}"
            lines.append(line)

        return "\n".join(lines)

    def _detect_game_type_from_source(self, source_code: str, abi_analysis: Dict[str, Any]) -> str:
        """
        Detect specific game type by analyzing source code and ABI together.
        Returns a descriptive game type string.
        """
        src = source_code.lower() if source_code else ""
        func_names = [f["name"].lower() for f in abi_analysis.get("game_functions", [])]
        all_func_names = [f["name"].lower() for f in abi_analysis.get("read_functions", [])] + \
                         [f["name"].lower() for f in abi_analysis.get("write_functions", [])]

        # TicTacToe / grid-based strategy
        if any(kw in src for kw in ["tictactoe", "tic-tac-toe", "tic_tac_toe"]):
            return "tic_tac_toe"
        if "uint8[9]" in src and any(kw in src for kw in ["board", "position"]):
            return "tic_tac_toe"
        if any("play" in fn for fn in all_func_names) and "uint8[9]" in source_code:
            return "tic_tac_toe"

        # Snake & Ladder
        if any(kw in src for kw in ["snake", "ladder", "snakeandladder"]):
            return "snake_and_ladder"
        if abi_analysis["has_positions"] and abi_analysis["has_dice"]:
            return "snake_and_ladder"

        # Dice games
        if abi_analysis["has_dice"] and abi_analysis["has_staking"]:
            return "dice_betting"
        if abi_analysis["has_dice"]:
            return "dice_game"

        # Chess-like
        if any(kw in src for kw in ["chess", "checkers", "draughts"]):
            return "chess"

        # 2048/2248 style puzzle games (score submission)
        if any(kw in src for kw in ["2048", "2248", "submitscore", "submit_score", "highscore", "leaderboard"]):
            return "puzzle_score_game"
        if any("submitscore" in fn or "score" in fn for fn in all_func_names):
            return "puzzle_score_game"

        # Card / coin flip
        if any(kw in src for kw in ["coinflip", "coin_flip", "flip"]):
            return "coin_flip"

        # Multiplayer strategy (fallback)
        if abi_analysis["has_multiplayer"]:
            return "strategy_game"

        return "generic_game"

    def _create_interactive_game_prompt(
        self,
        original_prompt: str,
        contract_address: str,
        contract_name: str,
        abi: list,
        network: str,
        chain_id: int,
        abi_analysis: Dict[str, Any],
        source_code: str = ""
    ) -> str:
        """
        Create prompt for interactive, playable Web3 game frontends.
        Dynamically generates game-specific UI instructions based on ABI
        analysis and contract source code.
        """
        # Detect specific game type
        game_type = self._detect_game_type_from_source(source_code, abi_analysis)

        # Build function→UI mapping
        func_mapping = self._generate_function_ui_mapping(abi, abi_analysis, source_code)

        # Build game-specific UI instructions
        game_ui_instructions = self._get_game_specific_instructions(game_type, abi_analysis, source_code)

        # Truncate source code if very long (keep first 4000 chars)
        source_snippet = source_code[:4000] if source_code else "(not available)"

        return f"""
🎮 BUILD AN INTERACTIVE, PLAYABLE WEB3 GAME

You are building a REAL, PLAYABLE game — NOT a form/dashboard for contract functions.
The user wants to PLAY the game visually: see the board, click to move, watch the game unfold.

═══════════════════════════════════════════════════════════════════════════════
                              CONTRACT DETAILS
═══════════════════════════════════════════════════════════════════════════════

📋 **Contract:** {contract_name}
📍 **Address:** {contract_address}
🌐 **Network:** {network} (Chain ID: {chain_id})
🎮 **Detected Game Type:** {game_type}

📜 **Full ABI:**
{json.dumps(abi, indent=2)}

═══════════════════════════════════════════════════════════════════════════════
                         CONTRACT SOURCE CODE
═══════════════════════════════════════════════════════════════════════════════

Read the source carefully to understand the game rules, state struct, and how
the game board works. This is critical for building the correct UI.

```solidity
{source_snippet}
```

═══════════════════════════════════════════════════════════════════════════════
                   FUNCTION → UI ACTION MAPPING
═══════════════════════════════════════════════════════════════════════════════

Each contract function must map to a specific UI element:

{func_mapping}

═══════════════════════════════════════════════════════════════════════════════
                              USER REQUEST
═══════════════════════════════════════════════════════════════════════════════

{original_prompt}

═══════════════════════════════════════════════════════════════════════════════
           🎮 GAME-SPECIFIC UI REQUIREMENTS ({game_type}) 🎮
═══════════════════════════════════════════════════════════════════════════════

{game_ui_instructions}

═══════════════════════════════════════════════════════════════════════════════
                         WEB3 SETUP (MANDATORY)
═══════════════════════════════════════════════════════════════════════════════

1. FIRST call create_web3_boilerplate() for wagmi + RainbowKit setup
2. THEN call save_contract_info() with the contract details above
3. Wallet connection button in header using RainbowKit
4. Network check — prompt user to switch to {network} if on wrong chain
5. Transaction status: pending spinner → success checkmark / error toast

═══════════════════════════════════════════════════════════════════════════════
                         VISUAL DESIGN
═══════════════════════════════════════════════════════════════════════════════

- Dark theme with game-themed accents (neon purple/blue/pink)
- Framer Motion animations on board interactions, page transitions
- Mobile-responsive (board scales, touch-friendly 44px+ tap targets)
- Use react-hot-toast for transaction status notifications

═══════════════════════════════════════════════════════════════════════════════
                         FILE STRUCTURE
═══════════════════════════════════════════════════════════════════════════════

- src/App.jsx — Main app with WagmiProvider, RainbowKitProvider, Router
- src/components/Header.jsx — Wallet connect + nav
- src/components/GameBoard.jsx — THE PLAYABLE GAME BOARD (most important file)
- src/components/GameLobby.jsx — Create/Join games (secondary)
- src/hooks/useGameContract.js — All contract read/write hooks using wagmi
- src/config/contracts.js — Contract address + ABI (use get_deployed_contracts)
- src/config/wagmi.js — Chain & wallet config
- src/pages/HomePage.jsx — Hero + GameLobby
- src/pages/GamePage.jsx — GameBoard (the actual gameplay screen)
- src/contracts/{contract_name}.sol — Solidity source code (for reference)
- src/contracts/{contract_name}.json — Contract ABI bundle

**IMPORTANT: Create the contracts folder with BOTH the .sol and .json files!**
The user expects to see the smart contract source code in the file viewer.

═══════════════════════════════════════════════════════════════════════════════
                              ⚠️ CRITICAL RULES ⚠️
═══════════════════════════════════════════════════════════════════════════════

🚫 **ABSOLUTELY DO NOT:**
❌ DO NOT call deploy_game_contract() — the contract is ALREADY DEPLOYED above
❌ DO NOT call deploy_smart_contract() — the contract is ALREADY DEPLOYED above
❌ DO NOT deploy any contracts — use the contract address provided above
❌ DO NOT import from '__experimental__' — that module does not exist
❌ DO NOT just create forms that call contract functions — build a VISUAL GAME
❌ DO NOT use mock/hardcoded game data — read REAL state from the contract
❌ DO NOT skip the game board — it is the #1 most important component
❌ DO NOT make a "betting dashboard" — make an ACTUAL PLAYABLE GAME
❌ DO NOT show only a lobby — the user must be able to PLAY after joining

✅ **YOU MUST:**
✅ DO use the EXACT contract address: {contract_address}
✅ DO use the EXACT contract name: {contract_name}
✅ DO configure wagmi for network: {network} (Chain ID: {chain_id})
✅ DO import from '__web_builder_host__' for get_deployed_contracts (virtual module)
✅ DO read the contract source to understand game rules and board structure
✅ DO build a clickable/interactive game board that calls contract functions
✅ DO show real-time game state by reading from the blockchain
✅ DO handle the full game flow: Create → Join → Play → Win/Draw → Withdraw
✅ DO make GameBoard.jsx the star of the app — it should be beautiful and functional

**CONTRACT CONFIG FILE (src/config/contracts.js):**
```javascript
// Use the pre-deployed contract — DO NOT deploy a new one!
import {{ get_deployed_contracts }} from '__web_builder_host__';

let contract;
try {{
  const contracts = get_deployed_contracts();
  contract = contracts.find(c => c.name === '{contract_name}');
}} catch (e) {{
  console.warn('Could not fetch contracts:', e);
}}

export const GAME_CONTRACT_ADDRESS = contract?.address || '{contract_address}';
export const GAME_CONTRACT_ABI = contract?.abi || {json.dumps(abi[:3])}; // Full ABI from prompt
```

**WAGMI CONFIG FILE (src/config/wagmi.js):**
```javascript
import {{ getDefaultConfig }} from '@rainbow-me/rainbowkit';
import {{ {self._get_chain_import(network)} }} from 'wagmi/chains';

export const config = getDefaultConfig({{
  appName: 'Game DApp',
  projectId: 'YOUR_PROJECT_ID',
  chains: [{self._get_chain_import(network)}],
  ssr: false,
}});
```

**SOLIDITY SOURCE FILE (src/contracts/{contract_name}.sol):**
Create this file with the full contract source code provided above.
This allows users to view the smart contract code in the file browser.

**CONTRACT ABI BUNDLE (src/contracts/{contract_name}.json):**
```json
{{
  "name": "{contract_name}",
  "address": "{contract_address}",
  "chainId": {chain_id},
  "network": "{network}",
  "abi": [... full ABI from above ...]
}}
```

═══════════════════════════════════════════════════════════════════════════════
                    ⚠️ NO MOCK DATA — READ FROM BLOCKCHAIN ⚠️
═══════════════════════════════════════════════════════════════════════════════

**CRITICAL: The game MUST read REAL state from the blockchain, NOT mock data!**

For a 2048/puzzle game:
- Score should come from contract OR local state (NOT hardcoded 1234)
- High score should be stored in localStorage or read from contract
- Moves counter should track actual player moves

For multiplayer games (Tic-Tac-Toe, etc.):
- Board state MUST be read from contract using useReadContract
- Player turn MUST be read from contract
- Game list MUST be read from contract

Example useReadContract hook:
```javascript
import {{ useReadContract }} from 'wagmi';
import {{ GAME_CONTRACT_ADDRESS, GAME_CONTRACT_ABI }} from '../config/contracts';

// Read game state from blockchain
const {{ data: gameState, refetch }} = useReadContract({{
  address: GAME_CONTRACT_ADDRESS,
  abi: GAME_CONTRACT_ABI,
  functionName: 'games',
  args: [gameId],
}});
```

The user expects to SEE and PLAY the game, not just manage contract calls!
"""

    def _get_game_specific_instructions(self, game_type: str, abi_analysis: Dict[str, Any], source_code: str = "") -> str:
        """
        Return detailed, game-type-specific UI building instructions.
        """
        if game_type == "tic_tac_toe":
            return self._instructions_tic_tac_toe(abi_analysis, source_code)
        elif game_type == "snake_and_ladder":
            return self._instructions_snake_and_ladder(abi_analysis, source_code)
        elif game_type in ("dice_betting", "dice_game"):
            return self._instructions_dice_game(abi_analysis)
        elif game_type == "coin_flip":
            return self._instructions_coin_flip(abi_analysis)
        elif game_type == "chess":
            return self._instructions_chess(abi_analysis)
        elif game_type == "puzzle_score_game":
            return self._instructions_puzzle_score_game(abi_analysis, source_code)
        else:
            return self._instructions_generic_strategy(abi_analysis, source_code)

    def _instructions_tic_tac_toe(self, abi_analysis: Dict[str, Any], source_code: str = "") -> str:
        # Find the actual play function name from ABI
        play_fn = "play"
        create_fn = "createPublicGame"
        join_fn = "joinPublicGame"
        games_fn = "games"
        queue_fn = "getPublicGamesQueue"
        withdraw_fn = "withdraw"
        timeout_fn = "claimTimeout"

        for f in abi_analysis.get("write_functions", []):
            n = f["name"].lower()
            if n in ["play", "makemove", "move"]:
                play_fn = f["name"]
            elif "create" in n and ("game" in n or "public" in n):
                create_fn = f["name"]
            elif "join" in n:
                join_fn = f["name"]
            elif "withdraw" in n:
                withdraw_fn = f["name"]
            elif "timeout" in n or "claim" in n:
                timeout_fn = f["name"]

        for f in abi_analysis.get("read_functions", []):
            n = f["name"].lower()
            if n in ["games", "getgame", "gamestate"]:
                games_fn = f["name"]
            elif "queue" in n or "publicgame" in n:
                queue_fn = f["name"]

        return f"""🎯 TIC-TAC-TOE SPECIFIC INSTRUCTIONS:

**THE GAME BOARD (GameBoard.jsx) — MOST IMPORTANT COMPONENT:**

1. Render a 3×3 GRID of clickable cells (9 squares total).
2. Read the board state from the contract:
   - Call `{games_fn}(gameId)` to get the Game struct.
   - The struct contains a `board` array of 9 values: 0=empty, 1=Player1(X), 2=Player2(O).
3. Display each cell:
   - 0 → empty (clickable if it's the user's turn)
   - 1 → show "X" in pink/red color
   - 2 → show "O" in blue/purple color
4. When user clicks an empty cell:
   - Call `{play_fn}(gameId, cellIndex)` where cellIndex is 0–8.
   - Show a pending spinner on that cell while the transaction confirms.
   - After confirmation, re-read game state to update the board.
5. Disable clicks when:
   - It's not the user's turn (compare `game.turn` with connected wallet address)
   - The cell is already occupied
   - The game is finished
6. Show whose turn it is: "Your Turn" vs "Opponent's Turn" banner above the board.
7. Show game result: Winner announcement with confetti/celebration, or "Draw!" message.

**GAME FLOW — FULL LIFECYCLE:**

1. **Lobby (HomePage):**
   - "Create Game" button → calls `{create_fn}()`{' with ETH value if payable' if abi_analysis.get('has_staking') else ''}
   - List open games by reading `{queue_fn}()` → get game IDs, then `{games_fn}(id)` for each
   - Each game card shows: creator address, game status, "Join" button{', stake amount' if abi_analysis.get('has_staking') else ''}
   - "Join" button → calls `{join_fn}(gameId)`{' with matching value' if abi_analysis.get('has_staking') else ''}

2. **Game Screen (GamePage):**
   - After creating/joining, navigate to /game/:gameId
   - Read `{games_fn}(gameId)` to get full game state
   - Render the 3×3 board with current marks
   - Poll or use events to detect opponent's moves (re-read every 3-5 seconds)
   - Show player addresses (truncated) with their symbol (X or O)

3. **Post-Game:**
   - Show winner/draw result
   - "{withdraw_fn}" button to claim winnings from `pendingWithdrawals`
   - "{timeout_fn}" button if opponent is inactive too long

**HOOKS (useGameContract.js):**

Build these wagmi hooks:
- `useCreateGame(stake)` — calls `{create_fn}` with value
- `useJoinGame(gameId, stake)` — calls `{join_fn}` with value
- `usePlay(gameId, position)` — calls `{play_fn}`
- `useGameState(gameId)` — reads `{games_fn}` to get board/turn/status
- `useOpenGames()` — reads `{queue_fn}` then fetches each game
- `useWithdraw()` — calls `{withdraw_fn}`
- `usePendingBalance(address)` — reads `pendingWithdrawals(address)`

**CELL STYLING:**
- Large cells (min 80×80px on mobile, 120×120px on desktop)
- Hover effect on empty cells (subtle glow)
- Click animation (scale down briefly)
- X in gradient pink/red, O in gradient blue/purple
- Winning line highlighted with glow effect"""

    def _instructions_snake_and_ladder(self, abi_analysis: Dict[str, Any], source_code: str = "") -> str:
        # Extract board modifiers from source if available
        board_data = ""
        if source_code:
            if "ladder" in source_code.lower():
                board_data = """\n**BOARD DATA (extract from contract source above):**
Read the contract source code to find ladder and snake mappings.
Visualize ladders as GREEN arrows going UP and snakes as RED arrows going DOWN."""

        return f"""🐍 SNAKE & LADDER SPECIFIC INSTRUCTIONS:

**THE GAME BOARD (GameBoard.jsx):**

1. Render a 10×10 grid (100 squares) in boustrophedon (snake) pattern:
   - Row 1 (bottom): 1→10 left-to-right
   - Row 2: 20→11 right-to-left
   - Row 3: 21→30 left-to-right
   - ... alternating until Row 10: 100→91 right-to-left
2. Draw SNAKES as red curved paths going DOWN between squares
3. Draw LADDERS as green straight paths going UP between squares
4. Show player tokens as colored circles ON the correct square
5. Highlight current player with a glow/pulse effect
{board_data}

**INTERACTIVE GAMEPLAY:**
- Large "Roll Dice" button with dice animation (spinning → showing result)
- After rolling, animate player token moving square-by-square
- If landing on snake: animate sliding down
- If landing on ladder: animate climbing up
- Show turn indicator: "Your Turn" vs "Opponent's Turn"
- Disable dice when not your turn

**LOBBY:** Create/Join game with stake, list open games.

**HOOKS:** useRollDice, useGameState, useCreateGame, useJoinGame, usePlayerPosition"""

    def _instructions_dice_game(self, abi_analysis: Dict[str, Any]) -> str:
        return """🎲 DICE GAME SPECIFIC INSTRUCTIONS:

**GAMEPLAY:**
1. Large animated dice in the center of the screen
2. "Roll" button that triggers the contract's roll function
3. Dice spinning animation → lands on result
4. Show bet amount input, current pot, and odds
5. History of recent rolls with outcomes
6. Withdraw winnings button

**VISUALS:**
- 3D-style dice with dot faces
- Roll animation (tumbling/spinning)
- Win → confetti + green flash, Lose → subtle red shake
- Running balance display"""

    def _instructions_coin_flip(self, abi_analysis: Dict[str, Any]) -> str:
        return """🪙 COIN FLIP SPECIFIC INSTRUCTIONS:

**GAMEPLAY:**
1. Large coin in center with flip animation
2. Choose Heads or Tails buttons
3. Bet amount input
4. Coin flip animation (spinning coin → lands)
5. Result display with win/loss
6. History of recent flips

**VISUALS:**
- 3D rotating coin animation
- Satisfying flip arc
- Gold shimmer effect on win"""

    def _instructions_chess(self, abi_analysis: Dict[str, Any]) -> str:
        return """♟️ CHESS/STRATEGY BOARD SPECIFIC INSTRUCTIONS:

**GAMEPLAY:**
1. Render an 8×8 chess board with alternating light/dark squares
2. Show pieces using Unicode chess symbols or SVG icons
3. Click a piece to select, click destination to move
4. Highlight valid move squares
5. Call the contract's move function with from/to positions
6. Read board state from contract after each move

**VISUALS:**
- Classic wooden board theme or dark modern theme
- Selected piece glow effect
- Move animation (piece slides to new square)
- Captured pieces shown on the side"""

    def _instructions_puzzle_score_game(self, abi_analysis: Dict[str, Any], source_code: str = "") -> str:
        """Instructions for 2048/2248 style puzzle games with score submission."""
        # Find function names from ABI
        submit_fn = "submitScore"
        withdraw_fn = "withdraw"
        pending_fn = "pendingWithdrawals"

        for f in abi_analysis.get("write_functions", []):
            n = f["name"].lower()
            if "submit" in n and "score" in n:
                submit_fn = f["name"]
            elif "withdraw" in n:
                withdraw_fn = f["name"]

        for f in abi_analysis.get("read_functions", []):
            n = f["name"].lower()
            if "pending" in n or "withdrawal" in n:
                pending_fn = f["name"]

        return f"""🧩 2048/2248 PUZZLE GAME INSTRUCTIONS:

**THIS IS A CLIENT-SIDE GAME WITH ON-CHAIN SCORE SUBMISSION.**
The game logic runs entirely in the browser. The smart contract is used ONLY
for submitting verified scores and claiming rewards.

⚠️ **CRITICAL: NO MOCK/HARDCODED DATA!**
- Score: Start at 0, increment when tiles merge (NOT hardcoded 1234)
- Moves: Start at 0, increment on each valid move (NOT hardcoded 56)
- High Score: Store in localStorage, update when current score exceeds it
- Grid: Initialize with 2 random tiles (value 2 or 4), NOT hardcoded positions

**GAME BOARD (GameBoard.jsx) — CORE COMPONENT:**

1. Render a 4×4 GRID (16 tiles) for the puzzle game.
2. Tiles have values: 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, etc.
3. Empty tiles = value 0 (show as empty/transparent).
4. Color-code tiles by value (2=light, 4=beige, 8=orange, 16=coral, etc.).
5. Handle swipe/keyboard input (ArrowUp, ArrowDown, ArrowLeft, ArrowRight).
6. Implement the 2048 merge logic:
   - Tiles slide in the direction of input
   - Adjacent tiles with same value merge (2+2=4, 4+4=8, etc.)
   - New tile (2 or 4) spawns in empty cell after each move
   - Score increases by merged tile values
7. Game over when no valid moves remain.

**GAME LOGIC (useGameLogic.js hook):**
- `grid` state: Array of 16 values (0 = empty)
- `score` state: Current score
- `gameOver` state: Boolean
- `move(direction)` function: Handles swipe/arrow key
- `resetGame()` function: Start new game
- Implement proper 2048 sliding/merging algorithm

**CONTRACT INTEGRATION:**

The contract requires a SERVER SIGNATURE to submit scores (anti-cheat).
Since we don't have a signing server, show a UI that explains this:

1. Display current score prominently during gameplay.
2. After game over, show a "Submit Score" button.
3. When clicked, show a message explaining signature requirement:
   "Score submission requires server verification. In production, your score
   would be signed by our game server before on-chain submission."
4. Show the user's pending balance by reading `{pending_fn}(address)`.
5. Provide "{withdraw_fn}" button to claim rewards if balance > 0.

**DO NOT try to call `{submit_fn}` without a valid signature** — it will revert.
Instead, focus on making the game playable and show mock/demo submission flow.

**DASHBOARD (PlayerDashboard.jsx):**
- Show connected wallet address
- Show pending withdrawal balance (read from contract)
- Withdraw button (calls `{withdraw_fn}`)
- Leaderboard (if contract has public score data)
- Statistics: games played, best score (local storage)

**STYLING:**
- Large, smooth tiles with rounded corners
- Tile slide animations (Framer Motion)
- Score counter with animated increment
- Game over modal with final score
- Mobile: touch swipe support
- Desktop: arrow key support

**FILE STRUCTURE:**
- src/components/game/GameBoard.jsx — 4x4 grid with tiles
- src/components/game/Tile.jsx — Individual tile component
- src/components/game/GameOverModal.jsx — Game over overlay
- src/components/dashboard/PlayerDashboard.jsx — Stats + withdraw
- src/hooks/useGameLogic.js — Full 2048 game logic
- src/hooks/useContract.js — wagmi hooks for contract calls

**KEY POINTS:**
- The GAME runs client-side (no blockchain calls during play)
- Contract is only for score submission + reward withdrawal
- Make the game FUN and PLAYABLE first
- Contract integration is secondary (signature-gated anyway)"""

    def _instructions_generic_strategy(self, abi_analysis: Dict[str, Any], source_code: str = "") -> str:
        return f"""🎮 GAME UI INSTRUCTIONS:

**Read the contract source code above carefully** to understand:
- What the game board looks like (array sizes, cell values)
- How moves work (which function, what parameters)
- How turns alternate
- Win/draw conditions

**THEN BUILD:**
1. A visual game board that matches the contract's data structure
2. Clickable cells/squares that call the contract's move/play function
3. Real-time state display by reading from the contract
4. Turn indicator showing whose move it is
5. Game result display (winner/draw/timeout)
6. Lobby for creating and joining games

**HOOKS:** Build wagmi hooks for each contract function:
- One hook per write function (useCreateGame, useJoinGame, usePlay, etc.)
- One hook per read function (useGameState, useOpenGames, useBalance, etc.)
- Poll game state every 3-5 seconds during active gameplay

**KEY RULE:** The game board is the STAR. Build it first, make it beautiful,
make it interactive. The lobby is secondary."""

    async def _send_status(self, project_id: str, socket: Optional[WebSocket], event: str, message: str, extra: Dict[str, Any] = None):
        """Send status update via WebSocket"""
        try:
            payload = {
                "e": event,
                "message": message
            }
            if extra:
                payload.update(extra)
            sent = await safe_send_to_project(project_id, payload)
            if sent:
                return
            if socket:
                await socket.send_json(payload)
        except Exception as e:
            print(f"Failed to send WebSocket message: {e}")

    async def _send_pipeline_progress(
        self,
        project_id: str,
        socket: Optional[WebSocket],
        job_id: str,
        stage: str,
        progress: int,
        state: str,
        data: Dict[str, Any]
    ):
        """Send detailed pipeline progress during contract compilation/deployment."""
        # Map EVI pipeline stages to user-friendly labels
        stage_labels = {
            "generating": "Generating Solidity code...",
            "compiling": "Compiling smart contract...",
            "compiled": "Compilation successful",
            "deploying": "Deploying to blockchain...",
            "deployed": "Contract deployed on-chain",
            "verifying": "Verifying on block explorer...",
            "verified": "Contract verified",
            "completed": "Pipeline complete",
        }

        label = stage_labels.get(stage, stage)

        # Extract useful details from verbose status
        result = data.get("result") or {}
        address = result.get("address", "") if isinstance(result, dict) else ""
        tx_hash = result.get("transactionHash", "") if isinstance(result, dict) else ""
        fq_name = result.get("fullyQualifiedName", "") if isinstance(result, dict) else ""

        try:
            payload = {
                "e": "pipeline_progress",
                "type": "pipeline_progress",
                "job_id": job_id,
                "stage": stage,
                "progress": progress,
                "state": state,
                "message": label,
                "contract_address": address,
                "tx_hash": tx_hash,
                "fq_name": fq_name,
            }
            sent = await safe_send_to_project(project_id, payload)
            if sent:
                return
            if socket:
                await socket.send_json(payload)
        except Exception as e:
            print(f"Failed to send pipeline progress: {e}")

    async def deploy_game(
        self,
        db: AsyncSession,
        chat_id: str,
        game_type: str,
        network: str = "avalanche-fuji",
        socket: Optional[WebSocket] = None,
        with_frontend: bool = True
    ) -> Dict[str, Any]:
        """
        Deploy a predefined game contract with optional frontend.

        Available game types:
        - tic-tac-toe, temple-run, 2048, coin-flip, idle-clicker, bouncing-balls

        Args:
            db: Database session
            chat_id: Chat/Project ID
            game_type: Game template to deploy
            network: Target blockchain network
            socket: WebSocket for updates
            with_frontend: Generate React frontend if True

        Returns:
            {"success": bool, "contract_address": str, "frontend_url": str, ...}
        """
        if game_type not in GAME_TEMPLATES:
            return {
                "success": False,
                "error": f"Unknown game type: {game_type}",
                "available_games": list(GAME_TEMPLATES.keys())
            }

        template = GAME_TEMPLATES[game_type]

        if socket:
            await self._send_status(chat_id, socket, "game_starting", f"🎮 Deploying {game_type} game...")

        # Use the full DApp flow with the game template prompt
        return await self.create_full_dapp(
            db=db,
            chat_id=chat_id,
            prompt=template["prompt"],
            network=network,
            socket=socket,
            contract_only=not with_frontend
        )

    def get_available_games(self) -> Dict[str, Any]:
        """Get list of available game templates"""
        games = []
        for key, template in GAME_TEMPLATES.items():
            games.append({
                "type": key,
                "contract_name": template["contract_name"],
                "expected_type": template["expected_type"],
                "description": template["prompt"][:150] + "..."
            })
        return {"games": games}


# Singleton instance
dapp_orchestrator = DAppOrchestrator()

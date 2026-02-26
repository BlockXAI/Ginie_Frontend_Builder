from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
import asyncio
import json
import os
import io
import zipfile
import httpx
from fastapi import Depends
from datetime import datetime, timezone

from sqlalchemy import select
from agent.service import agent_service
from routes.download import router as download_router
from routes.projects import router as projects_router
from routes.user import router as user_router
from db.models import User, Chat, Message
from sqlalchemy.ext.asyncio import AsyncSession
from db.base import get_db
from utils.socket_registry import register_socket, unregister_socket, get_live_socket, safe_send_to_project
import uuid
import re


app = FastAPI(title="Evi")

origins = [
    "http://localhost:3000",
    "http://localhost:3001",  # Frontend running on port 3001
    "https://webbuilder.elevenai.xyz",
    "https://evi-web-lovat.vercel.app",  # Vercel production deployment
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router=download_router)
app.include_router(router=projects_router)
app.include_router(router=user_router)

# Note: active_sockets is now managed via utils/socket_registry.py for cross-module access
active_sockets: dict[str, WebSocket] = {}  # Keep local reference for backward compat in ws_listener
active_runs: dict[str, asyncio.Task] = {}
agent_tasks: dict[str, dict] = {}  # Store agent task state independently of WebSocket


async def get_or_create_anonymous_user(db: AsyncSession) -> User:
    result = await db.execute(select(User).where(User.email == "anonymous@local"))
    user = result.scalar_one_or_none()
    if user:
        return user

    user = User(
        email="anonymous@local",
        name="Anonymous",
        hashed_password="auth-disabled",
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


class ChatPayload(BaseModel):
    prompt: str
    model: str = "gemini-2.5-pro"  # Default model, supports: gemini-2.5-pro, gemini-2.5-flash, gemini-3-pro-preview, gpt-5, gpt-4o, claude-3


@app.get("/")
async def get_health():
    return {"message": "Welome", "status": "Healthy"}


@app.get("/chats/{id}/messages")
async def get_chat_messages(
    id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get message history for a chat"""
    # Verify the chat exists and belongs to the user
    result = await db.execute(select(Chat).where(Chat.id == id))
    chat = result.scalar_one_or_none()

    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    # Get all messages for the chat
    result = await db.execute(
        select(Message)
        .where(Message.chat_id == id)
        .order_by(Message.created_at)
    )
    messages = result.scalars().all()

    return {
        "chat": {
            "id": chat.id,
            "title": chat.title,
            "app_url": chat.app_url,
            "vercel_url": chat.vercel_url,  # Include Vercel permanent deployment URL
            "deployment_status": chat.deployment_status,
            "github_repo_url": getattr(chat, "github_repo_url", None),
            "created_at": chat.created_at
        },
        "messages": [
            {
                "id": msg.id,
                "role": msg.role,
                "content": msg.content,
                "event_type": msg.event_type,
                "created_at": msg.created_at
            }
            for msg in messages
        ]
    }


@app.get("/chats/{id}/build-status")
async def get_build_status(
    id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get the build status of a project with real-time task progress"""
    result = await db.execute(select(Chat).where(Chat.id == id))
    chat = result.scalar_one_or_none()

    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    task_running = id in active_runs and not active_runs[id].done()

    # Include agent task state if available
    task_state = agent_tasks.get(id, {})

    return {
        "chat_id": id,
        "build_status": chat.build_status,
        "build_started_at": chat.build_started_at,
        "last_build_event": chat.last_build_event,
        "task_running": task_running,
        "is_building": task_running or chat.build_status == "building",
        "task_state": {
            "status": task_state.get("status", "unknown"),
            "started_at": task_state.get("started_at"),
            "last_update": task_state.get("last_update"),
            "error": task_state.get("error")
        } if task_state else None
    }


@app.post("/chat")
async def create_project(
    payload: ChatPayload,
    db: AsyncSession = Depends(get_db),
):
    import uuid

    # Generate UUID on backend
    chat_id = str(uuid.uuid4())

    prompt = payload.prompt
    model = payload.model  # Get selected model from payload

    if not prompt:
        return JSONResponse({"error": "Too short or no description"}, status_code=400)

    anonymous_user = await get_or_create_anonymous_user(db)

    if chat_id in active_runs:
        return JSONResponse(
            {"error": "Project is being created. Kindly wait"}, status_code=400
        )

    new_chat = Chat(
        id=chat_id,
        user_id=anonymous_user.id,
        title=prompt[:100] if len(prompt) > 100 else prompt,
    )

    db.add(new_chat)
    await db.commit()

    async def agent_task():
        try:
            while chat_id not in active_sockets:
                await asyncio.sleep(0.2)
            socket = active_sockets[chat_id]
            await agent_service.run_agent_stream(prompt=prompt, id=chat_id, socket=socket, model=model)
        except Exception as e:
            print(f"Error in agent task for project {chat_id}: {e}")
            print(f"Error type: {type(e)}")
            import traceback

            traceback.print_exc()
        finally:
            active_runs.pop(chat_id, None)

    active_runs[chat_id] = asyncio.create_task(agent_task())
    return {
        "status": "success",
        "message": f"Agent started for project {chat_id}. Connect via WebSocket to see progress.",
        "chat_id": chat_id,
        "tokens_remaining": 999,
        "reset_in_hours": 0
    }


@app.get("/projects/{id}/files")
async def get_project_files(id: str, db: AsyncSession = Depends(get_db)):
    sandbox = agent_service.sandboxes.get(id)

    # If sandbox not available, try to get files from database
    if not sandbox:
        try:
            from utils.file_manager import get_project_files_list
            files = await get_project_files_list(db=db, project_id=id)
            if files:
                return {
                    "project_id": id,
                    "files": files,
                    "sandbox_id": None,
                    "sandbox_active": False,
                    "source": "database"
                }
        except Exception as db_error:
            print(f"Failed to get files from database: {db_error}")

        raise HTTPException(
            status_code=404, detail="Project sandbox not found and no files in database."
        )

    try:
        # Use a simple Python script to list files, excluding node_modules and other unnecessary files
        list_files_script = """
import os
import json

def should_exclude(path):
    # Exclude patterns
    exclude_dirs = ['node_modules', '.git', '__pycache__', '.next', 'dist', 'build', '.venv', 'venv']
    exclude_files = ['.DS_Store', 'package-lock.json', 'yarn.lock']

    parts = path.split(os.sep)

    # Check if any part of the path matches excluded directories
    for part in parts:
        if part in exclude_dirs:
            return True

    # Check if filename matches excluded files
    filename = os.path.basename(path)
    if filename in exclude_files:
        return True

    return False

def list_files_recursive(path):
    file_structure = []
    for root, dirs, files in os.walk(path):
        # Modify dirs in-place to skip excluded directories
        dirs[:] = [d for d in dirs if d not in ['node_modules', '.git', '__pycache__', '.next', 'dist', 'build', '.venv', 'venv']]

        for name in files:
            relative_path = os.path.relpath(os.path.join(root, name), path)
            if not should_exclude(relative_path):
                file_structure.append(relative_path)
    return file_structure

react_app_path = "."
if os.path.exists(react_app_path):
    files = list_files_recursive(react_app_path)
    print(json.dumps(files))
else:
    print(json.dumps([]))
"""

        # Write the script to the sandbox and execute it from sandbox root
        await sandbox.files.write("list_files.py", list_files_script)
        proc = await sandbox.commands.run("python list_files.py", cwd=".")

        if proc.exit_code != 0:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to list files: {proc.stderr}"
            )

        files = json.loads(proc.stdout)

        return {
            "project_id": id,
            "files": files,
            "sandbox_id": getattr(sandbox, "sandbox_id", getattr(sandbox, "project_id", None)),
            "sandbox_active": True,
        }
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to parse file list: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching files: {str(e)}"
        )


@app.get("/projects/{id}/files/{file_path:path}")
async def get_file_content(id: str, file_path: str, db: AsyncSession = Depends(get_db)):
    """Get the content of a specific file from the project"""
    sandbox = agent_service.sandboxes.get(id)

    # If sandbox not available, try to get file from database
    if not sandbox:
        try:
            from utils.file_manager import get_project_file_content
            content = await get_project_file_content(db=db, project_id=id, file_path=file_path)
            if content is not None:
                return {
                    "file_path": file_path,
                    "content": content,
                    "source": "database"
                }
        except Exception as db_error:
            print(f"Failed to get file from database: {db_error}")

        raise HTTPException(
            status_code=404, detail="Project sandbox not found and file not in database."
        )

    try:
        content = await sandbox.files.read(file_path)

        return {
            "file_path": file_path,
            "content": content,
            "source": "sandbox"
        }
    except Exception as e:
        # Fallback to database if sandbox read fails
        try:
            from utils.file_manager import get_project_file_content
            content = await get_project_file_content(db=db, project_id=id, file_path=file_path)
            if content is not None:
                return {
                    "file_path": file_path,
                    "content": content,
                    "source": "database"
                }
        except Exception as db_error:
            print(f"Failed to get file from database: {db_error}")

        raise HTTPException(
            status_code=500,
            detail=f"Error reading file: {str(e)}"
        )


@app.get("/projects/{id}/download")
async def download_all_files(id: str, db: AsyncSession = Depends(get_db)):
    """Download all project files as a ZIP archive"""
    sandbox = agent_service.sandboxes.get(id)

    # If sandbox not available, redirect to database-backed download
    if not sandbox:
        from utils.file_manager import get_project_files_with_content
        try:
            files = await get_project_files_with_content(db=db, project_id=id)
            if not files:
                raise HTTPException(
                    status_code=404, detail="Project not found or no files in database."
                )

            # Create ZIP from database files
            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for file_path, content in files.items():
                    try:
                        zip_file.writestr(file_path, content)
                    except Exception as e:
                        print(f"Failed to add {file_path} to ZIP: {e}")
                        continue

            zip_buffer.seek(0)
            return StreamingResponse(
                zip_buffer,
                media_type="application/zip",
                headers={
                    "Content-Disposition": f"attachment; filename={id}-project.zip"
                }
            )
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500, detail=f"Error creating ZIP from database: {str(e)}"
            )

    try:
        # Get list of files first (excluding node_modules, etc.)
        list_files_script = """
import os
import json

def should_exclude(path):
    # Exclude patterns
    exclude_dirs = ['node_modules', '.git', '__pycache__', '.next', 'dist', 'build', '.venv', 'venv']
    exclude_files = ['.DS_Store', 'package-lock.json', 'yarn.lock']

    parts = path.split(os.sep)

    # Check if any part of the path matches excluded directories
    for part in parts:
        if part in exclude_dirs:
            return True

    # Check if filename matches excluded files
    filename = os.path.basename(path)
    if filename in exclude_files:
        return True

    return False

def list_files_recursive(path):
    file_structure = []
    for root, dirs, files in os.walk(path):
        # Modify dirs in-place to skip excluded directories
        dirs[:] = [d for d in dirs if d not in ['node_modules', '.git', '__pycache__', '.next', 'dist', 'build', '.venv', 'venv']]

        for name in files:
            relative_path = os.path.relpath(os.path.join(root, name), path)
            if not should_exclude(relative_path):
                file_structure.append(relative_path)
    return file_structure

react_app_path = "."
if os.path.exists(react_app_path):
    files = list_files_recursive(react_app_path)
    print(json.dumps(files))
else:
    print(json.dumps([]))
"""

        await sandbox.files.write("list_files.py", list_files_script)
        proc = await sandbox.commands.run("python list_files.py", cwd=".")

        if proc.exit_code != 0:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to list files: {proc.stderr}"
            )

        files = json.loads(proc.stdout)

        # Create ZIP file in memory
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for file_path in files:
                try:
                    content = await sandbox.files.read(file_path)
                    zip_file.writestr(file_path, content)
                except Exception as e:
                    print(f"Failed to add {file_path} to ZIP: {e}")
                    continue

        zip_buffer.seek(0)

        return StreamingResponse(
            zip_buffer,
            media_type="application/zip",
            headers={
                "Content-Disposition": f"attachment; filename={id}-project.zip"
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error creating ZIP: {str(e)}"
        )


@app.get("/projects")
async def list_user_projects(
    db: AsyncSession = Depends(get_db)
):
    """List all Projects per user"""
    result = await db.execute(select(Chat).order_by(Chat.created_at.desc()))
    projects = result.scalars().all()
    return {
        "projects" : projects
    }


# ==================== DApp Creation Endpoints ====================

class DAppPayload(BaseModel):
    prompt: str
    network: str = "avalanche-fuji"  # Default to Avalanche Fuji testnet
    contract_only: bool = False  # If True, only deploy contract
    game_mode: bool = False  # If True, generate interactive game UI; if False, generate creative website


class FrontendForContractPayload(BaseModel):
    contract_address: str
    abi: list
    network: str
    prompt: str  # Description of desired UI


class GitHubExportPayload(BaseModel):
    repo_name: str | None = None


@app.post("/dapp/create")
async def create_dapp(
    payload: DAppPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a complete DApp: deploy smart contract + generate Web3 frontend

    This endpoint orchestrates both AcademicChain (contract) and WebBuilder (frontend).
    When called by user-api, the X-User-Id header carries the authenticated user's ID.
    """
    # Read forwarded user ID from user-api (service-to-service)
    forwarded_user_id = request.headers.get("x-user-id")

    anonymous_user = await get_or_create_anonymous_user(db)

    # Generate chat ID
    chat_id = str(uuid.uuid4())

    # Create chat
    new_chat = Chat(
        id=chat_id,
        user_id=anonymous_user.id,
        title=f"DApp: {payload.prompt[:80]}",
    )
    db.add(new_chat)
    await db.commit()

    # Start DApp creation in background
    from integrations.dapp_orchestrator import dapp_orchestrator

    async def dapp_creation_task():
        try:
            while chat_id not in active_sockets:
                await asyncio.sleep(0.2)

            socket = active_sockets[chat_id]

            # Use forwarded user_id for service-to-service auth (pipeline ownership)
            effective_user_id = forwarded_user_id or str(anonymous_user.id)

            # Create a fresh DB session for the background task
            # (the endpoint's Depends(get_db) session closes after response)
            from db.base import AsyncSessionLocal
            async with AsyncSessionLocal() as task_db:
                result = await dapp_orchestrator.create_full_dapp(
                    db=task_db,
                    chat_id=chat_id,
                    prompt=payload.prompt,
                    network=payload.network,
                    socket=socket,
                    user_id=effective_user_id,
                    contract_only=payload.contract_only,
                    game_mode=payload.game_mode
                )

            if not result["success"]:
                await socket.send_json({
                    "e": "error",
                    "message": result.get("error", "DApp creation failed")
                })
        except Exception as e:
            print(f"Error in DApp creation: {e}")
            import traceback
            traceback.print_exc()
        finally:
            active_runs.pop(chat_id, None)

    active_runs[chat_id] = asyncio.create_task(dapp_creation_task())

    return {
        "status": "success",
        "message": "DApp creation started. Connect via WebSocket to see progress.",
        "chat_id": chat_id,
        "tokens_remaining": 999,
        "network": payload.network
    }


@app.post("/api/projects/{project_id}/export-github")
async def export_project_to_github(
    project_id: str,
    payload: GitHubExportPayload,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Chat).where(Chat.id == project_id))
    chat = result.scalar_one_or_none()

    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    from utils.file_manager import get_project_files_with_content

    files = await get_project_files_with_content(db=db, project_id=project_id)
    if not files:
        raise HTTPException(
            status_code=400,
            detail="No files found in database for this project. Build must complete and snapshot files first.",
        )

    # Attach on-chain contract artifacts (if any) under contracts/
    try:
        from db.models import Contract

        result = await db.execute(select(Contract).where(Contract.chat_id == project_id))
        contracts = result.scalars().all()

        def _safe_name(s: str) -> str:
            s = (s or "contract").strip()
            s = re.sub(r"[^a-zA-Z0-9._-]+", "_", s)
            return s or "contract"

        deployments = []
        for c in contracts:
            name = _safe_name(getattr(c, "contract_name", "Contract"))
            addr = getattr(c, "contract_address", "") or ""
            addr_suffix = addr[-6:] if len(addr) >= 6 else ""
            base = f"{name}_{addr_suffix}" if addr_suffix else name

            # Solidity source (if present)
            if getattr(c, "source_code", None):
                files[f"contracts/{base}.sol"] = c.source_code

            # ABI (always stored in DB in Contract model)
            try:
                abi_json = json.dumps(c.abi, indent=2)
                files[f"contracts/abi/{base}.abi.json"] = abi_json
            except Exception:
                pass

            deployments.append(
                {
                    "contract_name": getattr(c, "contract_name", None),
                    "contract_address": getattr(c, "contract_address", None),
                    "network": getattr(c, "network", None),
                    "chain_id": getattr(c, "chain_id", None),
                    "explorer_url": getattr(c, "explorer_url", None),
                    "verified": getattr(c, "verified", None),
                    "deployment_status": getattr(c, "deployment_status", None),
                    "job_id": getattr(c, "job_id", None),
                    "deploy_tx_hash": getattr(c, "deploy_tx_hash", None),
                    "created_at": c.created_at.isoformat() if getattr(c, "created_at", None) else None,
                }
            )

        if deployments:
            files["contracts/deployments.json"] = json.dumps(
                {
                    "project_id": project_id,
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "deployments": deployments,
                },
                indent=2,
            )
    except Exception:
        # Export should still succeed even if contract metadata retrieval fails
        pass

    def _slugify(name: str) -> str:
        s = name.lower().strip()
        s = re.sub(r"[^a-z0-9\-_ ]+", "-", s)
        s = s.replace("_", "-").replace(" ", "-")
        s = re.sub(r"-+", "-", s).strip("-")
        return s or "webbuilder-project"

    base_name = payload.repo_name or _slugify(chat.title)
    suffix = project_id[-8:] if len(project_id) >= 8 else project_id
    repo_name = f"{base_name}-{suffix}" if suffix else base_name
    repo_name = repo_name[:90]

    from integrations.github_client import GitHubClient

    gh = GitHubClient()
    try:
        # Force public repos for now (PAT-based MVP)
        repo_full_name, repo_html_url = await gh.export_files_to_new_repo(
            repo_name=repo_name,
            files=files,
            description=f"Exported from WebBuilder project {project_id}",
            private=False,
        )
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=400,
            detail=f"GitHub export failed: {e.response.status_code} - {e.response.text}",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"GitHub export failed: {str(e)}")

    chat.github_repo_url = repo_html_url
    await db.commit()

    try:
        msg = Message(
            id=str(uuid.uuid4()),
            chat_id=project_id,
            role="assistant",
            content=f"✅ Exported to GitHub!\n\nRepository: {repo_html_url}",
            event_type="github_export_success",
        )
        db.add(msg)
        await db.commit()
    except Exception:
        await db.rollback()

    socket = active_sockets.get(project_id)
    if socket:
        try:
            await socket.send_json(
                {
                    "e": "github_export_success",
                    "message": "✅ Exported to GitHub!",
                    "github_repo_url": repo_html_url,
                    "repo_full_name": repo_full_name,
                }
            )
        except Exception:
            pass

    return {
        "ok": True,
        "project_id": project_id,
        "repo_full_name": repo_full_name,
        "github_repo_url": repo_html_url,
    }


@app.post("/dapp/frontend-for-contract")
async def create_frontend_for_existing_contract(
    payload: FrontendForContractPayload,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate Web3 frontend for an existing deployed contract

    User provides contract address, ABI, and network
    """
    anonymous_user = await get_or_create_anonymous_user(db)

    # Generate chat ID
    chat_id = str(uuid.uuid4())

    # Create chat
    new_chat = Chat(
        id=chat_id,
        user_id=anonymous_user.id,
        title=f"Frontend: {payload.contract_address[:10]}...",
    )
    db.add(new_chat)
    await db.commit()

    # Start frontend creation
    from integrations.dapp_orchestrator import dapp_orchestrator

    async def frontend_task():
        try:
            while chat_id not in active_sockets:
                await asyncio.sleep(0.2)

            socket = active_sockets[chat_id]

            # Create a fresh DB session for the background task
            from db.base import AsyncSessionLocal
            async with AsyncSessionLocal() as task_db:
                result = await dapp_orchestrator.create_frontend_for_existing_contract(
                    db=task_db,
                    chat_id=chat_id,
                    contract_address=payload.contract_address,
                    abi=payload.abi,
                    network=payload.network,
                    prompt=payload.prompt,
                    socket=socket
                )

            if not result["success"]:
                await socket.send_json({
                    "e": "error",
                    "message": result.get("error", "Frontend creation failed")
                })
        except Exception as e:
            print(f"Error in frontend creation: {e}")
            import traceback
            traceback.print_exc()
        finally:
            active_runs.pop(chat_id, None)

    active_runs[chat_id] = asyncio.create_task(frontend_task())

    return {
        "status": "success",
        "message": "Frontend creation started. Connect via WebSocket.",
        "chat_id": chat_id,
        "tokens_remaining": 999
    }


@app.get("/projects/{id}/contracts")
async def get_project_contracts(
    id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get all contracts associated with a project"""
    from db.models import Contract

    # Verify chat belongs to user
    result = await db.execute(select(Chat).where(Chat.id == id))
    chat = result.scalar_one_or_none()

    if not chat:
        raise HTTPException(status_code=404, detail="Project not found")

    # Get contracts
    result = await db.execute(
        select(Contract).where(Contract.chat_id == id)
    )
    contracts = result.scalars().all()

    return {
        "project_id": id,
        "contracts": [
            {
                "id": c.id,
                "name": c.contract_name,
                "address": c.contract_address,
                "network": c.network,
                "chain_id": c.chain_id,
                "explorer_url": c.explorer_url,
                "verified": c.verified,
                "deployment_status": c.deployment_status,
                "created_at": c.created_at
            }
            for c in contracts
        ]
    }


@app.websocket("/ws/{id}")
async def ws_listener(websocket: WebSocket, id: str):
    """WebSocket endpoint for real-time chat communication (authentication disabled)"""

    async def safe_ws_send_json(data: dict) -> bool:
        """Safely send JSON only if this websocket is still the active socket for this id."""
        try:
            if active_sockets.get(id) is not websocket:
                return False
            if hasattr(websocket, "application_state") and websocket.application_state.value != 1:
                return False
            if hasattr(websocket, "client_state") and websocket.client_state.value != 1:
                return False
            await websocket.send_json(data)
            return True
        except Exception as e:
            print(f"Failed to send WebSocket message for {id}: {e}")
            return False

    try:
        async for db in get_db():
            result = await db.execute(select(Chat).where(Chat.id == id))
            chat = result.scalar_one_or_none()
            if chat is None:
                await websocket.close(code=1008, reason="Chat not found")
                return
            break
    except Exception as e:
        print(f"WebSocket initialization error: {e}")
        await websocket.close(code=1011, reason="Initialization failed")
        return

    # If there's already an active connection, close the OLD one and accept the new one
    # (handles page refresh, network reconnect, etc.)
    old_ws = get_live_socket(id)
    if old_ws:
        print(f"Replacing stale WebSocket for {id} with new connection")
        try:
            await old_ws.close(code=1000, reason="Replaced by new connection")
        except Exception:
            pass  # Old socket may already be dead

    # Now safe to accept the connection
    await websocket.accept()
    print(f"WebSocket accepted and connected for project {id}")

    # Register in both local dict and global registry
    active_sockets[id] = websocket
    register_socket(id, websocket)

    # Heartbeat task to keep connection alive during long operations
    async def heartbeat_task():
        """Send periodic pings to prevent idle timeout during audit/deployment"""
        try:
            while True:
                await asyncio.sleep(30)  # Ping every 30 seconds
                if active_sockets.get(id) is not websocket:
                    break
                await safe_ws_send_json(
                    {
                        "e": "heartbeat",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    }
                )
        except Exception as e:
            # Connection closed or error - stop heartbeat
            print(f"Heartbeat stopped for {id}: {e}")

    # Start heartbeat in background
    heartbeat = asyncio.create_task(heartbeat_task())

    # Send message history on connect
    try:
        async for db in get_db():
            # Get chat info including app_url
            chat_result = await db.execute(
                select(Chat).where(Chat.id == id)
            )
            chat = chat_result.scalar_one_or_none()

            print(f"Chat info for {id}: {chat}")
            print(f"App URL: {chat.app_url if chat else 'No chat found'}")

            result = await db.execute(
                select(Message)
                .where(Message.chat_id == id)
                .order_by(Message.created_at)
            )
            messages = result.scalars().all()

            print(f"Sending history with {len(messages)} messages and app_url: {chat.app_url if chat else None}")

            if messages:  # Only send if there are messages
                await safe_ws_send_json({
                    "type": "history",
                    "messages": [
                        {
                            "id": msg.id,
                            "role": msg.role,
                            "content": msg.content,
                            "event_type": msg.event_type,
                            "created_at": msg.created_at.isoformat(),
                            "tool_calls": msg.tool_calls if hasattr(msg, 'tool_calls') else None
                        }
                        for msg in messages
                    ],
                    "app_url": chat.app_url if chat else None,
                    "vercel_url": chat.vercel_url if chat else None
                })
            else:
                # Send empty history for new chats
                await safe_ws_send_json({
                    "type": "history",
                    "messages": [],
                    "app_url": chat.app_url if chat else None,
                    "vercel_url": chat.vercel_url if chat else None
                })
            print(f"Successfully sent history for {id}")
            break
    except Exception as e:
        print(f"Error sending message history: {e}")
        import traceback
        traceback.print_exc()
        # Continue anyway, this is not critical

    try:
        # If there's an active agent task waiting for the socket, keep it alive
        # by receiving messages while the agent sends
        while True:
            try:
                # Stop the old listener if this socket has been replaced
                if active_sockets.get(id) is not websocket:
                    break
                # Set a receive timeout to handle long deployments (1 hour)
                # Heartbeat keeps connection alive, this catches truly idle clients
                data = await asyncio.wait_for(websocket.receive_json(), timeout=3600.0)
            except asyncio.TimeoutError:
                # Client idle for 1 hour, close connection
                print(f"WebSocket timeout for {id} - closing idle connection after 1 hour")
                break
            except RuntimeError as e:
                # WebSocket was closed (probably replaced by new connection)
                print(f"WebSocket receive error for {id}: {e}")
                break

            try:
                print(f"WS recv for {id}: {data}")
            except Exception:
                pass

            if data.get("type") == "chat_message":
                prompt = data.get("prompt")
                model = data.get("model", "gemini-2.5-pro")  # Get model from WebSocket data, default to Gemini

                # Immediate ack so the frontend can show that the message reached the server
                await safe_ws_send_json(
                    {
                        "e": "chat_message_received",
                        "prompt_preview": (prompt or "")[:120],
                        "model": model,
                    }
                )

                if not prompt:
                    await safe_ws_send_json({"e": "error", "message": "No prompt provided"})
                    continue

                if id in active_runs:
                    await safe_ws_send_json(
                        {
                            "e": "error",
                            "message": "Project is being created. Please wait for the current build to complete.",
                        }
                    )
                    continue

                # Store the user message
                async for db in get_db():
                    user_message = Message(
                        id=str(uuid.uuid4()),
                        chat_id=id,
                        role="user",
                        content=prompt
                    )
                    db.add(user_message)
                    await db.commit()
                    break

                # Start the agent task
                async def agent_task():
                    try:
                        # Store task state
                        agent_tasks[id] = {
                            "status": "starting",
                            "prompt": prompt,
                            "started_at": datetime.now(timezone.utc).isoformat(),
                            "last_update": None
                        }

                        # Mark build as started in database
                        async for db in get_db():
                            chat = await db.get(Chat, id)
                            if chat:
                                chat.build_status = "building"
                                chat.build_started_at = datetime.now(timezone.utc)
                                await db.commit()
                            break

                        agent_tasks[id]["status"] = "running"
                        agent_tasks[id]["last_update"] = datetime.now(timezone.utc).isoformat()

                        await agent_service.run_agent_stream(
                            prompt=prompt, id=id, socket=websocket, model=model
                        )

                        # Mark build as completed
                        agent_tasks[id]["status"] = "completed"
                        agent_tasks[id]["completed_at"] = datetime.now(timezone.utc).isoformat()

                        async for db in get_db():
                            chat = await db.get(Chat, id)
                            if chat:
                                chat.build_status = "completed"
                                await db.commit()
                            break

                    except Exception as e:
                        print(f"Error in agent task for project {id}: {e}")
                        print(f"Error type: {type(e)}")
                        import traceback

                        traceback.print_exc()

                        # Store failure state
                        agent_tasks[id]["status"] = "failed"
                        agent_tasks[id]["error"] = str(e)
                        agent_tasks[id]["failed_at"] = datetime.now(timezone.utc).isoformat()

                        # Mark build as failed in database
                        try:
                            async for db in get_db():
                                chat = await db.get(Chat, id)
                                if chat:
                                    chat.build_status = "failed"
                                    chat.last_build_event = f"Build failed: {str(e)}"
                                    await db.commit()
                                break
                        except Exception as db_err:
                            print(f"Failed to update build status: {db_err}")

                        # Store the error message
                        try:
                            async for db in get_db():
                                error_message = Message(
                                    id=str(uuid.uuid4()),
                                    chat_id=id,
                                    role="assistant",
                                    content=f"Build failed: {str(e)}",
                                    event_type="error"
                                )
                                db.add(error_message)
                                await db.commit()
                                break
                        except Exception as db_err:
                            print(f"Failed to store error message: {db_err}")

                        # Try to send error to client, but don't fail if WebSocket is closed
                        try:
                            await safe_ws_send_json({
                                "e": "error",
                                "message": f"Build failed: {str(e)}",
                            })
                        except Exception as ws_err:
                            print(f"Failed to send error to WebSocket: {ws_err}")
                    finally:
                        active_runs.pop(id, None)

                active_runs[id] = asyncio.create_task(agent_task())

            else:
                # Unknown/ignored message type
                await safe_ws_send_json(
                    {
                        "e": "ignored_message",
                        "message": f"Ignored WS message type: {data.get('type')}",
                    }
                )

    except WebSocketDisconnect:
        print(f"WebSocket disconnected for project {id}")
    finally:
        # Clean up WebSocket connection from both local dict and global registry
        if active_sockets.get(id) is websocket:
            active_sockets.pop(id, None)
        unregister_socket(id, websocket)

        # Cancel heartbeat task
        if 'heartbeat' in locals():
            heartbeat.cancel()
            try:
                await heartbeat
            except asyncio.CancelledError:
                pass

        # DON'T cancel agent task - let it complete independently
        # Task will continue running and update database state
        # Client can reconnect and poll for status
        if id in active_runs:
            task = active_runs.get(id)
            if task and not task.done():
                print(f"Agent task for {id} continues running after WebSocket disconnect")
                # Task will clean itself up from active_runs when complete

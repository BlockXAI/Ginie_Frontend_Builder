from .graph_builder import get_workflow
from typing import Dict
from .filesystem_sandbox import FilesystemSandboxManager, FilesystemSandbox
from dotenv import load_dotenv
from fastapi import WebSocket
from db.base import get_db
from db.models import Message, Chat
from sqlalchemy import select
import os
import json
import time
import traceback
import uuid
from utils.store import load_json_store, save_json_store
import time

load_dotenv()

# Filesystem-based sandbox (no Docker needed!)
base_path = ""  # Files are relative to sandbox root


class Service:
    """
    LangGraph-based multi-agent service for React application development
    Uses filesystem sandboxes (no Docker required - Railway compatible!)
    """

    def __init__(self) -> None:
        self.sandbox_manager = FilesystemSandboxManager()
        self.sandboxes: Dict[str, FilesystemSandbox] = {}
        self.workflow = get_workflow()
        self.project_timestamps: Dict[str, float] = {}
        self.sandbox_timeout = 1800
        self.storage_base_path = os.path.join(
            os.path.dirname(__file__), "..", "projects"
        )
        os.makedirs(self.storage_base_path, exist_ok=True)

    async def get_e2b_sandbox(self, id: str) -> FilesystemSandbox:
        """Get or create filesystem sandbox for project (renamed for E2B compatibility)"""

        current_time = time.time()

        # Check if sandbox exists and is still valid
        if id in self.sandboxes:
            self.project_timestamps[id] = current_time
            print(f"Reusing existing filesystem sandbox: {id}")
            return self.sandboxes[id]

        # Create new filesystem sandbox
        print(f"Initializing new filesystem sandbox for project id = {id}")
        self.sandboxes[id] = await self.sandbox_manager.create_sandbox(id)
        self.project_timestamps[id] = current_time
        print("Filesystem sandbox created successfully")

        # Initialize React app directory structure
        await self._initialize_react_app_directory(self.sandboxes[id])

        # Restore files from database first (primary source of truth)
        await self._restore_files_from_database(id, self.sandboxes[id])

        # Fallback: Restore files from disk if no database files found
        await self._restore_files_from_disk(id, self.sandboxes[id])

        return self.sandboxes[id]

    async def _initialize_react_app_directory(self, sandbox: FilesystemSandbox):
        """Initialize the React app directory structure (already done by FilesystemSandboxManager)"""
        # FilesystemSandboxManager already creates the structure in _initialize_react_structure
        # This method kept for compatibility but is now a no-op
        pass

    async def _restore_files_from_database(self, project_id: str, sandbox: FilesystemSandbox):
        """Restore files from database to sandbox when sandbox is recreated"""
        try:
            from db.base import AsyncSessionLocal
            from utils.file_manager import get_project_files_with_content

            async with AsyncSessionLocal() as db:
                files = await get_project_files_with_content(db=db, project_id=project_id)

                if not files:
                    print(f"No database files found for project {project_id}")
                    return

                print(f"Restoring {len(files)} files from database for project {project_id}")

                # Create necessary directories and write files
                restored_count = 0
                for file_path, content in files.items():
                    try:
                        full_path = file_path

                        # Ensure parent directory exists
                        parent_dir = os.path.dirname(full_path)
                        if parent_dir:
                            await sandbox.commands.run(f"mkdir -p {parent_dir}")

                        # Write file to sandbox
                        await sandbox.files.write(full_path, content)
                        restored_count += 1
                    except Exception as e:
                        print(f"Failed to restore {file_path} from database: {e}")

                print(f"Database file restoration complete: {restored_count}/{len(files)} files restored for project {project_id}")

        except Exception as e:
            print(f"Failed to restore files from database: {e}")
            import traceback
            traceback.print_exc()

    async def close_sandbox(self, id: str):
        """Close and cleanup Docker sandbox"""
        if id in self.sandboxes:
            sandbox = self.sandboxes.pop(id)
            await sandbox.cleanup()
            print(f"closed sandbox: {id}")

    async def _restore_files_from_disk(self, project_id: str, sandbox: FilesystemSandbox):
        """Restore files from disk to sandbox"""

        project_dir = os.path.join(self.storage_base_path, project_id)

        if not os.path.exists(project_dir):
            print(f"No stored files found for project {project_id}")
            return

        metadata_file = os.path.join(project_dir, "metadata.json")
        if not os.path.exists(metadata_file):
            print(f"No metadata found for project {project_id}")
            return

        with open(metadata_file, "r") as f:
            metadata = json.load(f)

        files = metadata.get("files", [])
        print(f"Restoring {len(files)} files for project {project_id}")

        for file_path in files:
            try:
                # Read from disk
                local_file = os.path.join(project_dir, file_path.replace("/", "_"))
                if os.path.exists(local_file):
                    with open(local_file, "r", encoding="utf-8") as f:
                        content = f.read()

                    # Write to sandbox
                    full_path = file_path
                    await sandbox.files.write(full_path, content)
                else:
                    print(f"Local file not found: {local_file}")
            except Exception as e:
                print(f"Failed to restore {file_path}: {e}")

        print(f"File restoration complete for project {project_id}")

        # Clean Vite cache to prevent permission issues
        try:
            await sandbox.commands.run(
                "rm -rf node_modules/.vite-temp"
            )
            print("Cleaned Vite cache after restoration")
        except Exception as e:
            print(f"Failed to clean Vite cache: {e}")

    async def _save_conversation_history(
        self, project_id: str, user_prompt: str, success: bool
    ):
        """Save conversation history to context for future reference"""
        try:


            # Load existing context
            context = load_json_store(project_id, "context.json")

            # Get or initialize conversation history
            conversation_history = context.get("conversation_history", [])

            # Add new conversation entry
            conversation_entry = {
                "timestamp": time.time(),
                "user_prompt": user_prompt,
                "success": success,
                "date": str(os.popen("date").read().strip()),
            }

            conversation_history.append(conversation_entry)

            # Keep only last 10 conversations to avoid bloat
            if len(conversation_history) > 10:
                conversation_history = conversation_history[-10:]

            # Update context
            context["conversation_history"] = conversation_history
            save_json_store(project_id, "context.json", context)

            print(f"Saved conversation history for project {project_id}")

        except Exception as e:
            print(f"Failed to save conversation history: {e}")

    async def snapshot_project_files(self, project_id: str):
        """Snapshot all source files from sandbox to disk"""

        if project_id not in self.sandboxes:
            return

        sandbox = self.sandboxes[project_id]

        project_dir = os.path.join(self.storage_base_path, project_id)
        os.makedirs(project_dir, exist_ok=True)

        paths_to_snapshot = [
            "src",
            "public",
            "package.json",
            "index.html",
        ]

        files_stored = []

        for path in paths_to_snapshot:
            try:
                full_path = path
                result = await sandbox.commands.run(
                    f"test -f {full_path} && echo 'file' || test -d {full_path} && echo 'dir'",
                )

                if "file" in result.stdout:
                    content = await sandbox.files.read(full_path)
                    local_file = os.path.join(project_dir, path.replace("/", "_"))
                    with open(local_file, "w", encoding="utf-8") as f:
                        f.write(content)
                    files_stored.append(path)

                elif "dir" in result.stdout:
                    find_result = await sandbox.commands.run(
                        f"find {path} -type f"
                    )
                    file_paths = find_result.stdout.strip().split("\n")

                    for file_path in file_paths:
                        if file_path and not file_path.startswith("."):
                            try:
                                content = await sandbox.files.read(
                                    file_path
                                )
                                local_file = os.path.join(
                                    project_dir, file_path.replace("/", "_")
                                )
                                with open(local_file, "w", encoding="utf-8") as f:
                                    f.write(content)
                                files_stored.append(file_path)
                            except Exception as e:
                                print(f"Failed to snapshot {file_path}: {e}")
            except Exception as e:
                print(f"Failed to snapshot {path}: {e}")

        # Save metadata
        metadata = {
            "project_id": project_id,
            "files": files_stored,
            "timestamp": time.time(),
        }
        metadata_file = os.path.join(project_dir, "metadata.json")
        with open(metadata_file, "w") as f:
            json.dump(metadata, f, indent=2)

        print(f"Snapshotted {len(files_stored)} files for project {project_id} to disk")

    async def _store_message(
        self,
        chat_id: str,
        role: str,
        content: str,
        event_type: str = None,
        tool_calls: list = None,
    ):
        """Helper to store a message in the database"""


        async for db in get_db():
            message = Message(
                id=str(uuid.uuid4()),
                chat_id=chat_id,
                role=role,
                content=content,
                event_type=event_type,
                tool_calls=tool_calls,
            )
            db.add(message)
            await db.commit()
            break

    async def _send_ws_message(self, socket: WebSocket, data: dict, project_id: str = None):
        """Helper to safely send WebSocket message using socket registry when project_id provided"""
        from utils.socket_registry import safe_send_to_project

        # If project_id is provided, use the registry to get the live socket
        if project_id:
            success = await safe_send_to_project(project_id, data)
            if not success:
                print(f"Failed to send WebSocket message to project {project_id}")
            return

        # Fallback to direct socket send
        try:
            await socket.send_json(data)
        except Exception as e:
            print(f"Failed to send WebSocket message: {e}")
            return

    async def run_agent_stream(self, prompt: str, id: str, socket: WebSocket, model: str = "gemini-2.5-pro"):
        """
        Run the LangGraph multi-agent workflow

        Args:
            prompt: User's prompt for the AI
            id: Project/chat ID
            socket: WebSocket for real-time updates
            model: Selected AI model (gemini-2.5-pro, gemini-2.5-flash, gpt-4, claude-3)
        """
        try:
            # Store user message first
            await self._store_message(
                chat_id=id,
                role="user",
                content=prompt,
                event_type=None
            )

            await self._send_ws_message(socket,
                {
                    "e": "started",
                    "message": f"Starting LangGraph workflow with {model}...",
                },
                project_id=id
            )

            sandbox = await self.get_e2b_sandbox(id=id)

            initial_state = {
                "project_id": id,
                "user_prompt": prompt,
                "enhanced_prompt": prompt,
                "plan": None,
                "files_created": [],
                "files_modified": [],
                "current_errors": {},
                "validation_errors": [],
                "runtime_errors": [],
                "retry_count": {
                    "validation_errors": 0,
                    "runtime_errors": 0,
                },
                "max_retries": 3,  # 2 actual retries (counter is pre-incremented). Needed for games & complex builds.
                "sandbox": sandbox,
                "socket": socket,
                "current_node": "",
                "execution_log": [],
                "success": False,
                "error_message": None,
                "fatal_error": False,
                "selected_model": model,  # Pass selected model to workflow
            }

            print(f"Starting LangGraph workflow with prompt: {prompt}")
            print(f"Project ID: {id}")
            print(f"Selected Model: {model}")

            # Run the workflow
            final_state = await self.workflow.run_workflow(initial_state)

            # Use Vercel URL if available, otherwise indicate no deployment
            vercel_url = final_state.get("vercel_url")

            # If vercel_url not in state, try fetching from DB (deployer may have saved it)
            if not vercel_url:
                async for db in get_db():
                    result = await db.execute(select(Chat).where(Chat.id == id))
                    chat = result.scalar_one_or_none()
                    if chat and chat.vercel_url:
                        vercel_url = chat.vercel_url
                    break

            preview_url = final_state.get("app_url") or final_state.get("preview_url")
            url = preview_url or vercel_url or ""

            print(f"\nWorkflow completed. Project live at: {url}\n")
            print(f"Workflow success: {final_state.get('success')}")
            print(f"Files created: {final_state.get('files_created')}")

            # Save conversation history for future context
            await self._save_conversation_history(
                project_id=id,
                user_prompt=prompt,
                success=final_state.get('success', False)
            )

            async for db in get_db():
                completion_message = Message(
                    id=str(uuid.uuid4()),
                    chat_id=id,
                    role="assistant",
                    content="LangGraph workflow completed" if final_state.get('success') else f"Workflow completed with errors: {final_state.get('error_message')}",
                    event_type="completed",
                )
                db.add(completion_message)

                result = await db.execute(select(Chat).where(Chat.id == id))
                chat = result.scalar_one_or_none()
                if chat:
                    # Prefer local preview_url, fall back to vercel_url for persistence
                    effective_url = preview_url or vercel_url
                    if effective_url:
                        chat.app_url = effective_url
                        print(f"Saved app_url to database: {effective_url}")

                await db.commit()
                break

            ws_payload = {
                "e": "completed",
                "vercel_url": vercel_url,
                "success": final_state.get('success'),
                "files_created": final_state.get('files_created', [])
            }
            if preview_url:
                ws_payload["url"] = preview_url
            await self._send_ws_message(socket, ws_payload, project_id=id)

        except Exception as e:
            print(f"Error during LangGraph workflow execution: {e}")
            print(f"Error type: {type(e)}")
            print(f"Error details: {str(e)}")


            traceback.print_exc()

            await self._send_ws_message(socket, {
                "e": "error",
                "message": f"Workflow failed: {str(e)}"
            }, project_id=id)


agent_service = Service()

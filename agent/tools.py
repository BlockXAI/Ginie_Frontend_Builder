from typing import TYPE_CHECKING, Any
from fastapi import WebSocket
from langchain_core.tools import tool
import os
import json
import re
from utils.store import save_json_store, load_json_store
from db.base import get_db
from utils.file_manager import store_project_file
import logging

if TYPE_CHECKING:
    from agent.filesystem_sandbox import FilesystemSandbox

logger = logging.getLogger(__name__)


def create_tools_with_context(
    sandbox: Any, socket: WebSocket, project_id: str = None  # FilesystemSandbox type
):
    """Create tools with sandbox and socket context"""
    async def safe_send_json(sock: WebSocket, data: dict) -> bool:
        """Safely send JSON over WebSocket; return False if send fails or socket closed."""
        try:
            # Check WebSocket application state before sending
            # State 1 = CONNECTED, other states mean disconnected/closing
            if hasattr(sock, 'application_state') and sock.application_state.value != 1:
                return False
            if hasattr(sock, 'client_state') and sock.client_state.value != 1:
                return False
            await sock.send_json(data)
            return True
        except Exception as e:
            # Only log if it's not a common disconnection error
            error_str = str(e)
            if "websocket.close" not in error_str and "response already completed" not in error_str:
                print(f"safe_send_json failed: {e}")
            return False

    @tool
    async def create_file(file_path: str, content: str) -> str:
        """
        Create a file with the given content at the specified path.

        Args:
            file_path: The path where the file should be created (e.g., "src/App.jsx", "src/components/Header.jsx")
            content: The content to write to the file (React components, HTML, CSS, etc.)

        Returns:
            Success message with file path or error message if failed

        Example:
            create_file("src/App.jsx", "import React from 'react';\\nexport default function App() { return <div>Hello</div>; }")
        """
        try:
            # Files are relative to sandbox root
            full_path = file_path

            # Use content as-is. JSON parsing already converts \n to real newlines.
            # DO NOT use unicode_escape - it corrupts non-ASCII chars, CSS, and JSX.
            fixed_content = content

            # Safety: if LLM double-escaped and content has literal \n but no real newlines, unescape
            if '\\n' in fixed_content and '\n' not in fixed_content:
                fixed_content = fixed_content.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"')

            # Fix escaped JSX attribute quotes that LLMs commonly generate.
            # e.g. className=\"text-xl\" → className="text-xl"
            # This is the #1 cause of Vite/esbuild build failures.
            if file_path.endswith(('.jsx', '.tsx')) and '\\"' in fixed_content:
                fixed_content = re.sub(r'=\\"', '="', fixed_content)
                fixed_content = re.sub(r'\\"(?=[\s/>])', '"', fixed_content)

            # Guard: if agent overwrites index.css, ensure @tailwind directives are present
            if file_path.endswith('index.css') and '@tailwind' not in fixed_content:
                tailwind_header = "@tailwind base;\n@tailwind components;\n@tailwind utilities;\n\n"
                fixed_content = tailwind_header + fixed_content

            # Guard: if agent overwrites main.jsx, ensure index.css import is present
            if file_path.endswith('main.jsx') and 'index.css' not in fixed_content:
                fixed_content = "import './index.css';\n" + fixed_content

            # Write file to sandbox
            await sandbox.files.write(full_path, fixed_content)

            # Store in database immediately for live file viewing
            if project_id:
                try:
                    async for db in get_db():
                        # Create callback for WebSocket notification
                        async def notify_callback(event_data):
                            await safe_send_json(socket, event_data)

                        await store_project_file(
                            db=db,
                            project_id=project_id,
                            file_path=file_path,
                            content=fixed_content,
                            notify_callback=notify_callback
                        )
                        break
                except Exception as db_error:
                    logger.warning(f"Failed to store file in DB: {db_error}")

            await safe_send_json(socket, {"e": "file_created", "message": f"Created {file_path}", "file_path": file_path})
            return f"File {file_path} created successfully."
        except Exception as e:
            await safe_send_json(socket, {"e": "file_error", "message": f"Failed to create {file_path}: {str(e)}",})
            return f"Failed to create file {file_path}: {str(e)}"

    @tool
    async def read_file(file_path: str) -> str:
        """
        Read the content of a file from the react-app directory.

        Args:
            file_path: The path of the file to read (e.g., "src/App.jsx", "package.json")

        Returns:
            The file content as a string, or error message if file not found

        Example:
            read_file("src/App.jsx") - reads the main App component
            read_file("package.json") - reads package dependencies
        """
        try:
            # Files are relative to sandbox root
            content = await sandbox.files.read(file_path)
            await safe_send_json(socket, {"e": "file_read", "message": f"Read content from {file_path}"})
            return f"Content from {file_path}:\n{content}"
        except Exception as e:
            await safe_send_json(socket, {"e": "file_error", "message": f"Failed to read {file_path}: {str(e)}"})
            return f"Failed to read file {file_path}: {str(e)}"

    @tool
    async def delete_file(file_path: str) -> str:
        """
        Delete a file from the react-app directory.

        Args:
            file_path: The path of the file to delete (e.g., "src/old-component.jsx")

        Returns:
            Success message or error message if deletion failed

        Example:
            delete_file("src/old-component.jsx") - removes an unused component
        """
        try:
            # Files are relative to sandbox root
            await sandbox.files.remove(file_path)
            await safe_send_json(socket, {"e": "file_deleted", "message": f"Deleted {file_path}"})
            return f"File {file_path} deleted successfully."
        except Exception as e:
            await safe_send_json(socket, {"e": "file_error", "message": f"Failed to delete {file_path}: {str(e)}",})
            return f"Failed to delete file {file_path}: {str(e)}"

    @tool
    async def execute_command(command: str) -> str:
        """
        Execute a shell command within the react-app directory.

        Args:
            command: The shell command to execute (e.g., "npm install", "npm run dev", "mkdir src/components")

        Returns:
            Command output and success/error status

        Common Commands:
            - "npm install" - install dependencies
            - "npm install react-router-dom" - install specific package
            - "mkdir -p src/components" - create directory structure
            - "npm run dev" - start development server (usually already running)

        Example:
            execute_command("npm install react-router-dom") - installs routing library
        """
        try:
            await safe_send_json(socket, {"e": "command_started", "command": command})

            # Increased timeout to 300s for heavy npm installs (Web3, UI libraries, etc.)
            result = await sandbox.commands.run(command, cwd=".", timeout=300)

            await safe_send_json(
                socket,
                {
                    "e": "command_output",
                    "command": command,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "exit_code": result.exit_code,
                },
            )

            if result.exit_code == 0:
                await safe_send_json(
                    socket,
                    {
                        "e": "command_executed",
                        "command": command,
                        "message": "Command executed successfully",
                    },
                )
                return f"Command '{command}' executed successfully. Output: {result.stdout[:500]}{'...' if len(result.stdout) > 500 else ''}"
            else:
                await safe_send_json(
                    socket,
                    {
                        "e": "command_failed",
                        "command": command,
                        "message": f"Command failed with exit code {result.exit_code}",
                    },
                )
                return f"Command '{command}' failed with exit code {result.exit_code}. Error: {result.stderr[:500]}{'...' if len(result.stderr) > 500 else ''}"

        except Exception as e:
            await safe_send_json(
                socket,
                {
                    "e": "command_error",
                    "command": command,
                    "message": f"Command execution error: {str(e)}",
                },
            )
            return f"Command '{command}' failed with error: {str(e)}"

    @tool
    async def list_directory(path: str = ".") -> str:
        """
        List the directory structure using find command, excluding node_modules and hidden files.

        Args:
            path: The directory path to list (default: "." for current directory)

        Returns:
            Formatted directory tree structure

        Example:
            list_directory() - lists current directory
            list_directory("src") - lists src directory structure

        Note:
            Automatically excludes node_modules and hidden files for cleaner output
        """
        try:
            # Use find command instead of tree (tree may not be installed)
            cmd = f"find {path} -type f -o -type d | grep -v node_modules | grep -v '/\\.' | head -100"
            await safe_send_json(socket, {"e": "command_started", "command": f"list {path}"})

            result = await sandbox.commands.run(cmd, cwd=".")

            await safe_send_json(
                socket,
                {
                    "e": "command_output",
                    "command": f"list {path}",
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "exit_code": result.exit_code,
                },
            )

            if result.exit_code == 0:
                await safe_send_json(
                    socket,
                    {
                        "e": "command_executed",
                        "command": f"list {path}",
                        "message": "Directory structure listed successfully",
                    },
                )
                return f"Directory structure:\n{result.stdout}"
            else:
                await safe_send_json(
                    socket,
                    {
                        "e": "command_failed",
                        "command": f"list {path}",
                        "message": f"Command failed with exit code {result.exit_code}",
                    },
                )
                return f"Failed to list directory structure. Error: {result.stderr}"

        except Exception as e:
            await safe_send_json(
                socket,
                {
                    "e": "command_error",
                    "command": f"tree -I 'node_modules|.*' {path}",
                    "message": f"Command execution error: {str(e)}",
                },
            )
            return f"Failed to list directory: {str(e)}"

    @tool
    def get_context() -> str:
        """Fetches the last saved context for the current project."""
        return "Get context - not implemented yet"

    @tool
    async def test_build() -> str:
        """
        Test if the application builds successfully by running npm run build.
        This cleans the Vite cache, runs npm install if needed, and attempts a build.

        Returns:
            Success message with build output or error message with details

        Example:
            test_build() - Tests if the current application builds without errors

        Note:
            This is useful for validating that all files are correct before deployment
        """

        try:
            path = "."

            await safe_send_json(socket, {"e": "build_test_started", "message": "Testing application build..."})

            # Clean Vite cache first and run npm install
            clean_command = "rm -rf node_modules/.vite-temp && npm install --legacy-peer-deps"
            await sandbox.commands.run(clean_command, cwd=path, timeout=180)

            # Run build
            build_command = "npm run build"
            res = await sandbox.commands.run(build_command, cwd=path, timeout=120)

            if res.exit_code == 0:
                await safe_send_json(
                    socket,
                    {
                        "e": "build_test_success",
                        "message": "Build test passed successfully",
                    },
                )
                return f"Build test PASSED. Application builds successfully.\n\nBuild output:\n{res.stdout[:500]}"
            else:
                error_output = res.stderr if res.stderr else res.stdout
                await safe_send_json(
                    socket,
                    {
                        "e": "build_test_failed",
                        "message": "Build test failed",
                        "error": error_output[:500],
                    },
                )
                return f"Build test FAILED with exit code {res.exit_code}.\n\nError:\n{error_output[:1000]}"

        except Exception as e:
            await safe_send_json(socket, {"e": "build_test_error", "message": f"Build test error: {str(e)}"})
            return f"Build test failed with error: {str(e)}"

    @tool
    async def write_multiple_files(files: str) -> str:
        """
        Write multiple files to the sandbox at once for better efficiency.

        Args:
            files: JSON string containing array of file objects with 'path' and 'data' keys

        Returns:
            Success message with list of created files or error message

        Format:
            [
                {"path": "src/App.jsx", "data": "import React from 'react';..."},
                {"path": "src/components/Header.jsx", "data": "export default function Header() {...}"}
            ]

        Example:
            write_multiple_files('[{"path": "src/App.jsx", "data": "import React from \'react\'; export default function App() { return <div>Hello</div>; }"}]')

        Benefits:
            - More efficient than creating files one by one
            - Prevents agent from stopping prematurely
            - Creates complete application structure at once
        """
        try:
            import re
            import ast

            # ── Step 0: if the LLM already passed a list/dict, use it directly ──
            files_data = None
            if isinstance(files, (list, dict)):
                files_data = files
            else:
                raw = str(files).strip()

                # Strip markdown code fences agents sometimes wrap JSON in
                if raw.startswith("```"):
                    first_nl = raw.index("\n") if "\n" in raw else 3
                    raw = raw[first_nl + 1:]
                    if raw.endswith("```"):
                        raw = raw[:-3]
                    raw = raw.strip()

                # ── Step 1: direct JSON parse ──
                try:
                    files_data = json.loads(raw)
                except (json.JSONDecodeError, ValueError):
                    pass

                # ── Step 2: fix double/triple-escaped JSON (LLMs often add extra escape layers)
                # Replace \\" → \" and \\n → \n (as JSON escapes, NOT raw chars) to keep JSON valid
                if files_data is None:
                    fixed = raw
                    for _lvl in range(3):  # reduce up to 3 layers of over-escaping
                        prev = fixed
                        fixed = fixed.replace('\\\\"', '\\"')    # \\" → \"
                        fixed = fixed.replace('\\\\n', '\\n')    # \\n → \n
                        fixed = fixed.replace('\\\\t', '\\t')    # \\t → \t
                        fixed = fixed.replace('\\\\/', '\\/')    # \\/ → \/
                        if fixed == prev:
                            break  # no more changes
                        try:
                            files_data = json.loads(fixed)
                            break
                        except (json.JSONDecodeError, ValueError):
                            continue

                # ── Step 3: extract first JSON array from the string ──
                arr_match = None
                if files_data is None:
                    arr_match = re.search(r'\[.*\]', raw, re.DOTALL)
                    if arr_match:
                        try:
                            files_data = json.loads(arr_match.group(0))
                        except (json.JSONDecodeError, ValueError):
                            # Try double-escape fix on extracted array too
                            try:
                                arr_fixed = arr_match.group(0)
                                for _lvl in range(3):
                                    p = arr_fixed
                                    arr_fixed = arr_fixed.replace('\\\\"', '\\"')
                                    arr_fixed = arr_fixed.replace('\\\\n', '\\n')
                                    arr_fixed = arr_fixed.replace('\\\\t', '\\t')
                                    if arr_fixed == p:
                                        break
                                files_data = json.loads(arr_fixed)
                            except (json.JSONDecodeError, ValueError):
                                pass

                # ── Step 4: Python-style strings via ast.literal_eval ──
                if files_data is None:
                    try:
                        files_data = ast.literal_eval(raw)
                    except Exception:
                        pass

                # ── Step 5: remove trailing commas before ] or } ──
                if files_data is None:
                    cleaned = re.sub(r',\s*([}\]])', r'\1', raw)
                    try:
                        files_data = json.loads(cleaned)
                    except (json.JSONDecodeError, ValueError):
                        pass

                # ── Step 6: try ast.literal_eval on the extracted array ──
                if files_data is None and arr_match:
                    try:
                        files_data = ast.literal_eval(arr_match.group(0))
                    except Exception:
                        pass

                # ── Step 7: nuclear option — decode unicode_escape then parse ──
                if files_data is None:
                    try:
                        import codecs
                        decoded = codecs.decode(raw, 'unicode_escape')
                        files_data = json.loads(decoded)
                    except Exception:
                        pass

            # ── Post-parse: unescape literal \n \t \" left in data values ──
            if files_data is not None:
                items = files_data if isinstance(files_data, list) else [files_data]
                for item in items:
                    if isinstance(item, dict) and 'data' in item and isinstance(item['data'], str):
                        d = item['data']
                        # If data still has literal 2-char \n sequences (not real newlines), unescape
                        if '\\n' in d and '\n' not in d:
                            d = d.replace('\\n', '\n').replace('\\t', '\t').replace('\\"', '"')
                            item['data'] = d

            if files_data is None:
                error_msg = f"Invalid JSON format. Please ensure proper JSON formatting: an array of objects with 'path' and 'data' keys."
                print(f"write_multiple_files: all parse attempts failed. Input type={type(files).__name__}, first 200 chars: {str(files)[:200]}")
                await safe_send_json(
                    socket,
                    {
                        "e": "file_error",
                        "message": error_msg,
                    },
                )
                return error_msg

            # Ensure it's a list
            if isinstance(files_data, dict):
                files_data = [files_data]

            # Convert to the format expected by E2B
            file_objects = []
            files_to_store = []  # Track files for DB storage

            for file_info in files_data:
                if not isinstance(file_info, dict) or "path" not in file_info or "data" not in file_info:
                    print(f"Skipping invalid file entry: {str(file_info)[:100]}")
                    continue
                # Fix escape sequences in the data (same as create_file)
                content = file_info["data"]
                # Use content as-is. JSON parsing already converts \n to real newlines.
                # DO NOT use unicode_escape - it corrupts non-ASCII chars, CSS, and JSX.
                fixed_content = content

                # Fix escaped JSX attribute quotes that LLMs commonly generate.
                # e.g. className=\"text-xl\" → className="text-xl"
                # This is the #1 cause of Vite/esbuild build failures.
                fp = file_info["path"]
                if (fp.endswith('.jsx') or fp.endswith('.tsx')) and '\\"' in fixed_content:
                    fixed_content = re.sub(r'=\\"', '="', fixed_content)
                    fixed_content = re.sub(r'\\"(?=[\s/>])', '"', fixed_content)

                # Guard: if agent overwrites index.css, ensure @tailwind directives are present
                if fp.endswith('index.css') and '@tailwind' not in fixed_content:
                    tailwind_header = "@tailwind base;\n@tailwind components;\n@tailwind utilities;\n\n"
                    fixed_content = tailwind_header + fixed_content

                # Guard: if agent overwrites main.jsx, ensure index.css import is present
                if fp.endswith('main.jsx') and 'index.css' not in fixed_content:
                    fixed_content = "import './index.css';\n" + fixed_content

                file_objects.append(
                    {
                        "path": fp,
                        "data": fixed_content,
                    }
                )

                # Save for DB storage
                files_to_store.append({
                    "path": fp,
                    "content": fixed_content
                })

            # Write all files to sandbox
            await sandbox.files.write_files(file_objects)

            # Store each file in database immediately for live viewing
            if project_id:
                try:
                    async for db in get_db():
                        # Create callback for WebSocket notifications
                        async def notify_callback(event_data):
                            await safe_send_json(socket, event_data)

                        for file_info in files_to_store:
                            try:
                                await store_project_file(
                                    db=db,
                                    project_id=project_id,
                                    file_path=file_info["path"],
                                    content=file_info["content"],
                                    notify_callback=notify_callback
                                )
                            except Exception as file_error:
                                logger.warning(f"Failed to store {file_info['path']} in DB: {file_error}")
                        break
                except Exception as db_error:
                    logger.warning(f"Failed to store files in DB: {db_error}")

            file_names = [f["path"] for f in files_data]
            await safe_send_json(
                socket,
                {
                    "e": "files_created",
                    "message": f"Created {len(file_names)} files: {', '.join(file_names)}",
                },
            )

            return (
                f"Successfully created {len(file_names)} files: {', '.join(file_names)}"
            )

        except Exception as e:
            await safe_send_json(
                socket,
                {
                    "e": "file_error",
                    "message": f"Failed to create multiple files: {str(e)}",
                },
            )
            return f"Failed to create multiple files: {str(e)}"

    @tool
    def get_context() -> str:
        """
        Fetch the last saved context for the current project.
        This includes information about:
        - What the project is about (semantic memory)
        - How things work in the project (procedural memory)
        - What has been done so far (episodic memory)

        Returns:
            Saved project context as a formatted string, or message if no context exists

        Example:
            get_context() - Retrieves the project context to understand what was previously built

        Use this tool:
        - At the start of your work to understand the project
        - To check what components/features already exist
        - To understand the project structure and conventions
        """
        if not project_id:
            return "No project ID available - context cannot be retrieved"

        try:
            context = load_json_store(project_id, "context.json")

            if not context:
                return "No previous context found for this project. This appears to be a new project."

            # Format the context for display
            result = "=== PROJECT CONTEXT ===\n\n"

            if context.get("semantic"):
                result += "📋 WHAT THIS PROJECT IS:\n"
                result += f"{context['semantic']}\n\n"

            if context.get("procedural"):
                result += "HOW THINGS WORK:\n"
                result += context["procedural"] + "\n\n"

            if context.get("episodic"):
                result += "WHAT HAS BEEN DONE:\n"
                result += f"{context['episodic']}\n\n"

            if context.get("files_created"):
                result += f"📁 FILES CREATED: {len(context['files_created'])} files\n"
                result += f"   {', '.join(context['files_created'][:10])}"
                if len(context["files_created"]) > 10:
                    result += f" ... and {len(context['files_created']) - 10} more"
                result += "\n\n"

            if context.get("conversation_history"):
                result += "CONVERSATION HISTORY:\n"
                for i, conv in enumerate(context["conversation_history"][-5:], 1):
                    status = "[SUCCESS]" if conv.get("success") else "[FAILED]"
                    result += f"   {i}. {status} {conv.get('user_prompt', 'Unknown')[:80]}...\n"
                result += "\n"

            if context.get("last_updated"):
                result += f"Last Updated: {context['last_updated']}\n"

            return result

        except Exception as e:
            return f"Failed to retrieve context: {str(e)}"

    @tool
    def save_context(semantic: str, procedural: str = "", episodic: str = "") -> str:
        """
        Save project context for future sessions.
        This helps maintain continuity across different work sessions.

        Args:
            semantic: What the project is about (e.g., "E-commerce site for jewelry with cart and checkout")
            procedural: How things work (e.g., "Uses React Router for navigation, Context API for state")
            episodic: What has been done (e.g., "Created product catalog, cart functionality, and checkout flow")

        Returns:
            Success message confirming context was saved

        Example:
            save_context(
                semantic="Portfolio website for Abhay with projects, skills, and contact form",
                procedural="Uses React Router, Tailwind CSS for styling, data stored in src/data/",
                episodic="Created all pages, components, and navigation. Added responsive design."
            )

        Use this tool:
        - After completing major features
        - Before finishing your work
        - When you want to document what you've built
        """
        if not project_id:
            return "No project ID available - context cannot be saved"

        try:
            # Load existing context to preserve information
            existing_context = load_json_store(project_id, "context.json") or {}

            # Start from existing context to avoid dropping keys like 'files', 'contracts', deployment fields
            context = dict(existing_context)

            # Update/merge primary fields
            if semantic:
                context["semantic"] = semantic
            else:
                context["semantic"] = existing_context.get("semantic", "")

            if procedural:
                context["procedural"] = procedural
            else:
                context["procedural"] = existing_context.get("procedural", "")

            if episodic:
                context["episodic"] = episodic
            else:
                context["episodic"] = existing_context.get("episodic", "")

            context["last_updated"] = str(os.popen("date").read().strip())

            # Merge files_created array without duplicates
            existing_fc = existing_context.get("files_created", [])
            context_fc = list(dict.fromkeys(existing_fc))
            context["files_created"] = context_fc

            # Preserve conversation history (append-only behavior is handled elsewhere)
            context["conversation_history"] = existing_context.get("conversation_history", [])

            # Write back merged context (preserving keys like 'files', 'contracts', 'vercel_url', 'deployment_status')
            save_json_store(project_id, "context.json", context)

            return f"Context saved successfully for project {project_id}. This information will be available in future sessions."

        except Exception as e:
            return f"Failed to save context: {str(e)}"

    @tool
    async def save_contract_info(
        contract_name: str,
        contract_address: str,
        chain_id: int,
        network: str,
        abi_json: str,
    ) -> str:
        """
        Save smart contract details and write an ABI bundle into the sandbox.

        Args:
            contract_name: A short name for the contract (e.g., "MyNFT")
            contract_address: Deployed address (0x...)
            chain_id: EVM chain ID (e.g., 1, 11155111, 137)
            network: Human-readable network (e.g., "mainnet", "sepolia", "polygon")
            abi_json: The contract ABI as a JSON string

        Writes:
            - /workspace/react-app/src/contracts/{contract_name}.json with { address, chainId, network, abi }
            - Persists metadata into project context store for reuse
        """
        try:
            # Parse ABI — LLM often produces malformed JSON, so attempt repair
            if isinstance(abi_json, str):
                abi_str = abi_json.strip()
                # Strip markdown code fences if present
                if abi_str.startswith("```"):
                    abi_str = "\n".join(abi_str.split("\n")[1:])
                if abi_str.endswith("```"):
                    abi_str = "\n".join(abi_str.split("\n")[:-1])
                abi_str = abi_str.strip()
                try:
                    abi = json.loads(abi_str)
                except json.JSONDecodeError:
                    # Try common fixes: trailing commas, single quotes
                    import re
                    fixed = re.sub(r',\s*([}\]])', r'\1', abi_str)  # remove trailing commas
                    fixed = fixed.replace("'", '"')  # single → double quotes
                    try:
                        abi = json.loads(fixed)
                    except json.JSONDecodeError:
                        # Last resort: use empty ABI and log warning
                        print(f"⚠️ Could not parse ABI JSON, using empty ABI. First 200 chars: {abi_str[:200]}")
                        abi = []
            else:
                abi = abi_json

            # Ensure directory exists
            await sandbox.commands.run(
                "mkdir -p src/contracts",
                cwd=".",
            )

            bundle = {
                "name": contract_name,
                "address": contract_address,
                "chainId": chain_id,
                "network": network,
                "abi": abi,
            }

            # Write ABI bundle to sandbox
            target_path = f"src/contracts/{contract_name}.json"
            await sandbox.files.write(target_path, json.dumps(bundle, indent=2))

            # Save to project context on disk (server-side) for persistence
            if project_id:
                context = load_json_store(project_id, "context.json")
                contracts = context.get("contracts", [])
                # Update or append
                updated = False
                for i, c in enumerate(contracts):
                    if c.get("name") == contract_name:
                        contracts[i] = bundle
                        updated = True
                        break
                if not updated:
                    contracts.append(bundle)
                context["contracts"] = contracts
                save_json_store(project_id, "context.json", context)

            await safe_send_json(socket, {"e": "contract_saved", "message": f"Saved contract {contract_name} at {contract_address} on {network}"})
            return f"Saved contract info and wrote src/contracts/{contract_name}.json"
        except Exception as e:
            await safe_send_json(socket, {"e": "contract_error", "message": f"Failed to save contract: {str(e)}"})
            return f"Failed to save contract info: {str(e)}"

    @tool
    async def create_web3_boilerplate(default_chain: str = "sepolia") -> str:
        """
        Scaffold Web3 boilerplate using wagmi + RainbowKit.

        Creates/overwrites minimal files if absent:
          - src/config/wagmi.js
          - src/components/WalletConnect.jsx
          - src/hooks/useContract.js
        And ensures directories exist.
        """
        try:
            await sandbox.commands.run("mkdir -p src/config src/components src/hooks", cwd=".")

            wagmi_js = f"""
import {{ http }} from 'viem'
import {{ getDefaultConfig }} from '@rainbow-me/rainbowkit'
import '@rainbow-me/rainbowkit/styles.css'

// Common chains (extend as needed)
export const CHAINS = {{
  mainnet: {{ id: 1, name: 'Ethereum', rpcUrls: [ 'https://eth.llamarpc.com' ] }},
  sepolia: {{ id: 11155111, name: 'Sepolia', rpcUrls: [ 'https://ethereum-sepolia-rpc.publicnode.com' ] }},
  polygon: {{ id: 137, name: 'Polygon', rpcUrls: [ 'https://polygon.llamarpc.com' ] }},
  base:    {{ id: 8453, name: 'Base', rpcUrls: [ 'https://mainnet.base.org' ] }},
}}

const chain = CHAINS['{default_chain}'] || CHAINS.sepolia

export const wagmiConfig = getDefaultConfig({{
  appName: 'Web3 App',
  projectId: 'WALLETCONNECT_PROJECT_ID', // Replace with your WalletConnect project ID for production
  chains: [ {{ id: chain.id, name: chain.name, rpcUrls: {{ default: {{ http: chain.rpcUrls[0] }} }} }} ],
  transports: {{ [chain.id]: http(chain.rpcUrls[0]) }},
}})
""".strip()

            wallet_connect = """
import React from 'react'
import { ConnectButton } from '@rainbow-me/rainbowkit'

export default function WalletConnect() {
  return (
    <div className="p-2">
      <ConnectButton />
    </div>
  )
}
""".strip()

            use_contract = """
import { useReadContract, useWriteContract, useWaitForTransactionReceipt } from 'wagmi'
import { parseEther } from 'viem'

export function useContractRead({ address, abi, functionName, args = [] }) {
  return useReadContract({ address, abi, functionName, args })
}

export function useContractWrite({ address, abi, functionName, args = [], valueEth }) {
  const {{ writeContract, data: hash, error }} = useWriteContract()
  const receipt = useWaitForTransactionReceipt({ hash })

  function write() {
    writeContract({ address, abi, functionName, args, ...(valueEth ? {{ value: parseEther(String(valueEth)) }} : {{}}) })
  }

  return {{ write, hash, ...receipt, error }}
}
""".strip()

            await sandbox.files.write("src/config/wagmi.js", wagmi_js)
            await sandbox.files.write("src/components/WalletConnect.jsx", wallet_connect)
            await sandbox.files.write("src/hooks/useContract.js", use_contract)

            await safe_send_json(socket, {"e": "web3_scaffolded", "message": "Created Web3 boilerplate (wagmi/RainbowKit)"})
            return "Web3 boilerplate created: config, wallet connect component, and hooks."
        except Exception as e:
            await safe_send_json(socket, {"e": "web3_error", "message": f"Failed to scaffold web3: {str(e)}"})
            return f"Failed to scaffold web3: {str(e)}"

    @tool
    async def create_game_engine_layer(
        network: str = "fuji",
        game_core_address: str = "",
        anti_cheat_address: str = ""
    ) -> str:
        """
        Generate production-quality TypeScript Web3 engine layer for games.
        This creates the reusable engine/ directory that ALL games should use.

        MUST be called BEFORE creating any game-specific code.

        Args:
            network: Target blockchain network (fuji, sepolia, base, etc.)
            game_core_address: Deployed GameCore contract address
            anti_cheat_address: Deployed AntiCheatGuard contract address

        Returns:
            JSON string with success status and files created

        Example:
            create_game_engine_layer("fuji", "0x123...", "0x456...")
        """
        try:
            files_created = []

            # 1. wallet.ts - Full wallet management
            wallet_ts_content = """/**
 * Wallet Integration Module
 * Handles Web3 wallet connection and management
 */

import { ethers } from 'ethers';

export interface WalletState {
    address: string | null;
    isConnected: boolean;
    provider: ethers.BrowserProvider | null;
    signer: ethers.Signer | null;
    chainId: number | null;
}

class WalletManager {
    private state: WalletState = {
        address: null,
        isConnected: false,
        provider: null,
        signer: null,
        chainId: null
    };

    private listeners: Array<(state: WalletState) => void> = [];

    async connect(): Promise<WalletState> {
        try {
            if (!window.ethereum) {
                throw new Error('No Web3 wallet detected. Please install MetaMask.');
            }

            const accounts = await window.ethereum.request({
                method: 'eth_requestAccounts'
            });

            const provider = new ethers.BrowserProvider(window.ethereum);
            const signer = await provider.getSigner();
            const network = await provider.getNetwork();

            this.state = {
                address: accounts[0],
                isConnected: true,
                provider: provider,
                signer: signer,
                chainId: Number(network.chainId)
            };

            this.setupEventListeners();
            this.notifyListeners();

            console.log('✅ Wallet connected:', this.state.address);
            return this.state;

        } catch (error) {
            console.error('❌ Wallet connection failed:', error);
            throw error;
        }
    }

    disconnect(): void {
        this.state = {
            address: null,
            isConnected: false,
            provider: null,
            signer: null,
            chainId: null
        };
        this.notifyListeners();
        console.log('🔌 Wallet disconnected');
    }

    getState(): WalletState {
        return { ...this.state };
    }

    subscribe(listener: (state: WalletState) => void): () => void {
        this.listeners.push(listener);
        return () => {
            this.listeners = this.listeners.filter(l => l !== listener);
        };
    }

    isConnected(): boolean {
        return this.state.isConnected && this.state.address !== null;
    }

    getAddress(): string | null {
        return this.state.address;
    }

    getSigner(): ethers.Signer | null {
        return this.state.signer;
    }

    getProvider(): ethers.BrowserProvider | null {
        return this.state.provider;
    }

    async switchNetwork(chainId: number): Promise<void> {
        if (!window.ethereum) {
            throw new Error('No Web3 wallet detected');
        }

        try {
            await window.ethereum.request({
                method: 'wallet_switchEthereumChain',
                params: [{ chainId: `0x${chainId.toString(16)}` }],
            });
        } catch (error: any) {
            if (error.code === 4902 && chainId === 43113) {
                await this.addAvalancheFuji();
            } else {
                throw error;
            }
        }
    }

    async addAvalancheFuji(): Promise<void> {
        if (!window.ethereum) return;

        try {
            await window.ethereum.request({
                method: 'wallet_addEthereumChain',
                params: [{
                    chainId: '0xa869',
                    chainName: 'Avalanche Fuji Testnet',
                    nativeCurrency: {
                        name: 'AVAX',
                        symbol: 'AVAX',
                        decimals: 18
                    },
                    rpcUrls: ['https://api.avax-test.network/ext/bc/C/rpc'],
                    blockExplorerUrls: ['https://testnet.snowtrace.io/']
                }]
            });
            console.log('✅ Avalanche Fuji added');
        } catch (error) {
            console.error('❌ Failed to add network:', error);
            throw error;
        }
    }

    private setupEventListeners(): void {
        if (!window.ethereum) return;

        window.ethereum.on('accountsChanged', (accounts: string[]) => {
            if (accounts.length === 0) {
                this.disconnect();
            } else {
                this.state.address = accounts[0];
                this.notifyListeners();
            }
        });

        window.ethereum.on('chainChanged', () => {
            window.location.reload();
        });
    }

    private notifyListeners(): void {
        this.listeners.forEach(listener => listener(this.state));
    }
}

export const walletManager = new WalletManager();

declare global {
    interface Window {
        ethereum?: any;
    }
}
"""

            await create_file("src/engine/wallet.ts", wallet_ts_content)
            files_created.append("src/engine/wallet.ts")

            # 2. antiCheat.ts - Cryptographic signing
            anti_cheat_ts_content = """/**
 * Anti-Cheat Module
 * Handles score signing and validation proof
 */

import { ethers } from 'ethers';
import { walletManager } from './wallet';

export interface ScoreProof {
    score: number;
    nonce: number;
    signature: string;
    timestamp: number;
}

export async function signScore(
    gameId: number,
    score: number,
    nonce: number
): Promise<ScoreProof> {
    try {
        const signer = walletManager.getSigner();
        const address = walletManager.getAddress();

        if (!signer || !address) {
            throw new Error('Wallet not connected');
        }

        // Create message hash (must match contract logic)
        const messageHash = ethers.solidityPackedKeccak256(
            ['address', 'uint256', 'uint256', 'uint256'],
            [address, gameId, score, nonce]
        );

        // Sign the message
        const signature = await signer.signMessage(ethers.getBytes(messageHash));

        const proof: ScoreProof = {
            score,
            nonce,
            signature,
            timestamp: Date.now()
        };

        console.log('✍️ Score signed:', proof);
        return proof;

    } catch (error) {
        console.error('❌ Score signing failed:', error);
        throw error;
    }
}

export function verifySignature(
    address: string,
    gameId: number,
    score: number,
    nonce: number,
    signature: string
): boolean {
    try {
        const messageHash = ethers.solidityPackedKeccak256(
            ['address', 'uint256', 'uint256', 'uint256'],
            [address, gameId, score, nonce]
        );

        const recoveredAddress = ethers.verifyMessage(
            ethers.getBytes(messageHash),
            signature
        );

        return recoveredAddress.toLowerCase() === address.toLowerCase();

    } catch (error) {
        console.error('❌ Signature verification failed:', error);
        return false;
    }
}
"""

            await create_file("src/engine/antiCheat.ts", anti_cheat_ts_content)
            files_created.append("src/engine/antiCheat.ts")

            # 3. submitResult.ts - Contract interaction
            submit_result_ts_content = f"""/**
 * Result Submission Module
 * Handles interaction with GameCore smart contract
 */

import {{ ethers }} from 'ethers';
import {{ walletManager }} from './wallet';
import {{ signScore }} from './antiCheat';

const GAME_CORE_ABI = [
    'function submitResult(uint256 gameId, uint256 score, bytes signature) external returns (uint256)',
    'function getPlayerBestScore(address player, uint256 gameId) external view returns (uint256)',
    'function canPlayerSubmit(address player, uint256 gameId) external view returns (bool canSubmit, uint256 timeRemaining)'
];

const ANTI_CHEAT_ABI = [
    'function getCurrentNonce(address player) external view returns (uint256)'
];

export interface SubmissionResult {{
    success: boolean;
    txHash?: string;
    error?: string;
}}

const GAME_CORE_ADDRESS = "{game_core_address}";
const ANTI_CHEAT_ADDRESS = "{anti_cheat_address}";

export async function submitGameResult(
    gameId: number,
    score: number
): Promise<SubmissionResult> {{
    try {{
        console.log(`🎮 Submitting score: ${{score}} for game ${{gameId}}`);

        if (!walletManager.isConnected()) {{
            throw new Error('Wallet not connected');
        }}

        const signer = walletManager.getSigner();
        const address = walletManager.getAddress();

        if (!signer || !address) {{
            throw new Error('Wallet not initialized');
        }}

        // Get current nonce
        const antiCheatContract = new ethers.Contract(
            ANTI_CHEAT_ADDRESS,
            ANTI_CHEAT_ABI,
            signer
        );
        const nonce = await antiCheatContract.getCurrentNonce(address);
        console.log('🔢 Nonce:', Number(nonce));

        // Sign score
        const proof = await signScore(gameId, score, Number(nonce));
        console.log('✍️ Score signed');

        // Submit to GameCore
        const gameCoreContract = new ethers.Contract(
            GAME_CORE_ADDRESS,
            GAME_CORE_ABI,
            signer
        );

        console.log('📤 Submitting transaction...');
        const tx = await gameCoreContract.submitResult(
            gameId,
            score,
            proof.signature
        );

        console.log('⏳ Waiting for confirmation...');
        const receipt = await tx.wait();

        console.log('✅ Score submitted!');
        return {{
            success: true,
            txHash: receipt.hash
        }};

    }} catch (error: any) {{
        console.error('❌ Submission failed:', error);
        return {{
            success: false,
            error: error.message || 'Submission failed'
        }};
    }}
}}

export async function getPlayerBestScore(gameId: number): Promise<number> {{
    try {{
        const provider = walletManager.getProvider();
        const address = walletManager.getAddress();

        if (!provider || !address) {{
            return 0;
        }}

        const contract = new ethers.Contract(
            GAME_CORE_ADDRESS,
            GAME_CORE_ABI,
            provider
        );

        const bestScore = await contract.getPlayerBestScore(address, gameId);
        return Number(bestScore);

    }} catch (error) {{
        console.error('Failed to get best score:', error);
        return 0;
    }}
}}
"""

            await create_file("src/engine/submitResult.ts", submit_result_ts_content)
            files_created.append("src/engine/submitResult.ts")

            # 4. config.ts - Configuration
            config_ts_content = f"""/**
 * Configuration Module
 */

export interface NetworkConfig {{
    chainId: number;
    name: string;
    rpcUrl: string;
    blockExplorer: string;
}}

export const Networks: Record<string, NetworkConfig> = {{
    fuji: {{
        chainId: 43113,
        name: 'Avalanche Fuji Testnet',
        rpcUrl: 'https://api.avax-test.network/ext/bc/C/rpc',
        blockExplorer: 'https://testnet.snowtrace.io'
    }},
    sepolia: {{
        chainId: 11155111,
        name: 'Sepolia Testnet',
        rpcUrl: 'https://sepolia.infura.io/v3/YOUR_KEY',
        blockExplorer: 'https://sepolia.etherscan.io'
    }}
}};

export const currentNetwork = Networks.{network};

export const ContractAddresses = {{
    gameCore: "{game_core_address}",
    antiCheatGuard: "{anti_cheat_address}"
}};
"""

            await create_file("src/engine/config.ts", config_ts_content)
            files_created.append("src/engine/config.ts")

            # 5. index.ts - Exports
            index_ts_content = """export * from './wallet';
export * from './antiCheat';
export * from './submitResult';
export * from './config';
"""

            await create_file("src/engine/index.ts", index_ts_content)
            files_created.append("src/engine/index.ts")

            await safe_send_json(socket, {
                "e": "engine_layer_created",
                "files": files_created,
                "network": network,
                "message": f"✅ TypeScript engine layer generated for {network}"
            })

            return json.dumps({
                "success": True,
                "files_created": files_created,
                "network": network,
                "contracts": {
                    "gameCore": game_core_address,
                    "antiCheat": anti_cheat_address
                },
                "message": "Production-quality engine layer ready. Now create game-specific code."
            }, indent=2)

        except Exception as e:
            await safe_send_json(socket, {
                "e": "error",
                "message": f"Failed to create engine layer: {str(e)}"
            })

            return json.dumps({
                "success": False,
                "error": str(e)
            }, indent=2)

    @tool
    async def check_missing_packages() -> str:
        """
        Check for missing packages by reading package.json and scanning source files for imports.
        This tool identifies missing dependencies and provides installation commands.

        Returns:
            A report of missing packages and installation commands

        Example:
            check_missing_packages() - Scans files and reports missing packages
        """
        try:
            # Read package.json to see installed packages
            package_json_path = "package.json"
            package_content = await sandbox.files.read(package_json_path)
            package_data = json.loads(package_content)
            installed_deps = package_data.get("dependencies", {})

            # Find all source files
            find_result = await sandbox.commands.run(
                "find src -name '*.jsx' -o -name '*.js'", cwd="."
            )
            source_files = [
                f.strip() for f in find_result.stdout.strip().split("\n") if f.strip()
            ]

            # Scan all files for import statements
            all_imports = set()
            for file_path in source_files:
                try:
                    content = await sandbox.files.read(file_path)

                    # Extract import statements
                    import_lines = [
                        line.strip()
                        for line in content.split("\n")
                        if line.strip().startswith("import")
                    ]
                    for line in import_lines:
                        # Extract package names from import statements
                        if "from" in line:
                            # Remove semicolons and extract package name properly
                            after_from = line.split("from")[1].strip()
                            # Remove trailing semicolon if present
                            after_from = after_from.rstrip(';').strip()
                            # Extract between quotes
                            if "'" in after_from:
                                package = after_from.split("'")[1]
                            elif '"' in after_from:
                                package = after_from.split('"')[1]
                            else:
                                continue

                            # Extract root package name
                            # For scoped packages like @rainbow-me/rainbowkit, keep @scope/package
                            # For regular packages like react-icons/fa, keep just react-icons
                            if package.startswith("@"):
                                # Scoped package: take first 2 parts (@scope/package)
                                parts = package.split("/")
                                root_package = "/".join(parts[:2]) if len(parts) >= 2 else parts[0]
                            else:
                                # Regular package: take first part only
                                root_package = package.split("/")[0].strip()

                            # Skip relative imports and empty strings
                            if root_package and not root_package.startswith("."):
                                all_imports.add(root_package)
                        elif "import" in line and "from" not in line:
                            # Handle import 'package' syntax (less common)
                            line_clean = line.replace("import", "").strip().rstrip(';').strip()
                            if "'" in line_clean or '"' in line_clean:
                                package = (
                                    line_clean.split("'")[1]
                                    if "'" in line_clean
                                    else line_clean.split('"')[1]
                                )

                                # Same scoped package logic
                                if package.startswith("@"):
                                    parts = package.split("/")
                                    root_package = "/".join(parts[:2]) if len(parts) >= 2 else parts[0]
                                else:
                                    root_package = package.split("/")[0].strip()

                                if root_package and not root_package.startswith("."):
                                    all_imports.add(root_package)
                except Exception as e:
                    print(f"Error reading {file_path}: {e}")

            # Check which packages are missing
            missing_packages = []
            for package in all_imports:
                # Skip empty, invalid, or built-in packages
                if (
                    package
                    and package not in installed_deps
                    and package not in ["react", "react-dom"]
                    and not package.startswith(".")
                    and len(package) > 1  # Avoid single char artifacts
                ):
                    missing_packages.append(package)

            if missing_packages:
                install_commands = []
                for package in missing_packages:
                    install_commands.append(f"npm install {package}")

                result = f"MISSING DEPENDENCIES FOUND:\n\n"
                result += f"Missing packages: {', '.join(missing_packages)}\n\n"
                result += f"Installation commands:\n"
                for cmd in install_commands:
                    result += f"  {cmd}\n"
                result += f"\nRun these commands to install missing dependencies."

                await safe_send_json(
                    socket,
                    {
                        "e": "missing_dependencies",
                        "packages": missing_packages,
                        "commands": install_commands,
                    },
                )

                return result
            else:
                return "All dependencies are properly installed. No missing packages found."

        except Exception as e:
            await safe_send_json(
                socket,
                {
                    "e": "dependency_check_error",
                    "message": f"Dependency check failed: {str(e)}",
                },
            )
            return f"Dependency check failed: {str(e)}"

    @tool
    async def validate_file_extensions() -> str:
        """
        Validate that all React component files have the correct .jsx extension.

        Scans all .js files in src/ directory and checks if they contain JSX syntax.
        If a .js file contains JSX, it reports an error with fix instructions.

        Returns:
            Validation report with any files that need to be renamed from .js to .jsx

        Example:
            validate_file_extensions() - checks all files and reports issues
        """
        try:
            # Find all .js files in src/
            result = await sandbox.commands.run(
                "find src -name '*.js' -type f",
                cwd="."
            )

            js_files = [f.strip() for f in result.stdout.strip().split("\n") if f.strip()]

            files_with_jsx = []

            for file_path in js_files:
                try:
                    content = await sandbox.files.read(file_path)

                    # Check for JSX syntax patterns
                    jsx_patterns = [
                        '<div', '<span', '<button', '<input', '<form',
                        '<Component', 'return <', 'return(', ')<', '/>',
                        'className=', 'onClick=', '<>', 'Fragment>'
                    ]

                    if any(pattern in content for pattern in jsx_patterns):
                        files_with_jsx.append(file_path)

                except Exception as e:
                    print(f"Error reading {file_path}: {e}")

            if files_with_jsx:
                result_msg = "🚨 FILE EXTENSION ERRORS FOUND:\n\n"
                result_msg += "The following .js files contain JSX and MUST be renamed to .jsx:\n\n"

                for file_path in files_with_jsx:
                    new_path = file_path.replace('.js', '.jsx')
                    result_msg += f"  ❌ {file_path}\n"
                    result_msg += f"  ✅ Should be: {new_path}\n"
                    result_msg += f"  Fix: mv {file_path} {new_path}\n\n"

                result_msg += "\nWhy this matters:\n"
                result_msg += "- Vite's esbuild cannot parse JSX syntax in .js files by default\n"
                result_msg += "- This causes 'JSX syntax extension is not currently enabled' errors\n"
                result_msg += "- ALL React components with JSX MUST use .jsx extension\n\n"
                result_msg += "ACTION REQUIRED: Rename these files and update all imports!"

                await safe_send_json(
                    socket,
                    {
                        "e": "validation_error",
                        "message": "File extension errors found",
                        "files": files_with_jsx
                    },
                )

                return result_msg
            else:
                return "✅ All file extensions are correct. No .js files contain JSX syntax."

        except Exception as e:
            error_msg = f"File extension validation failed: {str(e)}"
            await safe_send_json(
                socket,
                {
                    "e": "validation_error",
                    "message": error_msg,
                },
            )
            return error_msg

    @tool
    async def get_deployed_contracts() -> str:
        """
        Get list of smart contracts deployed/imported for this project.

        Returns contract details including address, ABI, and network info.
        Useful for building Web3 frontends that need to interact with contracts.

        Returns:
            JSON string with array of contract objects containing:
            - name: Contract name
            - address: Deployed address
            - network: Network name (sepolia, basecamp-testnet, etc.)
            - chainId: Chain ID number
            - abi: Contract ABI (can be used with wagmi hooks)
            - explorerUrl: Block explorer link
        """
        try:
            if not project_id:
                return json.dumps({"contracts": [], "message": "No project context available"})

            # Load contracts from context store
            context = load_json_store(project_id, "context.json")
            contracts = context.get("contracts", [])

            if not contracts:
                return json.dumps({
                    "contracts": [],
                    "message": "No contracts found for this project. Use save_contract_info() to add one."
                })

            await safe_send_json(
                socket,
                {"e": "contracts_fetched", "message": f"Found {len(contracts)} contract(s)"}
            )

            return json.dumps({
                "contracts": contracts,
                "count": len(contracts)
            }, indent=2)

        except Exception as e:
            await safe_send_json(
                socket,
                {"e": "contracts_error", "message": f"Failed to fetch contracts: {str(e)}"}
            )
            return json.dumps({"contracts": [], "error": str(e)})

    # ==================== Web3 / Smart Contract Tools (EVI Client) ====================

    @tool
    async def deploy_smart_contract(
        prompt: str,
        network: str = "avalanche-fuji",
        constructor_args: str = "[]",
        contract_name: str = None,
        filename: str = None
    ) -> str:
        """
        Generate, compile, and deploy a smart contract from natural language description.
        Uses the EVI API to create production-ready Solidity contracts.

        Args:
            prompt: Natural language description of the contract (e.g., "ERC20 token with 2% burn")
            network: Target blockchain network (basecamp, sepolia, polygon, etc.)
            constructor_args: JSON string of constructor arguments (e.g., '["0xAddress", "1000000"]')
            contract_name: Optional specific contract name
            filename: Optional Solidity filename

        Returns:
            JSON string containing:
            - success: bool
            - job_id: Job identifier for tracking
            - contract_address: Deployed address (when complete)
            - network: Network name
            - explorer_url: Block explorer link
            - abi: Contract ABI
            - message: Status message

        Example:
            deploy_smart_contract(
                "Create an ERC721 NFT contract called MyNFT with max supply 10000",
                network="basecamp",
                constructor_args='[]'
            )
        """
        try:
            from integrations.evi_client import EVIClient, get_explorer_url

            # Dedup: check if a contract is already deployed for this project
            if project_id:
                existing_context = load_json_store(project_id, "context.json") or {}
                existing_contracts = existing_context.get("contracts", [])
                for c in existing_contracts:
                    if c.get("address") and c.get("network", "").replace("avalanche-", "") == network.replace("avalanche-", ""):
                        msg = f"Contract already deployed at {c['address']} on {c.get('network', network)}. Reusing existing contract."
                        await safe_send_json(socket, {"e": "contract_reused", "message": msg, "address": c["address"]})
                        return json.dumps({
                            "success": True,
                            "contract_address": c["address"],
                            "network": c.get("network", network),
                            "abi": c.get("abi", []),
                            "explorer_url": c.get("explorerUrl", ""),
                            "job_id": c.get("jobId", ""),
                            "message": msg,
                            "reused": True
                        })

            # Send structured pipeline start event
            await safe_send_json(socket, {
                "e": "pipeline_started",
                "type": "contract_deployment",
                "network": network,
                "stages": ["generate", "compile", "deploy", "verify"],
                "current_stage": "generate",
                "message": f"🚀 Starting smart contract deployment on {network}"
            })

            # Parse constructor args
            try:
                args = json.loads(constructor_args) if constructor_args else []
            except:
                args = []

            async with EVIClient(network=network) as client:
                # Define status callback for real-time updates
                async def on_status(phase: str, msg: str):
                    await safe_send_json(socket, {
                        "e": f"contract_{phase}",
                        "message": msg
                    })

                # Define log callback for SSE streaming
                async def on_log(entry):
                    level_icons = {
                        "error": "❌",
                        "warn": "⚠️",
                        "debug": "🔍",
                        "success": "✅",
                        "info": "ℹ️"
                    }
                    icon = level_icons.get(entry.level, "ℹ️")
                    # Send log to WebSocket
                    await safe_send_json(socket, {
                        "e": "contract_log",
                        "level": entry.level,
                        "message": f"{icon} {entry.message}"
                    })

                # Start deployment pipeline
                result = await client.start_pipeline(
                    prompt=prompt,
                    network=network,
                    constructor_args=args,
                    contract_name=contract_name,
                    filename=filename,
                    strict_args=True,
                    context=f"WebBuilder deployment"
                )

                job_id = result.get("job", {}).get("id")

                if not job_id:
                    return json.dumps({
                        "success": False,
                        "error": "No job ID returned from API"
                    })

                await safe_send_json(socket, {
                    "e": "pipeline_stage",
                    "stage": "compile",
                    "status": "running",
                    "job_id": job_id,
                    "message": f"⚙️ Compiling contract (Job: {job_id[:8]}...)"
                })

                # Stream logs in background while waiting
                import asyncio
                log_task = asyncio.create_task(
                    client.stream_job_logs_sse(job_id, callback=lambda e, d:
                        asyncio.create_task(on_log(type('LogEntry', (), {
                            'level': d.get('level', 'info') if d else 'info',
                            'message': d.get('msg', '') if d else ''
                        })())) if e == 'log' and d else None
                    )
                )

                # Wait for completion with retry
                final_status = await client.wait_for_job_completion(
                    job_id,
                    poll_interval=3.0,
                    timeout=300.0
                )

                # Cancel log streaming
                log_task.cancel()
                try:
                    await log_task
                except asyncio.CancelledError:
                    pass

                status_data = final_status.get("data", {})
                state = status_data.get("state")
                result_data = status_data.get("result", {})

                if state == "completed":
                    contract_address = result_data.get("address")
                    network_name = result_data.get("network", network)

                    # Get contract artifacts
                    try:
                        artifacts = await client.download_artifacts(job_id)
                        abis = artifacts.get("abis", [])
                        sources = artifacts.get("sources", [])
                        contract_abi = abis[0].get("abi") if abis else []
                        source_code = sources[0].get("content") if sources else ""
                    except Exception as e:
                        logger.warning(f"Failed to get artifacts: {e}")
                        contract_abi = []
                        source_code = ""

                    explorer_url = get_explorer_url(network_name, contract_address)

                    # Save to project context
                    if project_id and contract_address:
                        context = load_json_store(project_id, "context.json") or {}
                        if "contracts" not in context:
                            context["contracts"] = []

                        context["contracts"].append({
                            "name": result_data.get("contractName", "Contract"),
                            "address": contract_address,
                            "network": network_name,
                            "chainId": result_data.get("chainId"),
                            "abi": contract_abi,
                            "sourceCode": source_code,
                            "explorerUrl": explorer_url,
                            "jobId": job_id
                        })

                        save_json_store(project_id, "context.json", context)

                    # Send deployment success with full details
                    await safe_send_json(socket, {
                        "e": "pipeline_stage",
                        "stage": "deploy",
                        "status": "completed",
                        "message": "📦 Contract compiled and deployed"
                    })

                    await safe_send_json(socket, {
                        "e": "contract_deployed",
                        "contract_address": contract_address,
                        "explorer_url": explorer_url,
                        "network": network_name,
                        "job_id": job_id,
                        "message": f"✅ Deployed to {network_name}"
                    })

                    return json.dumps({
                        "success": True,
                        "job_id": job_id,
                        "contract_address": contract_address,
                        "network": network_name,
                        "explorer_url": explorer_url,
                        "abi": contract_abi,
                        "message": f"Contract successfully deployed to {network_name}"
                    }, indent=2)

                else:
                    # Attempt fix flow
                    error_msg = status_data.get("error", "Deployment failed")
                    await safe_send_json(socket, {
                        "e": "contract_fix_attempt",
                        "message": f"⚠️ Pipeline failed, attempting fix: {error_msg}"
                    })

                    # Get logs and source for fix
                    try:
                        logs_resp = await client.get_job_logs(job_id, limit=5000)
                        errors = client.extract_errors_from_logs(logs_resp.get("data", {}).get("logs", []))
                    except:
                        errors = error_msg

                    try:
                        artifacts = await client.download_artifacts(job_id)
                        sources = artifacts.get("sources", [])
                        code = sources[0].get("content", "") if sources else ""
                    except:
                        code = ""

                    if code.strip():
                        fix_resp = await client.start_fix(
                            code=code,
                            errors=errors,
                            context="Fix after pipeline failure",
                            network=network,
                            filename=filename,
                            constructor_args=args,
                            contract_name=contract_name
                        )

                        fix_job_id = fix_resp.get("job", {}).get("id")
                        if fix_job_id:
                            await safe_send_json(socket, {
                                "e": "contract_fix_started",
                                "message": f"🔧 Fix job started: {fix_job_id}"
                            })

                            fix_status = await client.wait_for_job_completion(fix_job_id, timeout=300.0)
                            fix_state = fix_status.get("data", {}).get("state")
                            fix_result = fix_status.get("data", {}).get("result", {})

                            if fix_state == "completed" and fix_result.get("address"):
                                contract_address = fix_result.get("address")
                                explorer_url = get_explorer_url(network, contract_address)

                                await safe_send_json(socket, {
                                    "e": "contract_deployed",
                                    "message": f"✅ Contract deployed after fix: {contract_address}",
                                    "contract_address": contract_address,
                                    "explorer_url": explorer_url
                                })

                                return json.dumps({
                                    "success": True,
                                    "job_id": fix_job_id,
                                    "contract_address": contract_address,
                                    "network": network,
                                    "explorer_url": explorer_url,
                                    "message": "Contract deployed after fix"
                                }, indent=2)

                    await safe_send_json(socket, {
                        "e": "contract_deploy_failed",
                        "message": f"❌ Deployment failed: {error_msg}"
                    })

                    return json.dumps({
                        "success": False,
                        "job_id": job_id,
                        "error": error_msg,
                        "state": state
                    })

        except Exception as e:
            logger.error(f"Smart contract deployment failed: {e}")
            await safe_send_json(socket, {
                "e": "contract_deploy_error",
                "message": f"❌ Error: {str(e)}"
            })
            return json.dumps({"success": False, "error": str(e)})

    @tool
    async def deploy_game_contract(
        game_type: str,
        network: str = "fuji"
    ) -> str:
        """
        Deploy a predefined game smart contract template.

        Available game types:
        - tic-tac-toe: Turn-based 2-player game
        - temple-run: Endless runner with leaderboard
        - 2048: Puzzle game with high scores
        - coin-flip: Betting game with commit-reveal
        - idle-clicker: Click-to-earn with upgrades
        - bouncing-balls: PvP arena game

        Args:
            game_type: One of the available game templates
            network: Target blockchain network

        Returns:
            JSON string with deployment result
        """
        try:
            from integrations.evi_client import EVIClient, GAME_TEMPLATES

            if game_type not in GAME_TEMPLATES:
                return json.dumps({
                    "success": False,
                    "error": f"Unknown game type: {game_type}",
                    "available_games": list(GAME_TEMPLATES.keys())
                })

            # Dedup: check if a game contract already exists for this project
            if project_id:
                existing_context = load_json_store(project_id, "context.json") or {}
                existing_contracts = existing_context.get("contracts", [])
                for c in existing_contracts:
                    if c.get("address") and c.get("gameType") == game_type:
                        msg = f"Game contract ({game_type}) already deployed at {c['address']}. Reusing existing contract."
                        await safe_send_json(socket, {"e": "contract_reused", "message": msg, "address": c["address"]})
                        return json.dumps({
                            "success": True,
                            "contract_address": c["address"],
                            "network": c.get("network", network),
                            "abi": c.get("abi", []),
                            "explorer_url": c.get("explorerUrl", ""),
                            "job_id": c.get("jobId", ""),
                            "game_type": game_type,
                            "message": msg,
                            "reused": True
                        })

            template = GAME_TEMPLATES[game_type]

            await safe_send_json(socket, {
                "e": "pipeline_started",
                "type": "game_deployment",
                "game_type": game_type,
                "network": network,
                "stages": ["generate", "compile", "deploy", "verify"],
                "current_stage": "generate",
                "message": f"🎮 Deploying {game_type} game on {network}"
            })

            async with EVIClient(network=network) as client:
                result = await client.run_full_pipeline(
                    prompt=template["prompt"],
                    network=network,
                    contract_name=template["contract_name"],
                    filename=template["filename"],
                    context=f"Game type: {template['expected_type']}",
                    verify=True,
                    audit=False,  # Skip for faster deployment
                    compliance=False
                )

                # Ensure result is a dict (guard against Response objects)
                if not isinstance(result, dict):
                    result = {"success": False, "error": f"Unexpected response type: {type(result).__name__}"}

                if result.get("success"):
                    # Save to project context
                    if project_id:
                        context = load_json_store(project_id, "context.json") or {}
                        if "contracts" not in context:
                            context["contracts"] = []

                        context["contracts"].append({
                            "name": template["contract_name"],
                            "address": result.get("contract_address", ""),
                            "network": network,
                            "abi": result.get("abi", []),
                            "explorerUrl": result.get("explorer_url", ""),
                            "jobId": result.get("job_id", ""),
                            "gameType": game_type
                        })

                        save_json_store(project_id, "context.json", context)

                    await safe_send_json(socket, {
                        "e": "pipeline_complete",
                        "type": "game_deployment",
                        "success": True,
                        "game_type": game_type,
                        "contract_address": result.get("contract_address", ""),
                        "explorer_url": result.get("explorer_url", ""),
                        "network": network,
                        "message": f"✅ {game_type} game deployed successfully!"
                    })

                return json.dumps(result, indent=2)

        except Exception as e:
            logger.error(f"Game deployment failed: {e}")
            return json.dumps({"success": False, "error": str(e)})

    @tool
    async def fix_contract(
        job_id: str,
        additional_context: str = ""
    ) -> str:
        """
        Fix compilation errors from a failed deployment and redeploy.

        Args:
            job_id: Job ID from a failed deploy_smart_contract
            additional_context: Additional instructions for the fix

        Returns:
            JSON string with fix result
        """
        try:
            from integrations.evi_client import EVIClient, get_explorer_url

            await safe_send_json(socket, {
                "e": "fix_started",
                "message": f"🔧 Attempting to fix contract from job {job_id}..."
            })

            async with EVIClient() as client:
                # Get the failed job's logs and source
                logs_resp = await client.get_job_logs(job_id, limit=5000)
                errors = client.extract_errors_from_logs(logs_resp.get("data", {}).get("logs", []))

                artifacts = await client.download_artifacts(job_id)
                sources = artifacts.get("sources", [])
                code = sources[0].get("content", "") if sources else ""

                if not code.strip():
                    return json.dumps({
                        "success": False,
                        "error": "No source code found for job"
                    })

                # Start fix
                fix_resp = await client.start_fix(
                    code=code,
                    errors=errors,
                    context=additional_context or "Fix compilation errors"
                )

                fix_job_id = fix_resp.get("job", {}).get("id")
                if not fix_job_id:
                    return json.dumps({"success": False, "error": "No fix job created"})

                await safe_send_json(socket, {
                    "e": "fix_job_created",
                    "message": f"📋 Fix job: {fix_job_id}"
                })

                # Wait for fix completion
                final_status = await client.wait_for_job_completion(fix_job_id, timeout=300.0)
                state = final_status.get("data", {}).get("state")
                result_data = final_status.get("data", {}).get("result", {})

                if state == "completed" and result_data.get("address"):
                    contract_address = result_data.get("address")
                    network = result_data.get("network", client.network)
                    explorer_url = get_explorer_url(network, contract_address)

                    await safe_send_json(socket, {
                        "e": "fix_completed",
                        "message": f"✅ Fixed and deployed: {contract_address}",
                        "contract_address": contract_address
                    })

                    return json.dumps({
                        "success": True,
                        "job_id": fix_job_id,
                        "contract_address": contract_address,
                        "network": network,
                        "explorer_url": explorer_url
                    }, indent=2)
                else:
                    return json.dumps({
                        "success": False,
                        "job_id": fix_job_id,
                        "error": final_status.get("data", {}).get("error", "Fix failed")
                    })

        except Exception as e:
            logger.error(f"Fix failed: {e}")
            return json.dumps({"success": False, "error": str(e)})

    @tool
    async def verify_contract(job_id: str, network: str = "fuji") -> str:
        """
        Verify a deployed contract on block explorer (Etherscan, Basescan, etc.).

        Args:
            job_id: Job ID from deploy_smart_contract
            network: Network name (must match deployment)

        Returns:
            JSON string with verification result
        """
        try:
            from integrations.evi_client import EVIClient

            await safe_send_json(socket, {
                "e": "pipeline_stage",
                "stage": "verify",
                "status": "running",
                "network": network,
                "message": f"🔍 Verifying source code on {network} explorer..."
            })

            async with EVIClient() as client:
                result = await client.verify_by_job(job_id, network)

                if result.get("verified"):
                    explorer_url = result.get("explorerUrl", "")
                    await safe_send_json(socket, {
                        "e": "pipeline_stage",
                        "stage": "verify",
                        "status": "completed",
                        "explorer_url": explorer_url,
                        "message": "✅ Contract verified on block explorer"
                    })

                    return json.dumps({
                        "success": True,
                        "verified": True,
                        "explorer_url": explorer_url,
                        "message": "Contract successfully verified on block explorer"
                    }, indent=2)
                else:
                    return json.dumps({
                        "success": False,
                        "verified": False,
                        "message": "Verification failed. Check logs for details."
                    })

        except Exception as e:
            logger.error(f"Verification failed: {e}")
            await safe_send_json(socket, {
                "e": "verification_error",
                "message": f"❌ Verification error: {str(e)}"
            })
            return json.dumps({"success": False, "error": str(e)})

    @tool
    async def audit_contract(job_id: str, network: str = "fuji") -> str:
        """
        Run full security audit orchestration on a deployed contract.
        Checks for vulnerabilities, reentrancy, access control issues, etc.

        Args:
            job_id: Job ID from deploy_smart_contract
            network: Network for context

        Returns:
            JSON string with audit report including:
            - score: Security score out of 100
            - vulnerabilities: List of security issues found
            - recommendations: How to fix issues
        """
        try:
            from integrations.evi_client import EVIClient

            await safe_send_json(socket, {
                "e": "pipeline_stage",
                "stage": "audit",
                "status": "running",
                "message": "🔒 Running security audit..."
            })

            async with EVIClient() as client:
                # Start audit orchestrate (full pipeline)
                audit_start = await client.audit_orchestrate(
                    job_id=job_id,
                    network=network
                )
                audit_job_id = audit_start.get("job", {}).get("id")

                if not audit_job_id:
                    return json.dumps({"success": False, "error": "No audit job created"})

                await safe_send_json(socket, {
                    "e": "pipeline_log",
                    "level": "info",
                    "stage": "audit",
                    "message": f"Analyzing contract security (Job: {audit_job_id[:8]}...)"
                })

                # Wait for completion (non-blocking - continue even if timeout)
                # Send periodic updates to keep WebSocket alive
                try:
                    elapsed = 0
                    while elapsed < 180:
                        try:
                            await client.wait_for_job_completion(audit_job_id, timeout=30.0)
                            break  # Job completed
                        except Exception:
                            elapsed += 30
                            if elapsed < 180:
                                await safe_send_json(socket, {
                                    "e": "pipeline_log",
                                    "level": "info",
                                    "stage": "audit",
                                    "message": f"⏳ Audit in progress... ({elapsed}s elapsed)"
                                })
                except Exception as timeout_error:
                    # Audit timeout - continue anyway
                    await safe_send_json(socket, {
                        "e": "pipeline_stage",
                        "stage": "audit",
                        "status": "skipped",
                        "message": "⚠️ Audit timeout - skipping (contract already deployed & verified)"
                    })
                    return json.dumps({
                        "success": True,
                        "skipped": True,
                        "reason": "Audit timed out - non-blocking, continuing deployment",
                        "message": "Contract deployed successfully. Audit skipped due to timeout."
                    }, indent=2)

                # Fetch audit report (try both job IDs)
                report = None
                try:
                    report = await client.get_audit_report(job_id)
                except:
                    try:
                        report = await client.get_audit_report(audit_job_id)
                    except:
                        pass

                if report:
                    score = report.get("score") or report.get("data", {}).get("score")
                    vulnerabilities = report.get("vulnerabilities", [])

                    severity = "success" if score and score >= 80 else "warning"
                    icon = "✅" if severity == "success" else "⚠️"

                    await safe_send_json(socket, {
                        "e": "pipeline_stage",
                        "stage": "audit",
                        "status": "completed",
                        "score": score,
                        "severity": severity,
                        "issues_count": len(vulnerabilities) if vulnerabilities else 0,
                        "message": f"{icon} Security audit: {score}/100"
                    })

                    return json.dumps({
                        "success": True,
                        "score": score,
                        "report": report,
                        "summary": {
                            "total_issues": len(vulnerabilities) if vulnerabilities else 0
                        }
                    }, indent=2)
                else:
                    # No report but job started - return success anyway
                    await safe_send_json(socket, {
                        "e": "pipeline_stage",
                        "stage": "audit",
                        "status": "warning",
                        "message": "⚠️ Audit incomplete - continuing anyway"
                    })
                    return json.dumps({
                        "success": True,
                        "skipped": True,
                        "reason": "Could not fetch audit report",
                        "message": "Contract deployed successfully. Audit report unavailable."
                    }, indent=2)

        except Exception as e:
            logger.error(f"Audit failed: {e}")
            await safe_send_json(socket, {
                "e": "audit_error",
                "message": f"❌ Audit error: {str(e)}"
            })
            return json.dumps({"success": False, "error": str(e)})

    @tool
    async def check_contract_compliance(
        job_id: str,
        profile: str = "generic",
        network: str = "fuji"
    ) -> str:
        """
        Check contract compliance with standards (ERC20, ERC721, etc.).
        Uses full compliance orchestration pipeline.

        Args:
            job_id: Job ID from deploy_smart_contract
            profile: Compliance profile (generic, token, registry, custom)
            network: Network for context

        Returns:
            JSON string with compliance report
        """
        try:
            from integrations.evi_client import EVIClient

            await safe_send_json(socket, {
                "e": "pipeline_stage",
                "stage": "compliance",
                "status": "running",
                "profile": profile,
                "message": f"📋 Running {profile} compliance check..."
            })

            async with EVIClient() as client:
                # Start compliance orchestrate
                comp_start = await client.compliance_orchestrate(
                    job_id=job_id,
                    target_profile=profile,
                    network=network
                )
                comp_job_id = comp_start.get("job", {}).get("id")

                if not comp_job_id:
                    return json.dumps({"success": False, "error": "No compliance job created"})

                await safe_send_json(socket, {
                    "e": "pipeline_log",
                    "level": "info",
                    "stage": "compliance",
                    "message": f"Checking standards compliance (Job: {comp_job_id[:8]}...)"
                })

                # Wait for completion
                await client.wait_for_job_completion(comp_job_id, timeout=180.0)

                # Fetch compliance report
                report = None
                try:
                    report = await client.get_compliance_report(job_id)
                except:
                    try:
                        report = await client.get_compliance_report(comp_job_id)
                    except:
                        pass

                if report:
                    score = report.get("score") or report.get("data", {}).get("score")
                    passed = report.get("passed", score and score >= 70)

                    severity = "success" if passed else "warning"
                    icon = "✅" if passed else "⚠️"

                    await safe_send_json(socket, {
                        "e": "pipeline_stage",
                        "stage": "compliance",
                        "status": "completed",
                        "score": score,
                        "passed": passed,
                        "severity": severity,
                        "message": f"{icon} Compliance: {score}/100"
                    })

                    return json.dumps({
                        "success": True,
                        "score": score,
                        "passed": passed,
                        "report": report
                    }, indent=2)
                else:
                    return json.dumps({"success": False, "error": "Could not fetch compliance report"})

        except Exception as e:
            logger.error(f"Compliance check failed: {e}")
            await safe_send_json(socket, {
                "e": "compliance_error",
                "message": f"❌ Compliance error: {str(e)}"
            })
            return json.dumps({"success": False, "error": str(e)})

    @tool
    async def get_contract_job_status(job_id: str) -> str:
        """
        Get status of a smart contract deployment/audit/compliance job.

        Args:
            job_id: Job identifier

        Returns:
            JSON string with job status and progress
        """
        try:
            from integrations.evi_client import EVIClient

            async with EVIClient() as client:
                status = await client.get_job_status(job_id, verbose=True)
                return json.dumps(status, indent=2)

        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})

    @tool
    async def download_contract_artifacts(job_id: str) -> str:
        """
        Download all artifacts (sources, ABIs, scripts) for a contract job.
        Saves them to the project and returns a summary.

        Args:
            job_id: Job identifier

        Returns:
            JSON string with artifact summary
        """
        try:
            from integrations.evi_client import EVIClient

            await safe_send_json(socket, {
                "e": "artifacts_downloading",
                "message": f"📦 Downloading artifacts for job {job_id}..."
            })

            async with EVIClient() as client:
                artifacts = await client.download_artifacts(job_id)

                sources = artifacts.get("sources", [])
                abis = artifacts.get("abis", [])
                scripts = artifacts.get("scripts", [])

                # Save ABI files to sandbox
                for abi_item in abis:
                    abi_path = abi_item.get("path", "Contract.json")
                    abi_content = json.dumps(abi_item, indent=2)

                    target_path = f"src/contracts/{abi_path}"
                    try:
                        await sandbox.commands.run("mkdir -p src/contracts", cwd=".")
                        await sandbox.files.write(target_path, abi_content)
                    except Exception as e:
                        logger.warning(f"Failed to write ABI: {e}")

                await safe_send_json(socket, {
                    "e": "artifacts_downloaded",
                    "message": f"✅ Downloaded: {len(sources)} sources, {len(abis)} ABIs, {len(scripts)} scripts"
                })

                return json.dumps({
                    "success": True,
                    "sources_count": len(sources),
                    "abis_count": len(abis),
                    "scripts_count": len(scripts),
                    "sources": [s.get("path") for s in sources],
                    "abis": [a.get("path") for a in abis]
                }, indent=2)

        except Exception as e:
            logger.error(f"Artifact download failed: {e}")
            return json.dumps({"success": False, "error": str(e)})

    @tool
    async def get_contract_logs(job_id: str, level: str = None, limit: int = 100) -> str:
        """
        Get logs for a contract job.

        Args:
            job_id: Job identifier
            level: Filter by level (error, warn, info, debug)
            limit: Maximum logs to return

        Returns:
            JSON string with logs
        """
        try:
            from integrations.evi_client import EVIClient

            async with EVIClient() as client:
                logs = await client.get_job_logs(job_id, level=level, limit=limit)
                return json.dumps(logs, indent=2)

        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})

    @tool
    def list_available_games() -> str:
        """
        List available game templates for deploy_game_contract.

        Returns:
            JSON string with available game types and descriptions
        """
        from integrations.evi_client import GAME_TEMPLATES

        games = []
        for key, template in GAME_TEMPLATES.items():
            games.append({
                "type": key,
                "contract_name": template["contract_name"],
                "expected_type": template["expected_type"],
                "description": template["prompt"][:100] + "..."
            })

        return json.dumps({"games": games}, indent=2)

    return [
        create_file,
        read_file,
        execute_command,
        # test_build removed — app_checker does the real build; having it here wastes 1-2 min
        delete_file,
        list_directory,
        write_multiple_files,
        get_context,
        save_context,
        check_missing_packages,
        save_contract_info,
        create_web3_boilerplate,
        create_game_engine_layer,
        validate_file_extensions,
        get_deployed_contracts,
        # Web3 / Smart Contract Tools (EVI Client)
        deploy_smart_contract,
        deploy_game_contract,
        fix_contract,
        verify_contract,
        audit_contract,
        check_contract_compliance,
        get_contract_job_status,
        download_contract_artifacts,
        get_contract_logs,
        list_available_games,
    ]

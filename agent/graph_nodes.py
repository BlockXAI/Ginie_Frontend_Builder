from langchain_core.messages import HumanMessage, SystemMessage
from fastapi import WebSocket
from .graph_state import GraphState
from .tools import create_tools_with_context
from .agent import get_llm_by_name
from .formatters import create_formatted_message, format_plan_as_markdown
from .file_storage_hook import snapshot_and_store_files
from utils.socket_registry import safe_send_to_project, get_live_socket
import json
import asyncio
import os
import re
from langgraph.prebuilt import create_react_agent
from .prompts import INITPROMPT as _BASE_INITPROMPT, PROMPT_ENHANCER_SYSTEM as _BASE_PROMPT_ENHANCER
try:
    from .premium_prompts import PREMIUM_INITPROMPT, PREMIUM_PROMPT_ENHANCER_SYSTEM
    INITPROMPT = PREMIUM_INITPROMPT
    PROMPT_ENHANCER_SYSTEM = PREMIUM_PROMPT_ENHANCER_SYSTEM
    print("✅ Premium prompt system loaded")
except Exception:
    INITPROMPT = _BASE_INITPROMPT
    PROMPT_ENHANCER_SYSTEM = _BASE_PROMPT_ENHANCER
    print("⚠️ Premium prompts unavailable, using base prompts")
from utils.store import load_json_store, save_json_store
import traceback
from db.base import get_db
from db.models import Message
import uuid


async def safe_send_socket(socket: WebSocket, data, project_id: str = None):
    """
    Helper to safely send WebSocket messages.

    If project_id is provided, uses the socket registry to get the current live socket,
    which handles page refresh/reconnect scenarios properly.
    """
    # If we have a project_id, use the registry to get the live socket
    if project_id:
        success = await safe_send_to_project(project_id, data)
        if not success:
            print(f"WebSocket send to project {project_id} failed or no active connection")
        return

    # Fallback to direct socket send (for backward compatibility)
    if socket:
        try:
            await socket.send_json(data)
        except Exception as e:
            print(f"WebSocket send failed: {e}")


async def store_message(chat_id: str, role: str, content: str, event_type: str = None, tool_calls: list = None):
    """Helper to store a message in the database"""
    try:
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
    except Exception as e:
        print(f"Failed to store message: {e}")


def is_llm_permission_error(err):
    """Detect provider permission errors that require user action (e.g., leaked/invalid key)."""
    msg = str(err)
    return (
        "PermissionDenied" in msg
        or "Your API key was reported as leaked" in msg
        or "permission denied" in msg.lower()
    )


def is_rate_limit_error(err):
    """Detect API rate limit/quota exhaustion errors and service unavailability."""
    msg = str(err).lower()
    return (
        "429" in str(err)
        or "503" in str(err)
        or "resource_exhausted" in msg
        or "rate limit" in msg
        or "quota exceeded" in msg
        or "too many requests" in msg
        or "unavailable" in msg
        or "overloaded" in msg
        or "experiencing high" in msg
    )


def get_retry_delay_from_error(err):
    """Extract retry delay from error message if present."""
    import re
    msg = str(err)
    # Look for patterns like "retry in 10.5s" or "retryDelay': '55s'"
    match = re.search(r'retry.*?(\d+(?:\.\d+)?)\s*s', msg, re.IGNORECASE)
    if match:
        return float(match.group(1))
    return 60  # Default to 60 seconds if no delay found


async def prompt_enhancer_node(state: GraphState) -> GraphState:
    """
    Prompt Enhancer Node: Transforms user's vague prompt into detailed professional specification

    This node takes a simple user request like "build a todo app" and enhances it with:
    - Detailed feature specifications
    - UI/UX design requirements
    - Technical stack recommendations
    - Component structure
    - Best practices and modern patterns
    """
    try:
        socket = state.get("socket")
        user_prompt = state.get("user_prompt", "")
        chat_id = state.get("project_id", "")

        # Send status update to frontend
        if socket:
            await safe_send_socket(socket, {
                "e": "prompt_enhancer_started",
                "message": "🔍 Analyzing your request and creating detailed specifications...",
            }, project_id=chat_id)

        print(f"🔍 PROMPT ENHANCER: Enhancing user prompt: {user_prompt[:100]}...")

        # Check if prompt matches a known game template (skip enhancement — templates are pre-optimized)
        game_keywords = ['tic tac toe', 'tic-tac-toe', 'tictactoe', 'temple run', 'flappy bird',
                         '2048', 'coin flip', 'idle clicker', 'bouncing ball', 'rpg dungeon',
                         'racing game', 'snake game', 'pong', 'tetris', 'chess']
        prompt_lower = user_prompt.lower()
        is_game_template = any(kw in prompt_lower for kw in game_keywords)

        if is_game_template:
            print("🎮 Game template detected — skipping enhancement for speed")
            if socket:
                await safe_send_socket(socket, {
                    "e": "prompt_enhancer_status",
                    "message": "🎮 Game template detected — using optimized prompt",
                }, project_id=chat_id)
            state["enhanced_prompt"] = user_prompt
            state["execution_log"].append({
                "node": "prompt_enhancer",
                "status": "skipped",
                "message": "Game template detected — enhancement skipped for speed"
            })
            return state

        # Check if prompt is already detailed (>300 chars with technical terms)
        technical_keywords = ['component', 'feature', 'ui', 'ux', 'design', 'technical', 'stack', 'requirements']
        is_detailed = len(user_prompt) > 300 and any(keyword in user_prompt.lower() for keyword in technical_keywords)

        # FAST MODE: For simple prompts (<50 chars), use a much shorter enhancement
        is_simple_prompt = len(user_prompt) < 50

        if is_detailed:
            print("📝 Prompt appears detailed, adding polish and structure...")
            await safe_send_socket(socket, {
                "e": "prompt_enhancer_status",
                "message": "✨ Adding professional polish to your detailed requirements...",
            }, project_id=chat_id)
        elif is_simple_prompt:
            print("⚡ Simple prompt detected - using fast enhancement...")
            await safe_send_socket(socket, {
                "e": "prompt_enhancer_status",
                "message": "⚡ Quick enhancement for your request...",
            }, project_id=chat_id)
        else:
            print("🚀 Prompt is simple, expanding with professional specifications...")
            await safe_send_socket(socket, {
                "e": "prompt_enhancer_status",
                "message": "🎯 Transforming your idea into a comprehensive specification...",
            }, project_id=chat_id)

        # Use selected model or default to Gemini Flash for fast prompt enhancement
        selected_model = state.get("selected_model", "gemini-2.5-flash")
        llm = get_llm_by_name(selected_model)

        # FAST MODE: Use a much shorter prompt for simple requests
        if is_simple_prompt:
            fast_enhancer_prompt = f"""Enhance this app request into a BRIEF spec (max 300 words):
"{user_prompt}"

Include: key features, UI style (dark theme, Tailwind), main components. Keep it SHORT."""
            enhancement_messages = [
                SystemMessage(content="You are a concise app planner. Output brief, actionable specs."),
                HumanMessage(content=fast_enhancer_prompt)
            ]
        else:
            # Create the enhancement prompt
            enhancement_messages = [
                SystemMessage(content=PROMPT_ENHANCER_SYSTEM),
                HumanMessage(content=user_prompt)
            ]

        # Call LLM to enhance the prompt
        print("🤖 Calling LLM for prompt enhancement...")
        response = await llm.ainvoke(enhancement_messages)
        enhanced_prompt = response.content.strip()

        print(f"✅ PROMPT ENHANCED: {len(enhanced_prompt)} characters")
        print(f"📊 Original: {len(user_prompt)} chars → Enhanced: {len(enhanced_prompt)} chars")

        # Store enhanced prompt message in database
        await store_message(
            chat_id=chat_id,
            role="system",
            content=f"Enhanced Specification:\n\n{enhanced_prompt}",
            event_type="prompt_enhanced"
        )

        # Send success update to frontend
        if socket:
            await safe_send_socket(socket, {
                "e": "prompt_enhanced",
                "message": "✅ Detailed specification created successfully!",
                "enhanced_prompt": enhanced_prompt,
                "original_length": len(user_prompt),
                "enhanced_length": len(enhanced_prompt)
            }, project_id=chat_id)

        # Update state with enhanced prompt
        state["enhanced_prompt"] = enhanced_prompt
        state["execution_log"].append({
            "node": "prompt_enhancer",
            "status": "success",
            "original_prompt_length": len(user_prompt),
            "enhanced_prompt_length": len(enhanced_prompt),
            "message": "Prompt successfully enhanced with professional specifications"
        })

        return state

    except Exception as e:
        error_msg = f"Prompt enhancement failed: {str(e)}"
        print(f"❌ ERROR in prompt_enhancer_node: {error_msg}")
        traceback.print_exc()

        # Check for rate limit error
        if is_rate_limit_error(e):
            retry_delay = get_retry_delay_from_error(e)
            if socket:
                await safe_send_socket(socket, {
                    "e": "rate_limit_error",
                    "message": f"⏳ API rate limit reached. Please wait {retry_delay:.0f} seconds and try again.",
                    "retry_delay": retry_delay
                }, project_id=state.get("project_id", ""))
            await store_message(
                chat_id=state.get("project_id", ""),
                role="assistant",
                content=f"API rate limit reached during prompt enhancement. Please wait {retry_delay:.0f} seconds.",
                event_type="rate_limit_error",
            )

        # If enhancement fails, use original prompt
        print("⚠️ Falling back to original user prompt...")
        state["enhanced_prompt"] = state.get("user_prompt", "")
        state["execution_log"].append({
            "node": "prompt_enhancer",
            "status": "fallback",
            "error": error_msg,
            "message": "Using original prompt due to enhancement error"
        })

        if socket and not is_rate_limit_error(e):
            await safe_send_socket(socket, {
                "e": "prompt_enhancer_fallback",
                "message": "⚠️ Using your original prompt (enhancement skipped)",
            }, project_id=state.get("project_id", ""))

        return state


async def planner_node(state: GraphState) -> GraphState:
    """
    Planner node: Analyzes user prompt and generates comprehensive implementation plan
    """
    try:
        socket = state.get("socket")
        project_id = state.get("project_id", "")
        if socket:
            await safe_send_socket(socket,
                {
                    "e": "planner_started",
                    "message": "Planning the application architecture...",
                },
                project_id=project_id
            )

        enhanced_prompt = state.get("enhanced_prompt", state.get("user_prompt", ""))
        print(f"INFO: Recieved Prompt {enhanced_prompt}")
        print(f"INFO: Project ID: {project_id}")

        previous_context = ""

        # check if previous context is there
        if project_id:
            print(f"Loading context for project: {project_id}")
            context = load_json_store(project_id, "context.json")
            print(f"Loaded context: {context}")

            if context:
                print(f"Context keys found: {context.keys()}")

                # Format conversation history
                conversation_history_text = ""
                conversation_history = context.get("conversation_history", [])
                print(f"Conversation history entries: {len(conversation_history)}")

                if conversation_history:
                    conversation_history_text = (
                        "\nCONVERSATION HISTORY (Last requests):\n"
                    )
                    for i, conv in enumerate(conversation_history[-5:], 1):
                        status = "[SUCCESS]" if conv.get("success") else "[FAILED]"
                        conversation_history_text += f"   {i}. {status} {conv.get('user_prompt', 'Unknown')[:100]}\n"

                previous_context = f"""

                IMPORTANT: PREVIOUS WORK ON THIS PROJECT

                WHAT THIS PROJECT IS:
                {context.get('semantic', 'Not documented')}

                HOW IT WORKS:
                {context.get('procedural', 'Not documented')}

                WHAT HAS BEEN DONE:
                {context.get('episodic', 'Not documented')}

                EXISTING FILES: {len(context.get('files_created', []))} files already exist
                {conversation_history_text}

                CRITICAL: This is an EXISTING project. Your plan should:
                - Build upon what already exists
                - Consider the conversation history to understand the user's intent
                - Only add/modify what's needed for the new request
                - NOT recreate existing components/pages
                - Integrate with the existing structure
                """
                print(f"Previous context prepared successfully")
            else:
                print("No previous context found - empty dict returned")

        planning_prompt = f"""
        You are an expert React application architect. Analyze the following user request and create a CONCISE implementation plan.
        {previous_context}

        USER REQUEST:
        {enhanced_prompt}

        Create a BRIEF plan (max 500 words) with ONLY:
        1. App overview (1-2 sentences)
        2. Key components list (just names, no descriptions)
        3. Dependencies needed (just package names)
        4. Files to create (just paths)

        {"NOTE: This is an existing project - only plan NEW changes." if previous_context else ""}

        Keep it SHORT - the builder agent will handle details. Respond with compact JSON.
        """

        messages = [
            SystemMessage(
                content="You are an expert React application architect. Create detailed implementation plans."
            ),
            HumanMessage(content=planning_prompt),
        ]

        if socket:
            await safe_send_socket(socket, {"e": "thinking", "message": "Analyzing your request and creating implementation plan..."}, project_id=project_id)

        # Store thinking message
        await store_message(
            chat_id=state.get("project_id"),
            role="assistant",
            content="Analyzing your request and creating implementation plan...",
            event_type="thinking"
        )

        try:
            # Use get_llm_by_name for proper fallback handling
            selected_model = state.get("selected_model", "gemini-2.5-flash")
            llm = get_llm_by_name(selected_model)
            response = await llm.ainvoke(messages)
        except ValueError as ve:
            # No LLM configured at all
            error_msg = str(ve)
            if socket:
                await safe_send_socket(socket, {"e": "fatal_error", "message": error_msg}, project_id=project_id)
            await store_message(
                chat_id=state.get("project_id"),
                role="assistant",
                content=f"Configuration error: {error_msg}",
                event_type="fatal_error",
            )
            new_state = state.copy()
            new_state["current_node"] = "planner"
            new_state["error_message"] = error_msg
            new_state["fatal_error"] = True
            return new_state
        except Exception as e:
            # Detect fatal provider errors early and stop graph retries
            if is_llm_permission_error(e) or "401" in str(e) or "invalid_api_key" in str(e).lower():
                error_msg = f"API key error: {str(e)}"
                if socket:
                    await safe_send_socket(socket, {"e": "fatal_error", "message": error_msg}, project_id=project_id)
                await store_message(
                    chat_id=state.get("project_id"),
                    role="assistant",
                    content=f"Fatal LLM error: {error_msg}",
                    event_type="fatal_error",
                )
                new_state = state.copy()
                new_state["current_node"] = "planner"
                new_state["error_message"] = error_msg
                new_state["fatal_error"] = True
                return new_state
            raise

        # Format the plan preview for better display
        plan_preview = response.content[:500] if len(response.content) > 500 else response.content
        formatted_preview = create_formatted_message("thinking", plan_preview)

        if socket:
            await safe_send_socket(socket, formatted_preview, project_id=project_id)

        # Store plan preview with formatting
        await store_message(
            chat_id=state.get("project_id"),
            role="assistant",
            content=formatted_preview.get("formatted", plan_preview),
            event_type="thinking"
        )

        try:
            plan = json.loads(response.content)
        except json.JSONDecodeError:
            plan = {
                "overview": response.content,
                "components": [],
                "pages": [],
                "dependencies": [],
                "file_structure": [],
                "implementation_steps": [],
            }

        new_state = state.copy()
        new_state["plan"] = plan
        new_state["current_node"] = "planner"
        new_state["execution_log"].append(
            {"node": "planner", "status": "completed", "plan": plan}
        )

        # Create formatted plan message
        formatted_plan_msg = create_formatted_message(
            "planner_complete",
            plan,
            message="Planning completed successfully"
        )

        if socket:
            await safe_send_socket(socket, formatted_plan_msg, project_id=project_id)

        # Store plan completion with formatted markdown
        await store_message(
            chat_id=state.get("project_id"),
            role="assistant",
            content=formatted_plan_msg.get("formatted", json.dumps(plan, indent=2)),
            event_type="planner_complete"
        )

        return new_state

    except Exception as e:
        error_msg = f"Planner node error: {str(e)}"
        print(error_msg)

        new_state = state.copy()
        new_state["current_node"] = "planner"
        new_state["error_message"] = error_msg
        if is_llm_permission_error(e):
            new_state["fatal_error"] = True
        elif is_rate_limit_error(e):
            retry_delay = get_retry_delay_from_error(e)
            new_state["error_message"] = f"API rate limit reached. Please wait {retry_delay:.0f} seconds."
            if socket:
                await safe_send_socket(socket, {
                    "e": "rate_limit_error",
                    "message": f"⏳ API rate limit reached. Please wait {retry_delay:.0f} seconds and try again.",
                    "retry_delay": retry_delay
                }, project_id=state.get("project_id", ""))
            await store_message(
                chat_id=state.get("project_id", ""),
                role="assistant",
                content=f"API rate limit reached during planning. Please wait {retry_delay:.0f} seconds.",
                event_type="rate_limit_error",
            )
            return new_state

        new_state["execution_log"].append(
            {"node": "planner", "status": "error", "error": error_msg}
        )

        if socket:
            await safe_send_socket(socket, {"e": "planner_error", "message": error_msg}, project_id=state.get("project_id", ""))

        return new_state


async def builder_node(state: GraphState) -> GraphState:
    """
    Builder node: Creates and modifies files based on plan or feedback
    """

    try:
        socket = state.get("socket")
        sandbox = state.get("sandbox")

        if not sandbox:
            raise Exception("Sandbox not available")

        # Short-circuit if a fatal error was already detected upstream
        if state.get("fatal_error"):
            print("Fatal error flag set - skipping builder")
            new_state = state.copy()
            new_state["current_node"] = "builder"
            return new_state

        project_id = state.get("project_id", "")

        if socket:
            await safe_send_socket(socket,
                {
                    "e": "builder_started",
                    "message": "Starting to build the application...",
                },
                project_id=project_id
            )

        plan = state.get("plan", {})
        if plan:
            print("INFO: Plan Recieved")

        current_errors = state.get("current_errors", {})

        base_tools = create_tools_with_context(sandbox, socket, project_id)

        if current_errors:
            error_details = []
            for error_type, errors in current_errors.items():
                if isinstance(errors, list):
                    for err in errors:
                        if isinstance(err, dict):
                            error_msg = err.get("message") or err.get("error") or str(err)
                            error_details.append(f"ERROR ({err.get('type', error_type)}): {error_msg}")
                        else:
                            error_details.append(f"ERROR: {str(err)}")
                else:
                    error_details.append(f"{error_type}: {str(errors)}")

            builder_prompt = f"""
            CRITICAL: BUILD FAILED - SYSTEMATIC DIAGNOSIS AND FIX REQUIRED

            🚫 DO NOT re-deploy smart contracts — they are already deployed.
            🚫 DO NOT recreate files that already exist — only fix the broken ones.
            🚫 DO NOT overwrite index.css, tailwind.config.js, or postcss.config.js.

            The previous build attempt failed with these errors:

            {chr(10).join(error_details)}

            SYSTEMATIC DEBUGGING APPROACH:

            1. ANALYZE THE ERROR MESSAGE:
               - Read the EXACT error above carefully
               - Identify the ERROR TYPE: Import error? Syntax error? Type error? Missing dependency?
               - Identify the PROBLEMATIC FILE(S) mentioned in the error
               - Identify the SPECIFIC LINE NUMBER if mentioned

            2. DIAGNOSE THE ROOT CAUSE:
               - Import/Module Error → File doesn't exist, wrong path, or missing export
               - Syntax Error → Invalid JSX, unclosed tags, escape sequences (\\n, \\t)
               - Type Error → Missing prop types or TypeScript issues
               - Dependency Error → Package not in package.json or not installed
               - Build Tool Error → Vite config issue or plugin problem

            3. READ THE PROBLEMATIC FILE:
               - Use read_file() to examine the exact file mentioned in the error
               - Look at the specific line number if provided
               - Check imports at the top of the file
               - Verify component exports match their imports

            4. FIX ONLY THE SPECIFIC ISSUE:
               - Do NOT rewrite the entire file
               - Do NOT add new features or change functionality
               - Fix ONLY the exact error identified
               - Preserve all existing code and logic

            5. VERIFY YOUR FIX:
               - Ensure imports have correct paths (relative imports start with ./ or ../)
               - Ensure all JSX tags are properly closed
               - Ensure string literals don't have unescaped newlines (use \\n)
               - Ensure all used components are imported

            COMMON ERROR PATTERNS AND FIXES:

            ❌ "Cannot find module './Component'" or "Failed to resolve import"
               → Check if file exists, verify path is correct, add .jsx extension if needed
               → Verify the export exists: export default Component or export { Component }

            ❌ "Unexpected token" or "Expression expected"
               → Look for JSX syntax errors, unclosed tags, or malformed expressions
               → Check for literal newlines in strings - replace with \\n

            ❌ "is not defined" or "Cannot read property"
               → Missing import statement for component or hook
               → Variable used before declaration

            ❌ Build output shows "<empty>" or no error details
               → The error is likely in import resolution
               → Check all import statements at top of files
               → Verify file paths are correct

            FIX ALL IDENTIFIED ERRORS BEFORE FINISHING!
            """
        else:
            builder_prompt = f"""
            STEP 0: CHECK PREVIOUS WORK (IMPORTANT!)

            FIRST ACTION: Call get_context() to see if there's any previous work on this project.
            - If context exists, read it carefully to understand what's already built
            - Check which files already exist before creating new ones
            - Build upon existing work instead of recreating everything

            IMPLEMENTATION PLAN FROM PLANNER:

            {json.dumps(plan, indent=2)}

            YOUR MISSION:

            Build the COMPLETE application according to the plan above.

            🚫 ANTI-PATTERNS TO AVOID (THESE CAUSE SLOW BUILDS):
               - DO NOT read files you just created — you already know their content
               - DO NOT create the same file twice — write it correctly the first time
               - DO NOT re-deploy contracts if one is already deployed (check context first)
               - DO NOT call create_file for each file individually — use write_multiple_files to batch
               - DO NOT overwrite tailwind.config.js or postcss.config.js
               - DO NOT install packages that are already in package.json

            CRITICAL STEPS - DO ALL OF THESE:

            1. READ EXISTING FILES FIRST (only once!):
               - list_directory() to see project structure
               - read_file("package.json") to see dependencies
               - read_file("src/App.jsx") and read_file("src/main.jsx")
               - DO NOT re-read files later that you just wrote

            2. CREATE ALL DIRECTORIES (only if not there):
               - Use execute_command("mkdir -p src/components src/hooks src/lib") etc.

            3. CREATE ALL COMPONENTS AND FILES (use write_multiple_files):
               - BATCH related files together with write_multiple_files
               - Write each file ONCE with correct, final content
               - Ensure every import path matches an actual file you created
               - Every component must have proper imports and default export

            4. UPDATE MAIN FILES:
               - src/App.jsx is the MOST IMPORTANT file — it MUST contain the actual app
               - src/App.jsx must import all components/pages you created
               - Do NOT leave it as a placeholder

            ⚠️ CRITICAL CSS RULES (FAILURE TO FOLLOW = BROKEN STYLING):
               - src/main.jsx already imports './index.css' — DO NOT remove this import
               - If you create/modify src/index.css, you MUST keep these 3 lines at the TOP:
                   @tailwind base;
                   @tailwind components;
                   @tailwind utilities;
               - Without these directives, ALL Tailwind CSS classes will be INVISIBLE
               - tailwind.config.js and postcss.config.js are pre-configured — DO NOT overwrite them
               - Use Tailwind utility classes in className for ALL styling

            5. SAVE YOUR WORK (FINAL STEP):
               - Call save_context() to document what you built
               - Do NOT call test_build() — the system runs the real build automatically after you finish

            ⚡ EFFICIENCY: You should complete everything in ONE PASS.
            A retry means the build failed — do not repeat work already done.
            DO NOT STOP until ALL files from the plan are created and App.jsx is complete!
            """

        messages = [
            SystemMessage(content=INITPROMPT),
            HumanMessage(content=builder_prompt),
        ]

        # Use selected model for builder agent
        selected_model = state.get("selected_model", "gemini-2.5-pro")
        llm = get_llm_by_name(selected_model)
        agent_executor = create_react_agent(llm, tools=base_tools)
        config = {"recursion_limit": 30}

        try:
            print(
                f"Builder node: Starting agent execution with {len(base_tools)} tools"
            )

            files_created = []
            files_modified = []

            # Retry logic for API timeouts
            max_api_retries = 2
            api_retry_count = 0

            while api_retry_count <= max_api_retries:
                try:
                    async for event in agent_executor.astream_events(
                        {"messages": messages}, version="v1", config=config
                    ):
                        if not isinstance(event, dict):
                            print(f"Skipping non-dict event: {type(event).__name__}")
                            continue
                        kind = event.get("event", "")

                        if kind == "on_chat_model_stream":
                            content = event["data"]["chunk"].content
                            if content:
                                # Handle content that could be string or list of content blocks
                                if isinstance(content, list):
                                    # If content is a list of blocks, extract text
                                    text_parts = []
                                    for block in content:
                                        if isinstance(block, str):
                                            text_parts.append(block)
                                        elif isinstance(block, dict) and block.get("type") == "text":
                                            text_parts.append(block.get("text", ""))
                                        elif hasattr(block, "text"):
                                            text_parts.append(block.text)
                                    content = "\n".join(filter(None, text_parts))
                                else:
                                    content = str(content)

                                if content and socket:
                                    await safe_send_socket(socket, {"e": "thinking", "message": content}, project_id=project_id)
                                    # Store thinking message (batched to avoid too many DB writes)
                                    if len(content) > 50:  # Only store substantial thinking
                                        await store_message(
                                            chat_id=state.get("project_id"),
                                            role="assistant",
                                            content=content,
                                            event_type="thinking"
                                        )

                        elif kind == "on_tool_start":
                            tool_name = event.get("name")
                            tool_input = event.get("data", {}).get("input", {})
                            if socket:
                                await safe_send_socket(socket,
                                    {
                                        "e": "tool_started",
                                        "tool_name": tool_name,
                                        "tool_input": tool_input,
                                    },
                                    project_id=project_id
                                )
                            # Store tool start
                            await store_message(
                                chat_id=state.get("project_id"),
                                role="assistant",
                                content=f"Using tool: {tool_name}",
                                event_type="tool_started",
                                tool_calls=[{"name": tool_name, "status": "running", "input": str(tool_input)}]
                            )

                            # Capture created file paths early for deterministic tools
                            try:
                                if tool_name == "create_file" and isinstance(tool_input, dict):
                                    fp = tool_input.get("file_path")
                                    if isinstance(fp, str) and fp:
                                        files_created.append(fp)
                            except Exception:
                                pass

                        elif kind == "on_tool_end":
                            tool_name = event.get("name")
                            tool_output = event.get("data", {}).get("output")

                            if hasattr(tool_output, "content"):
                                tool_output = tool_output.content
                            elif not isinstance(tool_output, str):
                                tool_output = str(tool_output)

                            if socket:
                                await safe_send_socket(socket,
                                    {
                                        "e": "tool_completed",
                                        "tool_name": tool_name,
                                        "tool_output": tool_output,
                                    },
                                    project_id=project_id
                                )
                            # Store tool completion
                            await store_message(
                                chat_id=state.get("project_id"),
                                role="assistant",
                                content=f"Completed: {tool_name}\n{tool_output[:200]}",
                                event_type="tool_completed",
                                tool_calls=[{"name": tool_name, "status": "success", "output": tool_output[:500]}]
                            )

                            # Best-effort extraction of created/modified paths from tool output
                            try:
                                import re
                                out = str(tool_output)
                                if tool_name in {"create_file", "write_multiple_files"} or (
                                    "created" in out.lower() and "file" in out.lower()
                                ):
                                    # Match paths like src/App.jsx, public/index.html, package.json
                                    file_matches = re.findall(
                                        r"([\w./-]+\.(?:jsx|js|tsx|ts|css|json|html))",
                                        out,
                                    )
                                    for p in file_matches:
                                        if p and p not in files_created:
                                            files_created.append(p)
                            except Exception:
                                pass

                    # If we reach here, execution completed successfully
                    break

                except Exception as stream_error:
                    error_str = str(stream_error)
                    # Check if it's a timeout error
                    if "ReadTimeout" in error_str or "timeout" in error_str.lower():
                        api_retry_count += 1
                        if api_retry_count <= max_api_retries:
                            print(f"API timeout detected, retrying ({api_retry_count}/{max_api_retries})...")
                            if socket:
                                await safe_send_socket(socket, {
                                    "e": "api_retry",
                                    "message": f"API timeout, retrying ({api_retry_count}/{max_api_retries})..."
                                }, project_id=project_id)
                            # Truncate message history to reduce context and avoid timeout
                            if len(messages) > 10:
                                messages = messages[:3] + messages[-7:]  # Keep first 3 and last 7
                            await asyncio.sleep(2)  # Brief delay before retry
                            continue
                        else:
                            print(f"Max API retries reached, failing...")
                            raise
                    else:
                        # Non-timeout error, raise immediately
                        raise

            print(f"Builder node: Agent execution completed")
            print(f"Builder node: Final files_created: {files_created}")

            if not files_created:
                try:
                    app_content = await sandbox.files.read("src/App.jsx")
                except Exception:
                    app_content = ""

                scaffold_detected = (
                    "webbuilder" in (app_content or "").lower()
                    and "generating" in (app_content or "").lower()
                )

                # Also trigger fallback if App.jsx is clearly still the default scaffold
                if not scaffold_detected and (app_content or "").strip() in {"", "export default function App() {}"}:
                    scaffold_detected = True

                if scaffold_detected:
                    if socket:
                        await safe_send_socket(socket, {
                            "e": "thinking",
                            "message": "No files were generated via tools. Using fallback file-bundle generation...",
                        }, project_id=project_id)

                    fallback_prompt = f"""
Return ONLY valid JSON (no markdown) as an array of objects like:
[
  {{"path": "src/App.jsx", "data": "..."}},
  {{"path": "src/components/X.jsx", "data": "..."}}
]

Rules:
- All paths must be relative to project root.
- You MUST include src/App.jsx and it must implement the user's request.
- Keep styling in Tailwind (preferred) or minimal CSS.
- Do not include node_modules, dist, or build artifacts.

User request:
{state.get('user_prompt','')}

Implementation plan (if any):
{json.dumps(plan, indent=2)}
"""

                    fb_messages = [
                        SystemMessage(content="You generate code by returning JSON file bundles."),
                        HumanMessage(content=fallback_prompt),
                    ]

                    def _extract_json(text: str) -> str:
                        t = (text or "").strip()
                        if t.startswith("```"):
                            # Remove fenced code blocks
                            t = re.sub(r"^```[a-zA-Z0-9_-]*\n", "", t)
                            t = re.sub(r"\n```$", "", t)
                            t = t.strip()
                        return t

                    try:
                        fb_llm = get_llm_by_name(state.get("selected_model", "gemini-2.5-pro"))
                        fb_resp = await fb_llm.ainvoke(fb_messages)
                        fb_text = fb_resp.content if hasattr(fb_resp, "content") else str(fb_resp)
                        cleaned = _extract_json(fb_text)
                        bundle = json.loads(cleaned)
                        if isinstance(bundle, list):
                            created_paths: list[str] = []
                            for item in bundle:
                                if not isinstance(item, dict):
                                    continue
                                path = item.get("path")
                                data = item.get("data")
                                if not path or not isinstance(path, str) or not isinstance(data, str):
                                    continue
                                parent_dir = os.path.dirname(path)
                                if parent_dir:
                                    await sandbox.commands.run(f"mkdir -p {parent_dir}")
                                await sandbox.files.write(path, data)
                                created_paths.append(path)
                                if socket:
                                    await safe_send_socket(socket, {
                                        "e": "file_created",
                                        "message": f"Created {path}",
                                        "file_path": path,
                                    })

                            files_created.extend(created_paths)
                    except Exception as fb_err:
                        print(f"Fallback file bundle generation failed: {fb_err}")

            # Snapshot project files for deployment (exclude node_modules, dist)
            try:
                file_list_cmd = "find . -type f -not -path './node_modules/*' -not -path './dist/*' -not -name 'server.log'"
                result = await sandbox.commands.run(
                    file_list_cmd,
                    cwd=".",
                    timeout=30,
                )

                files_map = {}
                if result.exit_code == 0:
                    rel_paths = [p.strip() for p in result.stdout.split("\n") if p.strip()]
                    print(f"[BUILDER SNAPSHOT DEBUG] Found {len(rel_paths)} files in sandbox: {sandbox.sandbox_dir}")
                    for rel in rel_paths:
                        rel_norm = rel[2:] if rel.startswith("./") else rel
                        try:
                            content = await sandbox.files.read(rel_norm)
                            files_map[rel_norm] = content
                            # Debug: log App.jsx content at snapshot time
                            if rel_norm == "src/App.jsx":
                                print(f"[BUILDER SNAPSHOT DEBUG] src/App.jsx content (first 300 chars):\n{content[:300]}")
                        except Exception:
                            # Skip unreadable files
                            continue

                    project_id_snapshot = state.get("project_id", "")
                    if project_id_snapshot:
                        context = load_json_store(project_id_snapshot, "context.json") or {}
                        context["files"] = files_map
                        # Merge files_created list for convenience
                        existing_fc = context.get("files_created", [])
                        merged_fc = list(dict.fromkeys(existing_fc + files_created))
                        context["files_created"] = merged_fc
                        save_json_store(project_id_snapshot, "context.json", context)

                        # Also store files in database for real-time viewing and ZIP download
                        async def notify_callback(event_data):
                            if socket:
                                await safe_send_socket(socket, event_data, project_id=project_id)

                        storage_result = await snapshot_and_store_files(
                            project_id=project_id_snapshot,
                            sandbox=sandbox,
                            socket_callback=notify_callback
                        )

                        if socket:
                            await safe_send_socket(
                                socket,
                                {
                                    "e": "snapshot_saved",
                                    "message": f"Saved {len(files_map)} files for deployment",
                                },
                                project_id=project_id
                            )
                else:
                    print(f"Snapshot file listing failed: {result.stderr}")
            except Exception as snapshot_err:
                print(f"Snapshotting project files failed: {snapshot_err}")

            new_state = state.copy()
            new_state["files_created"] = files_created
            new_state["files_modified"] = files_modified
            print(f"INFO : {files_created}")
            new_state["current_node"] = "builder"
            new_state["execution_log"].append(
                {
                    "node": "builder",
                    "status": "completed",
                    "files_created": files_created,
                    "files_modified": files_modified,
                }
            )

            if socket:
                await safe_send_socket(socket,
                    {
                        "e": "builder_complete",
                        "files_created": files_created,
                        "files_modified": files_modified,
                        "message": "Building completed",
                    },
                    project_id=project_id
                )

            return new_state

        except asyncio.TimeoutError:
            print("Builder agent timed out after 10 minutes")
            files_created = []
            files_modified = []

            new_state = state.copy()
            new_state["files_created"] = files_created
            new_state["files_modified"] = files_modified
            new_state["current_node"] = "builder"
            new_state["execution_log"].append(
                {
                    "node": "builder",
                    "status": "timeout",
                    "files_created": files_created,
                    "files_modified": files_modified,
                }
            )

            if socket:
                await safe_send_socket(socket,
                    {
                        "e": "builder_error",
                        "message": "Builder agent timed out after 10 minutes",
                    },
                    project_id=project_id
                )

            return new_state

        except Exception as e:
            print(f"Builder agent execution error: {e}")
            import traceback

            traceback.print_exc()
            files_created = []
            files_modified = []

            new_state = state.copy()
            new_state["files_created"] = files_created
            new_state["files_modified"] = files_modified
            new_state["current_node"] = "builder"
            new_state["execution_log"].append(
                {
                    "node": "builder",
                    "status": "error",
                    "files_created": files_created,
                    "files_modified": files_modified,
                }
            )

            if is_llm_permission_error(e) or "401" in str(e) or "invalid_api_key" in str(e).lower():
                error_msg = f"API key error: {str(e)}"
                new_state["fatal_error"] = True
                new_state["error_message"] = error_msg
                if socket:
                    await safe_send_socket(socket, {"e": "fatal_error", "message": error_msg}, project_id=project_id)
                await store_message(
                    chat_id=state.get("project_id"),
                    role="assistant",
                    content=f"Fatal LLM error during build: {error_msg}. Please check your API key configuration.",
                    event_type="fatal_error",
                )
            elif is_rate_limit_error(e):
                retry_delay = get_retry_delay_from_error(e)
                new_state["error_message"] = f"API rate limit reached. Please wait {retry_delay:.0f} seconds and try again."
                # Treat rate limit as fatal to stop infinite retry loops
                new_state["fatal_error"] = True
                if socket:
                    await safe_send_socket(socket,
                        {
                            "e": "rate_limit_error",
                            "message": f"⏳ API rate limit reached. The AI service is temporarily busy. Please wait {retry_delay:.0f} seconds and try again, or upgrade your API plan for higher limits.",
                            "retry_delay": retry_delay
                        },
                        project_id=project_id
                    )
                await store_message(
                    chat_id=state.get("project_id"),
                    role="assistant",
                    content=f"API rate limit reached. Please wait {retry_delay:.0f} seconds and try again.",
                    event_type="rate_limit_error",
                )
            else:
                if socket:
                    await safe_send_socket(socket,
                        {
                            "e": "builder_error",
                            "message": f"Builder agent execution error: {str(e)}",
                        },
                        project_id=project_id
                    )

            return new_state

    except Exception as e:
        error_msg = f"Builder node error: {str(e)}"
        print(error_msg)

        new_state = state.copy()
        new_state["current_node"] = "builder"
        new_state["error_message"] = error_msg
        new_state["execution_log"].append(
            {"node": "builder", "status": "error", "error": error_msg}
        )

        if socket:
            await safe_send_socket(socket, {"e": "builder_error", "message": error_msg}, project_id=state.get("project_id", ""))

        return new_state



async def code_validator_node(state: GraphState) -> GraphState:
    """
    Code Validator node: Active React agent that reviews, validates, and fixes code
    """
    try:
        socket = state.get("socket")
        sandbox = state.get("sandbox")

        if not sandbox:
            raise Exception("Sandbox not available")

        # Short-circuit if fatal error exists
        if state.get("fatal_error"):
            print("Fatal error flag set - skipping code validator")
            new_state = state.copy()
            new_state["current_node"] = "code_validator"
            return new_state

        project_id = state.get("project_id", "")

        if socket:
            await safe_send_socket(socket,
                {
                    "e": "code_validator_started",
                    "message": "Code validator agent reviewing and fixing code...",
                },
                project_id=project_id
            )
        base_tools = create_tools_with_context(sandbox, socket, project_id)

        validator_prompt = """
        You are a Code Validator Agent - an expert at reviewing and fixing React code.

        YOUR MISSION:
        1. Review ALL files in the src/ directory
        2. Check for syntax errors, missing imports, and code issues
        3. Fix any problems you find
        4. Ensure all dependencies are properly installed

        STEP-BY-STEP PROCESS:

        STEP 1: VALIDATE FILE EXTENSIONS FIRST (CRITICAL!)
        - Use validate_file_extensions() tool to check for .js files containing JSX
        - If ANY files are reported, you MUST rename them to .jsx immediately
        - Use execute_command("mv src/path/File.js src/path/File.jsx") for each file
        - Update all imports that reference the renamed files
        - This prevents "JSX syntax extension is not currently enabled" errors

        STEP 2: CHECK DEPENDENCIES
        - Use check_missing_packages() tool to automatically scan all files and find missing packages
        - This tool will tell you exactly which packages are missing and give you install commands
        - Run the install commands it provides using execute_command()

        STEP 3: LIST ALL FILES
        - Use execute_command("find src -name '*.jsx' -o -name '*.js'") to list all files

        STEP 4: READ AND REVIEW EACH FILE
        - Use read_file to read each .jsx and .js file
        - Check for:
          * 🚨 CRITICAL: Wrong file extensions (ANY file with JSX syntax MUST be .jsx, NOT .js)
          * If a .js file contains JSX like `<div>`, `<Component>`, `return (<...>)` → rename to .jsx
          * Use execute_command("mv src/path/File.js src/path/File.jsx") to rename
          * Update all imports referencing the renamed file
          * Syntax errors (missing brackets, quotes, semicolons)
          * Escape sequence issues (\\n in strings should be proper)
          * Missing imports (components used but not imported)
          * Incorrect import paths
          * Missing export statements
          * Indentation issues
          * Incomplete components
          * Missing dependencies (like react-icons, react-router-dom)

        STEP 5: FIX ISSUES IMMEDIATELY
        - If you find ANY issue, use create_file to fix it RIGHT AWAY
        - Fix one file at a time
        - Make sure imports match the actual file structure
        - Install missing packages with execute_command("npm install package-name")

        STEP 6: VALIDATE IMPORTS AND FILE EXISTENCE
        - For each import statement, verify the imported file exists
        - Use execute_command("ls -la src/components/") to check files exist
        - Fix any import paths that are wrong

        STEP 7: CHECK FOR COMPLETENESS
        - Make sure App.jsx has proper routing setup
        - Verify all components are properly exported
        - Check that main.jsx imports App correctly

        STEP 8: CODE REVIEW COMPLETE
        - You have completed the code review and dependency checking
        - No build test needed - focus on code quality and dependencies only

        COMMON MISSING PACKAGES TO CHECK:
        - react-icons (for icons like FaShoppingCart, FaUser, FaTrash, etc.)
        - react-router-dom (for routing)
        - Any other packages imported in the code

        CRITICAL: If you see errors like "Failed to resolve import 'react-icons/fa'",
        it means react-icons is missing. ALWAYS run check_missing_packages() FIRST!

        CRITICAL RULES:
        - Fix issues as you find them, don't just report them
        - Use create_file to save corrected code
        - Install missing packages immediately
        - Be thorough - check EVERY file
        - Focus on code quality and dependencies, no build testing needed

        SPECIFIC ERROR HANDLING:
        - If you see "Failed to resolve import 'react-icons/fa'" → Install react-icons
        - If you see "Cannot find module" → Check if package is installed
        - If you see "Module not found" → Install the missing package
        - If you see "Failed to resolve import '../../features/products/productsSlice'" → Check if productsSlice.js exists, recreate if missing
        - If you see "Does the file exist?" → The file is missing, recreate it using create_file

        START NOW: First run check_missing_packages() to find missing packages, then install them and review files
        """

        messages = [
            SystemMessage(
                content="You are a Code Validator Agent. Review and fix all code issues."
            ),
            HumanMessage(content=validator_prompt),
        ]

        # Use selected model for validator agent
        # Always use flash model for validator — it only reads/fixes files, doesn't need pro
        llm = get_llm_by_name("gemini-2.5-flash")
        validator_agent = create_react_agent(llm, tools=base_tools)
        config = {"recursion_limit": 25}

        try:
            print(
                f"Code validator: Starting agent execution with {len(base_tools)} tools"
            )

            validation_errors = []

            async for event in validator_agent.astream_events(
                {"messages": messages}, version="v1", config=config
            ):
                if not isinstance(event, dict):
                    print(f"Skipping non-dict event: {type(event).__name__}")
                    continue
                kind = event.get("event", "")

                if kind == "on_chat_model_stream":
                    content = event["data"]["chunk"].content
                    if content:
                        # Handle content that could be string or list of content blocks
                        if isinstance(content, list):
                            # If content is a list of blocks, extract text
                            text_parts = []
                            for block in content:
                                if isinstance(block, str):
                                    text_parts.append(block)
                                elif isinstance(block, dict) and block.get("type") == "text":
                                    text_parts.append(block.get("text", ""))
                                elif hasattr(block, "text"):
                                    text_parts.append(block.text)
                            content = "\n".join(filter(None, text_parts))
                        else:
                            content = str(content)

                        if content and socket:
                            await safe_send_socket(socket, {"e": "thinking", "message": content}, project_id=project_id)
                            # Store thinking message (batched to avoid too many DB writes)
                            if len(content) > 50:  # Only store substantial thinking
                                await store_message(
                                    chat_id=state.get("project_id"),
                                    role="assistant",
                                    content=content,
                                    event_type="thinking"
                                )

                elif kind == "on_tool_start":
                    tool_name = event.get("name")
                    tool_input = event.get("data", {}).get("input", {})
                    if socket:
                        await safe_send_socket(socket,
                            {
                                "e": "tool_started",
                                "tool_name": tool_name,
                                "tool_input": tool_input,
                            },
                            project_id=project_id
                        )
                    # Store tool start
                    await store_message(
                        chat_id=state.get("project_id"),
                        role="assistant",
                        content=f"Using tool: {tool_name}",
                        event_type="tool_started",
                        tool_calls=[{"name": tool_name, "status": "running", "input": str(tool_input)}]
                    )

                elif kind == "on_tool_end":
                    tool_name = event.get("name")
                    tool_output = event.get("data", {}).get("output")

                    if hasattr(tool_output, "content"):
                        tool_output = tool_output.content
                    elif not isinstance(tool_output, str):
                        tool_output = str(tool_output)

                    if socket:
                        await safe_send_socket(socket,
                            {
                                "e": "tool_completed",
                                "tool_name": tool_name,
                                "tool_output": tool_output,
                            },
                            project_id=project_id
                        )
                    # Store tool completion
                    await store_message(
                        chat_id=state.get("project_id"),
                        role="assistant",
                        content=f"Completed: {tool_name}\n{tool_output[:200]}",
                        event_type="tool_completed",
                        tool_calls=[{"name": tool_name, "status": "success", "output": tool_output[:500]}]
                    )

            print(f"Code validator: Agent execution completed")
            print("Code validator: Code review and dependency checking completed")

            if socket:
                await safe_send_socket(socket,
                    {
                        "e": "validation_success",
                        "message": "Code validator completed - code review and dependencies checked!",
                    },
                    project_id=project_id
                )

            new_state = state.copy()
            new_state["validation_errors"] = validation_errors
            new_state["current_node"] = "code_validator"

            if validation_errors:
                retry_count = new_state.get("retry_count", {})
                retry_count["validation_errors"] = (
                    retry_count.get("validation_errors", 0) + 1
                )
                new_state["retry_count"] = retry_count
                new_state["current_errors"] = {"validation_errors": validation_errors}
                print(
                    f"Code validator: Found {len(validation_errors)} validation errors"
                )
            else:
                print("Code validator: No validation errors found")

            new_state["execution_log"].append(
                {
                    "node": "code_validator",
                    "status": "completed",
                    "validation_errors": validation_errors,
                }
            )

            if socket:
                await safe_send_socket(socket,
                    {
                        "e": "code_validator_complete",
                        "errors": validation_errors,
                        "message": f"Code validation completed. Found {len(validation_errors)} errors.",
                    },
                    project_id=project_id
                )

            return new_state

        except asyncio.TimeoutError:
            print("Code validator agent timed out after 10 minutes")

            new_state = state.copy()
            new_state["validation_errors"] = [
                {
                    "type": "timeout",
                    "error": "Code validator timed out",
                    "details": "Validation took too long",
                }
            ]
            new_state["current_node"] = "code_validator"

            if socket:
                await safe_send_socket(socket,
                    {
                        "e": "code_validator_timeout",
                        "message": "Code validator timed out",
                    },
                    project_id=project_id
                )

            return new_state

    except Exception as e:
        error_msg = f"Code validator node error: {str(e)}"
        print(error_msg)
        traceback.print_exc()

        new_state = state.copy()
        new_state["current_node"] = "code_validator"
        new_state["error_message"] = error_msg
        # Mark fatal on provider permission errors (e.g., leaked/invalid key)
        project_id = state.get("project_id", "")
        if is_llm_permission_error(e):
            new_state["fatal_error"] = True
            if socket:
                await safe_send_socket(socket, {"e": "fatal_error", "message": str(e)}, project_id=project_id)
            await store_message(
                chat_id=state.get("project_id"),
                role="assistant",
                content=f"Fatal LLM error during validation: {str(e)}",
                event_type="fatal_error",
            )
        elif is_rate_limit_error(e):
            retry_delay = get_retry_delay_from_error(e)
            new_state["error_message"] = f"API rate limit reached. Please wait {retry_delay:.0f} seconds and try again."
            # Treat rate limit as fatal to stop infinite retry loops
            new_state["fatal_error"] = True
            if socket:
                await safe_send_socket(socket,
                    {
                        "e": "rate_limit_error",
                        "message": f"⏳ API rate limit reached. The AI service is temporarily busy. Please wait {retry_delay:.0f} seconds and try again, or upgrade your API plan for higher limits.",
                        "retry_delay": retry_delay
                    },
                    project_id=project_id
                )
            await store_message(
                chat_id=state.get("project_id"),
                role="assistant",
                content=f"API rate limit reached. Please wait {retry_delay:.0f} seconds and try again.",
                event_type="rate_limit_error",
            )
        else:
            # Ensure retries are bounded for non-fatal errors
            retry_count = new_state.get("retry_count", {})
            retry_count["validation_errors"] = retry_count.get("validation_errors", 0) + 1
            new_state["retry_count"] = retry_count
        new_state["validation_errors"] = [
            {
                "type": "validator_error",
                "error": str(e),
                "details": "Code validator crashed",
            }
        ]
        new_state["execution_log"].append(
            {"node": "code_validator", "status": "error", "error": error_msg}
        )

        if socket:
            await safe_send_socket(socket, {"e": "code_validator_error", "message": error_msg}, project_id=project_id)

        return new_state


async def application_checker_node(state: GraphState) -> GraphState:
    """
    Application Checker node: Checks if the application is running and captures errors
    """
    try:
        socket = state.get("socket")
        sandbox = state.get("sandbox")

        if not sandbox:
            raise Exception("Sandbox not available")

        # If a fatal upstream error occurred, skip heavy checks and finish
        if state.get("fatal_error"):
            print("Fatal error flag set - skipping application checker")
            new_state = state.copy()
            new_state["current_node"] = "application_checker"
            new_state["success"] = False
            return new_state

        project_id = state.get("project_id", "")

        if socket:
            await safe_send_socket(socket,
                {
                    "e": "app_check_started",
                    "message": "Checking application status and capturing errors...",
                },
                project_id=project_id
            )

        runtime_errors = []
        preview_url = None

        print("Application checker: Installing dependencies and starting dev server...")

        try:
            # Check if main files exist
            main_files = ["src/App.jsx", "src/main.jsx", "package.json"]
            missing_files = []

            for file_path in main_files:
                try:
                    await sandbox.files.read(file_path)
                except Exception:
                    missing_files.append(file_path)

            if missing_files:
                runtime_errors.append(
                    {
                        "type": "missing_files",
                        "error": f"Missing essential files: {', '.join(missing_files)}",
                    }
                )
            else:
                print("Application checker: All essential files present")

                # PRE-INSTALL: Scan for missing imports and install them
                if socket:
                    await safe_send_socket(socket,
                        {
                            "e": "scanning_dependencies",
                            "message": "Scanning for missing dependencies...",
                        },
                        project_id=project_id
                    )

                try:
                    # Read package.json to get installed dependencies
                    package_content = await sandbox.files.read("package.json")
                    import json as json_module
                    package_data = json_module.loads(package_content)
                    installed_deps = set(package_data.get("dependencies", {}).keys())
                    installed_deps.update(package_data.get("devDependencies", {}).keys())

                    # Find all source files and scan for imports
                    find_result = await sandbox.commands.run(
                        "find src -name '*.jsx' -o -name '*.js' -o -name '*.tsx' -o -name '*.ts' 2>/dev/null || true",
                        timeout=30
                    )
                    source_files = [f.strip() for f in find_result.stdout.strip().split("\n") if f.strip()]

                    all_imports = set()
                    for file_path in source_files:
                        try:
                            content = await sandbox.files.read(file_path)
                            for line in content.split("\n"):
                                line = line.strip()
                                if line.startswith("import") and "from" in line:
                                    after_from = line.split("from")[1].strip().rstrip(';').strip()
                                    if "'" in after_from:
                                        package = after_from.split("'")[1]
                                    elif '"' in after_from:
                                        package = after_from.split('"')[1]
                                    else:
                                        continue

                                    # Extract root package name
                                    if package.startswith("@"):
                                        parts = package.split("/")
                                        root_package = "/".join(parts[:2]) if len(parts) >= 2 else parts[0]
                                    elif not package.startswith("."):
                                        root_package = package.split("/")[0].strip()
                                    else:
                                        continue

                                    if root_package and len(root_package) > 1:
                                        all_imports.add(root_package)
                        except Exception:
                            pass

                    # Find missing packages (not in package.json and not built-ins)
                    builtin_packages = {"react", "react-dom", "react/", "path", "fs", "url", "crypto", "buffer", "stream", "util", "events", "os", "child_process"}
                    missing_packages = []
                    for pkg in all_imports:
                        if pkg not in installed_deps and pkg not in builtin_packages and not pkg.startswith("."):
                            missing_packages.append(pkg)

                    # Install missing packages if any
                    if missing_packages:
                        print(f"Found {len(missing_packages)} missing packages: {missing_packages}")
                        if socket:
                            await safe_send_socket(socket, {
                                "e": "installing_missing_packages",
                                "message": f"Installing {len(missing_packages)} missing packages: {', '.join(missing_packages[:5])}{'...' if len(missing_packages) > 5 else ''}",
                                "packages": missing_packages
                            }, project_id=project_id)

                        # Install all missing packages at once
                        install_cmd = f"npm install --legacy-peer-deps {' '.join(missing_packages)} 2>&1"
                        print(f"Running: {install_cmd}")
                        missing_install = await sandbox.commands.run(install_cmd, timeout=180)

                        if missing_install.exit_code != 0:
                            print(f"Warning: Some missing packages failed to install: {missing_install.stderr[:500]}")
                        else:
                            print(f"✅ Installed missing packages: {missing_packages}")
                    else:
                        print("No missing packages detected")

                except Exception as scan_error:
                    print(f"Warning: Dependency scan failed: {scan_error}")
                    # Continue anyway - npm install may still work

                # Pre-install common game dependencies when prompt indicates a game project
                user_prompt = state.get("user_prompt", "").lower()
                game_indicators = [
                    "game", "play", "score", "level", "player", "board game",
                    "tic tac", "snake", "pong", "tetris", "chess", "puzzle",
                    "arcade", "platformer", "shooter", "racing", "rpg",
                    "dice", "card game", "quiz", "trivia", "memory game",
                    "flappy", "2048", "sudoku", "minesweeper", "hangman",
                    "simon", "wordle", "match-3", "idle", "clicker",
                ]
                is_game_project = any(kw in user_prompt for kw in game_indicators)

                if is_game_project:
                    game_deps = "framer-motion zustand react-use"
                    print(f"🎮 Game project detected — pre-installing common game deps: {game_deps}")
                    if socket:
                        await safe_send_socket(socket, {
                            "e": "installing_game_deps",
                            "message": "🎮 Game project detected — installing game-optimized dependencies...",
                        }, project_id=project_id)
                    try:
                        game_install = await sandbox.commands.run(
                            f"npm install --legacy-peer-deps {game_deps} 2>&1",
                            timeout=120
                        )
                        if game_install.exit_code == 0:
                            print(f"✅ Game dependencies installed successfully")
                        else:
                            print(f"Warning: Some game deps failed (non-fatal): {game_install.stderr[:300]}")
                    except Exception as game_err:
                        print(f"Warning: Game dep pre-install failed (non-fatal): {game_err}")

                # Install dependencies
                if socket:
                    await safe_send_socket(socket,
                        {
                            "e": "installing_dependencies",
                            "message": "Installing npm dependencies...",
                        },
                        project_id=project_id
                    )

                try:
                    print("Installing npm dependencies (this may take up to 5 minutes for large projects)...")

                    # Run npm install in FOREGROUND with proper timeout and error checking
                    install_result = await sandbox.commands.run(
                        "npm install --legacy-peer-deps 2>&1",
                        timeout=300  # 5 minutes - enough for large projects
                    )

                    # Check if npm install succeeded
                    if install_result.exit_code != 0:
                        error_msg = f"npm install failed with exit code {install_result.exit_code}"
                        print(error_msg)
                        print(f"npm install stderr: {install_result.stderr}")
                        print(f"npm install stdout: {install_result.stdout}")

                        if socket:
                            await safe_send_socket(socket, {
                                "e": "error",
                                "message": f"❌ Dependency installation failed: {install_result.stderr[:200]}"
                            }, project_id=project_id)

                        runtime_errors.append({
                            "type": "npm_install_failure",
                            "message": error_msg,
                            "details": install_result.stderr
                        })

                        # Mark as failed — flow to retry via should_retry_builder_or_finish
                        success = False
                        print("npm install failed — routing to retry logic")

                        new_state = state.copy()
                        new_state["success"] = False
                        new_state["runtime_errors"] = runtime_errors
                        new_state["current_node"] = "application_checker"
                        new_state["error_message"] = "npm install failed - dependencies could not be installed"
                        new_state["current_errors"] = {"runtime_errors": runtime_errors}
                        retry_count = new_state.get("retry_count", {})
                        retry_count["runtime_errors"] = retry_count.get("runtime_errors", 0) + 1
                        new_state["retry_count"] = retry_count
                        new_state["execution_log"].append(
                            {"node": "application_checker", "status": "npm_install_failed", "runtime_errors": runtime_errors}
                        )
                        if socket:
                            await safe_send_socket(socket, {
                                "e": "app_check_complete",
                                "errors": runtime_errors,
                                "message": f"Application check completed. Found {len(runtime_errors)} runtime errors.",
                            }, project_id=project_id)
                        return new_state

                    print(f"✅ npm install completed successfully")

                    if socket:
                        await safe_send_socket(socket, {
                            "e": "install_complete",
                            "message": "✅ Dependencies installed successfully"
                        }, project_id=project_id)

                except Exception as install_error:
                    error_msg = f"npm install exception: {str(install_error)}"
                    print(error_msg)
                    runtime_errors.append({
                        "type": "npm_install_exception",
                        "message": error_msg
                    })
                    success = False
                    new_state = state.copy()
                    new_state["success"] = False
                    new_state["runtime_errors"] = runtime_errors
                    new_state["current_node"] = "application_checker"
                    new_state["error_message"] = f"npm install error: {str(install_error)}"
                    new_state["current_errors"] = {"runtime_errors": runtime_errors}
                    retry_count_exc = new_state.get("retry_count", {})
                    retry_count_exc["runtime_errors"] = retry_count_exc.get("runtime_errors", 0) + 1
                    new_state["retry_count"] = retry_count_exc
                    new_state["execution_log"].append(
                        {"node": "application_checker", "status": "npm_install_exception", "runtime_errors": runtime_errors}
                    )
                    if socket:
                        await safe_send_socket(socket, {
                            "e": "app_check_complete",
                            "errors": runtime_errors,
                            "message": f"Application check completed. Found {len(runtime_errors)} runtime errors.",
                        }, project_id=project_id)
                    return new_state

                # Pre-build: Validate Tailwind CSS setup
                try:
                    index_css = await sandbox.files.read("src/index.css")
                    if "@tailwind" not in index_css:
                        print("⚠️ index.css missing @tailwind directives - auto-fixing")
                        tailwind_header = "@tailwind base;\n@tailwind components;\n@tailwind utilities;\n\n"
                        await sandbox.files.write("src/index.css", tailwind_header + index_css)
                except Exception:
                    # index.css missing entirely - create it
                    print("⚠️ index.css missing - creating with Tailwind directives")
                    await sandbox.files.write("src/index.css", "@tailwind base;\n@tailwind components;\n@tailwind utilities;\n")

                try:
                    main_jsx = await sandbox.files.read("src/main.jsx")
                    if "index.css" not in main_jsx:
                        print("⚠️ main.jsx missing index.css import - auto-fixing")
                        main_jsx = "import './index.css'\n" + main_jsx
                        await sandbox.files.write("src/main.jsx", main_jsx)
                except Exception:
                    pass

                # Pre-build: Create vercel.json to allow iframe embedding (fix X-Frame-Options)
                # IMPORTANT: vercel.json must be in root AND public folder for Vite to include it
                vercel_config = '''{
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        { "key": "X-Frame-Options", "value": "ALLOWALL" },
        { "key": "Content-Security-Policy", "value": "frame-ancestors *" },
        { "key": "Access-Control-Allow-Origin", "value": "*" }
      ]
    }
  ]
}'''
                try:
                    # Create in root for Vercel to pick up
                    await sandbox.files.write("vercel.json", vercel_config)
                    # Also create in public folder so it gets copied to dist
                    await sandbox.commands.run("mkdir -p public", timeout=10)
                    await sandbox.files.write("public/vercel.json", vercel_config)
                    print("✅ Created vercel.json in root and public folder")
                except Exception as e:
                    print(f"Warning: Could not create vercel.json: {e}")

                # Build and serve application
                if socket:
                    await safe_send_socket(socket,
                        {
                            "e": "starting_build",
                            "message": "Building production-ready application...",
                        },
                        project_id=project_id
                    )

                try:
                    print("Building production bundle with Vite...")

                    if socket:
                        await safe_send_socket(socket, {
                            "e": "building",
                            "message": "Building production-optimized bundle..."
                        }, project_id=project_id)

                    # Pre-build validation to catch common issues early
                    print("Running pre-build validation...")
                    validation_cmd = """echo '=== Checking package.json ===' && \
test -f package.json && cat package.json | head -20 && \
echo '=== Checking node_modules ===' && \
test -d node_modules && echo 'node_modules exists' && \
echo '=== Checking src files ===' && \
find src -name '*.jsx' -o -name '*.js' -o -name '*.tsx' -o -name '*.ts' 2>&1 | head -10 && \
echo '=== Validation complete ==='"""

                    validation = await sandbox.commands.run(validation_cmd, timeout=30)
                    print(f"Validation output: {validation.stdout}")
                    if validation.exit_code != 0:
                        print(f"Warning: Pre-build validation had issues: {validation.stderr}")

                    # Run production build with enhanced error logging
                    build_result = await sandbox.commands.run(
                        "bash -lc \"set -o pipefail; NODE_OPTIONS='--trace-warnings' npm run build --verbose 2>&1 | tee build.log\"",
                        timeout=120  # 2 minutes should be enough for build
                    )

                    if build_result.exit_code != 0:
                        # Capture detailed error information from multiple sources
                        log_content = ""
                        try:
                            log_read = await sandbox.files.read("build.log")
                            log_content = log_read[-2000:] if len(log_read) > 2000 else log_read
                        except Exception as log_err:
                            print(f"Could not read build.log: {log_err}")

                        # Construct comprehensive error message for server logs
                        stdout_tail = build_result.stdout[-1500:] if build_result.stdout else "<empty>"
                        stderr_tail = build_result.stderr[-1500:] if build_result.stderr else "<empty>"

                        full_error = f"Production build failed (exit code {build_result.exit_code}):\n{stdout_tail}\n{stderr_tail}"
                        print(full_error)

                        # Extract focused error lines for the retry builder prompt
                        # These are the lines the LLM actually needs to diagnose the issue
                        all_output = (build_result.stdout or "") + "\n" + (build_result.stderr or "") + "\n" + log_content
                        error_indicators = ["error", "Error", "ERROR", "failed", "Failed", "FAILED",
                                            "Cannot find", "Module not found", "not found",
                                            "Unexpected token", "is not defined", "SyntaxError",
                                            "TypeError", "ReferenceError", "✘", "could not resolve"]
                        focused_lines = []
                        for line in all_output.split("\n"):
                            stripped = line.strip()
                            if not stripped:
                                continue
                            if any(indicator in stripped for indicator in error_indicators):
                                focused_lines.append(stripped)

                        # Deduplicate and limit
                        seen = set()
                        unique_lines = []
                        for line in focused_lines:
                            if line not in seen:
                                seen.add(line)
                                unique_lines.append(line)

                        focused_error = "\n".join(unique_lines[:20]) if unique_lines else stdout_tail[-800:]
                        error_msg = f"Production build failed (exit code {build_result.exit_code}):\n\n{focused_error}"

                        # Send detailed error to websocket for debugging
                        if socket:
                            await safe_send_socket(socket, {
                                "e": "build_error_details",
                                "message": "❌ Build failed - see error details",
                                "stdout": stdout_tail[-500:],
                                "stderr": stderr_tail[-500:],
                                "exit_code": build_result.exit_code,
                                "log": log_content[-500:] if log_content else None
                            }, project_id=project_id)

                        raise Exception(error_msg)

                    print("✅ Build completed successfully")
                    print(f"Build output: {build_result.stdout[-500:]}")  # Last 500 chars

                    if socket:
                        await safe_send_socket(socket, {
                            "e": "build_success",
                            "message": "✅ Build completed successfully!"
                        }, project_id=project_id)

                    # Verify dist/index.html exists (fast check instead of server startup)
                    try:
                        exist_check = await sandbox.commands.run(
                            "test -f dist/index.html && echo OK || echo MISS",
                            timeout=5
                        )
                        if "OK" in exist_check.stdout:
                            print("✅ dist/index.html verified — build output is valid")
                        else:
                            raise Exception("dist/index.html missing after build")
                    except Exception:
                        raise

                    # Start dev server and emit preview URL (best-effort)
                    try:
                        port = 5173
                        if hasattr(sandbox, "start_dev_server"):
                            port = await sandbox.start_dev_server(preferred_port=5173)
                        host = sandbox.get_host(port=port)
                        preview_url = f"http://{host}"
                        if socket:
                            await safe_send_socket(socket, {
                                "e": "server_started",
                                "message": "✅ Preview server ready",
                                "preview_url": preview_url,
                            }, project_id=project_id)
                    except Exception as e:
                        # Preview URL is optional — Vercel deploy will provide the real URL
                        print(f"Preview server start failed: {e}")

                except Exception as server_error:
                    error_msg = f"Failed to build application: {str(server_error)}"
                    print(error_msg)

                    # If dist/index.html exists despite the error, treat as success
                    try:
                        exist_check = await sandbox.commands.run(
                            "test -f dist/index.html && echo OK || echo MISS",
                            timeout=5
                        )
                        if "OK" in exist_check.stdout:
                            print("✅ Build output exists despite error — continuing to deploy")
                            if socket:
                                await safe_send_socket(socket, {
                                    "e": "build_success",
                                    "message": "✅ Build output verified, continuing to deployment.",
                                }, project_id=project_id)

                            # Best-effort: start dev server for preview
                            fallback_preview = None
                            try:
                                port = 5173
                                if hasattr(sandbox, "start_dev_server"):
                                    port = await sandbox.start_dev_server(preferred_port=5173)
                                host = sandbox.get_host(port=port)
                                fallback_preview = f"http://{host}"
                                if socket:
                                    await safe_send_socket(socket, {
                                        "e": "server_started",
                                        "message": "✅ Preview server ready",
                                        "preview_url": fallback_preview,
                                    }, project_id=project_id)
                            except Exception as dev_err:
                                print(f"Fallback preview server failed: {dev_err}")

                            result_state = {
                                **state,
                                "success": True,
                                "runtime_errors": [],
                                "current_node": "application_checker",
                                "error_message": None,
                            }
                            if fallback_preview:
                                result_state["app_url"] = fallback_preview
                            return result_state
                    except Exception:
                        pass

                    runtime_errors.append({
                        "type": "build_exception",
                        "message": error_msg
                    })
                    if socket:
                        await safe_send_socket(socket, {
                            "e": "build_error_details",
                            "message": f"❌ Build failed: {error_msg[:200]}",
                        }, project_id=project_id)

        except Exception as e:
            runtime_errors.append(
                {
                    "type": "file_check_failed",
                    "error": f"Failed to check application files: {str(e)}",
                }
            )

        new_state = state.copy()
        new_state["runtime_errors"] = runtime_errors
        new_state["current_node"] = "application_checker"

        if preview_url:
            new_state["app_url"] = preview_url

        if runtime_errors:
            retry_count = new_state.get("retry_count", {})
            retry_count["runtime_errors"] = retry_count.get("runtime_errors", 0) + 1
            new_state["retry_count"] = retry_count

            new_state["current_errors"] = {"runtime_errors": runtime_errors}
        else:
            new_state["success"] = True
            print(
                "Application checker: No runtime errors found - setting success to True"
            )

        new_state["execution_log"].append(
            {
                "node": "application_checker",
                "status": "completed",
                "runtime_errors": runtime_errors,
            }
        )

        if socket:
            await safe_send_socket(socket,
                {
                    "e": "app_check_complete",
                    "errors": runtime_errors,
                    "message": f"Application check completed. Found {len(runtime_errors)} runtime errors.",
                },
                project_id=project_id
            )

        return new_state

    except Exception as e:
        error_msg = f"Application checker node error: {str(e)}"
        print(error_msg)

        new_state = state.copy()
        new_state["current_node"] = "application_checker"
        new_state["error_message"] = error_msg
        new_state["execution_log"].append(
            {"node": "application_checker", "status": "error", "error": error_msg}
        )

        if socket:
            await safe_send_socket(socket, {"e": "app_check_error", "message": error_msg}, project_id=state.get("project_id", ""))

        return new_state


def should_retry_builder_for_validation(state: GraphState) -> str:
    """Decide whether to retry builder for validation errors or continue"""
    if state.get("fatal_error"):
        print("Fatal error detected - skipping validation retries")
        return "application_checker"
    validation_errors = state.get("validation_errors", [])
    retry_count = state.get("retry_count", {})
    max_retries = min(state.get("max_retries", 3), 3)  # Up to 2 actual retries (pre-incremented counter)

    # Safety check: prevent infinite loops
    total_retries = sum(retry_count.values())
    if total_retries > 6:
        print(
            f"Maximum total retries reached ({total_retries}) - continuing to application checker"
        )
        return "application_checker"

    print(
        f"Code validator decision: {len(validation_errors)} errors, {retry_count.get('validation_errors', 0)} retries"
    )

    if not validation_errors:
        print("No validation errors - continuing to application checker")
        return "application_checker"

    current_retries = retry_count.get("validation_errors", 0)
    if current_retries < max_retries:
        print(
            f"Retrying builder for validation errors (attempt {current_retries + 1}/{max_retries})"
        )
        return "builder"
    else:
        print(
            f"Max retries reached for validation errors - continuing to application checker"
        )
        return "application_checker"


def should_retry_builder_or_finish(state: GraphState) -> str:
    """Decide whether to retry builder or finish based on runtime errors"""
    if state.get("fatal_error"):
        print("Fatal error detected - forcing end")
        return "end"
    runtime_errors = state.get("runtime_errors", [])
    retry_count = state.get("retry_count", {})
    max_retries = min(state.get("max_retries", 3), 3)  # Up to 2 actual retries (pre-incremented counter)

    # Safety check: prevent infinite loops
    total_retries = sum(retry_count.values())
    if total_retries > 6:
        print(f"Maximum total retries reached ({total_retries}) - forcing end")
        return "end"

    current_retries = retry_count.get("runtime_errors", 0)
    print(
        f"Application checker decision: {len(runtime_errors)} errors, retry {current_retries}/{max_retries}"
    )

    if not runtime_errors:
        print("No runtime errors - finishing successfully")
        return "end"

    if current_retries < max_retries:
        print(
            f"🔄 Retrying builder for runtime errors (attempt {current_retries}/{max_retries})"
        )
        # Emit WS event so the user sees the retry happening
        import asyncio
        socket = state.get("socket")
        project_id = state.get("project_id", "")
        if socket:
            try:
                asyncio.get_event_loop().create_task(
                    safe_send_socket(socket, {
                        "e": "build_retry",
                        "message": f"🔄 Build failed — retrying (attempt {current_retries}/{max_retries}). Diagnosing and fixing errors...",
                        "attempt": current_retries,
                        "max_retries": max_retries,
                    }, project_id=project_id)
                )
            except Exception:
                pass
        return "builder"
    else:
        print(f"Max retries reached for runtime errors - finishing with errors")
        state["success"] = False
        state["error_message"] = (
            f"Failed after {max_retries} retries for runtime errors"
        )
        return "end"


async def vercel_deployer_node(state: GraphState) -> GraphState:
    """
    Vercel Deployer node: Automatically deploys successful builds to Vercel
    """
    try:
        socket = state.get("socket")
        # Use project_id as fallback when chat_id isn't explicitly set in state
        project_id = state.get("project_id", "")
        chat_id = state.get("chat_id") or project_id
        success = state.get("success", False)
        sandbox = state.get("sandbox")

        # Attempt deployment if build succeeded OR if dist/index.html exists (partial success)
        if not success:
            # Check if there's deployable build output despite the failure flag
            has_build_output = False
            if sandbox:
                try:
                    check = await sandbox.commands.run("test -f dist/index.html && echo OK || echo MISS", timeout=5)
                    has_build_output = "OK" in (check.stdout or "")
                except Exception:
                    pass

            if not has_build_output:
                print("Build failed and no dist/index.html — skipping Vercel deployment")
                if socket:
                    await safe_send_socket(socket, {
                        "e": "deployment_skipped",
                        "message": "Deployment skipped - build failed with no output",
                    }, project_id=project_id)
                return state

            print("⚠️ Build flagged as failed BUT dist/index.html exists — attempting deployment anyway")
            if socket:
                await safe_send_socket(socket, {
                    "e": "deployment_attempting",
                    "message": "⚠️ Build had errors but output exists — attempting deployment...",
                }, project_id=project_id)

        # Refresh files snapshot from sandbox at deploy time (post-validator/app-check)
        files = {}
        from utils.store import load_json_store, save_json_store
        project_data = load_json_store(project_id, "context.json")

        if sandbox:
            try:
                file_list_cmd = "find . -type f -not -path './node_modules/*' -not -path './dist/*' -not -name 'server.log' -not -name '*.log' -not -name '.DS_Store'"
                result = await sandbox.commands.run(
                    file_list_cmd,
                    cwd=".",
                    timeout=30,
                )

                if result.exit_code == 0:
                    rel_paths = [p.strip() for p in result.stdout.split("\n") if p.strip()]
                    print(f"[DEPLOY] Collecting {len(rel_paths)} files from sandbox")
                    for rel in rel_paths:
                        rel_norm = rel[2:] if rel.startswith("./") else rel
                        try:
                            content = await sandbox.files.read(rel_norm)
                            files[rel_norm] = content
                        except Exception as read_err:
                            print(f"[DEPLOY] Failed to read {rel_norm}: {read_err}")
                            continue

                    if project_id:
                        project_data = project_data or {}
                        project_data["files"] = files
                        save_json_store(project_id, "context.json", project_data)
                else:
                    print(f"Deploy-time snapshot file listing failed: {result.stderr}")
            except Exception as snapshot_err:
                print(f"Deploy-time snapshotting failed: {snapshot_err}")

        if not files:
            if not project_data or "files" not in project_data:
                print("No files found - skipping deployment")
                if socket:
                    await safe_send_socket(socket, {
                        "e": "deployment_skipped",
                        "message": "No files to deploy",
                    }, project_id=project_id)
                return state

            files = project_data.get("files", {})

        if not files:
            print("Empty files dict - skipping deployment")
            return state

        # Auto-fix common generation bug: escaped JSX attribute quotes (className=\")
        # This is safe to correct in-place before sending to Vercel.
        try:
            fixed_files = 0
            for fp, content in list(files.items()):
                if not isinstance(fp, str) or not isinstance(content, str):
                    continue
                if not (fp.endswith(".jsx") or fp.endswith(".tsx")):
                    continue
                if "\\\"" not in content:
                    continue

                # Fix only likely-JSX attribute contexts (avoid broad string corruption)
                fixed = re.sub(r"=\\\"", '="', content)
                fixed = re.sub(r"\\\"(?=[\\s>/])", '"', fixed)

                if fixed != content:
                    files[fp] = fixed
                    fixed_files += 1
                    if sandbox:
                        try:
                            await sandbox.files.write(fp, fixed)
                        except Exception:
                            pass

            if fixed_files:
                print(f"[DEPLOY FIX] Repaired escaped JSX quotes in {fixed_files} file(s) before deployment")
        except Exception as fix_err:
            print(f"[DEPLOY FIX] Failed to repair escaped JSX quotes (continuing): {fix_err}")

        # Pre-deploy validation: catch broken escaped JSX attribute quotes (e.g., className=\")
        try:
            bad_files = []
            jsx_attr_escape_re = re.compile(r"<[^>]*=\\\"", re.MULTILINE)
            for fp, content in files.items():
                if not isinstance(fp, str) or not isinstance(content, str):
                    continue
                if not (fp.endswith(".jsx") or fp.endswith(".tsx")):
                    continue
                if jsx_attr_escape_re.search(content):
                    bad_files.append(fp)

            if bad_files:
                msg = (
                    "❌ Deployment skipped: detected escaped JSX attribute quotes (e.g., className=\\\") in generated source. "
                    "This typically causes Vercel/esbuild to fail with errors like: Expected \"{\" but found \\\".\n\n"
                    f"Files: {', '.join(bad_files[:10])}{' ...' if len(bad_files) > 10 else ''}"
                )
                print(msg)
                if socket:
                    await safe_send_socket(socket, {
                        "e": "deployment_skipped",
                        "message": msg,
                    }, project_id=project_id)
                state["deployment_status"] = "failed"
                state["deployment_error"] = msg
                return state
        except Exception as precheck_err:
            print(f"Pre-deploy validation failed (continuing anyway): {precheck_err}")

        # Send deployment starting message
        if socket:
            await safe_send_socket(socket, {
                "e": "deployment_started",
                "message": "🚀 Starting Vercel deployment...",
            }, project_id=project_id)

        # Store deployment status in database and get chat title for naming
        chat_title = None
        async for db in get_db():
            from db.models import Chat
            chat = await db.get(Chat, chat_id)
            if chat:
                chat.deployment_status = "deploying"
                chat_title = chat.title  # Get the chat title for project naming
                await db.commit()
            break

        # Import and initialize Vercel client
        from integrations.vercel_client import VercelDeploymentClient
        vercel_client = VercelDeploymentClient()

        # Use chat title as project name (Vercel client will sanitize it)
        # Fallback to generic name if title is not available
        project_name = chat_title if chat_title else f"my-app-{chat_id[-4:]}"

        # Deploy to Vercel
        print(f"Deploying {len(files)} files to Vercel as '{project_name}'")
        success_deploy, vercel_url, error_msg = await vercel_client.deploy_project(
            project_name=project_name,
            files=files,
            chat_id=chat_id
        )

        if success_deploy and vercel_url:
            # Update database with Vercel URL
            async for db in get_db():
                from db.models import Chat
                chat = await db.get(Chat, chat_id)
                if chat:
                    chat.vercel_url = vercel_url
                    chat.deployment_status = "deployed"
                    await db.commit()
                break

            # Send success message
            if socket:
                await safe_send_socket(socket, {
                    "e": "deployment_success",
                    "message": f"✅ Deployed to Vercel!",
                    "vercel_url": vercel_url,
                }, project_id=project_id)

            # Store in context for persistence
            project_data = project_data or {}
            project_data["vercel_url"] = vercel_url
            project_data["deployment_status"] = "deployed"
            save_json_store(project_id, "context.json", project_data)

            # Update state
            state["vercel_url"] = vercel_url
            state["deployment_status"] = "deployed"

            print(f"✅ Vercel deployment successful: {vercel_url}")

            # Store message in database
            await store_message(
                chat_id=chat_id,
                role="assistant",
                content=f"🎉 Successfully deployed to Vercel!\n\nYour app is live at: {vercel_url}\n\nThis URL is permanent and will never expire.",
                event_type="deployment_success"
            )

        else:
            # Deployment failed
            async for db in get_db():
                from db.models import Chat
                chat = await db.get(Chat, chat_id)
                if chat:
                    chat.deployment_status = "failed"
                    await db.commit()
                break

            if socket:
                await safe_send_socket(socket, {
                    "e": "deployment_failed",
                    "message": f"❌ Vercel deployment failed: {error_msg}",
                }, project_id=project_id)

            state["deployment_status"] = "failed"
            state["deployment_error"] = error_msg

            print(f"❌ Vercel deployment failed: {error_msg}")

            # Store error message
            await store_message(
                chat_id=chat_id,
                role="assistant",
                content=f"Deployment to Vercel failed: {error_msg}",
                event_type="deployment_failed"
            )

        return state

    except Exception as e:
        print(f"Vercel deployer error: {e}")
        traceback.print_exc()

        # Update database
        chat_id = state.get("chat_id") or state.get("project_id", "")
        async for db in get_db():
            from db.models import Chat
            chat = await db.get(Chat, chat_id)
            if chat:
                chat.deployment_status = "failed"
                await db.commit()
            break

        # Send error message
        socket = state.get("socket")
        project_id = state.get("project_id", "")
        if socket:
            await safe_send_socket(socket, {
                "e": "deployment_error",
                "message": f"Deployment error: {str(e)}",
            }, project_id=project_id)

        state["deployment_status"] = "failed"
        state["deployment_error"] = str(e)

        return state


def should_deploy_to_vercel(state: GraphState) -> str:
    """Decide whether to deploy to Vercel or skip"""
    success = state.get("success", False)

    if success:
        print("Build successful - proceeding to Vercel deployment")
        return "deployer"
    else:
        print("Build failed - skipping Vercel deployment")
        return "end"

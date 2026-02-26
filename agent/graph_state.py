from typing import TypedDict, List, Dict, Any, Optional, TYPE_CHECKING
from fastapi import WebSocket

if TYPE_CHECKING:
    from .filesystem_sandbox import FilesystemSandbox


class GraphState(TypedDict):
    """State schema for the LangGraph multi-agent system"""

    project_id: str  # Also serves as chat_id
    user_prompt: str
    enhanced_prompt: str

    # Planning phase
    plan: Optional[Dict[str, Any]]

    # Building phase
    files_created: List[str]
    files_modified: List[str]

    # Error tracking
    current_errors: Dict[str, Any]
    validation_errors: List[Dict[str, Any]]
    runtime_errors: List[Dict[str, Any]]

    # Retry tracking
    retry_count: Dict[str, int]
    max_retries: int

    # Environment
    sandbox: Optional[Any]  # FilesystemSandbox type
    socket: Optional[WebSocket]

    # Node execution tracking
    current_node: str
    execution_log: List[Dict[str, Any]]

    # Results
    success: bool
    error_message: Optional[str]
    # Fatal control: unrecoverable error (e.g., leaked/invalid LLM key)
    fatal_error: Optional[bool]
    
    # Model selection
    selected_model: Optional[str]  # Model selected by user (e.g., "gemini-3-pro-preview")

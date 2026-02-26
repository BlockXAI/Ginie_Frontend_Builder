"""
Socket Registry - Central registry for active WebSocket connections.

This allows the agent service and graph nodes to look up the current live socket
for a project, even if the original socket reference has become stale (e.g., after
a page refresh).
"""

from fastapi import WebSocket
from typing import Dict, Optional

# Global registry of active sockets by project_id
_active_sockets: Dict[str, WebSocket] = {}


def register_socket(project_id: str, websocket: WebSocket) -> None:
    """Register or replace the active socket for a project."""
    _active_sockets[project_id] = websocket


def unregister_socket(project_id: str, websocket: WebSocket) -> None:
    """Unregister a socket only if it's still the active one for this project."""
    if _active_sockets.get(project_id) is websocket:
        _active_sockets.pop(project_id, None)


def get_live_socket(project_id: str) -> Optional[WebSocket]:
    """Get the current live socket for a project, or None if not connected."""
    return _active_sockets.get(project_id)


def is_socket_active(project_id: str, websocket: WebSocket) -> bool:
    """Check if the given websocket is still the active one for this project."""
    return _active_sockets.get(project_id) is websocket


async def safe_send_to_project(project_id: str, data: dict) -> bool:
    """
    Safely send JSON to the current live socket for a project.
    
    Returns True if sent successfully, False if socket is unavailable or send failed.
    """
    socket = _active_sockets.get(project_id)
    if not socket:
        return False
    
    try:
        # Check socket state before sending
        if hasattr(socket, "application_state") and socket.application_state.value != 1:
            return False
        if hasattr(socket, "client_state") and socket.client_state.value != 1:
            return False
        
        await socket.send_json(data)
        return True
    except Exception as e:
        print(f"Failed to send to project {project_id}: {e}")
        return False

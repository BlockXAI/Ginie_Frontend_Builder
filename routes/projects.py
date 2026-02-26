"""
Project management & metrics endpoints.

These endpoints are designed to be wrapped by Evi_User_Management/user-api
for authenticated access from the frontend.

Wrapper pattern in user-api:
  GET /u/wb/projects/:id/metrics  →  proxy to GET /projects/:id/metrics
  DELETE /u/wb/projects/:id       →  proxy to DELETE /projects/:id
  etc.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, or_
from db.base import get_db
from db.models import Chat, Message, ProjectFile, Contract, User
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["projects"])


# ──────────────────────────────────────────────────
# Pydantic schemas for request bodies
# ──────────────────────────────────────────────────

class ProjectUpdatePayload(BaseModel):
    title: Optional[str] = None


# ──────────────────────────────────────────────────
# GET /projects/{id}/metrics
# Full project metrics for the detail page
# ──────────────────────────────────────────────────

@router.get("/projects/{project_id}/metrics")
async def get_project_metrics(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Comprehensive metrics for a single project.

    Returns dates, original prompt, deployed links, build info,
    file count, message count, contract count, and tech stack hints.
    """
    # ── Fetch chat ──
    result = await db.execute(select(Chat).where(Chat.id == project_id))
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Project not found")

    # ── File count ──
    file_count_q = await db.execute(
        select(func.count(ProjectFile.id)).where(ProjectFile.project_id == project_id)
    )
    file_count = file_count_q.scalar() or 0

    # ── Total file size ──
    total_size_q = await db.execute(
        select(func.coalesce(func.sum(ProjectFile.size), 0)).where(
            ProjectFile.project_id == project_id
        )
    )
    total_size_bytes = total_size_q.scalar() or 0

    # ── Message count ──
    msg_count_q = await db.execute(
        select(func.count(Message.id)).where(Message.chat_id == project_id)
    )
    message_count = msg_count_q.scalar() or 0

    # ── Original user prompt (first user message) ──
    first_user_msg_q = await db.execute(
        select(Message.content)
        .where(Message.chat_id == project_id, Message.role == "user")
        .order_by(Message.created_at)
        .limit(1)
    )
    original_prompt = first_user_msg_q.scalar()

    # ── Last assistant message ──
    last_assistant_q = await db.execute(
        select(Message.content, Message.created_at)
        .where(Message.chat_id == project_id, Message.role == "assistant")
        .order_by(desc(Message.created_at))
        .limit(1)
    )
    last_assistant = last_assistant_q.first()

    # ── Contracts ──
    contracts_q = await db.execute(
        select(Contract).where(Contract.chat_id == project_id)
    )
    contracts = contracts_q.scalars().all()

    # ── Build duration estimate ──
    build_duration_seconds = None
    if chat.build_started_at:
        # If completed, compute actual duration
        # Otherwise, show elapsed time
        end_time = datetime.now(timezone.utc)
        if chat.build_status == "completed":
            # Use last message timestamp as proxy for completion time
            if last_assistant:
                end_time = last_assistant[1]
        build_duration_seconds = round((end_time - chat.build_started_at).total_seconds(), 1)

    return {
        "project_id": project_id,
        "title": chat.title,
        "original_prompt": original_prompt,

        # Dates
        "created_at": chat.created_at.isoformat() if chat.created_at else None,
        "build_started_at": chat.build_started_at.isoformat() if chat.build_started_at else None,
        "build_duration_seconds": build_duration_seconds,

        # Links
        "app_url": chat.app_url,
        "vercel_url": chat.vercel_url,
        "github_repo_url": chat.github_repo_url,

        # Build status
        "build_status": chat.build_status,
        "deployment_status": chat.deployment_status,
        "last_build_event": chat.last_build_event,

        # Counts
        "file_count": file_count,
        "total_size_bytes": total_size_bytes,
        "message_count": message_count,

        # Contracts (if any)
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
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in contracts
        ],

        # Last update
        "last_activity_at": (
            last_assistant[1].isoformat() if last_assistant else
            (chat.created_at.isoformat() if chat.created_at else None)
        ),
    }


# ──────────────────────────────────────────────────
# GET /projects/{id}/activity
# Timeline of build events for the project
# ──────────────────────────────────────────────────

@router.get("/projects/{project_id}/activity")
async def get_project_activity(
    project_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """
    Build event timeline for a project.

    Returns assistant messages (build events) in chronological order.
    Useful for showing a build log / activity feed in the frontend.
    """
    result = await db.execute(select(Chat).where(Chat.id == project_id))
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Project not found")

    # Get total count
    total_q = await db.execute(
        select(func.count(Message.id)).where(Message.chat_id == project_id)
    )
    total = total_q.scalar() or 0

    # Fetch messages
    msgs_q = await db.execute(
        select(Message)
        .where(Message.chat_id == project_id)
        .order_by(Message.created_at)
        .offset(offset)
        .limit(limit)
    )
    messages = msgs_q.scalars().all()

    return {
        "project_id": project_id,
        "total": total,
        "offset": offset,
        "limit": limit,
        "events": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "event_type": m.event_type,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in messages
        ],
    }


# ──────────────────────────────────────────────────
# GET /projects/search
# Search / filter projects
# ──────────────────────────────────────────────────

@router.get("/projects/search")
async def search_projects(
    q: str = Query(default="", description="Search query (matches title)"),
    status: Optional[str] = Query(default=None, description="Filter by build_status: building|completed|failed"),
    deployed: Optional[bool] = Query(default=None, description="Filter by has vercel_url"),
    sort: str = Query(default="newest", description="Sort: newest|oldest|title"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """
    Search and filter projects with pagination.

    Designed to be wrapped by user-api which will inject user_id filtering.
    """
    query = select(Chat)

    # Text search on title
    if q:
        query = query.where(Chat.title.ilike(f"%{q}%"))

    # Status filter
    if status:
        query = query.where(Chat.build_status == status)

    # Deployed filter
    if deployed is True:
        query = query.where(Chat.vercel_url.isnot(None))
    elif deployed is False:
        query = query.where(Chat.vercel_url.is_(None))

    # Count
    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar() or 0

    # Sort
    if sort == "oldest":
        query = query.order_by(Chat.created_at)
    elif sort == "title":
        query = query.order_by(Chat.title)
    else:
        query = query.order_by(desc(Chat.created_at))

    # Pagination
    query = query.offset(offset).limit(limit)

    result = await db.execute(query)
    chats = result.scalars().all()

    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "projects": [
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "build_status": c.build_status,
                "deployment_status": c.deployment_status,
                "vercel_url": c.vercel_url,
                "github_repo_url": c.github_repo_url,
                "app_url": c.app_url,
            }
            for c in chats
        ],
    }


# ──────────────────────────────────────────────────
# PATCH /projects/{id}
# Update project metadata (title, etc.)
# ──────────────────────────────────────────────────

@router.patch("/projects/{project_id}")
async def update_project(
    project_id: str,
    payload: ProjectUpdatePayload,
    db: AsyncSession = Depends(get_db),
):
    """
    Update project metadata.

    Currently supports updating the project title.
    user-api wrapper should enforce ownership before proxying.
    """
    result = await db.execute(select(Chat).where(Chat.id == project_id))
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Project not found")

    if payload.title is not None:
        chat.title = payload.title[:255]

    await db.commit()

    return {
        "ok": True,
        "project_id": project_id,
        "title": chat.title,
    }


# ──────────────────────────────────────────────────
# DELETE /projects/{id}
# Delete a project and all associated data
# ──────────────────────────────────────────────────

@router.delete("/projects/{project_id}")
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a project and all associated data (messages, files, contracts).

    CASCADE in the DB schema handles child record cleanup.
    user-api wrapper should enforce ownership before proxying.
    """
    result = await db.execute(select(Chat).where(Chat.id == project_id))
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Project not found")

    await db.delete(chat)
    await db.commit()

    return {
        "ok": True,
        "project_id": project_id,
        "message": "Project and all associated data deleted",
    }

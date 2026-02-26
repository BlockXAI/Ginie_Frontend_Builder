"""
User-level endpoints for dashboard stats and account management.

These endpoints are designed to be wrapped by Evi_User_Management/user-api
for authenticated access from the frontend.

Wrapper pattern in user-api:
  GET /u/wb/user/stats         →  proxy to GET /user/stats?user_id=...
  GET /u/wb/user/projects      →  proxy to GET /user/projects?user_id=...
  GET /u/wb/user/tokens        →  proxy to GET /user/tokens?user_id=...
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, case
from db.base import get_db
from db.models import Chat, Message, ProjectFile, Contract, User
from datetime import datetime, timezone
from typing import Optional
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/user", tags=["user"])


# ──────────────────────────────────────────────────
# GET /user/stats
# Dashboard-level statistics for a user
# ──────────────────────────────────────────────────

@router.get("/stats")
async def get_user_stats(
    user_id: Optional[int] = Query(default=None, description="User ID (injected by user-api wrapper)"),
    db: AsyncSession = Depends(get_db),
):
    """
    Aggregated dashboard statistics for a user.

    Returns total projects, deployments, builds, file counts,
    tokens remaining, and recent activity.

    When user_id is None, returns stats for all projects (anonymous/dev mode).
    user-api wrapper should always inject the authenticated user_id.
    """
    # Base query filter
    chat_filter = Chat.user_id == user_id if user_id else True

    # ── Total projects ──
    total_q = await db.execute(
        select(func.count(Chat.id)).where(chat_filter)
    )
    total_projects = total_q.scalar() or 0

    # ── Build status breakdown ──
    status_q = await db.execute(
        select(
            Chat.build_status,
            func.count(Chat.id),
        )
        .where(chat_filter)
        .group_by(Chat.build_status)
    )
    status_breakdown = {row[0] or "unknown": row[1] for row in status_q.all()}

    # ── Deployed count (has vercel_url) ──
    deployed_q = await db.execute(
        select(func.count(Chat.id)).where(
            chat_filter,
            Chat.vercel_url.isnot(None),
        )
    )
    deployed_count = deployed_q.scalar() or 0

    # ── GitHub exported count ──
    github_q = await db.execute(
        select(func.count(Chat.id)).where(
            chat_filter,
            Chat.github_repo_url.isnot(None),
        )
    )
    github_exported_count = github_q.scalar() or 0

    # ── Total files across all projects ──
    if user_id:
        files_q = await db.execute(
            select(func.count(ProjectFile.id))
            .join(Chat, ProjectFile.project_id == Chat.id)
            .where(Chat.user_id == user_id)
        )
    else:
        files_q = await db.execute(
            select(func.count(ProjectFile.id))
        )
    total_files = files_q.scalar() or 0

    # ── Total contracts deployed ──
    if user_id:
        contracts_q = await db.execute(
            select(func.count(Contract.id))
            .join(Chat, Contract.chat_id == Chat.id)
            .where(Chat.user_id == user_id)
        )
    else:
        contracts_q = await db.execute(
            select(func.count(Contract.id))
        )
    total_contracts = contracts_q.scalar() or 0

    # ── Most recent project ──
    recent_q = await db.execute(
        select(Chat.id, Chat.title, Chat.created_at, Chat.build_status)
        .where(chat_filter)
        .order_by(desc(Chat.created_at))
        .limit(1)
    )
    recent = recent_q.first()

    # ── Token info (if user_id provided) ──
    token_info = None
    if user_id:
        user_q = await db.execute(select(User).where(User.id == user_id))
        user = user_q.scalar_one_or_none()
        if user:
            token_info = {
                "tokens_remaining": user.tokens_remaining,
                "tokens_reset_at": user.tokens_reset_at.isoformat() if user.tokens_reset_at else None,
                "hours_until_reset": round(user.get_time_until_reset(), 2),
            }

    return {
        "user_id": user_id,
        "total_projects": total_projects,
        "deployed_count": deployed_count,
        "github_exported_count": github_exported_count,
        "total_files": total_files,
        "total_contracts": total_contracts,
        "build_status_breakdown": status_breakdown,
        "token_info": token_info,
        "most_recent_project": {
            "id": recent[0],
            "title": recent[1],
            "created_at": recent[2].isoformat() if recent[2] else None,
            "build_status": recent[3],
        } if recent else None,
    }


# ──────────────────────────────────────────────────
# GET /user/projects
# Enhanced project listing with summaries
# ──────────────────────────────────────────────────

@router.get("/projects")
async def get_user_projects_enhanced(
    user_id: Optional[int] = Query(default=None, description="User ID (injected by user-api wrapper)"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    sort: str = Query(default="newest", description="Sort: newest|oldest|title"),
    status: Optional[str] = Query(default=None, description="Filter by build_status"),
    db: AsyncSession = Depends(get_db),
):
    """
    Enhanced project listing with per-project summaries.

    Each project includes file count, message count, deployment links,
    and build status — everything the frontend needs for a project card.
    """
    chat_filter = Chat.user_id == user_id if user_id else True

    query = select(Chat).where(chat_filter)

    if status:
        query = query.where(Chat.build_status == status)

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

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    chats = result.scalars().all()

    # Batch fetch file counts and message counts
    project_ids = [c.id for c in chats]

    # File counts per project
    file_counts = {}
    if project_ids:
        fc_q = await db.execute(
            select(ProjectFile.project_id, func.count(ProjectFile.id))
            .where(ProjectFile.project_id.in_(project_ids))
            .group_by(ProjectFile.project_id)
        )
        file_counts = dict(fc_q.all())

    # Message counts per project
    msg_counts = {}
    if project_ids:
        mc_q = await db.execute(
            select(Message.chat_id, func.count(Message.id))
            .where(Message.chat_id.in_(project_ids))
            .group_by(Message.chat_id)
        )
        msg_counts = dict(mc_q.all())

    # Contract counts per project
    contract_counts = {}
    if project_ids:
        cc_q = await db.execute(
            select(Contract.chat_id, func.count(Contract.id))
            .where(Contract.chat_id.in_(project_ids))
            .group_by(Contract.chat_id)
        )
        contract_counts = dict(cc_q.all())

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
                "app_url": c.app_url,
                "vercel_url": c.vercel_url,
                "github_repo_url": c.github_repo_url,
                "file_count": file_counts.get(c.id, 0),
                "message_count": msg_counts.get(c.id, 0),
                "contract_count": contract_counts.get(c.id, 0),
            }
            for c in chats
        ],
    }


# ──────────────────────────────────────────────────
# GET /user/tokens
# Token / credit balance for the user
# ──────────────────────────────────────────────────

@router.get("/tokens")
async def get_user_tokens(
    user_id: int = Query(..., description="User ID (injected by user-api wrapper)"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get the user's token/credit balance and reset timing.

    user-api wrapper should inject the authenticated user_id.
    """
    user_q = await db.execute(select(User).where(User.id == user_id))
    user = user_q.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    can_query = user.can_make_query()

    return {
        "user_id": user_id,
        "email": user.email,
        "tokens_remaining": user.tokens_remaining,
        "tokens_per_day": 10,
        "tokens_reset_at": user.tokens_reset_at.isoformat() if user.tokens_reset_at else None,
        "hours_until_reset": round(user.get_time_until_reset(), 2),
        "can_make_query": can_query,
    }

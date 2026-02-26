"""
Query user information from database
"""
import asyncio
from sqlalchemy import select
from db.base import async_session_maker
from db.models import User, Chat, Message, Contract, ProjectFile
from datetime import datetime
import json


async def get_user_info(email: str):
    """Fetch all information about a user"""
    async with async_session_maker() as session:
        # Get user
        result = await session.execute(
            select(User).where(User.email == email)
        )
        user = result.scalar_one_or_none()
        
        if not user:
            print(f"❌ User not found: {email}")
            return
        
        print("=" * 80)
        print(f"👤 USER INFORMATION")
        print("=" * 80)
        print(f"ID: {user.id}")
        print(f"Email: {user.email}")
        print(f"Name: {user.name}")
        print(f"Created: {user.created_at}")
        print(f"Tokens Remaining: {user.tokens_remaining}")
        print(f"Token Reset At: {user.tokens_reset_at}")
        print(f"Last Query: {user.last_query_at}")
        print()
        
        # Get all chats
        result = await session.execute(
            select(Chat).where(Chat.user_id == user.id).order_by(Chat.created_at.desc())
        )
        chats = result.scalars().all()
        
        print("=" * 80)
        print(f"💬 PROJECTS/CHATS ({len(chats)} total)")
        print("=" * 80)
        
        for i, chat in enumerate(chats, 1):
            print(f"\n[{i}] Project ID: {chat.id}")
            print(f"    Title: {chat.title}")
            print(f"    Created: {chat.created_at}")
            print(f"    Build Status: {chat.build_status or 'N/A'}")
            print(f"    Build Started: {chat.build_started_at or 'N/A'}")
            print(f"    App URL: {chat.app_url or 'N/A'}")
            print(f"    Vercel URL: {chat.vercel_url or 'N/A'}")
            print(f"    Deployment Status: {chat.deployment_status or 'N/A'}")
            print(f"    GitHub Repo: {chat.github_repo_url or 'N/A'}")
            print(f"    Last Build Event: {chat.last_build_event or 'N/A'}")
            
            # Get message count
            msg_result = await session.execute(
                select(Message).where(Message.chat_id == chat.id)
            )
            messages = msg_result.scalars().all()
            print(f"    Messages: {len(messages)}")
            
            # Get contracts
            contract_result = await session.execute(
                select(Contract).where(Contract.chat_id == chat.id)
            )
            contracts = contract_result.scalars().all()
            
            if contracts:
                print(f"    📜 Smart Contracts ({len(contracts)}):")
                for contract in contracts:
                    print(f"       - {contract.contract_name}")
                    print(f"         Address: {contract.contract_address}")
                    print(f"         Network: {contract.network} (Chain ID: {contract.chain_id})")
                    print(f"         Status: {contract.deployment_status}")
                    print(f"         Verified: {'✅' if contract.verified else '❌'}")
                    print(f"         Explorer: {contract.explorer_url or 'N/A'}")
                    print(f"         Job ID: {contract.job_id or 'N/A'}")
                    print(f"         TX Hash: {contract.deploy_tx_hash or 'N/A'}")
            
            # Get project files count
            files_result = await session.execute(
                select(ProjectFile).where(ProjectFile.project_id == chat.id)
            )
            files = files_result.scalars().all()
            if files:
                print(f"    📁 Project Files: {len(files)}")
                total_size = sum(f.size for f in files)
                print(f"       Total Size: {total_size:,} bytes ({total_size/1024:.2f} KB)")
        
        print("\n" + "=" * 80)
        print("SUMMARY")
        print("=" * 80)
        print(f"Total Projects: {len(chats)}")
        
        # Count deployments
        deployed_count = sum(1 for c in chats if c.app_url or c.vercel_url)
        print(f"Deployed Projects: {deployed_count}")
        
        # Count contracts
        all_contracts_result = await session.execute(
            select(Contract).join(Chat).where(Chat.user_id == user.id)
        )
        all_contracts = all_contracts_result.scalars().all()
        print(f"Total Smart Contracts: {len(all_contracts)}")
        verified_count = sum(1 for c in all_contracts if c.verified)
        print(f"Verified Contracts: {verified_count}")
        print("=" * 80)


async def main():
    email = "FGBr@sg.cdf"
    await get_user_info(email)


if __name__ == "__main__":
    asyncio.run(main())

"""
Hook for storing files in database when agent creates them
"""
import asyncio
from typing import Optional, Dict, TYPE_CHECKING, Any
from sqlalchemy.ext.asyncio import AsyncSession
from db.base import get_db
from utils.file_manager import store_project_file
import logging

if TYPE_CHECKING:
    from agent.filesystem_sandbox import FilesystemSandbox

logger = logging.getLogger(__name__)


async def snapshot_and_store_files(
    project_id: str,
    sandbox: Any,  # FilesystemSandbox type
    socket_callback: Optional[callable] = None
) -> Dict[str, int]:
    """
    Snapshot all files from sandbox and store them in database
    Returns: dict with 'stored' and 'failed' counts
    """
    try:
        # Get list of files from sandbox (exclude node_modules, dist, etc.)
        file_list_cmd = "find . -type f -not -path './node_modules/*' -not -path './dist/*' -not -name 'server.log' -not -name '*.log' -not -name '.DS_Store'"
        result = await sandbox.commands.run(
            file_list_cmd,
            cwd=".",
            timeout=30,
        )
        
        if result.exit_code != 0:
            logger.error(f"Failed to list files: {result.stderr}")
            return {"stored": 0, "failed": 0}
        
        file_paths = [p.strip() for p in result.stdout.split("\n") if p.strip()]
        
        # Normalize paths (remove leading ./)
        file_paths = [p[2:] if p.startswith("./") else p for p in file_paths]
        
        logger.info(f"Found {len(file_paths)} files to store")
        
        stored_count = 0
        failed_count = 0
        
        # Get database session
        async for db in get_db():
            for file_path in file_paths:
                try:
                    # Read file content from sandbox
                    content = await sandbox.files.read(file_path)
                    
                    # Store in database
                    await store_project_file(
                        db=db,
                        project_id=project_id,
                        file_path=file_path,
                        content=content,
                        notify_callback=socket_callback
                    )
                    
                    stored_count += 1
                    
                except Exception as e:
                    logger.warning(f"Failed to store file {file_path}: {e}")
                    failed_count += 1
                    continue
            
            break  # Exit after first db session
        
        logger.info(f"Stored {stored_count} files, {failed_count} failed")
        
        # Send summary notification
        if socket_callback:
            await socket_callback({
                "e": "files_stored",
                "stored_count": stored_count,
                "failed_count": failed_count,
                "message": f"📦 Stored {stored_count} files in database"
            })
        
        return {"stored": stored_count, "failed": failed_count}
        
    except Exception as e:
        logger.error(f"Error in snapshot_and_store_files: {e}")
        return {"stored": 0, "failed": 0}


async def store_single_file_from_sandbox(
    project_id: str,
    sandbox: Any,  # DockerSandbox type
    file_path: str,
    socket_callback: Optional[callable] = None
) -> bool:
    """
    Store a single file from Docker sandbox to database
    Returns: True if successful, False otherwise
    """
    try:
        # Read file content from sandbox
        content = await sandbox.files.read(file_path)
        
        # Store in database
        async for db in get_db():
            await store_project_file(
                db=db,
                project_id=project_id,
                file_path=file_path,
                content=content,
                notify_callback=socket_callback
            )
            break
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to store single file {file_path}: {e}")
        return False

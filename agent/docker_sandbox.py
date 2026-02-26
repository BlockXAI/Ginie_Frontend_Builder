"""Docker-based sandbox - replaces E2B"""
import docker
import asyncio
import os
import tempfile
from typing import Dict
import logging

logger = logging.getLogger(__name__)

class CommandResult:
    def __init__(self, stdout="", stderr="", exit_code=0):
        self.stdout = stdout
        self.stderr = stderr
        self.exit_code = exit_code

class Commands:
    def __init__(self, container):
        self.container = container
    
    async def run(self, command: str, timeout=30, cwd="/workspace"):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._run_sync, command, cwd)
    
    def _run_sync(self, command, cwd):
        try:
            result = self.container.exec_run(f"bash -c 'cd {cwd} && {command}'", demux=True)
            stdout_bytes, stderr_bytes = result.output
            return CommandResult(
                stdout=stdout_bytes.decode('utf-8') if stdout_bytes else "",
                stderr=stderr_bytes.decode('utf-8') if stderr_bytes else "",
                exit_code=result.exit_code
            )
        except Exception as e:
            return CommandResult(stderr=str(e), exit_code=1)

class Files:
    def __init__(self, container, volume_path):
        self.container = container
        self.volume_path = volume_path
    
    async def write(self, path: str, content: str):
        if path.startswith('/workspace/'):
            path = path[11:]
        full_path = os.path.join(self.volume_path, path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, 'w') as f:
            f.write(content)
    
    async def read(self, path: str):
        if path.startswith('/workspace/'):
            path = path[11:]
        with open(os.path.join(self.volume_path, path)) as f:
            return f.read()

class DockerSandbox:
    def __init__(self, container, volume_path, project_id):
        self.container = container
        self.volume_path = volume_path
        self.project_id = project_id
        self.commands = Commands(container)
        self.files = Files(container, volume_path)
    
    async def set_timeout(self, seconds):
        pass
    
    async def kill(self):
        try:
            self.container.stop(timeout=10)
            self.container.remove()
        except:
            pass

class DockerSandboxManager:
    def __init__(self):
        self._client = None
        self.sandboxes: Dict[str, DockerSandbox] = {}
        self.volume_base = os.path.join(tempfile.gettempdir(), 'webbuilder-volumes')
        os.makedirs(self.volume_base, exist_ok=True)
    
    @property
    def client(self):
        """Lazy initialize Docker client"""
        if self._client is None:
            try:
                self._client = docker.from_env()
            except Exception as e:
                raise RuntimeError(
                    "Docker is not available. Please ensure Docker is installed and running. "
                    f"Error: {e}"
                )
        return self._client
    
    async def create_sandbox(self, project_id: str):
        volume_path = os.path.join(self.volume_base, project_id)
        os.makedirs(volume_path, exist_ok=True)
        
        container = self.client.containers.run(
            'node:20-slim',
            command='tail -f /dev/null',
            volumes={volume_path: {'bind': '/workspace', 'mode': 'rw'}},
            detach=True,
            name=f'webbuilder-{project_id}'
        )
        
        sandbox = DockerSandbox(container, volume_path, project_id)
        self.sandboxes[project_id] = sandbox
        return sandbox
    
    async def get_or_create(self, project_id: str):
        if project_id in self.sandboxes:
            return self.sandboxes[project_id]
        return await self.create_sandbox(project_id)

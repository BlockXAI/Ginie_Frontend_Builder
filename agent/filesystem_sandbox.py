"""
Filesystem-based Sandbox Manager
==================================
Similar to the Hardhat cloud sandbox architecture:
- Each project gets an isolated directory in /tmp/webbuilder-projects/
- Runs npm/vite commands with subprocess (no Docker needed)
- Works on Railway and any cloud platform
- Cleanup after timeout or completion
"""

import os
import shutil
import subprocess
import tempfile
import asyncio
import logging
from typing import Dict, Optional, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class CommandResult:
    exit_code: int
    stdout: str
    stderr: str


class Commands:
    def __init__(self, sandbox_dir: str):
        self.sandbox_dir = sandbox_dir

    async def run(self, command: str, cwd: Optional[str] = None, timeout: int = 300) -> CommandResult:
        """Run a shell command in the sandbox directory"""
        working_dir = os.path.join(self.sandbox_dir, cwd) if cwd else self.sandbox_dir

        try:
            process = await asyncio.create_subprocess_shell(
                command,
                cwd=working_dir,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={**os.environ}
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=timeout
            )

            return CommandResult(
                exit_code=process.returncode or 0,
                stdout=stdout.decode('utf-8', errors='ignore'),
                stderr=stderr.decode('utf-8', errors='ignore')
            )
        except asyncio.TimeoutError:
            if process:
                process.kill()
            return CommandResult(
                exit_code=124,
                stdout="",
                stderr=f"Command timed out after {timeout} seconds"
            )
        except Exception as e:
            logger.error(f"Command execution error: {e}")
            return CommandResult(
                exit_code=1,
                stdout="",
                stderr=str(e)
            )


class Files:
    def __init__(self, sandbox_dir: str):
        self.sandbox_dir = sandbox_dir

    async def write(self, path: str, content: str) -> None:
        """Write content to a file in the sandbox"""
        full_path = os.path.join(self.sandbox_dir, path.lstrip('/'))
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)

    async def read(self, path: str) -> str:
        """Read content from a file in the sandbox"""
        full_path = os.path.join(self.sandbox_dir, path.lstrip('/'))

        if not os.path.exists(full_path):
            raise FileNotFoundError(f"File not found: {path}")

        with open(full_path, 'r', encoding='utf-8') as f:
            return f.read()

    async def list(self, path: str = ".") -> List[str]:
        """List files in a directory"""
        full_path = os.path.join(self.sandbox_dir, path.lstrip('/'))

        if not os.path.exists(full_path):
            return []

        return os.listdir(full_path)

    async def remove(self, path: str) -> None:
        """Remove a file from the sandbox"""
        full_path = os.path.join(self.sandbox_dir, path.lstrip('/'))

        if os.path.exists(full_path):
            os.remove(full_path)
        else:
            raise FileNotFoundError(f"File not found: {path}")

    async def write_files(self, file_objects: List[dict]) -> None:
        """
        Write multiple files at once.

        Args:
            file_objects: List of dicts with 'path' and 'data' keys
        """
        for file_obj in file_objects:
            path = file_obj.get('path')
            data = file_obj.get('data', '')
            if path:
                await self.write(path, data)


class FilesystemSandbox:
    """
    A lightweight sandbox using filesystem directories instead of Docker containers.
    Similar to how the Hardhat cloud sandbox works.
    """

    def __init__(self, sandbox_dir: str, project_id: str):
        self.sandbox_dir = sandbox_dir
        self.project_id = project_id
        self.commands = Commands(sandbox_dir)
        self.files = Files(sandbox_dir)
        self._dev_server_process: Optional[asyncio.subprocess.Process] = None
        self._dev_server_port: Optional[int] = None

    def get_host(self, port: int = 5173) -> str:
        """
        Return the host URL for the sandbox.
        For filesystem sandboxes, this is just localhost since we're not using Docker.
        This method exists for compatibility with the DockerSandbox interface.
        """
        return f"localhost:{port}"

    async def start_dev_server(self, preferred_port: int = 5173, max_tries: int = 10) -> int:
        """Start Vite dev server for the sandbox (best-effort) and return the port."""

        if self._dev_server_process and self._dev_server_process.returncode is None:
            return self._dev_server_port or preferred_port

        last_error: Optional[str] = None
        for i in range(max_tries):
            port = preferred_port + i
            try:
                process = await asyncio.create_subprocess_shell(
                    f"npm run dev -- --host 0.0.0.0 --port {port} --strictPort > devserver.log 2>&1",
                    cwd=self.sandbox_dir,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    env={**os.environ},
                )

                await asyncio.sleep(0.5)
                if process.returncode is not None:
                    stdout, stderr = await process.communicate()
                    last_error = (stderr or stdout).decode("utf-8", errors="ignore")
                    if not (last_error or "").strip():
                        try:
                            with open(os.path.join(self.sandbox_dir, "devserver.log"), "r") as f:
                                last_error = f.read()[-2000:]
                        except Exception:
                            pass
                    continue

                self._dev_server_process = process
                self._dev_server_port = port
                logger.info(f"Started Vite dev server for {self.project_id} on port {port}")
                return port
            except Exception as e:
                last_error = str(e)

        raise RuntimeError(f"Failed to start dev server. Last error: {last_error}")

    async def cleanup(self):
        """Clean up sandbox directory"""
        try:
            # Kill dev server if running
            if self._dev_server_process:
                self._dev_server_process.kill()
                await self._dev_server_process.wait()
                self._dev_server_process = None
                self._dev_server_port = None

            # Remove directory
            if os.path.exists(self.sandbox_dir):
                shutil.rmtree(self.sandbox_dir)
                logger.info(f"Cleaned up sandbox: {self.sandbox_dir}")
        except Exception as e:
            logger.error(f"Error cleaning up sandbox: {e}")


class FilesystemSandboxManager:
    """
    Manages filesystem-based sandboxes for React projects.
    No Docker required - works on any platform including Railway!
    """

    def __init__(self):
        self.sandboxes: Dict[str, FilesystemSandbox] = {}
        # Use /tmp for ephemeral storage (Railway automatically cleans this up)
        self.base_dir = os.path.join(tempfile.gettempdir(), 'webbuilder-projects')
        os.makedirs(self.base_dir, exist_ok=True)
        logger.info(f"FilesystemSandboxManager initialized at {self.base_dir}")

    async def create_sandbox(self, project_id: str) -> FilesystemSandbox:
        """Create a new isolated sandbox directory for a project"""
        sandbox_dir = os.path.join(self.base_dir, project_id)

        # Clean up if exists
        if os.path.exists(sandbox_dir):
            shutil.rmtree(sandbox_dir)

        os.makedirs(sandbox_dir, exist_ok=True)

        # Initialize React project structure
        await self._initialize_react_structure(sandbox_dir)

        sandbox = FilesystemSandbox(sandbox_dir, project_id)
        self.sandboxes[project_id] = sandbox

        logger.info(f"Created sandbox for project {project_id} at {sandbox_dir}")
        return sandbox

    async def _initialize_react_structure(self, sandbox_dir: str):
        """Initialize basic React + Vite project structure"""
        # Create directories
        src_dir = os.path.join(sandbox_dir, 'src')
        os.makedirs(src_dir, exist_ok=True)

        # package.json - includes Tailwind CSS from the start
        package_json = {
            "name": "webbuilder-app",
            "private": True,
            "version": "0.0.0",
            "type": "module",
            "scripts": {
                "dev": "vite --host 0.0.0.0 --port 5173",
                "build": "vite build",
                "preview": "vite preview"
            },
            "dependencies": {
                "react": "^18.2.0",
                "react-dom": "^18.2.0",
                "wagmi": "^2.9.0",
                "viem": "^2.9.0",
                "@tanstack/react-query": "^5.0.0"
            },
            "devDependencies": {
                "@types/react": "^18.2.66",
                "@types/react-dom": "^18.2.22",
                "@vitejs/plugin-react": "^4.2.1",
                "vite": "^5.2.0",
                "tailwindcss": "^3.4.0",
                "postcss": "^8.4.35",
                "autoprefixer": "^10.4.17"
            }
        }

        with open(os.path.join(sandbox_dir, 'package.json'), 'w') as f:
            import json
            json.dump(package_json, f, indent=2)

        # vite.config.js
        vite_config = """import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
  },
})
"""
        with open(os.path.join(sandbox_dir, 'vite.config.js'), 'w') as f:
            f.write(vite_config)

        # index.html
        index_html = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>WebBuilder App</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
"""
        with open(os.path.join(sandbox_dir, 'index.html'), 'w') as f:
            f.write(index_html)

        # src/main.jsx - MUST import index.css here so Tailwind always loads
        main_jsx = """import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
"""
        with open(os.path.join(src_dir, 'main.jsx'), 'w') as f:
            f.write(main_jsx)

        # src/App.jsx (placeholder)
        app_jsx = """import React from 'react'
import './index.css'

function App() {
  return (
    <div className="min-h-screen bg-gray-900 text-white flex items-center justify-center">
      <div className="text-center">
        <h1 className="text-4xl font-bold mb-4">WebBuilder App</h1>
        <p className="text-gray-400">Generating your application...</p>
      </div>
    </div>
  )
}

export default App
"""
        with open(os.path.join(src_dir, 'App.jsx'), 'w') as f:
            f.write(app_jsx)

        # src/index.css with Tailwind directives (v3 syntax - stable)
        index_css = """@tailwind base;
@tailwind components;
@tailwind utilities;
"""
        with open(os.path.join(src_dir, 'index.css'), 'w') as f:
            f.write(index_css)

        # tailwind.config.js
        tailwind_config = """/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}
"""
        with open(os.path.join(sandbox_dir, 'tailwind.config.js'), 'w') as f:
            f.write(tailwind_config)

        # postcss.config.js
        postcss_config = """export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
}
"""
        with open(os.path.join(sandbox_dir, 'postcss.config.js'), 'w') as f:
            f.write(postcss_config)

        # Create config directory for wagmi
        config_dir = os.path.join(src_dir, 'config')
        os.makedirs(config_dir, exist_ok=True)

        # src/config/wagmi.js - Pre-configured for Avalanche Fuji
        # NOTE: avalancheFuji must be imported from viem/chains, NOT wagmi/chains
        wagmi_config = """import { http, createConfig } from 'wagmi';
import { avalancheFuji } from 'viem/chains';
import { injected } from 'wagmi/connectors';

// Avalanche Fuji Testnet configuration
export const config = createConfig({
  chains: [avalancheFuji],
  connectors: [injected()],
  transports: {
    [avalancheFuji.id]: http(),
  },
});

// Export chain for use in components
export const CHAIN = avalancheFuji;
export const CHAIN_ID = avalancheFuji.id;
"""
        with open(os.path.join(config_dir, 'wagmi.js'), 'w') as f:
            f.write(wagmi_config)

        # src/lib/constants.js - Contract and chain constants
        lib_dir = os.path.join(src_dir, 'lib')
        os.makedirs(lib_dir, exist_ok=True)

        constants_js = """// Chain configuration - Avalanche Fuji Testnet
export const CHAIN_ID = 43113;
export const CHAIN_NAME = 'Avalanche Fuji';
export const BLOCK_EXPLORER = 'https://testnet.snowtrace.io';
export const RPC_URL = 'https://api.avax-test.network/ext/bc/C/rpc';

// Contract address - will be set after deployment
export const CONTRACT_ADDRESS = '0x0000000000000000000000000000000000000000';

// Contract ABI - will be populated after deployment
export const CONTRACT_ABI = [];
"""
        with open(os.path.join(lib_dir, 'constants.js'), 'w') as f:
            f.write(constants_js)

    async def get_or_create(self, project_id: str) -> FilesystemSandbox:
        """Get existing sandbox or create new one"""
        if project_id in self.sandboxes:
            return self.sandboxes[project_id]
        return await self.create_sandbox(project_id)

    async def cleanup_sandbox(self, project_id: str):
        """Clean up a specific sandbox"""
        if project_id in self.sandboxes:
            await self.sandboxes[project_id].cleanup()
            del self.sandboxes[project_id]

    async def cleanup_all(self):
        """Clean up all sandboxes"""
        for sandbox in list(self.sandboxes.values()):
            await sandbox.cleanup()
        self.sandboxes.clear()

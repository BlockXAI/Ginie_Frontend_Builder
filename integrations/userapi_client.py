"""
UserAPI Client - Routes smart contract operations through user-api service endpoints
instead of calling the EVI pipeline directly.

This is a drop-in replacement for EVIClient used by DAppOrchestrator.
Auth: Bearer USERAPI_SERVICE_SECRET + X-User-Id header.
"""
import asyncio
import json
import os
import logging
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)

# Defaults
USERAPI_BASE_URL = os.getenv("USERAPI_BASE_URL", "http://localhost:8080")
USERAPI_SERVICE_SECRET = os.getenv("USERAPI_SERVICE_SECRET", "")
DEFAULT_NETWORK = "avalanche-fuji"
DEFAULT_MAX_ITERS = 5


@dataclass
class LogEntry:
    index: int
    timestamp: float
    level: str
    message: str
    raw: dict = None


class UserAPIClient:
    """
    Client that routes EVI pipeline calls through user-api /u/service/* endpoints.
    Same interface as EVIClient so DAppOrchestrator can swap with minimal changes.
    """

    def __init__(
        self,
        base_url: str = None,
        service_secret: str = None,
        user_id: str = None,
        network: str = None,
        max_iters: int = None,
        timeout: float = 300.0
    ):
        self.base_url = (base_url or USERAPI_BASE_URL).rstrip("/")
        self.service_secret = service_secret or USERAPI_SERVICE_SECRET
        self.user_id = user_id  # Set per-request by orchestrator
        self.network = network or DEFAULT_NETWORK
        self.max_iters = max_iters or DEFAULT_MAX_ITERS
        self.client = httpx.AsyncClient(timeout=timeout)

    def set_user_id(self, user_id: str):
        """Set the user ID for service-to-service calls (called by orchestrator)."""
        self.user_id = user_id

    def _auth_headers(self) -> Dict[str, str]:
        """Build auth headers for service-to-service calls."""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.service_secret}",
        }
        if self.user_id:
            headers["X-User-Id"] = str(self.user_id)
        return headers

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    # =========================================================================
    # HTTP Helper with retry
    # =========================================================================

    async def _request(
        self,
        method: str,
        endpoint: str,
        params: Dict[str, Any] = None,
        json_body: Dict[str, Any] = None,
        retries: int = 3,
        retry_delay: float = 2.0
    ) -> Dict[str, Any]:
        """Make HTTP request to user-api service endpoints with retry."""
        url = f"{self.base_url}{endpoint}"
        last_error = None

        for attempt in range(retries):
            try:
                response = await self.client.request(
                    method=method,
                    url=url,
                    params=params,
                    json=json_body,
                    headers=self._auth_headers()
                )

                text = response.text
                try:
                    result = json.loads(text)
                except json.JSONDecodeError:
                    result = {"raw": text}

                if not response.is_success:
                    error_msg = f"HTTP {response.status_code}: {text[:500]}"
                    logger.warning(f"UserAPI request failed: {error_msg}")
                    if attempt < retries - 1:
                        await asyncio.sleep(retry_delay * (attempt + 1))
                        continue
                    raise Exception(error_msg)

                return result

            except httpx.RequestError as e:
                last_error = e
                logger.warning(f"UserAPI request error (attempt {attempt + 1}/{retries}): {e}")
                if attempt < retries - 1:
                    await asyncio.sleep(retry_delay * (attempt + 1))
                    continue
                raise

        raise last_error or Exception("Request failed after retries")

    # =========================================================================
    # AI Pipeline Endpoints (via user-api /u/service/*)
    # =========================================================================

    async def start_pipeline(
        self,
        prompt: str,
        network: str = None,
        max_iters: int = None,
        contract_name: str = None,
        filename: str = None,
        constructor_args: List[str] = None,
        strict_args: bool = True,
        context: str = None
    ) -> Dict[str, Any]:
        """
        Start the AI pipeline via user-api service endpoint.
        POST /u/service/ai/pipeline
        """
        payload = {
            "prompt": prompt,
            "network": network or self.network,
            "maxIters": max_iters or self.max_iters,
            "constructorArgs": constructor_args or [],
            "strictArgs": strict_args,
            "context": context or ""
        }
        if contract_name:
            payload["contractName"] = contract_name
        if filename:
            payload["filename"] = filename

        return await self._request("POST", "/u/service/ai/pipeline", json_body=payload)

    # =========================================================================
    # Job Management (via user-api /u/service/*)
    # =========================================================================

    async def get_job_status(
        self,
        job_id: str,
        verbose: bool = False
    ) -> Dict[str, Any]:
        """
        Get job status via user-api.
        GET /u/service/job/:id/status
        """
        params = {"verbose": "1" if verbose else "0"}
        return await self._request("GET", f"/u/service/job/{job_id}/status", params=params)

    async def get_job_detail(self, job_id: str) -> Dict[str, Any]:
        """
        Get job detail via user-api.
        GET /u/service/job/:id
        """
        return await self._request("GET", f"/u/service/job/{job_id}")

    async def wait_for_job_completion(
        self,
        job_id: str,
        poll_interval: float = 3.0,
        timeout: float = 300.0,
        on_status: Callable[[Dict[str, Any]], None] = None
    ) -> Dict[str, Any]:
        """
        Poll job until completion or timeout.
        Same logic as EVIClient.wait_for_job_completion.
        """
        start_time = asyncio.get_event_loop().time()

        while True:
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > timeout:
                raise TimeoutError(f"Job {job_id} did not complete within {timeout}s")

            try:
                status = await self.get_job_status(job_id, verbose=True)
            except Exception as e:
                logger.warning(f"Status poll failed: {e}, retrying...")
                await asyncio.sleep(poll_interval)
                continue

            if on_status:
                on_status(status)

            state = status.get("data", {}).get("state", "pending")
            if state in ["completed", "failed"]:
                return status

            await asyncio.sleep(poll_interval)

    # =========================================================================
    # Artifacts (via user-api /u/service/*)
    # =========================================================================

    async def download_artifacts(
        self,
        job_id: str,
        include: str = "all"
    ) -> Dict[str, Any]:
        """
        Download job artifacts via user-api.
        GET /u/service/artifacts?jobId=X&include=all
        """
        params = {"jobId": job_id, "include": include}
        return await self._request("GET", "/u/service/artifacts", params=params)

    async def get_contract_abi(self, job_id: str) -> Dict[str, Any]:
        """GET /u/service/artifacts/abis?jobId=X"""
        return await self._request("GET", "/u/service/artifacts/abis", params={"jobId": job_id})

    async def get_contract_source(self, job_id: str) -> Dict[str, Any]:
        """GET /u/service/artifacts/sources?jobId=X"""
        return await self._request("GET", "/u/service/artifacts/sources", params={"jobId": job_id})

    # =========================================================================
    # Verification (via user-api /u/service/*)
    # =========================================================================

    async def verify_by_job(
        self,
        job_id: str,
        network: str = None,
        fully_qualified_name: str = None
    ) -> Dict[str, Any]:
        """
        Verify contract via user-api.
        POST /u/service/verify/byJob
        """
        payload = {"jobId": job_id}
        if network:
            payload["network"] = network
        if fully_qualified_name:
            payload["fullyQualifiedName"] = fully_qualified_name

        return await self._request("POST", "/u/service/verify/byJob", json_body=payload)

    # =========================================================================
    # Audit & Compliance (via user-api /u/service/*)
    # =========================================================================

    async def audit_by_job(
        self,
        job_id: str,
        model: str = None,
        policy: str = None
    ) -> Dict[str, Any]:
        """POST /u/service/audit/byJob"""
        payload = {"jobId": job_id}
        if model:
            payload["model"] = model
        if policy:
            payload["policy"] = policy
        return await self._request("POST", "/u/service/audit/byJob", json_body=payload)

    async def compliance_by_job(
        self,
        job_id: str
    ) -> Dict[str, Any]:
        """POST /u/service/compliance/byJob"""
        return await self._request("POST", "/u/service/compliance/byJob", json_body={"jobId": job_id})

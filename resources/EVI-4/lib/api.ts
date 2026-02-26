export type JobState = 'queued' | 'running' | 'failed' | 'completed'

export interface PipelineRequest {
  prompt: string
  network: string
  maxIters?: number
  filename?: string
  constructorArgs?: any[]
  strictArgs?: boolean
  context?: string
  contractName?: string
}

// Enhanced AI Fix (compile/x/deploy) payload per backend documentation
export interface AiFixRequest {
  code: string;
  errors?: string;
  context?: string;
  model?: string;
  network?: string; // e.g., 'basecamp' | 'hardhat'
  filename?: string; // e.g., 'MyToken.sol'
  constructorArgs?: unknown[]; // pass big uints as decimal strings
  contractName?: string; // optional explicit contract to deploy
  strictArgs?: boolean; // enforce strict constructor args handling
  maxIters?: number; // optional cap for fix/compile iterations
}

export interface PipelineResponse {
  ok: boolean
  job: { id: string; state: JobState; progress: number; step: string }
}

export interface JobStatusResponse {
  ok: boolean
  data: {
    id: string
    state: JobState
    progress: number
    step: string
    result?: {
      network: string
      deployer: string
      contract: string
      fqName: string
      address: string
      params: { args: any[] }
    }
  }
}
export interface JobLogsOptions {
  since?: number
  afterIndex?: number
  level?: string
  contains?: string
  limit?: number
  offset?: number
}

export interface LogsResponse {
  ok: boolean
  data: { logs: { level: 'info' | 'warn' | 'error'; msg: string }[] }
}

export interface ArtifactsResponse {
  ok: boolean
  data: {
    sources?: Record<string, string>
    abis?: Record<string, { abi: any[]; bytecode?: string }>
    scripts?: Record<string, string>
  }
}

export interface ERC20DeployRequest {
  name: string
  symbol: string
  initialSupply: string
  owner?: string
  network: string
}

export interface ERC20DeployResponse {
  ok: boolean
  result: {
    network: string
    deployer: string
    contract: string
    address: string
    params: { name: string; symbol: string; initialSupply: string; owner: string }
    explorerUrl?: string
  }
}

// Resolve API base (single source of truth):
// Priority order (first non-empty wins):
// 1) NEXT_PUBLIC_API_BASE_URL
// 2) API_BASE_URL
// 3) NEXT_PUBLIC_API_BASE
// 4) API_BASE
// 5) default production backend
const API_BASE = (() => {
  const candidates = [
    process.env.NEXT_PUBLIC_API_BASE_URL,
    process.env.API_BASE_URL,
    process.env.NEXT_PUBLIC_API_BASE,
    process.env.API_BASE,
  ];
  const first = candidates.find((v) => typeof v === 'string' && v.trim().length);
  if (first) return (first as string).trim();
  // Default to EVI v4 base if no env provided
  return 'https://evi-v4-production.up.railway.app';
})()

function buildUrl(path: string): string {
  const base = API_BASE || ''
  const baseNoSlash = base.replace(/\/$/, '')
  const pathNorm = path.startsWith('/') ? path : `/${path}`
  // If base already ends with '/api' and path begins with '/api/', drop one '/api'
  if (baseNoSlash.endsWith('/api') && pathNorm.startsWith('/api/')) {
    return `${baseNoSlash}${pathNorm.slice(4)}`
  }
  return `${baseNoSlash}${pathNorm}`
}

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  const url = buildUrl(path)
  const method = (init?.method || 'GET').toUpperCase()
  const isGet = method === 'GET'
  const headers: Record<string, string> = { Accept: 'application/json', ...(init?.headers as Record<string, string> | undefined) }
  if (!isGet) {
    headers['Content-Type'] = headers['Content-Type'] || 'application/json'
  }
  const res = await fetch(url, {
    ...init,
    method,
    headers,
  })
  if (!res.ok) {
    let body: any = null
    try { body = await res.json() } catch { /* ignore */ }
    throw new Error(body?.error?.message || res.statusText)
  }
  return res.json() as Promise<T>
}

export const Api = {
  runPipeline(body: PipelineRequest) {
    return http<PipelineResponse>('/api/ai/pipeline', { method: 'POST', body: JSON.stringify(body) })
  },
  enhancePrompt(prompt: string, provider?: 'openai' | 'gemini', model?: string) {
    // Always call our local Next.js route (not the remote API_BASE)
    return fetch('/api/ai/enhance-prompt', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ prompt, provider, model })
    }).then(async (res) => {
      if (!res.ok) {
        let body: any = null; try { body = await res.json(); } catch {}
        throw new Error(body?.error?.message || res.statusText);
      }
      return res.json() as Promise<{ ok: boolean; data?: { prompt?: string } }>
    })
  },
  getJobStatus(jobId: string, opts?: { verbose?: boolean }) {
    const qs = opts?.verbose ? '?verbose=1' : ''
    return http<JobStatusResponse>(`/api/job/${encodeURIComponent(jobId)}/status${qs}`)
  },
  getJobLogs(jobId: string, sinceOrOptions: number | JobLogsOptions = 0) {
    const o: JobLogsOptions = typeof sinceOrOptions === 'number' ? { since: sinceOrOptions } : (sinceOrOptions || {})
    const p = new URLSearchParams()
    if (o.since !== undefined) p.set('since', String(o.since))
    if (o.afterIndex !== undefined) p.set('afterIndex', String(o.afterIndex))
    if (o.level) p.set('level', o.level)
    if (o.contains) p.set('contains', o.contains)
    if (o.limit !== undefined) p.set('limit', String(o.limit))
    if (o.offset !== undefined) p.set('offset', String(o.offset))
    const qs = p.toString() ? `?${p.toString()}` : ''
    return http<LogsResponse>(`/api/job/${encodeURIComponent(jobId)}/logs${qs}`)
  },
  // Live logs via Server-Sent Events (browser only)
  streamJobLogs(jobId: string, params?: { afterIndex?: number; level?: string; contains?: string }) {
    const p = new URLSearchParams()
    if (params?.afterIndex !== undefined) p.set('afterIndex', String(params.afterIndex))
    if (params?.level) p.set('level', params.level)
    if (params?.contains) p.set('contains', params.contains)
    const path = `/api/job/${encodeURIComponent(jobId)}/logs/stream${p.toString() ? `?${p.toString()}` : ''}`
    const url = buildUrl(path)
    if (typeof window !== 'undefined' && typeof (window as any).EventSource !== 'undefined') {
      return new (window as any).EventSource(url)
    }
    return null as any
  },
  getArtifactsAll(jobId: string) {
    const p = new URLSearchParams({ include: 'all', jobId })
    return http<ArtifactsResponse>(`/api/artifacts?${p.toString()}`)
  },
  // Some deployments expect different query param keys
  getArtifactsAllBy(jobId: string, key: 'job' | 'id') {
    const p = new URLSearchParams({ include: 'all' });
    p.set(key, jobId);
    return http<ArtifactsResponse>(`/api/artifacts?${p.toString()}`)
  },
  // Some deployments serve combined artifacts without include=all
  getArtifactsAllNoInclude(jobId: string) {
    const p = new URLSearchParams({ jobId });
    return http<ArtifactsResponse>(`/api/artifacts?${p.toString()}`)
  },
  getArtifactsSources(jobId: string) {
    return http<ArtifactsResponse>(`/api/artifacts/sources?jobId=${encodeURIComponent(jobId)}`)
  },
  getArtifactsAbis(jobId: string) {
    return http<ArtifactsResponse>(`/api/artifacts/abis?jobId=${encodeURIComponent(jobId)}`)
  },
  getArtifactsScripts(jobId: string) {
    return http<ArtifactsResponse>(`/api/artifacts/scripts?jobId=${encodeURIComponent(jobId)}`)
  },
  // Additional v4 artifact endpoints
  getArtifactsCompliance(jobId: string) {
    return http<any>(`/api/artifacts/compliance?jobId=${encodeURIComponent(jobId)}`)
  },
  getArtifactsAudit(jobId: string) {
    return http<any>(`/api/artifacts/audit?jobId=${encodeURIComponent(jobId)}`)
  },
  // Nested under job in some deployments
  getJobArtifacts(jobId: string) {
    return http<ArtifactsResponse>(`/api/job/${encodeURIComponent(jobId)}/artifacts`)
  },
  getJobArtifactsPart(jobId: string, part: 'sources' | 'abis' | 'scripts') {
    return http<ArtifactsResponse>(`/api/job/${encodeURIComponent(jobId)}/${part}`)
  },
  // Verification endpoint (v4)
  verifyByJob(jobId: string, network: string) {
    return http<{ ok: boolean; data?: any }>(
      '/api/verify/byJob',
      { method: 'POST', body: JSON.stringify({ jobId, network }) }
    )
  },
  deployErc20(body: ERC20DeployRequest) {
    return http<ERC20DeployResponse>('/api/deploy/erc20', { method: 'POST', body: JSON.stringify(body) })
  },
  aiGenerate(prompt: string) {
    return http<{ ok: boolean; data?: { code?: string; sources?: Record<string, string> } }>(
      '/api/ai/generate',
      { method: 'POST', body: JSON.stringify({ prompt }) }
    )
  },
  aiFix(code: string, errors: string) {
    return http<{ ok: boolean; data?: { code?: string } }>(
      '/api/ai/fix',
      { method: 'POST', body: JSON.stringify({ code, errors }) }
    )
  },
  // Enhanced endpoint call that passes through the full payload for server-side fix -> compile -> deploy flow
  aiFixEnhanced(body: AiFixRequest) {
    return http<{ ok: boolean; job: { id: string; type: string; state: JobState; progress: number; step: string } }>(
      '/api/ai/fix',
      { method: 'POST', body: JSON.stringify(body) }
    )
  },
  aiCompile(filename: string, code: string) {
    return http<{ ok: boolean; data?: any }>(
      '/api/ai/compile',
      { method: 'POST', body: JSON.stringify({ filename, code }) }
    )
  },
}

export function stepToIndex(step?: string): number {
  const order = ['init', 'generate', 'compile', 'fix', 'deploy', 'complete']
  const idx = step ? order.indexOf(step) : -1
  return idx >= 0 ? idx : 0
}
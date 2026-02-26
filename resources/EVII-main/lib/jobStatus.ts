export type JobStatus = 'generating' | 'compiling' | 'ready' | 'deploying' | 'deployed' | 'failed';

export interface JobData {
  status: JobStatus;
  sourceCode?: string;
  contractAddress?: string;
  updatedAt: string;
  prompt?: string;
}

export const jobStatusMap = new Map<string, JobData>();

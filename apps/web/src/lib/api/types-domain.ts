export type Agent = {
  id: string;
  name: string;
  code: string;
  description?: string | null;
  goal: string;
  role?: string | null;
  department_id?: string | null;
  runtime_id?: string | null;
  status: string;
  current_version?: number;
  risk_level: string;
  skill_ids: string[];
  tool_ids: string[];
  knowledge_space_ids?: string[];
  versions?: Array<{
    id: string;
    version: number;
    status: string;
    system_prompt?: string | null;
    model_id?: string | null;
    config?: Record<string, unknown>;
  }>;
};

export type Skill = {
  id: string;
  name: string;
  code: string;
  description?: string | null;
  risk_level: string;
  status: string;
};

export type Tool = {
  id: string;
  name: string;
  code: string;
  type: string;
  description?: string | null;
  risk_level: string;
  enabled: boolean;
};

export type Task = {
  id: string;
  title: string;
  description?: string | null;
  agent_id?: string | null;
  user_id?: string;
  status: string;
  risk_level?: string | null;
  current_step?: string | null;
  input?: Record<string, unknown> | null;
  output?: Record<string, unknown> | null;
  created_at?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
};

export type Runtime = {
  id: string;
  name: string;
  code: string;
  provider: string;
  endpoint?: string | null;
  capabilities: string[];
  status: string;
  config?: Record<string, unknown>;
  has_api_key?: boolean;
  resource_count?: number;
  created_at?: string | null;
  updated_at?: string | null;
};

export type RuntimeResource = {
  id: string;
  runtime_id: string;
  resource_type: string;
  resource_id: string;
  name: string;
  version?: string | null;
  input_schema: Record<string, unknown>;
  output_schema: Record<string, unknown>;
  status: string;
  metadata?: Record<string, unknown>;
  has_api_key?: boolean;
};

export type RuntimeExecution = {
  id: string;
  runtime_id: string;
  resource_id?: string | null;
  status: string;
  provider?: string | null;
  output?: Record<string, unknown> | null;
  error?: Record<string, unknown> | null;
  provider_ref?: Record<string, unknown>;
  duration_ms?: number | null;
  created_at?: string | null;
};

export type KnowledgeSpace = {
  id: string;
  name: string;
  description?: string | null;
  visibility: string;
  document_count: number;
  created_at?: string | null;
};

export type KnowledgeDocument = {
  id: string;
  knowledge_space_id: string;
  name: string;
  status: string;
  source_type?: string | null;
  source_uri?: string | null;
  mime_type?: string | null;
  size_bytes?: number | null;
  created_at?: string | null;
  updated_at?: string | null;
};

export type KnowledgeSpaceDetail = KnowledgeSpace & {
  documents?: KnowledgeDocument[];
};

export type SearchHit = {
  document_id: string;
  knowledge_space_id: string;
  chunk_id: string;
  content: string;
  score: number;
  method: string;
  document_name?: string | null;
};

export type BusinessObject = {
  id: string;
  object_type: string;
  name?: string | null;
  source_system?: string | null;
  source_id?: string | null;
  data: Record<string, unknown>;
  organization_id?: string | null;
};

export type Integration = {
  id: string;
  name: string;
  type: string;
  provider: string;
  status: string;
  config: Record<string, unknown>;
  last_sync_at?: string | null;
  created_at?: string | null;
};

export type Workflow = {
  id: string;
  name: string;
  code: string;
  description?: string | null;
  trigger_type: string;
  status: string;
};

export type EnterpriseEvent = {
  id: string;
  type: string;
  source: string;
  subject_type?: string | null;
  subject_id?: string | null;
  payload: Record<string, unknown>;
  status: string;
  created_at?: string | null;
};

export type EventSubscription = {
  id: string;
  name: string;
  event_type: string;
  source_filter?: string | null;
  workflow_id?: string | null;
  agent_id?: string | null;
  enabled: boolean;
};

export type ObservabilityMetrics = {
  task_count: number;
  task_success_rate: number;
  approval_pending: number;
  average_latency_ms: number;
  total_tokens: number;
  total_cost: number;
  tool_call_count: number;
  agent_success_rate: number;
};

export type TraceSpan = {
  id: string;
  trace_id: string;
  parent_span_id?: string | null;
  name: string;
  span_type: string;
  status: string;
  duration_ms?: number | null;
  tokens: number;
  cost: number;
  children?: TraceSpan[];
};

export type Trace = {
  id: string;
  root_type: string;
  root_id: string;
  name: string;
  status: string;
  duration_ms?: number | null;
  total_tokens: number;
  total_cost: number;
  spans: TraceSpan[];
};

export type AuditLog = {
  id: string;
  actor_type: string;
  actor_id?: string | null;
  action: string;
  resource_type?: string | null;
  resource_id?: string | null;
  before_data?: Record<string, unknown> | null;
  after_data?: Record<string, unknown> | null;
  metadata?: Record<string, unknown>;
  created_at?: string | null;
};

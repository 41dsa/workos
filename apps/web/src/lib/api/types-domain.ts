export type Agent = {
  id: string;
  name: string;
  code: string;
  description?: string | null;
  goal: string;
  status: string;
  risk_level: string;
  skill_ids: string[];
  tool_ids: string[];
};

export type Task = {
  id: string;
  title: string;
  description?: string | null;
  agent_id?: string | null;
  status: string;
  risk_level?: string | null;
  current_step?: string | null;
  created_at?: string | null;
};

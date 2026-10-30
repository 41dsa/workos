const STATUS_STYLES: Record<string, string> = {
  CREATED: "bg-slate-100 text-muted",
  QUEUED: "bg-blue-50 text-primary",
  RUNNING: "bg-blue-50 text-primary",
  WAITING_APPROVAL: "bg-amber-50 text-warning",
  PAUSED: "bg-slate-100 text-muted",
  RETRYING: "bg-amber-50 text-warning",
  COMPLETED: "bg-emerald-50 text-success",
  FAILED: "bg-red-50 text-danger",
  CANCELLED: "bg-slate-100 text-muted",
  completed: "bg-emerald-50 text-success",
  running: "bg-blue-50 text-primary",
  waiting: "bg-amber-50 text-warning",
  pending: "bg-amber-50 text-warning",
  failed: "bg-red-50 text-danger",
  success: "bg-emerald-50 text-success",
  approved: "bg-emerald-50 text-success",
  rejected: "bg-red-50 text-danger",
  published: "bg-emerald-50 text-success",
  draft: "bg-slate-100 text-muted",
  paused: "bg-amber-50 text-warning",
  connected: "bg-emerald-50 text-success",
  disconnected: "bg-slate-100 text-muted",
};

const STATUS_LABELS: Record<string, string> = {
  CREATED: "已创建",
  QUEUED: "排队中",
  RUNNING: "执行中",
  WAITING_APPROVAL: "待审批",
  PAUSED: "已暂停",
  RETRYING: "重试中",
  COMPLETED: "已完成",
  FAILED: "已失败",
  CANCELLED: "已取消",
  completed: "已完成",
  running: "执行中",
  waiting: "等待中",
  pending: "待处理",
  failed: "失败",
  success: "成功",
  approved: "已批准",
  rejected: "已拒绝",
  published: "已发布",
  draft: "草稿",
  paused: "已暂停",
  queued: "排队中",
  cancelled: "已取消",
  retrying: "重试中",
  approval_rejected: "审批已拒绝",
  connected: "已连接",
  disconnected: "未连接",
  active: "启用",
  inactive: "停用",
  processed: "已处理",
  processing: "处理中",
  received: "已接收",
  R0: "R0 公开",
  R1: "R1 内部查询",
  R2: "R2 内容生成",
  R3: "R3 业务修改",
  R4: "R4 对外发送",
  R5: "R5 高风险",
  // 兼容旧询盘任务里存的 step_id（新任务会直接写中文标题）
  step_1: "查询客户",
  step_2: "查询产品",
  step_3: "查询库存",
  step_4: "查询价格",
  step_5: "生成报价",
  step_6: "创建CRM商机",
  step_7: "发送客户",
};

export function formatStatusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status;
}

export function StatusBadge({ status }: { status: string }) {
  const style = STATUS_STYLES[status] ?? "bg-slate-100 text-muted";
  return (
    <span className={`inline-flex rounded px-2 py-0.5 text-xs font-medium ${style}`}>
      {formatStatusLabel(status)}
    </span>
  );
}

import type {
  ReviewCreatePayload,
  RunCreatePayload,
  RunStatus,
  VerifyCandidate,
  VerifyUsage,
  VerifyVerdict,
} from "@/api/module_verify";

export type TagType = "primary" | "success" | "warning" | "danger" | "info";

/** 运行状态展示元数据；文案走 i18n 词条，避免在逻辑层硬编码 */
export const RUN_STATUS_META: Record<RunStatus, { labelKey: string; type: TagType }> = {
  queued: { labelKey: "verify.status.queued", type: "info" },
  running: { labelKey: "verify.status.running", type: "primary" },
  completed: { labelKey: "verify.status.completed", type: "success" },
  failed: { labelKey: "verify.status.failed", type: "danger" },
};

/** 三档结论展示元数据 */
export const VERDICT_META: Record<VerifyVerdict, { labelKey: string; type: TagType }> = {
  AUTO: { labelKey: "verify.verdict.AUTO", type: "success" },
  MULTI: { labelKey: "verify.verdict.MULTI", type: "warning" },
  UNABLE: { labelKey: "verify.verdict.UNABLE", type: "info" },
};

/** 终态不再轮询 */
export function isTerminalStatus(status: RunStatus): boolean {
  return status === "completed" || status === "failed";
}

export function statusMeta(status: string): { labelKey: string; type: TagType } {
  return (
    RUN_STATUS_META[status as RunStatus] ?? { labelKey: "verify.status.unknown", type: "info" }
  );
}

export function verdictMeta(verdict: string): { labelKey: string; type: TagType } {
  return (
    VERDICT_META[verdict as VerifyVerdict] ?? { labelKey: "verify.verdict.unknown", type: "info" }
  );
}

/** ISO 17442：20 位大写字母数字与 MOD 97-10 校验位 */
export function isValidLei(value: string): boolean {
  if (!/^[A-Z0-9]{18}[0-9]{2}$/.test(value)) return false;
  const digits = [...value]
    .map((char) => (char >= "A" && char <= "Z" ? String(char.charCodeAt(0) - 55) : char))
    .join("");
  return BigInt(digits) % 97n === 1n;
}

export function formatScore(value: number | null | undefined): string {
  return value == null ? "—" : value.toFixed(4);
}

export function formatElapsed(ms: number | null | undefined): string {
  if (!ms) return "—";
  return ms >= 1000 ? `${(ms / 1000).toFixed(2)} s` : `${ms} ms`;
}

/** 未知用量不显示为零费用 */
export function formatCost(usage: Pick<VerifyUsage, "cost_usd" | "unknown">): string {
  if (usage.unknown || usage.cost_usd == null) return "—";
  return `$${usage.cost_usd}`;
}

export function formatTokens(usage: Pick<VerifyUsage, "total_tokens" | "unknown">): string {
  if (usage.unknown || usage.total_tokens == null) return "—";
  return String(usage.total_tokens);
}

/** 候选按分数降序，最多展示前若干条 */
export function topCandidates(candidates: VerifyCandidate[], limit = 5): VerifyCandidate[] {
  return [...candidates].sort((left, right) => right.score - left.score).slice(0, limit);
}

export interface RunDraft {
  sampleId: string;
  name: string;
  country: string;
  lei: string;
}

/** 前端仅做基础校验，最终以服务端严格校验为准 */
export function validateRunDraft(draft: RunDraft): string[] {
  const errors: string[] = [];
  const sampleId = draft.sampleId.trim();
  const hasCustom =
    draft.name.trim().length > 0 || draft.country.trim().length > 0 || draft.lei.trim().length > 0;
  if (sampleId && hasCustom) {
    errors.push("mixedInput");
    return errors;
  }
  if (sampleId) return errors;
  if (!draft.name.trim()) errors.push("nameRequired");
  else if (draft.name.length > 255) errors.push("nameTooLong");
  if (draft.country.length > 64) errors.push("countryTooLong");
  if (draft.lei.trim() && !isValidLei(draft.lei.trim())) errors.push("leiInvalid");
  return errors;
}

/** 构造严格 JSON 载荷：样例与自定义输入互斥，且不发送多余字段 */
export function buildRunPayload(draft: RunDraft): RunCreatePayload | null {
  if (validateRunDraft(draft).length > 0) return null;
  const sampleId = draft.sampleId.trim();
  if (sampleId) return { sample_id: sampleId };
  const payload: { name: string; country?: string; lei?: string } = { name: draft.name };
  if (draft.country.trim()) payload.country = draft.country.trim();
  if (draft.lei.trim()) payload.lei = draft.lei.trim();
  return payload;
}

export interface ReviewDraft {
  verdict: VerifyVerdict | "";
  reason: string;
  evidenceRef: string;
  lei: string;
  expectedRevision: number;
}

export function validateReviewDraft(draft: ReviewDraft): string[] {
  const errors: string[] = [];
  if (!draft.verdict) errors.push("verdictRequired");
  if (!draft.reason.trim()) errors.push("reasonRequired");
  else if (draft.reason.length > 255) errors.push("reasonTooLong");
  if (!draft.evidenceRef.trim()) errors.push("evidenceRequired");
  else if (draft.evidenceRef.length > 255) errors.push("evidenceTooLong");
  const lei = draft.lei.trim();
  if (draft.verdict === "AUTO" && !lei) errors.push("leiRequiredForAuto");
  if (lei && !isValidLei(lei)) errors.push("leiInvalid");
  return errors;
}

export function buildReviewPayload(draft: ReviewDraft): ReviewCreatePayload | null {
  if (validateReviewDraft(draft).length > 0 || !draft.verdict) return null;
  const payload: ReviewCreatePayload = {
    verdict: draft.verdict,
    reason: draft.reason.trim(),
    evidence_refs: [draft.evidenceRef.trim()],
    expected_revision: draft.expectedRevision,
  };
  if (draft.lei.trim()) payload.lei = draft.lei.trim();
  return payload;
}

import { describe, expect, it } from "vitest";

import type { VerifyCandidate } from "@/api/module_verify";
import {
  buildReviewPayload,
  buildRunPayload,
  formatCost,
  formatElapsed,
  formatScore,
  formatTokens,
  isTerminalStatus,
  isValidLei,
  statusMeta,
  topCandidates,
  validateReviewDraft,
  validateRunDraft,
  verdictMeta,
} from "@/views/module_verify/list/verify-view";

/** 按 ISO 17442 计算校验位，构造必定有效的 LEI */
function makeLei(prefix18: string): string {
  const digits =
    [...prefix18]
      .map((char) => (char >= "A" && char <= "Z" ? String(char.charCodeAt(0) - 55) : char))
      .join("") + "00";
  const check = 98 - Number(BigInt(digits) % 97n);
  return `${prefix18}${String(check).padStart(2, "0")}`;
}

const VALID_LEI = makeLei("TESTLEI00000000000");

const candidate = (score: number, lei: string): VerifyCandidate => ({
  lei,
  name: `name-${lei}`,
  jurisdiction: "US",
  source: "semantic",
  status: "ACTIVE",
  verified: true,
  score,
});

describe("状态与结论元数据", () => {
  it("命中已定义状态", () => {
    expect(statusMeta("running")).toEqual({ labelKey: "verify.status.running", type: "primary" });
    expect(verdictMeta("AUTO")).toEqual({ labelKey: "verify.verdict.AUTO", type: "success" });
  });

  it("未知值回退而不是抛错", () => {
    expect(statusMeta("unknown").labelKey).toBe("verify.status.unknown");
    expect(verdictMeta("weird").labelKey).toBe("verify.verdict.unknown");
  });

  it("仅 completed 与 failed 为终态", () => {
    expect(isTerminalStatus("queued")).toBe(false);
    expect(isTerminalStatus("running")).toBe(false);
    expect(isTerminalStatus("completed")).toBe(true);
    expect(isTerminalStatus("failed")).toBe(true);
  });
});

describe("LEI 校验", () => {
  it("接受有效 LEI", () => {
    expect(isValidLei(VALID_LEI)).toBe(true);
  });

  it("拒绝长度、字符集与校验位错误", () => {
    expect(isValidLei("")).toBe(false);
    expect(isValidLei(VALID_LEI.slice(0, 19))).toBe(false);
    expect(isValidLei(VALID_LEI.toLowerCase())).toBe(false);
    expect(isValidLei(`${VALID_LEI.slice(0, 18)}00`)).toBe(false);
  });
});

describe("展示格式化", () => {
  it("分数缺失显示占位符", () => {
    expect(formatScore(null)).toBe("—");
    expect(formatScore(0.87654)).toBe("0.8765");
  });

  it("耗时按量级显示", () => {
    expect(formatElapsed(0)).toBe("—");
    expect(formatElapsed(850)).toBe("850 ms");
    expect(formatElapsed(2500)).toBe("2.50 s");
  });

  it("未知用量不显示为零费用", () => {
    expect(formatCost({ cost_usd: null, unknown: true })).toBe("—");
    expect(formatTokens({ total_tokens: null, unknown: true })).toBe("—");
    expect(formatCost({ cost_usd: "0.0012", unknown: false })).toBe("$0.0012");
    expect(formatTokens({ total_tokens: 1234, unknown: false })).toBe("1234");
  });

  it("候选按分数降序并截断", () => {
    const result = topCandidates(
      [candidate(0.4, "A"), candidate(0.9, "B"), candidate(0.6, "C")],
      2
    );
    expect(result.map((item) => item.lei)).toEqual(["B", "C"]);
  });
});

describe("运行输入校验与载荷", () => {
  it("样例与自定义输入同时出现被拒绝", () => {
    const draft = { sampleId: "auto-basic", name: "ACME", country: "", lei: "" };
    expect(validateRunDraft(draft)).toEqual(["mixedInput"]);
    expect(buildRunPayload(draft)).toBeNull();
  });

  it("样例只发送 sample_id", () => {
    expect(buildRunPayload({ sampleId: "auto-basic", name: "", country: "", lei: "" })).toEqual({
      sample_id: "auto-basic",
    });
  });

  it("自定义输入要求名称且不发送空可选字段", () => {
    expect(validateRunDraft({ sampleId: "", name: "  ", country: "", lei: "" })).toEqual([
      "nameRequired",
    ]);
    expect(buildRunPayload({ sampleId: "", name: "ACME CORP", country: "", lei: "" })).toEqual({
      name: "ACME CORP",
    });
  });

  it("自定义输入保留可选辖区与 LEI", () => {
    expect(
      buildRunPayload({ sampleId: "", name: "ACME CORP", country: "US", lei: VALID_LEI })
    ).toEqual({ name: "ACME CORP", country: "US", lei: VALID_LEI });
  });

  it("长度与 LEI 格式错误被拦截", () => {
    expect(validateRunDraft({ sampleId: "", name: "a".repeat(256), country: "", lei: "" })).toEqual(
      ["nameTooLong"]
    );
    expect(
      validateRunDraft({ sampleId: "", name: "ACME", country: "c".repeat(65), lei: "" })
    ).toEqual(["countryTooLong"]);
    expect(validateRunDraft({ sampleId: "", name: "ACME", country: "", lei: "NOTALEI" })).toEqual([
      "leiInvalid",
    ]);
  });
});

describe("人工改判校验与载荷", () => {
  const base = {
    verdict: "MULTI" as const,
    reason: "人工复核确认",
    evidenceRef: "doc-1",
    lei: "",
    expectedRevision: 2,
  };

  it("要求结论、理由与依据", () => {
    expect(validateReviewDraft({ ...base, verdict: "", reason: " ", evidenceRef: "" })).toEqual([
      "verdictRequired",
      "reasonRequired",
      "evidenceRequired",
    ]);
  });

  it("AUTO 结论必须给出有效 LEI", () => {
    expect(validateReviewDraft({ ...base, verdict: "AUTO" })).toEqual(["leiRequiredForAuto"]);
    expect(validateReviewDraft({ ...base, verdict: "AUTO", lei: "BAD" })).toEqual(["leiInvalid"]);
  });

  it("构造只含必需字段并携带期望版本", () => {
    expect(buildReviewPayload(base)).toEqual({
      verdict: "MULTI",
      reason: "人工复核确认",
      evidence_refs: ["doc-1"],
      expected_revision: 2,
    });
    expect(buildReviewPayload({ ...base, verdict: "AUTO", lei: VALID_LEI })).toEqual({
      verdict: "AUTO",
      reason: "人工复核确认",
      evidence_refs: ["doc-1"],
      expected_revision: 2,
      lei: VALID_LEI,
    });
    expect(buildReviewPayload({ ...base, reason: "" })).toBeNull();
  });
});

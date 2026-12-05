import { beforeEach, describe, expect, it, vi } from "vitest";

const requestMock = vi.fn();
vi.mock("@utils", () => ({ request: (config: unknown) => requestMock(config) }));

import VerifyAPI from "@/api/module_verify";

interface RequestConfig {
  url: string;
  method: string;
  data?: unknown;
  params?: unknown;
}

function lastConfig(): RequestConfig {
  return requestMock.mock.calls.at(-1)?.[0] as RequestConfig;
}

describe("核验运行资源接口契约", () => {
  beforeEach(() => {
    requestMock.mockReset();
    requestMock.mockResolvedValue({
      data: { code: 200, data: null, msg: "ok", success: true, status_code: 200 },
    });
  });

  it("创建运行使用 POST /verify/runs 且只发送严格 JSON", () => {
    VerifyAPI.createRun({ sample_id: "auto-basic" });
    expect(lastConfig()).toMatchObject({
      url: "/verify/runs",
      method: "post",
      data: { sample_id: "auto-basic" },
    });

    VerifyAPI.createRun({ name: "ACME CORP", country: "US" });
    expect(lastConfig()).toMatchObject({
      url: "/verify/runs",
      method: "post",
      data: { name: "ACME CORP", country: "US" },
    });
  });

  it("列表使用 GET /verify/runs 并带分页与状态过滤", () => {
    VerifyAPI.listRuns({ page_no: 2, page_size: 20, status: "failed" });
    expect(lastConfig()).toMatchObject({
      url: "/verify/runs",
      method: "get",
      params: { page_no: 2, page_size: 20, status: "failed" },
    });
  });

  it("详情、Trace 与回放按 run_id 寻址", () => {
    VerifyAPI.getRun("run-1");
    expect(lastConfig()).toMatchObject({ url: "/verify/runs/run-1", method: "get" });

    VerifyAPI.getTrace("run-1");
    expect(lastConfig()).toMatchObject({ url: "/verify/runs/run-1/trace", method: "get" });

    VerifyAPI.replayRun("run-1");
    expect(lastConfig()).toMatchObject({ url: "/verify/runs/run-1/replay", method: "post" });
  });

  it("重试与人工改判使用独立子路径", () => {
    VerifyAPI.retryRun("run-1");
    expect(lastConfig()).toMatchObject({ url: "/verify/runs/run-1/retry", method: "post" });

    VerifyAPI.listReviews("run-1");
    expect(lastConfig()).toMatchObject({ url: "/verify/runs/run-1/reviews", method: "get" });

    VerifyAPI.createReview("run-1", {
      verdict: "AUTO",
      reason: "人工复核",
      evidence_refs: ["doc-1"],
      lei: "5493001KJTIIGC8Y1R12",
      expected_revision: 3,
    });
    expect(lastConfig()).toMatchObject({
      url: "/verify/runs/run-1/reviews",
      method: "post",
      data: {
        verdict: "AUTO",
        reason: "人工复核",
        evidence_refs: ["doc-1"],
        lei: "5493001KJTIIGC8Y1R12",
        expected_revision: 3,
      },
    });
  });

  it("样例与评测只提供只读入口", () => {
    VerifyAPI.listSamples();
    expect(lastConfig()).toMatchObject({ url: "/verify/samples", method: "get" });

    VerifyAPI.listEvaluations();
    expect(lastConfig()).toMatchObject({ url: "/verify/evaluations", method: "get" });

    VerifyAPI.getEvaluation("report-1");
    expect(lastConfig()).toMatchObject({ url: "/verify/evaluations/report-1", method: "get" });
  });

  it("旧上传、行结果与探针接口已下线", () => {
    const legacy = ["ping", "createJob", "getJobList", "getJobDetail", "getRowList"] as const;
    for (const key of legacy) {
      expect((VerifyAPI as unknown as Record<string, unknown>)[key]).toBeUndefined();
    }
  });
});

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { createPollingController } from "@/views/module_verify/list/use-run-polling";

interface RunState {
  status: "queued" | "running" | "completed";
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: unknown) => void;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

function createController(fetcher: () => Promise<RunState>, onUpdate = vi.fn(), onError = vi.fn()) {
  return {
    controller: createPollingController<RunState>({
      intervalMs: 1000,
      fetcher,
      isTerminal: (value) => value.status === "completed",
      onUpdate,
      onError,
    }),
    onUpdate,
    onError,
  };
}

describe("运行状态轮询控制器", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("启动后立即拉取并在非终态时继续排程", async () => {
    const fetcher = vi.fn().mockResolvedValue({ status: "running" } satisfies RunState);
    const { controller, onUpdate } = createController(fetcher);
    controller.start();
    await vi.advanceTimersByTimeAsync(0);
    expect(fetcher).toHaveBeenCalledTimes(1);
    expect(onUpdate).toHaveBeenCalledWith({ status: "running" });

    await vi.advanceTimersByTimeAsync(1000);
    expect(fetcher).toHaveBeenCalledTimes(2);
    controller.stop();
  });

  it("终态后停止轮询", async () => {
    const fetcher = vi.fn().mockResolvedValue({ status: "completed" } satisfies RunState);
    const { controller } = createController(fetcher);
    controller.start();
    await vi.advanceTimersByTimeAsync(0);
    expect(controller.isActive()).toBe(false);

    await vi.advanceTimersByTimeAsync(5000);
    expect(fetcher).toHaveBeenCalledTimes(1);
  });

  it("停用后丢弃在途响应", async () => {
    const pending = deferred<RunState>();
    const fetcher = vi.fn().mockReturnValue(pending.promise);
    const { controller, onUpdate } = createController(fetcher);
    controller.start();
    controller.stop();
    pending.resolve({ status: "running" });
    await vi.advanceTimersByTimeAsync(0);
    expect(onUpdate).not.toHaveBeenCalled();
  });

  it("重新激活后丢弃乱序旧响应", async () => {
    const first = deferred<RunState>();
    const second = deferred<RunState>();
    const fetcher = vi.fn().mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
    const { controller, onUpdate } = createController(fetcher);

    controller.start();
    controller.stop();
    controller.start();

    second.resolve({ status: "completed" });
    await vi.advanceTimersByTimeAsync(0);
    first.resolve({ status: "running" });
    await vi.advanceTimersByTimeAsync(0);

    expect(onUpdate).toHaveBeenCalledTimes(1);
    expect(onUpdate).toHaveBeenCalledWith({ status: "completed" });
  });

  it("拉取失败后上报并在下一间隔重试", async () => {
    const fetcher = vi
      .fn()
      .mockRejectedValueOnce(new Error("network"))
      .mockResolvedValue({ status: "running" } satisfies RunState);
    const { controller, onError } = createController(fetcher);
    controller.start();
    await vi.advanceTimersByTimeAsync(0);
    expect(onError).toHaveBeenCalledTimes(1);

    await vi.advanceTimersByTimeAsync(1000);
    expect(fetcher).toHaveBeenCalledTimes(2);
    controller.stop();
  });

  it("重复启动不产生并发重复请求", async () => {
    const fetcher = vi.fn().mockResolvedValue({ status: "running" } satisfies RunState);
    const { controller } = createController(fetcher);
    controller.start();
    controller.start();
    await vi.advanceTimersByTimeAsync(0);
    expect(fetcher).toHaveBeenCalledTimes(1);
    controller.stop();
  });

  it("停用后不再排程", async () => {
    const fetcher = vi.fn().mockResolvedValue({ status: "running" } satisfies RunState);
    const { controller } = createController(fetcher);
    controller.start();
    await vi.advanceTimersByTimeAsync(0);
    controller.stop();
    await vi.advanceTimersByTimeAsync(5000);
    expect(fetcher).toHaveBeenCalledTimes(1);
  });
});

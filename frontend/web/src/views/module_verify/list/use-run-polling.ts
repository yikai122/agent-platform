/** 运行状态轮询控制器：终态停止、停用取消、激活恢复、乱序响应丢弃。 */
export interface PollingOptions<T> {
  /** 轮询间隔（毫秒） */
  intervalMs: number;
  /** 拉取最新状态 */
  fetcher: () => Promise<T>;
  /** 是否已达终态（终态后不再轮询） */
  isTerminal: (value: T) => boolean;
  /** 应用最新状态 */
  onUpdate: (value: T) => void;
  /** 拉取失败回调；控制器会在下一间隔继续尝试 */
  onError?: (error: unknown) => void;
}

export interface PollingController {
  start: () => void;
  stop: () => void;
  isActive: () => boolean;
}

export function createPollingController<T>(options: PollingOptions<T>): PollingController {
  let timer: ReturnType<typeof setTimeout> | null = null;
  let active = false;
  let requestSeq = 0;
  let appliedSeq = 0;

  async function tick(): Promise<void> {
    const seq = ++requestSeq;
    try {
      const value = await options.fetcher();
      // 停用后的在途响应与乱序旧响应一律丢弃，避免覆盖更新的状态
      if (!active || seq <= appliedSeq) return;
      appliedSeq = seq;
      options.onUpdate(value);
      if (options.isTerminal(value)) {
        stop();
        return;
      }
    } catch (error) {
      if (active) options.onError?.(error);
    }
    if (active) {
      timer = setTimeout(() => {
        void tick();
      }, options.intervalMs);
    }
  }

  function start(): void {
    if (active) return;
    active = true;
    void tick();
  }

  function stop(): void {
    active = false;
    if (timer !== null) {
      clearTimeout(timer);
      timer = null;
    }
  }

  return { start, stop, isActive: () => active };
}

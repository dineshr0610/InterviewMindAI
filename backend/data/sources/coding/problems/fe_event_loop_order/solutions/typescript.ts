type LoopOp = { op: string; msg?: string; delay?: number; body?: LoopOp[] };
type LoopTimer = { due: number; seq: number; body: LoopOp[] };

function eventLoopLog(script: any): string[] {
  const out: string[] = [];
  const queue: LoopOp[][] = [];
  const timers: LoopTimer[] = [];
  let now = 0;
  let seq = 0;
  const run = (body: LoopOp[]): void => {
    body.forEach((op) => {
      switch (op.op) {
        case "log":
          out.push(op.msg as string);
          break;
        case "micro":
          queue.push(op.body as LoopOp[]);
          break;
        case "timeout":
          timers.push({ due: now + (op.delay as number), seq: seq++, body: op.body as LoopOp[] });
          break;
      }
    });
  };
  const drain = (): void => {
    while (queue.length > 0) run(queue.shift() as LoopOp[]);
  };
  run(script as LoopOp[]);
  drain();
  while (timers.length > 0) {
    timers.sort((x, y) => x.due - y.due || x.seq - y.seq);
    const next = timers.shift() as LoopTimer;
    now = next.due;
    run(next.body);
    drain();
  }
  return out;
}

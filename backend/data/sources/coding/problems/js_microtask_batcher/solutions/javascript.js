function createBatcher(flush) {
  let pending = [];
  let scheduled = false;
  let busy = false;

  const settle = (entries, ok, value) => {
    for (const e of entries) (ok ? e.resolve : e.reject)(value);
  };

  const run = () => {
    scheduled = false;
    if (pending.length === 0) return;
    const entries = pending;
    pending = [];
    let result;
    busy = true; // items added while flush runs must wait for this batch
    try {
      result = flush(entries.map((e) => e.item));
    } catch (err) {
      busy = false;
      settle(entries, false, err);
      schedule();
      return;
    }
    if (result && typeof result.then === "function") {
      result.then(
        (v) => { busy = false; settle(entries, true, v); schedule(); },
        (err) => { busy = false; settle(entries, false, err); schedule(); },
      );
    } else {
      busy = false;
      settle(entries, true, result);
      schedule();
    }
  };

  function schedule() {
    if (scheduled || busy || pending.length === 0) return;
    scheduled = true;
    queueMicrotask(run);
  }

  return {
    add(item) {
      return new Promise((resolve, reject) => {
        pending.push({ item, resolve, reject });
        schedule();
      });
    },
  };
}

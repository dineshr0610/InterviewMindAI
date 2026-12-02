function runBuffer(capacity, operations) {
  // queue built from two stacks (different structure from the ring array)
  let inbox = [], outbox = [];
  const size = () => inbox.length + outbox.length;
  const shift = () => {
    if (!outbox.length) { while (inbox.length) outbox.push(inbox.pop()); }
    return outbox.pop();
  };
  const res = [];
  for (const op of operations) {
    const [name, arg] = op.split(" ");
    if (name === "read") res.push(size() ? String(shift()) : "empty");
    else if (name === "clear") { inbox = []; outbox = []; res.push("ok"); }
    else if (name === "write") {
      if (size() === capacity) res.push("full");
      else { inbox.push(Number(arg)); res.push("ok"); }
    } else {
      if (size() === capacity) shift();
      inbox.push(Number(arg));
      res.push("ok");
    }
  }
  return res;
}

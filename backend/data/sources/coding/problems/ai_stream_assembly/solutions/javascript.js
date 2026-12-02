function assembleStream(events) {
  const seen = new Set();
  const unique = [];
  for (const ev of events) if (!seen.has(ev.seq)) { seen.add(ev.seq); unique.push(ev); }
  unique.sort((a, b) => a.seq - b.seq);
  const choices = new Map();
  for (const ev of unique) {
    if (ev.type === "error") {
      for (const st of choices.values()) if (st.finish === null) st.finish = "error";
      break;
    }
    if (!choices.has(ev.choice)) choices.set(ev.choice, { text: [], calls: new Map(), finish: null });
    const st = choices.get(ev.choice);
    if (st.finish !== null) continue;
    if (ev.type === "text") st.text.push(ev.delta);
    else if (ev.type === "tool_start") { if (!st.calls.has(ev.call)) st.calls.set(ev.call, { id: ev.id, name: ev.name, parts: [] }); }
    else if (ev.type === "tool_args") { const call = st.calls.get(ev.call); if (call) call.parts.push(ev.delta); }
    else if (ev.type === "finish") st.finish = ev.reason;
  }
  const parseArgs = (text) => {
    if (text.replace(/[ \t\r\n]/g, "") === "") return {};
    try {
      const v = JSON.parse(text);
      return v !== null && typeof v === "object" && !Array.isArray(v) ? v : { _raw: text };
    } catch (e) { return { _raw: text }; }
  };
  return [...choices.keys()].sort((a, b) => a - b).map((c) => {
    const st = choices.get(c);
    const calls = [...st.calls.keys()].sort((a, b) => a - b).map((k) => {
      const call = st.calls.get(k);
      return { id: call.id, name: call.name, arguments: parseArgs(call.parts.join("")) };
    });
    return { choice: c, text: st.text.join(""), tool_calls: calls, finish_reason: st.finish };
  });
}

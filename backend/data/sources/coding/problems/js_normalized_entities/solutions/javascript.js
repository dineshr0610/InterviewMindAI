function applyEntityActions(state, actions) {
  const copy = (t) => ({ byId: { ...t.byId }, allIds: t.allIds.slice() });
  const s = { users: copy(state.users), posts: copy(state.posts), comments: copy(state.comments) };
  const upsert = (table, entity) => {
    if (Object.prototype.hasOwnProperty.call(table.byId, entity.id)) table.byId[entity.id] = { ...table.byId[entity.id], ...entity };
    else { table.byId[entity.id] = { ...entity }; table.allIds.push(entity.id); }
  };
  const remove = (table, ids) => {
    const gone = new Set(ids.filter((id) => Object.prototype.hasOwnProperty.call(table.byId, id)));
    if (gone.size === 0) return;
    for (const id of gone) delete table.byId[id];
    table.allIds = table.allIds.filter((id) => !gone.has(id));
  };
  for (const action of actions) {
    if (action.type === "posts/received") {
      for (const post of action.posts) {
        upsert(s.users, { id: post.author.id, name: post.author.name });
        const before = s.posts.byId[post.id] ? s.posts.byId[post.id].comments : [];
        const newIds = post.comments.map((c) => c.id);
        upsert(s.posts, { id: post.id, title: post.title, author: post.author.id, comments: newIds });
        for (const c of post.comments) {
          upsert(s.users, { id: c.author.id, name: c.author.name });
          upsert(s.comments, { id: c.id, body: c.body, author: c.author.id, post: post.id });
        }
        remove(s.comments, before.filter((id) => !newIds.includes(id)));
      }
    } else if (action.type === "user/renamed") {
      if (s.users.byId[action.id]) s.users.byId[action.id] = { ...s.users.byId[action.id], name: action.name };
    } else if (action.type === "comment/added") {
      const post = s.posts.byId[action.postId];
      const c = action.comment;
      if (!post || !s.users.byId[c.authorId] || s.comments.byId[c.id]) continue;
      upsert(s.comments, { id: c.id, body: c.body, author: c.authorId, post: action.postId });
      s.posts.byId[action.postId] = { ...post, comments: [...post.comments, c.id] };
    } else if (action.type === "post/removed") {
      const post = s.posts.byId[action.id];
      if (!post) continue;
      remove(s.comments, post.comments);
      remove(s.posts, [action.id]);
    } else if (action.type === "user/removed") {
      if (!s.users.byId[action.id]) continue;
      const ownPosts = s.posts.allIds.filter((pid) => s.posts.byId[pid].author === action.id);
      const ownPostSet = new Set(ownPosts);
      const doomed = new Set();
      for (const pid of ownPosts) for (const cid of s.posts.byId[pid].comments) doomed.add(cid);
      for (const cid of s.comments.allIds) if (s.comments.byId[cid].author === action.id) doomed.add(cid);
      for (const pid of s.posts.allIds) {
        if (ownPostSet.has(pid)) continue;
        const p = s.posts.byId[pid];
        if (p.comments.some((cid) => doomed.has(cid))) s.posts.byId[pid] = { ...p, comments: p.comments.filter((cid) => !doomed.has(cid)) };
      }
      remove(s.comments, [...doomed]);
      remove(s.posts, ownPosts);
      remove(s.users, [action.id]);
    }
  }
  return s;
}

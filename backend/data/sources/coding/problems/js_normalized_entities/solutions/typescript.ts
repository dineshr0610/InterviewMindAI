type Table<T> = { byId: Record<string, T>; allIds: string[] };
type User = { id: string; name: string };
type Post = { id: string; title: string; author: string; comments: string[] };
type Comment = { id: string; body: string; author: string; post: string };
type State = { users: Table<User>; posts: Table<Post>; comments: Table<Comment> };

// independent approach: work on Maps (which keep insertion order) and serialise at the end
function applyEntityActions(state: State, actions: any[]): State {
  const toMap = <T>(t: Table<T>) => new Map<string, T>(t.allIds.map((id) => [id, { ...(t.byId[id] as any) }]));
  const users = toMap(state.users);
  const posts = toMap(state.posts);
  const comments = toMap(state.comments);
  const put = <T extends { id: string }>(m: Map<string, T>, e: T) => {
    const old = m.get(e.id);
    m.set(e.id, old ? { ...old, ...e } : e);
  };
  const dropComments = (ids: Iterable<string>) => { for (const id of ids) comments.delete(id); };

  for (const a of actions) {
    switch (a.type) {
      case "posts/received":
        for (const p of a.posts) {
          put(users, { id: p.author.id, name: p.author.name });
          const previous = posts.get(p.id)?.comments ?? [];
          const incoming: string[] = p.comments.map((c: any) => c.id);
          put(posts, { id: p.id, title: p.title, author: p.author.id, comments: incoming });
          for (const c of p.comments) {
            put(users, { id: c.author.id, name: c.author.name });
            put(comments, { id: c.id, body: c.body, author: c.author.id, post: p.id });
          }
          dropComments(previous.filter((id) => !incoming.includes(id)));
        }
        break;
      case "user/renamed": {
        const u = users.get(a.id);
        if (u) users.set(a.id, { ...u, name: a.name });
        break;
      }
      case "comment/added": {
        const p = posts.get(a.postId);
        const c = a.comment;
        if (p && users.has(c.authorId) && !comments.has(c.id)) {
          comments.set(c.id, { id: c.id, body: c.body, author: c.authorId, post: a.postId });
          posts.set(a.postId, { ...p, comments: p.comments.concat(c.id) });
        }
        break;
      }
      case "post/removed": {
        const p = posts.get(a.id);
        if (p) {
          dropComments(p.comments);
          posts.delete(a.id);
        }
        break;
      }
      case "user/removed": {
        if (!users.has(a.id)) break;
        const removedPosts = [...posts.values()].filter((p) => p.author === a.id);
        for (const p of removedPosts) {
          dropComments(p.comments);
          posts.delete(p.id);
        }
        const theirComments = new Set([...comments.values()].filter((c) => c.author === a.id).map((c) => c.id));
        dropComments(theirComments);
        for (const [pid, p] of posts) {
          const kept = p.comments.filter((cid) => !theirComments.has(cid));
          if (kept.length !== p.comments.length) posts.set(pid, { ...p, comments: kept });
        }
        users.delete(a.id);
        break;
      }
      default:
        break;
    }
  }
  const toTable = <T>(m: Map<string, T>): Table<T> => ({ byId: Object.fromEntries(m), allIds: [...m.keys()] });
  return { users: toTable(users), posts: toTable(posts), comments: toTable(comments) };
}

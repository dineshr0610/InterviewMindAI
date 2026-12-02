// Saves every draft and returns the saved ids in draft order.
async function saveAll(drafts, api) {
  const saved = await Promise.all(drafts.map((draft) => api.save(draft)));
  return saved.map((s) => s.id);
}

// Loads a user and adds managerName (null when there is no manager).
async function loadWithManager(api, userId) {
  const user = await api.getUser(userId);
  user.managerName = null;
  if (user.managerId) {
    try {
      const manager = await api.getUser(user.managerId);
      user.managerName = manager.name;
    } catch (e) {
      user.managerName = null;
    }
  }
  return user;
}

// Returns the first user that loads successfully, or null.
async function firstAvailable(api, ids) {
  for (const id of ids) {
    try {
      return await api.getUser(id);
    } catch (e) {
      continue;
    }
  }
  return null;
}

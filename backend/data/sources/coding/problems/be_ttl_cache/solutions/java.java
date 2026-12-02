import java.util.*;

class Solution {
    private static final class Entry {
        final String value;
        final long expires;   // -1 = never
        Entry(String value, long expires) { this.value = value; this.expires = expires; }
        boolean expired(long now) { return expires >= 0 && now >= expires; }
    }

    public String[] ttlCache(int capacity, String[][] operations) {
        LinkedHashMap<String, Entry> store = new LinkedHashMap<>(16, 0.75f, true);
        List<String> out = new ArrayList<>();
        for (String[] op : operations) {
            long now = Long.parseLong(op[1]);
            switch (op[0]) {
                case "set": {
                    String key = op[2];
                    long ttl = Long.parseLong(op[4]);
                    Entry existing = store.get(key);
                    if (existing != null && existing.expired(now)) { store.remove(key); existing = null; }
                    if (existing == null) {
                        store.values().removeIf(e -> e.expired(now));
                        if (store.size() >= capacity) {
                            Iterator<String> it = store.keySet().iterator();
                            it.next();
                            it.remove();
                        }
                    }
                    store.put(key, new Entry(op[3], ttl > 0 ? now + ttl : -1));
                    break;
                }
                case "get": {
                    Entry e = store.get(op[2]);
                    if (e != null && e.expired(now)) { store.remove(op[2]); e = null; }
                    out.add(e == null ? "null" : e.value);
                    break;
                }
                case "del": {
                    Entry e = store.remove(op[2]);
                    out.add(e != null && !e.expired(now) ? "1" : "0");
                    break;
                }
                case "size": {
                    store.values().removeIf(e -> e.expired(now));
                    out.add(String.valueOf(store.size()));
                    break;
                }
                default:
                    break;
            }
        }
        return out.toArray(new String[0]);
    }
}

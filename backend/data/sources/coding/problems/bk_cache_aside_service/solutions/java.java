import java.util.*;

interface UserDb {
    String read(String id);              // null when the id does not exist
    void write(String id, String value); // may throw a RuntimeException
    void delete(String id);              // may throw a RuntimeException
}

class CachedUserService {
    private static final class Entry {
        final String value; final long at;
        Entry(String value, long at) { this.value = value; this.at = at; }
    }

    private final UserDb db;
    private final long ttl;
    private final Map<String, Entry> cache = new HashMap<>();

    CachedUserService(UserDb db, long ttl) { this.db = db; this.ttl = ttl; }

    String get(String id, long now) {
        Entry e = cache.get(id);
        if (e != null && now < e.at + ttl) return e.value;
        String v = db.read(id);
        cache.put(id, new Entry(v, now));
        return v;
    }

    void update(String id, String value, long now) {
        db.write(id, value);
        cache.put(id, new Entry(value, now));
    }

    void delete(String id, long now) {
        db.delete(id);
        cache.remove(id);
    }
}

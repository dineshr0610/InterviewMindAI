import java.util.*;
import java.util.concurrent.locks.*;

record Snapshot(long version, Map<String, String> values) {}

class VersionedConfig {
    private final ReentrantReadWriteLock rw = new ReentrantReadWriteLock();
    private final Map<String, String> values;
    private long version = 0;

    VersionedConfig(Map<String, String> initial) {
        this.values = new HashMap<>(initial);
    }

    long update(Map<String, String> changes) {
        rw.writeLock().lock();
        try {
            if (changes.isEmpty()) return version;
            for (Map.Entry<String, String> e : changes.entrySet()) {
                if (e.getValue() == null) values.remove(e.getKey());
                else values.put(e.getKey(), e.getValue());
            }
            return ++version;
        } finally {
            rw.writeLock().unlock();
        }
    }

    Snapshot snapshot() {
        rw.readLock().lock();
        try {
            return new Snapshot(version, Map.copyOf(values));
        } finally {
            rw.readLock().unlock();
        }
    }

    String get(String key) {
        rw.readLock().lock();
        try {
            return values.get(key);
        } finally {
            rw.readLock().unlock();
        }
    }

    long version() {
        rw.readLock().lock();
        try {
            return version;
        } finally {
            rw.readLock().unlock();
        }
    }
}

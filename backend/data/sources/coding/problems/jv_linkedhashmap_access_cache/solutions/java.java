import java.util.*;

class RecentlyUsedCache<K, V> extends LinkedHashMap<K, V> {
    private final int capacity;

    RecentlyUsedCache(int capacity) {
        super(16, 0.75f, true);
        if (capacity < 1) throw new IllegalArgumentException("capacity must be >= 1");
        this.capacity = capacity;
    }

    @Override
    protected boolean removeEldestEntry(Map.Entry<K, V> eldest) {
        return size() > capacity;
    }

    List<K> coldestFirst() {
        return new ArrayList<>(keySet());
    }
}

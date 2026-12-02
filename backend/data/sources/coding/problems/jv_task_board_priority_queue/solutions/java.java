import java.util.*;

class TaskBoard {
    private record Entry(String id, int priority, long seq) {}

    private final PriorityQueue<Entry> heap = new PriorityQueue<>(
            Comparator.comparingInt(Entry::priority).reversed().thenComparingLong(Entry::seq));
    private final Map<String, Long> live = new HashMap<>();
    private long nextSeq = 0;

    void add(String id, int priority) {
        if (live.containsKey(id)) throw new IllegalArgumentException("already on the board: " + id);
        long seq = nextSeq++;
        live.put(id, seq);
        heap.add(new Entry(id, priority, seq));
    }

    boolean cancel(String id) {
        return live.remove(id) != null;
    }

    private void dropStale() {
        while (!heap.isEmpty()) {
            Entry top = heap.peek();
            Long seq = live.get(top.id());
            if (seq != null && seq == top.seq()) return;
            heap.poll();
        }
    }

    String next() {
        dropStale();
        Entry e = heap.poll();
        if (e == null) return null;
        live.remove(e.id());
        return e.id();
    }

    String peek() {
        dropStale();
        Entry e = heap.peek();
        return e == null ? null : e.id();
    }

    int size() {
        return live.size();
    }
}

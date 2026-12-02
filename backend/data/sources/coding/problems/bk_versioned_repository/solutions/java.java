import java.util.*;

record Record(int id, int version, String data) {}

class NotFoundException extends RuntimeException {
    NotFoundException(int id) { super("not found: " + id); }
}

class VersionConflictException extends RuntimeException {
    private final int current;
    VersionConflictException(int current) { super("version conflict, current=" + current); this.current = current; }
    int current() { return current; }
}

class Repository {
    private final TreeMap<Integer, Record> rows = new TreeMap<>();
    private int nextId = 1;

    Record create(String data) {
        Record r = new Record(nextId++, 1, data);
        rows.put(r.id(), r);
        return r;
    }

    Record get(int id) {
        Record r = rows.get(id);
        if (r == null) throw new NotFoundException(id);
        return r;
    }

    private Record check(int id, int expectedVersion) {
        Record r = get(id);
        if (r.version() != expectedVersion) throw new VersionConflictException(r.version());
        return r;
    }

    Record update(int id, int expectedVersion, String data) {
        Record cur = check(id, expectedVersion);
        Record next = new Record(id, cur.version() + 1, data);
        rows.put(id, next);
        return next;
    }

    void delete(int id, int expectedVersion) {
        check(id, expectedVersion);
        rows.remove(id);
    }

    List<Record> listAll() {
        return new ArrayList<>(rows.values());
    }
}

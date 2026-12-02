import java.util.*;
import java.util.function.*;

interface Identifiable<ID extends Comparable<ID>> {
    ID id();
}

class InMemoryRepository<T extends Identifiable<ID>, ID extends Comparable<ID>> {
    private final TreeMap<ID, T> store = new TreeMap<>();

    T save(T entity) {
        if (entity == null || entity.id() == null) throw new IllegalArgumentException("entity and id are required");
        store.put(entity.id(), entity);
        return entity;
    }

    Optional<T> findById(ID id) {
        return Optional.ofNullable(store.get(id));
    }

    List<T> findAll() {
        return new ArrayList<>(store.values());
    }

    List<T> findAll(Predicate<? super T> filter) {
        List<T> out = new ArrayList<>();
        for (T t : store.values()) if (filter.test(t)) out.add(t);
        return out;
    }

    boolean deleteById(ID id) {
        return store.remove(id) != null;
    }

    int count() {
        return store.size();
    }

    Optional<T> firstAfter(ID id) {
        Map.Entry<ID, T> e = store.higherEntry(id);
        return e == null ? Optional.empty() : Optional.of(e.getValue());
    }

    <R> List<R> mapAll(Function<? super T, ? extends R> mapper) {
        List<R> out = new ArrayList<>();
        for (T t : store.values()) out.add(mapper.apply(t));
        return out;
    }
}

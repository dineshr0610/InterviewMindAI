import java.time.Duration;
import java.time.format.DateTimeParseException;
import java.util.*;

final class Key<T> {
    private final String name;
    private final Class<T> type;
    private final T defaultValue;

    private Key(String name, Class<T> type, T defaultValue) {
        this.name = name;
        this.type = type;
        this.defaultValue = defaultValue;
    }

    static <T> Key<T> of(String name, Class<T> type, T defaultValue) {
        if (name == null || name.isBlank() || type == null) throw new IllegalArgumentException("name and type are required");
        if (defaultValue != null && !type.isInstance(defaultValue)) throw new IllegalArgumentException("default has the wrong type");
        return new Key<>(name, type, defaultValue);
    }

    String name() { return name; }

    Class<T> type() { return type; }

    T defaultValue() { return defaultValue; }

    @Override
    public boolean equals(Object o) {
        if (!(o instanceof Key)) return false;
        Key<?> k = (Key<?>) o;
        return name.equals(k.name) && type.equals(k.type);
    }

    @Override
    public int hashCode() { return Objects.hash(name, type); }

    @Override
    public String toString() { return name; }
}

class Settings {
    private final Map<String, Key<?>> registered = new HashMap<>();
    private final Map<Key<?>, Object> values = new HashMap<>();

    Settings(Key<?>... known) {
        for (Key<?> k : known) {
            if (registered.putIfAbsent(k.name(), k) != null) throw new IllegalArgumentException("duplicate key " + k.name());
        }
    }

    private void check(Key<?> key) {
        if (key == null || !key.equals(registered.get(key.name()))) throw new IllegalArgumentException("unknown key " + key);
    }

    <T> Settings set(Key<T> key, T value) {
        check(key);
        if (value == null) values.remove(key);
        else values.put(key, key.type().cast(value));
        return this;
    }

    <T> T get(Key<T> key) {
        check(key);
        Object v = values.get(key);
        return v == null ? key.defaultValue() : key.type().cast(v);
    }

    <T> Optional<T> find(Key<T> key) {
        check(key);
        return Optional.ofNullable(key.type().cast(values.get(key)));
    }

    Settings setRaw(String name, String raw) {
        Key<?> key = registered.get(name);
        if (key == null) throw new IllegalArgumentException("unknown key " + name);
        putRaw(key, raw);
        return this;
    }

    @SuppressWarnings({"unchecked", "rawtypes"})
    private <T> void putRaw(Key<T> key, String raw) {
        Class<T> t = key.type();
        Object v;
        if (t == Integer.class) v = Integer.valueOf(raw);
        else if (t == Long.class) v = Long.valueOf(raw);
        else if (t == Boolean.class) {
            if (raw.equalsIgnoreCase("true")) v = Boolean.TRUE;
            else if (raw.equalsIgnoreCase("false")) v = Boolean.FALSE;
            else throw new IllegalArgumentException("not a boolean: " + raw);
        } else if (t == String.class) v = raw;
        else if (t == Duration.class) {
            try {
                v = Duration.parse(raw);
            } catch (DateTimeParseException e) {
                throw new IllegalArgumentException("not a duration: " + raw, e);
            }
        } else if (t.isEnum()) v = Enum.valueOf((Class) t, raw.toUpperCase(Locale.ROOT));
        else throw new IllegalArgumentException("unsupported type " + t.getSimpleName());
        values.put(key, t.cast(v));
    }

    int overrides() { return values.size(); }
}

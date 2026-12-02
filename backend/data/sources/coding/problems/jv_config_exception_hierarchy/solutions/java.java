import java.time.Duration;
import java.util.*;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

class ConfigException extends Exception {
    private final String key;

    ConfigException(String key, String message) {
        super(message);
        this.key = key;
    }

    String key() { return key; }
}

class MissingKeyException extends ConfigException {
    MissingKeyException(String key) { super(key, "missing key: " + key); }
}

class InvalidValueException extends ConfigException {
    private final String value;

    InvalidValueException(String key, String value) {
        super(key, "invalid value for " + key + ": " + value);
        this.value = value;
    }

    String value() { return value; }
}

class ConfigFrozenException extends IllegalStateException {
    ConfigFrozenException() { super("config is frozen"); }
}

class AppConfig {
    private static final Pattern DURATION = Pattern.compile("([0-9]+)(ms|s|m|h)");
    private final Map<String, String> values;
    private boolean frozen = false;

    AppConfig(Map<String, String> values) {
        this.values = new HashMap<>(values);
    }

    String get(String key) throws MissingKeyException {
        String v = values.get(key);
        if (v == null) throw new MissingKeyException(key);
        return v;
    }

    int getInt(String key) throws ConfigException {
        String v = get(key);
        try {
            return Integer.parseInt(v);
        } catch (NumberFormatException e) {
            throw new InvalidValueException(key, v);
        }
    }

    int getInt(String key, int defaultValue) throws InvalidValueException {
        String v = values.get(key);
        if (v == null) return defaultValue;
        try {
            return Integer.parseInt(v);
        } catch (NumberFormatException e) {
            throw new InvalidValueException(key, v);
        }
    }

    Duration getDuration(String key) throws ConfigException {
        String v = get(key);
        Matcher m = DURATION.matcher(v);
        if (!m.matches()) throw new InvalidValueException(key, v);
        long n;
        try {
            n = Long.parseLong(m.group(1));
        } catch (NumberFormatException e) {
            throw new InvalidValueException(key, v);
        }
        switch (m.group(2)) {
            case "ms": return Duration.ofMillis(n);
            case "s": return Duration.ofSeconds(n);
            case "m": return Duration.ofMinutes(n);
            default: return Duration.ofHours(n);
        }
    }

    boolean getBool(String key) throws ConfigException {
        String v = get(key);
        switch (v.toLowerCase(Locale.ROOT)) {
            case "true": case "yes": case "on": return true;
            case "false": case "no": case "off": return false;
            default: throw new InvalidValueException(key, v);
        }
    }

    void set(String key, String value) {
        if (frozen) throw new ConfigFrozenException();
        values.put(key, value);
    }

    void freeze() { frozen = true; }
}

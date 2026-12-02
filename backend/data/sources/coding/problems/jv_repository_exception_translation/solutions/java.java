import java.util.*;

class DataAccessException extends RuntimeException {
    DataAccessException(String message) { super(message); }

    DataAccessException(String message, Throwable cause) { super(message, cause); }
}

class DuplicateKeyException extends DataAccessException {
    DuplicateKeyException(String message, Throwable cause) { super(message, cause); }
}

class EntityNotFoundException extends DataAccessException {
    EntityNotFoundException(String message) { super(message); }
}

class TransientDataAccessException extends DataAccessException {
    TransientDataAccessException(String message, Throwable cause) { super(message, cause); }
}

class UserRepository {
    @FunctionalInterface
    private interface StorageCall<T> {
        T run() throws StorageException;
    }

    private final KeyValueStore store;
    private final int maxAttempts;

    UserRepository(KeyValueStore store, int maxAttempts) {
        if (maxAttempts < 1) throw new IllegalArgumentException("maxAttempts must be >= 1");
        this.store = store;
        this.maxAttempts = maxAttempts;
    }

    private <T> T withRetry(String id, StorageCall<T> call) {
        for (int attempt = 1; ; attempt++) {
            try {
                return call.run();
            } catch (StorageException e) {
                boolean transientError = e.code() == 1213 || e.code() == 2006;
                if (transientError && attempt < maxAttempts) continue;
                if (transientError) throw new TransientDataAccessException("gave up after " + maxAttempts + " attempts", e);
                if (e.code() == 1062) throw new DuplicateKeyException("user " + id + " already exists", e);
                throw new DataAccessException("storage error " + e.code(), e);
            }
        }
    }

    String findName(String id) {
        String name = withRetry(id, () -> store.read("user:" + id));
        if (name == null) throw new EntityNotFoundException("user " + id + " not found");
        return name;
    }

    void create(String id, String name) {
        withRetry(id, () -> {
            store.insert("user:" + id, name);
            return null;
        });
    }
}

import java.util.*;
import java.util.function.*;

final class Lazy<T> implements Supplier<T> {
    private final Supplier<? extends T> initializer;
    private volatile boolean initialized = false;
    private T value;

    private Lazy(Supplier<? extends T> initializer) {
        this.initializer = initializer;
    }

    static <T> Lazy<T> of(Supplier<? extends T> initializer) {
        if (initializer == null) throw new IllegalArgumentException("initializer is required");
        return new Lazy<>(initializer);
    }

    @Override
    public T get() {
        if (!initialized) {
            synchronized (this) {
                if (!initialized) {
                    value = initializer.get();
                    initialized = true;
                }
            }
        }
        return value;
    }

    boolean isInitialized() { return initialized; }

    <R> Lazy<R> map(Function<? super T, ? extends R> f) {
        return Lazy.of(() -> f.apply(get()));
    }
}

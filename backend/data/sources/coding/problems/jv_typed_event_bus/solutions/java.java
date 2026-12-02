import java.util.*;
import java.util.function.*;

interface Subscription {
    void cancel();
    boolean isActive();
}

class EventBus {
    private final class Sub<E> implements Subscription {
        private final Class<E> type;
        private final Consumer<? super E> handler;
        private boolean active = true;

        Sub(Class<E> type, Consumer<? super E> handler) {
            this.type = type;
            this.handler = handler;
        }

        boolean matches(Object event) { return active && type.isInstance(event); }

        void deliver(Object event) { handler.accept(type.cast(event)); }

        @Override
        public void cancel() {
            if (active) {
                active = false;
                subs.remove(this);
            }
        }

        @Override
        public boolean isActive() { return active; }
    }

    private final List<Sub<?>> subs = new ArrayList<>();
    private final List<Object> dead = new ArrayList<>();
    private int failures = 0;

    <E> Subscription subscribe(Class<E> type, Consumer<? super E> handler) {
        Sub<E> s = new Sub<>(Objects.requireNonNull(type), Objects.requireNonNull(handler));
        subs.add(s);
        return s;
    }

    int publish(Object event) {
        if (event == null) throw new IllegalArgumentException("event is null");
        int invoked = 0;
        for (Sub<?> s : new ArrayList<>(subs)) {
            if (!s.matches(event)) continue;
            invoked++;
            try {
                s.deliver(event);
            } catch (RuntimeException e) {
                failures++;
            }
        }
        if (invoked == 0) dead.add(event);
        return invoked;
    }

    int failures() { return failures; }

    List<Object> deadEvents() { return Collections.unmodifiableList(dead); }
}

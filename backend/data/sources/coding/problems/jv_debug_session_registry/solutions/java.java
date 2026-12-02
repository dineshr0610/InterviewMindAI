import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;

class SessionRegistry {
    private final ConcurrentHashMap<String, Integer> active = new ConcurrentHashMap<>();
    private final AtomicInteger logins = new AtomicInteger();

    void login(String user) {
        logins.incrementAndGet();
        active.merge(user, 1, Integer::sum);
    }

    void logout(String user) {
        active.computeIfPresent(user, (u, n) -> n == 1 ? null : n - 1);
    }

    int sessions(String user) {
        return active.getOrDefault(user, 0);
    }

    int totalLogins() {
        return logins.get();
    }

    int onlineUsers() {
        return active.size();
    }
}

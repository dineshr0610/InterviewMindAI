import java.util.*;

final class ResourceScope implements AutoCloseable {
    private final Deque<AutoCloseable> stack = new ArrayDeque<>();
    private boolean closed = false;

    <R extends AutoCloseable> R register(R resource) {
        if (resource == null) throw new IllegalArgumentException("resource is null");
        if (closed) throw new IllegalStateException("scope is closed");
        stack.push(resource);
        return resource;
    }

    @Override
    public void close() throws Exception {
        if (closed) return;
        closed = true;
        Exception primary = null;
        while (!stack.isEmpty()) {
            try {
                stack.pop().close();
            } catch (Exception e) {
                if (primary == null) primary = e;
                else primary.addSuppressed(e);
            }
        }
        if (primary != null) throw primary;
    }

    int size() {
        return stack.size();
    }
}

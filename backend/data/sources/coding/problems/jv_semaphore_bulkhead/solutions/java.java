import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class Bulkhead {
    private final Semaphore permits;
    private final LongAdder rejected = new LongAdder();
    private final LongAdder completed = new LongAdder();
    private final LongAdder failed = new LongAdder();

    Bulkhead(int maxConcurrent) {
        if (maxConcurrent < 1) throw new IllegalArgumentException("maxConcurrent must be >= 1");
        permits = new Semaphore(maxConcurrent);
    }

    <T> Optional<T> tryCall(Callable<T> task) throws Exception {
        if (!permits.tryAcquire()) {
            rejected.increment();
            return Optional.empty();
        }
        try {
            T r = task.call();
            completed.increment();
            return Optional.of(r);
        } catch (Exception e) {
            failed.increment();
            throw e;
        } finally {
            permits.release();
        }
    }

    int available() { return permits.availablePermits(); }

    long rejected() { return rejected.sum(); }

    long completed() { return completed.sum(); }

    long failed() { return failed.sum(); }
}

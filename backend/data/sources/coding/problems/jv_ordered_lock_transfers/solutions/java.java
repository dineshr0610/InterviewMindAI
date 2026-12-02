import java.util.*;
import java.util.concurrent.locks.*;

class Bank {
    private final long[] balances;
    private final ReentrantLock[] locks;

    Bank(long[] initialBalances) {
        balances = initialBalances.clone();
        locks = new ReentrantLock[balances.length];
        for (int i = 0; i < locks.length; i++) locks[i] = new ReentrantLock();
    }

    private boolean valid(int id) { return id >= 0 && id < balances.length; }

    boolean transfer(int from, int to, long amount) {
        if (from == to || !valid(from) || !valid(to) || amount <= 0) return false;
        ReentrantLock first = locks[Math.min(from, to)];
        ReentrantLock second = locks[Math.max(from, to)];
        first.lock();
        try {
            second.lock();
            try {
                if (balances[from] < amount) return false;
                balances[from] -= amount;
                balances[to] += amount;
                return true;
            } finally {
                second.unlock();
            }
        } finally {
            first.unlock();
        }
    }

    long balance(int id) {
        locks[id].lock();
        try {
            return balances[id];
        } finally {
            locks[id].unlock();
        }
    }

    long total() {
        for (ReentrantLock l : locks) l.lock();
        try {
            long t = 0;
            for (long b : balances) t += b;
            return t;
        } finally {
            for (int i = locks.length - 1; i >= 0; i--) locks[i].unlock();
        }
    }
}

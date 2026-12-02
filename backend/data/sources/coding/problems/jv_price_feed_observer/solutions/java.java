import java.util.*;
import java.util.concurrent.CopyOnWriteArrayList;

@FunctionalInterface
interface PriceListener {
    void onPrice(String symbol, long oldCents, long newCents);
}

interface Subscription {
    void cancel();
}

class PriceFeed {
    private final class Sub implements Subscription {
        final String symbol;
        final PriceListener listener;

        Sub(String symbol, PriceListener listener) {
            this.symbol = symbol;
            this.listener = listener;
        }

        @Override
        public void cancel() { subs.remove(this); }
    }

    private final List<Sub> subs = new CopyOnWriteArrayList<>();
    private final Map<String, Long> prices = new HashMap<>();
    private int evicted = 0;

    Subscription subscribe(String symbol, PriceListener listener) {
        Sub s = new Sub(Objects.requireNonNull(symbol), Objects.requireNonNull(listener));
        subs.add(s);
        return s;
    }

    void publish(String symbol, long cents) {
        Long old = prices.put(symbol, cents);
        if (old == null || old == cents) return;
        for (Sub s : subs) {
            if (!s.symbol.equals(symbol) && !s.symbol.equals("*")) continue;
            try {
                s.listener.onPrice(symbol, old, cents);
            } catch (RuntimeException e) {
                if (subs.remove(s)) evicted++;
            }
        }
    }

    Optional<Long> last(String symbol) { return Optional.ofNullable(prices.get(symbol)); }

    int evicted() { return evicted; }
}

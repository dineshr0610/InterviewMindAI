import java.util.*;

final class LineKey {
    private final String sku;
    private final String currency;

    LineKey(String sku, String currency) {
        this.sku = sku;
        this.currency = currency;
    }

    String sku() { return sku; }

    String currency() { return currency; }

    @Override
    public boolean equals(Object o) {
        if (!(o instanceof LineKey)) return false;
        LineKey k = (LineKey) o;
        return sku.equals(k.sku) && currency.equals(k.currency);
    }

    @Override
    public int hashCode() {
        return Objects.hash(sku, currency);
    }
}

class Ledger {
    private final Map<LineKey, Integer> quantities = new HashMap<>();
    private final Map<LineKey, Integer> unitCents = new HashMap<>();

    void add(String sku, String currency, int unitPriceCents, int qty) {
        LineKey k = new LineKey(sku, currency);
        quantities.merge(k, qty, Integer::sum);
        unitCents.put(k, unitPriceCents);
    }

    long totalCents(String currency) {
        long total = 0;
        for (Map.Entry<LineKey, Integer> e : quantities.entrySet()) {
            if (e.getKey().currency().equals(currency)) {
                total += (long) unitCents.get(e.getKey()) * e.getValue();
            }
        }
        return total;
    }

    int removeEmpty() {
        int removed = 0;
        Iterator<Map.Entry<LineKey, Integer>> it = quantities.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<LineKey, Integer> e = it.next();
            if (e.getValue() == 0) {
                it.remove();
                unitCents.remove(e.getKey());
                removed++;
            }
        }
        return removed;
    }

    int distinctLines() { return quantities.size(); }

    int quantity(String sku, String currency) {
        return quantities.getOrDefault(new LineKey(sku, currency), 0);
    }
}

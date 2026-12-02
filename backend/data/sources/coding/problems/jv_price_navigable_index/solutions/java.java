import java.util.*;

class PriceIndex {
    private final Map<String, Long> priceOf = new HashMap<>();
    private final TreeMap<Long, TreeSet<String>> byPrice = new TreeMap<>();

    void put(String sku, long price) {
        Long old = priceOf.put(sku, price);
        if (old != null) detach(sku, old);
        byPrice.computeIfAbsent(price, k -> new TreeSet<>()).add(sku);
    }

    private void detach(String sku, long price) {
        TreeSet<String> bucket = byPrice.get(price);
        bucket.remove(sku);
        if (bucket.isEmpty()) byPrice.remove(price);
    }

    boolean remove(String sku) {
        Long old = priceOf.remove(sku);
        if (old == null) return false;
        detach(sku, old);
        return true;
    }

    int countBetween(long lo, long hi) {
        if (lo > hi) return 0;
        int n = 0;
        for (TreeSet<String> b : byPrice.subMap(lo, true, hi, true).values()) n += b.size();
        return n;
    }

    String cheapestAtLeast(long price) {
        Map.Entry<Long, TreeSet<String>> e = byPrice.ceilingEntry(price);
        return e == null ? null : e.getValue().first();
    }

    String priciestAtMost(long price) {
        Map.Entry<Long, TreeSet<String>> e = byPrice.floorEntry(price);
        return e == null ? null : e.getValue().first();
    }

    List<String> band(long lo, long hi) {
        List<String> out = new ArrayList<>();
        if (lo > hi) return out;
        for (TreeSet<String> b : byPrice.subMap(lo, true, hi, true).values()) out.addAll(b);
        return out;
    }
}

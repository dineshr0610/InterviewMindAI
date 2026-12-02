import java.util.*;
import java.util.stream.*;

record Sale(String region, String product, int units, long unitPriceCents) {}

final class SalesReport {
    private SalesReport() {}

    private static long revenue(Sale s) { return (long) s.units() * s.unitPriceCents(); }

    static SortedMap<String, Long> revenueByRegion(List<Sale> sales) {
        return sales.stream().collect(Collectors.groupingBy(Sale::region, TreeMap::new, Collectors.summingLong(SalesReport::revenue)));
    }

    static SortedMap<String, String> bestProductByRegion(List<Sale> sales) {
        Map<String, Map<String, Long>> byRegion = sales.stream().collect(Collectors.groupingBy(Sale::region, TreeMap::new,
                Collectors.groupingBy(Sale::product, Collectors.summingLong(SalesReport::revenue))));
        Comparator<Map.Entry<String, Long>> order = Map.Entry.<String, Long>comparingByValue()
                .thenComparing(Map.Entry.comparingByKey(Comparator.reverseOrder()));
        TreeMap<String, String> out = new TreeMap<>();
        byRegion.forEach((region, products) -> out.put(region, products.entrySet().stream().max(order).orElseThrow().getKey()));
        return out;
    }

    static List<String> topProducts(List<Sale> sales, int n) {
        if (n < 0) throw new IllegalArgumentException("n must be >= 0");
        return sales.stream()
                .collect(Collectors.groupingBy(Sale::product, Collectors.summingLong(Sale::units)))
                .entrySet().stream()
                .sorted(Map.Entry.<String, Long>comparingByValue().reversed().thenComparing(Map.Entry.comparingByKey()))
                .limit(n)
                .map(Map.Entry::getKey)
                .collect(Collectors.toList());
    }

    static long totalUnits(List<Sale> sales) {
        return sales.stream().mapToLong(Sale::units).sum();
    }
}

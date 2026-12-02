import java.util.*;
import java.util.stream.*;

record Line(String sku, int qty) {}

record Order(String id, String customer, List<Line> lines) {}

final class OrderAnalytics {
    private OrderAnalytics() {}

    static List<String> distinctSkus(List<Order> orders) {
        return orders.stream().flatMap(o -> o.lines().stream()).map(Line::sku).distinct().sorted().collect(Collectors.toList());
    }

    static SortedMap<String, Integer> quantityBySku(List<Order> orders) {
        return orders.stream().flatMap(o -> o.lines().stream())
                .collect(Collectors.groupingBy(Line::sku, TreeMap::new, Collectors.summingInt(Line::qty)));
    }

    static SortedMap<String, SortedSet<String>> customersBySku(List<Order> orders) {
        return orders.stream()
                .flatMap(o -> o.lines().stream().map(l -> Map.entry(l.sku(), o.customer())))
                .collect(Collectors.groupingBy(Map.Entry::getKey, TreeMap::new,
                        Collectors.mapping(Map.Entry::getValue, Collectors.toCollection(TreeSet::new))));
    }

    static List<String> ordersContainingAll(List<Order> orders, Set<String> skus) {
        return orders.stream()
                .filter(o -> o.lines().stream().map(Line::sku).collect(Collectors.toSet()).containsAll(skus))
                .map(Order::id)
                .collect(Collectors.toList());
    }
}

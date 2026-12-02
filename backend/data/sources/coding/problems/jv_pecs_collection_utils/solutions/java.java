import java.util.*;
import java.util.function.*;

final class CollectionUtils {
    private CollectionUtils() {}

    static <T> int copyIf(Collection<? extends T> src, Collection<? super T> dst, Predicate<? super T> keep) {
        int n = 0;
        for (T x : src) {
            if (keep.test(x)) {
                dst.add(x);
                n++;
            }
        }
        return n;
    }

    static <T> Optional<T> maxBy(Iterable<? extends T> items, Comparator<? super T> cmp) {
        T best = null;
        boolean found = false;
        for (T x : items) {
            if (!found || cmp.compare(x, best) > 0) {
                best = x;
                found = true;
            }
        }
        return found ? Optional.ofNullable(best) : Optional.empty();
    }

    static double sum(Collection<? extends Number> nums) {
        double s = 0;
        for (Number n : nums) s += n.doubleValue();
        return s;
    }

    static <K, V extends Comparable<? super V>> List<K> keysByValue(Map<K, ? extends V> map) {
        List<Map.Entry<K, ? extends V>> entries = new ArrayList<>(map.entrySet());
        entries.sort((a, b) -> a.getValue().compareTo(b.getValue()));
        List<K> keys = new ArrayList<>();
        for (Map.Entry<K, ? extends V> e : entries) keys.add(e.getKey());
        return keys;
    }
}

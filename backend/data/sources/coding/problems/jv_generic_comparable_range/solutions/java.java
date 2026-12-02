import java.util.*;

final class Range<T extends Comparable<? super T>> {
    private final T lo;
    private final T hi;

    private Range(T lo, T hi) {
        this.lo = lo;
        this.hi = hi;
    }

    static <T extends Comparable<? super T>> Range<T> of(T lo, T hi) {
        if (lo == null || hi == null) throw new IllegalArgumentException("bounds must not be null");
        if (lo.compareTo(hi) > 0) throw new IllegalArgumentException("lo > hi");
        return new Range<>(lo, hi);
    }

    T lo() { return lo; }

    T hi() { return hi; }

    boolean contains(T value) {
        return lo.compareTo(value) <= 0 && value.compareTo(hi) <= 0;
    }

    boolean overlaps(Range<T> other) {
        return lo.compareTo(other.hi) <= 0 && other.lo.compareTo(hi) <= 0;
    }

    private static <T extends Comparable<? super T>> T max(T a, T b) { return a.compareTo(b) >= 0 ? a : b; }

    private static <T extends Comparable<? super T>> T min(T a, T b) { return a.compareTo(b) <= 0 ? a : b; }

    Optional<Range<T>> intersect(Range<T> other) {
        if (!overlaps(other)) return Optional.empty();
        return Optional.of(new Range<>(max(lo, other.lo), min(hi, other.hi)));
    }

    Range<T> span(Range<T> other) {
        return new Range<>(min(lo, other.lo), max(hi, other.hi));
    }

    static <T extends Comparable<? super T>> List<Range<T>> mergeAll(Collection<Range<T>> ranges) {
        List<Range<T>> sorted = new ArrayList<>(ranges);
        sorted.sort((a, b) -> a.lo.compareTo(b.lo));
        List<Range<T>> out = new ArrayList<>();
        for (Range<T> r : sorted) {
            if (!out.isEmpty() && out.get(out.size() - 1).overlaps(r)) {
                out.set(out.size() - 1, out.get(out.size() - 1).span(r));
            } else {
                out.add(r);
            }
        }
        return out;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof Range)) return false;
        Range<?> r = (Range<?>) o;
        return lo.equals(r.lo) && hi.equals(r.hi);
    }

    @Override
    public int hashCode() { return Objects.hash(lo, hi); }

    @Override
    public String toString() { return "[" + lo + ".." + hi + "]"; }
}

import java.util.*;
import java.util.stream.*;

record Result(String student, String course, int score) {}

final class GradeStats {
    private GradeStats() {}

    static Map<Boolean, List<String>> passFail(List<Result> results, int passMark) {
        return results.stream().collect(Collectors.partitioningBy(r -> r.score() >= passMark,
                Collectors.collectingAndThen(Collectors.mapping(Result::student, Collectors.toCollection(TreeSet::new)),
                        ArrayList::new)));
    }

    private static String fmt(Result r) { return r.student() + "/" + r.course() + ":" + r.score(); }

    static Optional<String> spread(List<Result> results) {
        Comparator<Result> byScore = Comparator.comparingInt(Result::score);
        return results.stream().collect(Collectors.teeing(
                Collectors.minBy(byScore),
                Collectors.maxBy(byScore),
                (mn, mx) -> mn.map(a -> "min=" + fmt(a) + " max=" + fmt(mx.get()))));
    }

    static SortedMap<String, IntSummaryStatistics> statsByCourse(List<Result> results) {
        return results.stream().collect(Collectors.groupingBy(Result::course, TreeMap::new, Collectors.summarizingInt(Result::score)));
    }

    private static String letter(int s) {
        return s >= 90 ? "A" : s >= 80 ? "B" : s >= 70 ? "C" : s >= 60 ? "D" : "F";
    }

    static Map<String, Long> letterHistogram(List<Result> results) {
        Map<String, Long> h = new LinkedHashMap<>();
        for (String l : List.of("A", "B", "C", "D", "F")) h.put(l, 0L);
        results.forEach(r -> h.merge(letter(r.score()), 1L, Long::sum));
        return h;
    }
}

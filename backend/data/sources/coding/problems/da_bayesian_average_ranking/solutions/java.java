import java.util.*;

class Solution {
    public String[] bayesianRanking(String[][] reviews, int priorMeanTenths, int priorWeight) {
        Map<String, long[]> stats = new HashMap<>();
        for (String[] r : reviews) {
            long[] s = stats.computeIfAbsent(r[0], k -> new long[2]);
            s[0] += Long.parseLong(r[1]);
            s[1] += 1;
        }
        List<String> names = new ArrayList<>(stats.keySet());
        names.sort((a, b) -> {
            long na = (long) priorWeight * priorMeanTenths + 10 * stats.get(a)[0], da = priorWeight + stats.get(a)[1];
            long nb = (long) priorWeight * priorMeanTenths + 10 * stats.get(b)[0], db = priorWeight + stats.get(b)[1];
            int c = Long.compare(nb * da, na * db);
            return c != 0 ? c : a.compareTo(b);
        });
        return names.toArray(new String[0]);
    }
}

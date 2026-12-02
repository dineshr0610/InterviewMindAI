import java.util.*;

class Solution {
    private static String pct(long covered, long total) {
        if (total == 0) return "100.00";
        long bp = covered * 10000 / total;
        return String.format(Locale.ROOT, "%d.%02d", bp / 100, bp % 100);
    }

    public String[] coverageReport(int[] executable, int[] executed, int[][] branches) {
        TreeSet<Integer> lineSet = new TreeSet<>();
        for (int l : executable) lineSet.add(l);
        Set<Integer> ran = new HashSet<>();
        for (int l : executed) ran.add(l);
        List<Integer> lines = new ArrayList<>(lineSet);
        int covered = 0;
        for (int l : lines) if (ran.contains(l)) covered++;
        int taken = 0;
        TreeMap<Integer, int[]> perLine = new TreeMap<>();
        for (int[] b : branches) {
            if (b[2] > 0) taken++;
            int[] c = perLine.computeIfAbsent(b[0], k -> new int[2]);
            if (b[2] > 0) c[0]++;
            c[1]++;
        }
        List<String> ranges = new ArrayList<>();
        int i = 0;
        while (i < lines.size()) {
            if (ran.contains(lines.get(i))) { i++; continue; }
            int j = i;
            while (j + 1 < lines.size() && !ran.contains(lines.get(j + 1))) j++;
            ranges.add(i == j ? String.valueOf(lines.get(i)) : lines.get(i) + "-" + lines.get(j));
            i = j + 1;
        }
        List<String> partial = new ArrayList<>();
        for (Map.Entry<Integer, int[]> e : perLine.entrySet()) {
            if (e.getValue()[0] > 0 && e.getValue()[0] < e.getValue()[1]) partial.add(String.valueOf(e.getKey()));
        }
        return new String[]{
            "lines " + covered + "/" + lines.size() + " " + pct(covered, lines.size()) + "%",
            "branches " + taken + "/" + branches.length + " " + pct(taken, branches.length) + "%",
            "missed " + (ranges.isEmpty() ? "-" : String.join(",", ranges)),
            "partial " + (partial.isEmpty() ? "-" : String.join(",", partial)),
        };
    }
}

import java.util.*;

class Solution {
    private static String winner(long[] a, long[] b) {
        long l = a[0] * b[1], r = b[0] * a[1];
        return l > r ? "A" : r > l ? "B" : "tie";
    }

    public String[] simpsonsCheck(String[][] rows) {
        Map<String, long[][]> seg = new LinkedHashMap<>();
        long[][] tot = new long[2][2];
        for (String[] r : rows) {
            int v = r[1].equals("A") ? 0 : 1;
            long c = Long.parseLong(r[2]), u = Long.parseLong(r[3]);
            long[][] s = seg.computeIfAbsent(r[0], k -> new long[2][2]);
            s[v][0] += c; s[v][1] += u;
            tot[v][0] += c; tot[v][1] += u;
        }
        String overall = winner(tot[0], tot[1]);
        List<String> ws = new ArrayList<>();
        for (long[][] s : seg.values()) if (s[0][1] > 0 && s[1][1] > 0) ws.add(winner(s[0], s[1]));
        String verdict;
        String opposite = overall.equals("A") ? "B" : "A";
        if (ws.isEmpty()) verdict = "insufficient";
        else if (ws.stream().allMatch(w -> w.equals(overall))) verdict = "consistent";
        else if (!overall.equals("tie") && ws.stream().allMatch(w -> w.equals(opposite))) verdict = "paradox";
        else verdict = "mixed";
        return new String[]{overall, verdict};
    }
}

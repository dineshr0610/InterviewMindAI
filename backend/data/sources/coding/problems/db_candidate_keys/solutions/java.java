import java.util.*;

class Solution {
    public String[] candidateKeys(String[] attributes, String[] fds) {
        int n = attributes.length;
        Map<String, Integer> idx = new HashMap<>();
        for (int i = 0; i < n; i++) idx.put(attributes[i], i);
        int m = fds.length;
        int[] lhs = new int[m], rhs = new int[m];
        for (int i = 0; i < m; i++) {
            int arrow = fds[i].indexOf("->");
            for (String a : fds[i].substring(0, arrow).split(",")) if (!a.isEmpty()) lhs[i] |= 1 << idx.get(a);
            for (String a : fds[i].substring(arrow + 2).split(",")) if (!a.isEmpty()) rhs[i] |= 1 << idx.get(a);
        }
        int full = (1 << n) - 1;
        List<Integer> keys = new ArrayList<>();
        // enumerate subsets in order of size so that minimality can be checked against smaller keys
        List<Integer> subsets = new ArrayList<>();
        for (int s = 0; s <= full; s++) subsets.add(s);
        subsets.sort(Comparator.comparingInt(Integer::bitCount));
        for (int s : subsets) {
            boolean hasKey = false;
            for (int k : keys) if ((k & s) == k) { hasKey = true; break; }
            if (hasKey) continue;
            int c = s;
            boolean changed = true;
            while (changed) {
                changed = false;
                for (int i = 0; i < m; i++) {
                    if ((lhs[i] & c) == lhs[i] && (rhs[i] & c) != rhs[i]) { c |= rhs[i]; changed = true; }
                }
            }
            if (c == full) keys.add(s);
        }
        List<String> out = new ArrayList<>();
        for (int k : keys) {
            List<String> names = new ArrayList<>();
            for (int i = 0; i < n; i++) if ((k >> i & 1) == 1) names.add(attributes[i]);
            Collections.sort(names);
            out.add(String.join(",", names));
        }
        out.sort((a, b) -> {
            int ca = a.split(",", -1).length, cb = b.split(",", -1).length;
            if (a.isEmpty()) ca = 0;
            if (b.isEmpty()) cb = 0;
            return ca != cb ? Integer.compare(ca, cb) : a.compareTo(b);
        });
        return out.toArray(new String[0]);
    }
}

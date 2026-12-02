import java.util.*;

class Solution {
    private int n;
    private int[] lhs;
    private int[] rhsBit;

    private int closure(int s) {
        int c = s;
        boolean changed = true;
        while (changed) {
            changed = false;
            for (int i = 0; i < lhs.length; i++) {
                if ((c & rhsBit[i]) == 0 && (lhs[i] & c) == lhs[i]) { c |= rhsBit[i]; changed = true; }
            }
        }
        return c;
    }

    public String highestNormalForm(String[] attributes, String[] fds) {
        n = attributes.length;
        Map<String, Integer> idx = new HashMap<>();
        for (int i = 0; i < n; i++) idx.put(attributes[i], i);
        List<int[]> rules = new ArrayList<>();
        for (String fd : fds) {
            int arrow = fd.indexOf("->");
            int l = 0;
            for (String a : fd.substring(0, arrow).split(",")) if (!a.isEmpty()) l |= 1 << idx.get(a);
            for (String a : fd.substring(arrow + 2).split(",")) {
                if (a.isEmpty()) continue;
                int bit = 1 << idx.get(a);
                if ((l & bit) == 0) rules.add(new int[]{l, bit});
            }
        }
        lhs = new int[rules.size()];
        rhsBit = new int[rules.size()];
        for (int i = 0; i < rules.size(); i++) { lhs[i] = rules.get(i)[0]; rhsBit[i] = rules.get(i)[1]; }
        int full = (1 << n) - 1;
        Integer[] order = new Integer[full + 1];
        for (int s = 0; s <= full; s++) order[s] = s;
        Arrays.sort(order, Comparator.comparingInt(Integer::bitCount));
        List<Integer> keys = new ArrayList<>();
        for (int s : order) {
            boolean sup = false;
            for (int k : keys) if ((k & s) == k) { sup = true; break; }
            if (!sup && closure(s) == full) keys.add(s);
        }
        int prime = 0;
        for (int k : keys) prime |= k;
        boolean bcnf = true, third = true;
        for (int i = 0; i < lhs.length; i++) {
            boolean superKey = closure(lhs[i]) == full;
            if (!superKey) {
                bcnf = false;
                if ((prime & rhsBit[i]) == 0) third = false;
            }
        }
        if (bcnf) return "BCNF";
        if (third) return "3NF";
        for (int k : keys) {
            // every proper subset of k
            for (int sub = (k - 1) & k; ; sub = (sub - 1) & k) {
                int derived = closure(sub) & ~sub;
                if ((derived & ~prime) != 0) return "1NF";
                if (sub == 0) break;
            }
        }
        return "2NF";
    }
}

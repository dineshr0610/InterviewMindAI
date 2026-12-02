import java.util.*;

class Solution {
    private static boolean digits(String s) {
        if (s.isEmpty() || s.length() > 9) return false;
        for (int i = 0; i < s.length(); i++) if (s.charAt(i) < '0' || s.charAt(i) > '9') return false;
        return true;
    }

    public int[] expandCronField(String field, int minValue, int maxValue) {
        TreeSet<Integer> values = new TreeSet<>();
        for (String item : field.split(",", -1)) {
            String base = item;
            int step = 1;
            boolean slash = false;
            int si = item.indexOf('/');
            if (si >= 0) {
                slash = true;
                base = item.substring(0, si);
                String st = item.substring(si + 1);
                if (!digits(st) || Integer.parseInt(st) == 0) return new int[0];
                step = Integer.parseInt(st);
            }
            int lo, hi;
            if (base.equals("*")) {
                lo = minValue;
                hi = maxValue;
            } else {
                int di = base.indexOf('-');
                String a = di >= 0 ? base.substring(0, di) : base;
                String b = di >= 0 ? base.substring(di + 1) : null;
                if (!digits(a) || (b != null && !digits(b))) return new int[0];
                lo = Integer.parseInt(a);
                hi = b != null ? Integer.parseInt(b) : (slash ? maxValue : lo);
                if (lo < minValue || hi > maxValue || lo > hi) return new int[0];
            }
            for (long v = lo; v <= hi; v += step) values.add((int) v);
        }
        int[] out = new int[values.size()];
        int i = 0;
        for (int v : values) out[i++] = v;
        return out;
    }
}

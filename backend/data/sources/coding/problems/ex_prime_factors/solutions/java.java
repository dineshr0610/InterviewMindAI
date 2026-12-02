import java.util.*;

class Solution {
    public long[] primeFactors(long value) {
        List<Long> factors = new ArrayList<>();
        for (long d = 2; d * d <= value; d++) {
            while (value % d == 0) {
                factors.add(d);
                value /= d;
            }
        }
        if (value > 1) factors.add(value);
        long[] out = new long[factors.size()];
        for (int i = 0; i < out.length; i++) out[i] = factors.get(i);
        return out;
    }
}

import java.util.*;

class Solution {
    public int[] rebase(int inputBase, int[] digits, int outputBase) {
        long value = 0;
        for (int d : digits) value = value * inputBase + d;
        if (value == 0) return new int[] {0};
        List<Integer> out = new ArrayList<>();
        while (value > 0) {
            out.add((int) (value % outputBase));
            value /= outputBase;
        }
        int[] result = new int[out.size()];
        for (int i = 0; i < result.length; i++) result[i] = out.get(out.size() - 1 - i);
        return result;
    }
}

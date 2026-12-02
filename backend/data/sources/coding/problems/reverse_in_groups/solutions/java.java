class Solution {
    public int[] reverseInGroups(int[] values, int k) {
        int[] out = values.clone();
        for (int start = 0; start + k <= out.length; start += k) {
            for (int i = start, j = start + k - 1; i < j; i++, j--) {
                int t = out[i];
                out[i] = out[j];
                out[j] = t;
            }
        }
        return out;
    }
}

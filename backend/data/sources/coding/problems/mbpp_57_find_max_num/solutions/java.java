class Solution {
    public long findMaxNum(int[] arr) {
        int[] count = new int[10];
        for (int d : arr) count[d]++;
        long value = 0;
        for (int d = 9; d >= 0; d--) {
            for (int i = 0; i < count[d]; i++) value = value * 10 + d;
        }
        return value;
    }
}

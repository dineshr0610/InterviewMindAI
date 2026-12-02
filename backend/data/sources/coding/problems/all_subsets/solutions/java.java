import java.util.*;

class Solution {
    public int[][] allSubsets(int[] nums) {
        int[] values = nums.clone();
        Arrays.sort(values);
        List<int[]> out = new ArrayList<>();
        build(values, 0, new ArrayList<>(), out);
        return out.toArray(new int[0][]);
    }

    private void build(int[] values, int index, List<Integer> current, List<int[]> out) {
        if (index == values.length) {
            int[] subset = new int[current.size()];
            for (int i = 0; i < subset.length; i++) subset[i] = current.get(i);
            out.add(subset);
            return;
        }
        build(values, index + 1, current, out);
        current.add(values[index]);
        build(values, index + 1, current, out);
        current.remove(current.size() - 1);
    }
}

import java.util.*;

class Solution {
    public int[] mergeSortedLists(int[][] lists) {
        PriorityQueue<int[]> heap = new PriorityQueue<>((a, b) -> Integer.compare(lists[a[0]][a[1]], lists[b[0]][b[1]]));
        int total = 0;
        for (int i = 0; i < lists.length; i++) {
            total += lists[i].length;
            if (lists[i].length > 0) heap.add(new int[]{i, 0});
        }
        int[] out = new int[total];
        int size = 0;
        while (!heap.isEmpty()) {
            int[] top = heap.poll();
            out[size++] = lists[top[0]][top[1]];
            if (top[1] + 1 < lists[top[0]].length) heap.add(new int[]{top[0], top[1] + 1});
        }
        return out;
    }
}

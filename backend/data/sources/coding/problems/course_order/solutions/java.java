import java.util.*;

class Solution {
    public int[] courseOrder(int n, int[][] prerequisites) {
        List<List<Integer>> after = new ArrayList<>();
        for (int i = 0; i < n; i++) after.add(new ArrayList<>());
        int[] indegree = new int[n];
        for (int[] p : prerequisites) {
            after.get(p[1]).add(p[0]);
            indegree[p[0]]++;
        }
        PriorityQueue<Integer> ready = new PriorityQueue<>();
        for (int c = 0; c < n; c++) if (indegree[c] == 0) ready.add(c);
        int[] order = new int[n];
        int size = 0;
        while (!ready.isEmpty()) {
            int c = ready.poll();
            order[size++] = c;
            for (int nxt : after.get(c)) if (--indegree[nxt] == 0) ready.add(nxt);
        }
        return size == n ? order : new int[0];
    }
}

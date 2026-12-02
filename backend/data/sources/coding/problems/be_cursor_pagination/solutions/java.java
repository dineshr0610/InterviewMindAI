import java.util.*;

class Solution {
    public int[][] cursorPage(int[][] records, int pageSize, String cursor) {
        int[][] sorted = records.clone();
        Arrays.sort(sorted, (a, b) -> a[1] != b[1] ? Integer.compare(b[1], a[1]) : Integer.compare(b[0], a[0]));
        int start = 0;
        if (!cursor.isEmpty()) {
            if (!cursor.matches("[0-9]{1,9}:[0-9]{1,9}")) return new int[][]{{}, {}};
            String[] parts = cursor.split(":");
            int cTime = Integer.parseInt(parts[0]), cId = Integer.parseInt(parts[1]);
            while (start < sorted.length && (sorted[start][1] > cTime || (sorted[start][1] == cTime && sorted[start][0] >= cId))) start++;
        }
        int end = Math.min(sorted.length, start + pageSize);
        int[] ids = new int[end - start];
        for (int i = start; i < end; i++) ids[i - start] = sorted[i][0];
        int[] next = end < sorted.length && end > start ? new int[]{sorted[end - 1][1], sorted[end - 1][0]} : new int[0];
        return new int[][]{ids, next};
    }
}

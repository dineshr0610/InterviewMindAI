import java.util.*;

class Solution {
    public String[] chooseIndex(String[] indexes, String[] equalityCols, String rangeCol, String orderBy) {
        Set<String> eq = new HashSet<>(Arrays.asList(equalityCols));
        String bestName = null, bestCols = "";
        int bestUsed = 0, bestLen = 0;
        boolean bestSort = false;
        for (String spec : indexes) {
            int c = spec.indexOf(':');
            String name = spec.substring(0, c);
            String[] cols = spec.substring(c + 1).split(",");
            int used = 0;
            while (used < cols.length && eq.contains(cols[used])) used++;
            int eqPrefix = used;
            if (!rangeCol.isEmpty() && used < cols.length && cols[used].equals(rangeCol)) used++;
            if (used == 0) continue;
            boolean avoids = !orderBy.isEmpty() && eqPrefix < cols.length && cols[eqPrefix].equals(orderBy);
            boolean better;
            if (bestName == null) better = true;
            else if (used != bestUsed) better = used > bestUsed;
            else if (avoids != bestSort) better = avoids;
            else better = cols.length < bestLen;
            if (better) {
                bestName = name; bestUsed = used; bestSort = avoids; bestLen = cols.length;
                bestCols = String.join(",", Arrays.copyOfRange(cols, 0, used));
            }
        }
        return bestName == null ? new String[]{"FULL_SCAN", ""} : new String[]{bestName, bestCols};
    }
}

import java.util.*;

class Solution {
    public String[][] applyChanges(String[][] target, String[][] changes) {
        TreeMap<String, String[]> state = new TreeMap<>();
        for (String[] t : target) state.put(t[0], new String[]{t[1], t[2], "live"});
        for (String[] c : changes) {
            String[] cur = state.get(c[1]);
            if (cur != null && c[3].compareTo(cur[1]) <= 0) continue;
            if (c[0].equals("delete")) state.put(c[1], new String[]{"", c[3], "deleted"});
            else state.put(c[1], new String[]{c[2], c[3], "live"});
        }
        List<String[]> out = new ArrayList<>();
        for (Map.Entry<String, String[]> e : state.entrySet())
            if (e.getValue()[2].equals("live")) out.add(new String[]{e.getKey(), e.getValue()[0], e.getValue()[1]});
        return out.toArray(new String[0][]);
    }
}

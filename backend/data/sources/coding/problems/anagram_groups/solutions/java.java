import java.util.*;

class Solution {
    public String[][] anagramGroups(String[] words) {
        Map<String, List<String>> groups = new HashMap<>();
        for (String w : words) {
            char[] c = w.toCharArray();
            Arrays.sort(c);
            groups.computeIfAbsent(new String(c), x -> new ArrayList<>()).add(w);
        }
        List<List<String>> result = new ArrayList<>();
        for (List<String> g : groups.values()) {
            Collections.sort(g);
            result.add(g);
        }
        result.sort((a, b) -> a.get(0).compareTo(b.get(0)));
        String[][] out = new String[result.size()][];
        for (int i = 0; i < out.length; i++) out[i] = result.get(i).toArray(new String[0]);
        return out;
    }
}

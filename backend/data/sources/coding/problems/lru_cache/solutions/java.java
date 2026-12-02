import java.util.*;

class Solution {
    public int[] runLru(int capacity, String[][] operations) {
        LinkedHashMap<Integer, Integer> cache = new LinkedHashMap<>(16, 0.75f, true);
        List<Integer> results = new ArrayList<>();
        for (String[] op : operations) {
            int key = Integer.parseInt(op[1]);
            if (op[0].equals("get")) {
                Integer v = cache.get(key);
                results.add(v == null ? -1 : v);
            } else {
                cache.put(key, Integer.parseInt(op[2]));
                if (cache.size() > capacity) {
                    Integer eldest = cache.keySet().iterator().next();
                    cache.remove(eldest);
                }
            }
        }
        int[] out = new int[results.size()];
        for (int i = 0; i < out.length; i++) out[i] = results.get(i);
        return out;
    }
}

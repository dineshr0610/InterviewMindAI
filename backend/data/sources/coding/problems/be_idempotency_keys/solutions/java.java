import java.util.*;

class Solution {
    public String[] idempotencyResults(int window, String[][] requests) {
        Map<String, long[]> firstSeen = new HashMap<>();
        Map<String, String> fingerprints = new HashMap<>();
        String[] out = new String[requests.length];
        for (int i = 0; i < requests.length; i++) {
            long t = Long.parseLong(requests[i][0]);
            String key = requests[i][1], fp = requests[i][2];
            int status = Integer.parseInt(requests[i][3]);
            if (!key.isEmpty() && firstSeen.containsKey(key) && t < firstSeen.get(key)[0] + window) {
                out[i] = fingerprints.get(key).equals(fp) ? "replay" : "conflict";
                continue;
            }
            out[i] = "process";
            if (key.isEmpty()) continue;
            if (status < 500) {
                firstSeen.put(key, new long[]{t});
                fingerprints.put(key, fp);
            } else {
                firstSeen.remove(key);
                fingerprints.remove(key);
            }
        }
        return out;
    }
}

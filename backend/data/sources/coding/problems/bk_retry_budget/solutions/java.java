import java.util.*;

class Solution {
    public String[] runClient(int maxAttempts, int base, int cap, int ratio, int reserve, String[][] requests) {
        Set<String> retryable = Set.of("ERR", "429", "502", "503", "504");
        Set<String> safe = Set.of("GET", "HEAD", "PUT", "DELETE");
        long started = 0, retries = 0;
        String[] out = new String[requests.length];
        for (int i = 0; i < requests.length; i++) {
            started++;
            String[] items = requests[i][2].split(",");
            int n = 0; long waited = 0; String note = "", code;
            while (true) {
                String item = items[Math.min(n, items.length - 1)];
                n++;
                int c = item.indexOf(':');
                code = c < 0 ? item : item.substring(0, c);
                if (!retryable.contains(code)) break;
                if (!(safe.contains(requests[i][0]) || requests[i][1].equals("yes")) || n >= maxAttempts) break;
                if (!(retries < started * ratio / 100 + reserve)) { note = " budget"; break; }
                long delay = base;
                for (int k = 1; k < n && delay < cap; k++) delay *= 2;
                delay = Math.min(cap, delay);
                if (c >= 0) delay = Math.max(delay, Long.parseLong(item.substring(c + 1)) * 1000);
                waited += delay;
                retries++;
            }
            out[i] = code + " attempts=" + n + " waited=" + waited + note;
        }
        return out;
    }
}

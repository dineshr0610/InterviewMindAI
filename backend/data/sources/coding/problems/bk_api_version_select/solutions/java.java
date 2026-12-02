import java.util.*;

class Solution {
    private static boolean digits(String s) {
        if (s.isEmpty()) return false;
        for (char c : s.toCharArray()) if (c < '0' || c > '9') return false;
        return true;
    }

    public String[] resolveVersions(String[] versions, int defaultVersion, String[][] requests) {
        Map<Integer, String> status = new HashMap<>();
        for (String v : versions) { String[] p = v.split(":"); status.put(Integer.parseInt(p[0]), p[1]); }
        String[] out = new String[requests.length];
        for (int i = 0; i < requests.length; i++) {
            String path = requests[i][0], header = requests[i][1], accept = requests[i][2];
            Set<Integer> found = new HashSet<>();
            for (String seg : path.split("/")) {
                if (seg.isEmpty()) continue;
                if (seg.length() > 1 && seg.charAt(0) == 'v' && digits(seg.substring(1))) found.add(Integer.parseInt(seg.substring(1)));
                break;
            }
            if (!header.isEmpty()) {
                if (!digits(header)) { out[i] = "400 bad version"; continue; }
                found.add(Integer.parseInt(header));
            }
            for (String media : accept.split(",")) {
                String m = media.split(";")[0].trim().toLowerCase(Locale.ROOT);
                String pre = "application/vnd.shop.v", suf = "+json";
                if (m.startsWith(pre) && m.endsWith(suf) && m.length() > pre.length() + suf.length()
                        && digits(m.substring(pre.length(), m.length() - suf.length()))) {
                    found.add(Integer.parseInt(m.substring(pre.length(), m.length() - suf.length())));
                    break;
                }
            }
            if (found.size() > 1) { out[i] = "400 conflicting versions"; continue; }
            int n = found.isEmpty() ? defaultVersion : found.iterator().next();
            String s = status.get(n);
            if (s == null) out[i] = "404 unknown version";
            else if (s.equals("retired")) out[i] = "410 gone";
            else if (s.equals("current")) out[i] = "200 v" + n;
            else out[i] = "200 v" + n + " " + s;
        }
        return out;
    }
}

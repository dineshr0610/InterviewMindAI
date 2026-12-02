import java.util.*;

class Solution {
    // returns null for "*", otherwise list of {weakFlag, tag}
    private static List<String[]> tags(String v) {
        if (v.trim().equals("*")) return null;
        List<String[]> out = new ArrayList<>();
        for (String part : v.split(",", -1)) {
            String p = part.replaceAll("^ +| +$", "");
            boolean weak = p.startsWith("W/");
            String t = weak ? p.substring(2) : p;
            if (t.length() >= 2 && t.charAt(0) == '"' && t.charAt(t.length() - 1) == '"' && t.indexOf('"', 1) == t.length() - 1)
                out.add(new String[]{weak ? "w" : "s", t});
        }
        return out;
    }

    public String[] handleConditional(String[][] requests) {
        Map<String, String[]> store = new HashMap<>();
        int counter = 0;
        String[] out = new String[requests.length];
        for (int i = 0; i < requests.length; i++) {
            String method = requests[i][0], path = requests[i][1], im = requests[i][2], inm = requests[i][3], body = requests[i][4];
            String[] cur = store.get(path);
            if (!im.isEmpty()) {
                List<String[]> t = tags(im);
                boolean ok = false;
                if (cur != null) {
                    if (t == null) ok = true;
                    else for (String[] x : t) if (x[0].equals("s") && x[1].equals(cur[0])) ok = true;
                }
                if (!ok) { out[i] = "412"; continue; }
            }
            if (!inm.isEmpty()) {
                List<String[]> t = tags(inm);
                boolean hit = false;
                if (cur != null) {
                    if (t == null) hit = true;
                    else for (String[] x : t) if (x[1].equals(cur[0])) hit = true;
                }
                if (hit) { out[i] = method.equals("GET") ? "304 " + cur[0] : "412"; continue; }
            }
            if (method.equals("GET")) {
                out[i] = cur == null ? "404" : "200 " + cur[0] + " " + cur[1];
            } else if (method.equals("PUT")) {
                if (cur != null && im.isEmpty() && inm.isEmpty()) { out[i] = "428"; continue; }
                counter++;
                String etag = "\"" + counter + "\"";
                store.put(path, new String[]{etag, body});
                out[i] = (cur == null ? "201 " : "200 ") + etag;
            } else {
                if (cur == null) out[i] = "404";
                else if (im.isEmpty()) out[i] = "428";
                else { store.remove(path); out[i] = "204"; }
            }
        }
        return out;
    }
}

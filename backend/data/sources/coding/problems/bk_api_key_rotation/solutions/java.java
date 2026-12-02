import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;

class Solution {
    private static String sha(String s) {
        try {
            byte[] d = MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : d) sb.append(String.format("%02x", b & 0xff));
            return sb.toString();
        } catch (Exception e) { throw new IllegalStateException(e); }
    }

    static final class Key { String client; String state; long until; Key(String c) { client = c; state = "active"; } }

    public String[] keyService(String[][] ops) {
        Map<String, Key> byHash = new HashMap<>();
        Map<String, String> active = new HashMap<>(), deprecated = new HashMap<>();
        int counter = 0;
        String[] out = new String[ops.length];
        for (int i = 0; i < ops.length; i++) {
            String[] op = ops[i];
            long t = Long.parseLong(op[1]);
            switch (op[0]) {
                case "create":
                case "rotate": {
                    String client = op[2];
                    boolean rotate = op[0].equals("rotate");
                    if (!rotate && active.containsKey(client)) { out[i] = "exists"; break; }
                    if (rotate && !active.containsKey(client)) { out[i] = "404"; break; }
                    if (rotate) {
                        String prev = deprecated.get(client);
                        if (prev != null) byHash.get(prev).state = "revoked";
                        Key old = byHash.get(active.get(client));
                        old.state = "deprecated";
                        old.until = t + Long.parseLong(op[3]);
                        deprecated.put(client, active.get(client));
                    }
                    counter++;
                    String key = "ak_" + client + "_" + counter, h = sha(key);
                    byHash.put(h, new Key(client));
                    active.put(client, h);
                    out[i] = key + " " + h.substring(0, 12);
                    break;
                }
                case "revoke": {
                    int n = 0;
                    for (String h : new String[]{active.remove(op[2]), deprecated.remove(op[2])}) {
                        if (h == null) continue;
                        Key k = byHash.get(h);
                        if (k.state.equals("active") || (k.state.equals("deprecated") && t < k.until)) n++;
                        k.state = "revoked";
                    }
                    out[i] = "revoked " + n;
                    break;
                }
                default: {
                    Key k = byHash.get(sha(op[2]));
                    if (k != null && k.state.equals("active")) out[i] = "ok " + k.client;
                    else if (k != null && k.state.equals("deprecated") && t < k.until) out[i] = "ok " + k.client + " deprecated";
                    else out[i] = "invalid";
                }
            }
        }
        return out;
    }
}

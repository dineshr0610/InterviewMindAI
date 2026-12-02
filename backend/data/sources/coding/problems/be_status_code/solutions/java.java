import java.util.*;

class Solution {
    public int[] statusCodes(String[][] endpoints, String[][] requests) {
        Map<String, Map<String, String[]>> byPath = new HashMap<>();
        for (String[] e : endpoints) {
            byPath.computeIfAbsent(e[1], k -> new HashMap<>()).put(e[0], new String[]{e[2], e[3]});
        }
        int[] out = new int[requests.length];
        for (int i = 0; i < requests.length; i++) {
            String[] r = requests[i];
            String method = r[0], path = r[1], cred = r[2], ctype = r[3], body = r[4], resource = r[5];
            Map<String, String[]> methods = byPath.get(path);
            if (methods == null) { out[i] = 404; continue; }
            String[] ep = methods.get(method);
            if (ep == null) { out[i] = 405; continue; }
            String auth = ep[0];
            boolean json = ep[1].equals("json");
            int semi = ctype.indexOf(';');
            String media = (semi >= 0 ? ctype.substring(0, semi) : ctype).trim().toLowerCase();
            if (!auth.equals("public") && (cred.equals("none") || cred.equals("expired"))) out[i] = 401;
            else if (auth.equals("admin") && !cred.equals("admin")) out[i] = 403;
            else if (json && !media.equals("application/json")) out[i] = 415;
            else if (json && (body.equals("empty") || body.equals("malformed"))) out[i] = 400;
            else if (json && body.equals("invalid")) out[i] = 422;
            else if (resource.equals("missing")) out[i] = 404;
            else if (method.equals("POST")) out[i] = 201;
            else if (method.equals("DELETE")) out[i] = 204;
            else out[i] = 200;
        }
        return out;
    }
}

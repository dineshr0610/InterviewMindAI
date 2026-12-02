import java.util.*;

class Solution {
    private static List<String> segments(String path) {
        List<String> out = new ArrayList<>();
        for (String s : path.split("/")) if (!s.isEmpty()) out.add(s);
        return out;
    }

    public String[] matchRoutes(String[] routes, String[] requests) {
        int n = routes.length;
        String[] methods = new String[n];
        List<List<String>> paths = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            int sp = routes[i].indexOf(' ');
            methods[i] = routes[i].substring(0, sp);
            paths.add(segments(routes[i].substring(sp + 1)));
        }
        String[] out = new String[requests.length];
        for (int q = 0; q < requests.length; q++) {
            int sp = requests[q].indexOf(' ');
            String method = requests[q].substring(0, sp);
            String target = requests[q].substring(sp + 1);
            int qm = target.indexOf('?');
            if (qm >= 0) target = target.substring(0, qm);
            List<String> segs = segments(target);
            TreeSet<String> allowed = new TreeSet<>();
            int best = -1;
            String bestShape = null;
            List<String> bestParams = null;
            for (int i = 0; i < n; i++) {
                List<String> r = paths.get(i);
                if (r.size() != segs.size()) continue;
                List<String> params = new ArrayList<>();
                StringBuilder shape = new StringBuilder();
                boolean ok = true;
                for (int k = 0; k < r.size(); k++) {
                    String p = r.get(k);
                    if (p.length() >= 2 && p.startsWith("{") && p.endsWith("}")) {
                        params.add(p.substring(1, p.length() - 1) + "=" + segs.get(k));
                        shape.append('1');
                    } else if (p.equals(segs.get(k))) {
                        shape.append('0');
                    } else {
                        ok = false;
                        break;
                    }
                }
                if (!ok) continue;
                allowed.add(methods[i]);
                if (!methods[i].equals(method)) continue;
                String s = shape.toString();
                if (best == -1 || s.compareTo(bestShape) < 0) {
                    best = i;
                    bestShape = s;
                    bestParams = params;
                }
            }
            if (allowed.isEmpty()) out[q] = "404";
            else if (best == -1) out[q] = "405 " + String.join(",", allowed);
            else out[q] = bestParams.isEmpty() ? String.valueOf(best) : best + " " + String.join(",", bestParams);
        }
        return out;
    }
}

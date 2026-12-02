import java.util.*;

class Solution {
    public String[] cacheDecisions(String[][] cases) {
        String[] out = new String[cases.length];
        Set<String> numeric = Set.of("max-age", "s-maxage", "stale-while-revalidate");
        for (int i = 0; i < cases.length; i++) {
            Map<String, String> d = new HashMap<>();
            for (String raw : cases[i][0].split(",", -1)) {
                String item = raw.replaceAll("^ +| +$", "");
                if (item.isEmpty()) continue;
                int eq = item.indexOf('=');
                String name = (eq < 0 ? item : item.substring(0, eq)).replaceAll("^ +| +$", "").toLowerCase(Locale.ROOT);
                String value = eq < 0 ? "" : item.substring(eq + 1).replaceAll("^ +| +$", "");
                if (value.length() >= 2 && value.startsWith("\"") && value.endsWith("\"")) value = value.substring(1, value.length() - 1);
                if (numeric.contains(name) && !value.matches("[0-9]+")) continue;
                d.putIfAbsent(name, value);
            }
            boolean auth = cases[i][2].equals("yes");
            if (d.containsKey("no-store") || d.containsKey("private")) { out[i] = "bypass"; continue; }
            if (auth && !d.containsKey("public") && !d.containsKey("s-maxage") && !d.containsKey("must-revalidate")) { out[i] = "bypass"; continue; }
            long lifetime = d.containsKey("s-maxage") ? Long.parseLong(d.get("s-maxage")) : d.containsKey("max-age") ? Long.parseLong(d.get("max-age")) : 0;
            if (d.containsKey("no-cache") || lifetime == 0) { out[i] = "revalidate"; continue; }
            long current = (cases[i][1].isEmpty() ? 0 : Long.parseLong(cases[i][1])) + Long.parseLong(cases[i][3]);
            if (current < lifetime) out[i] = "fresh " + (lifetime - current);
            else if (d.containsKey("must-revalidate") || d.containsKey("proxy-revalidate")) out[i] = "revalidate";
            else if (d.containsKey("stale-while-revalidate") && current < lifetime + Long.parseLong(d.get("stale-while-revalidate"))) out[i] = "stale-while-revalidate";
            else out[i] = "revalidate";
        }
        return out;
    }
}

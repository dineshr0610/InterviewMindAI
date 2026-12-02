import java.util.*;
import java.util.regex.*;

class Solution {
    private static final Pattern Q = Pattern.compile("0(\\.\\d{0,3})?|1(\\.0{0,3})?");

    private static String trim(String s) {
        int a = 0, b = s.length();
        while (a < b && (s.charAt(a) == ' ' || s.charAt(a) == '\t')) a++;
        while (b > a && (s.charAt(b - 1) == ' ' || s.charAt(b - 1) == '\t')) b--;
        return s.substring(a, b);
    }

    public String[] negotiate(String[] available, String[] headers) {
        String[] out = new String[headers.length];
        for (int i = 0; i < headers.length; i++) {
            List<String[]> ranges = new ArrayList<>();
            List<Integer> qs = new ArrayList<>();
            for (String part : headers[i].split(",", -1)) {
                String[] pieces = part.split(";", -1);
                String mt = trim(pieces[0]).toLowerCase(Locale.ROOT);
                String[] sl = mt.split("/", -1);
                if (sl.length != 2 || sl[0].isEmpty() || sl[1].isEmpty() || mt.contains(" ") || mt.contains("\t")
                        || (sl[0].equals("*") && !sl[1].equals("*"))) continue;
                int q = 1000; boolean ok = true;
                for (int k = 1; k < pieces.length; k++) {
                    int eq = pieces[k].indexOf('=');
                    if (eq < 0) continue;
                    if (!trim(pieces[k].substring(0, eq)).toLowerCase(Locale.ROOT).equals("q")) continue;
                    String v = trim(pieces[k].substring(eq + 1));
                    if (!Q.matcher(v).matches()) { ok = false; break; }
                    int dot = v.indexOf('.');
                    String w = dot < 0 ? v : v.substring(0, dot), f = dot < 0 ? "" : v.substring(dot + 1);
                    q = Integer.parseInt(w) * 1000 + Integer.parseInt((f + "000").substring(0, 3));
                }
                if (ok) { ranges.add(sl); qs.add(q); }
            }
            if (ranges.isEmpty()) { ranges.add(new String[]{"*", "*"}); qs.add(1000); }
            String best = "406"; int bestQ = 0;
            for (String media : available) {
                String[] ts = media.toLowerCase(Locale.ROOT).split("/");
                int spec = -1, q = 0;
                for (int k = 0; k < ranges.size(); k++) {
                    String[] r = ranges.get(k);
                    int level = r[0].equals(ts[0]) && r[1].equals(ts[1]) ? 2 : r[0].equals(ts[0]) && r[1].equals("*") ? 1 : r[0].equals("*") ? 0 : -1;
                    if (level > spec) { spec = level; q = qs.get(k); }
                }
                if (q > bestQ) { bestQ = q; best = media; }
            }
            out[i] = best;
        }
        return out;
    }
}

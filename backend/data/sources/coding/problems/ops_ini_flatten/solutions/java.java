import java.util.*;

class Solution {
    private static String trim(String s) {
        int a = 0, b = s.length();
        while (a < b && (s.charAt(a) == ' ' || s.charAt(a) == '\t' || s.charAt(a) == '\r')) a++;
        while (b > a && (s.charAt(b - 1) == ' ' || s.charAt(b - 1) == '\t' || s.charAt(b - 1) == '\r')) b--;
        return s.substring(a, b);
    }

    private static String stripComment(String v) {
        boolean inQuotes = false;
        for (int i = 0; i < v.length(); i++) {
            char c = v.charAt(i);
            if (c == '"') inQuotes = !inQuotes;
            else if ((c == ';' || c == '#') && !inQuotes && (i == 0 || v.charAt(i - 1) == ' ' || v.charAt(i - 1) == '\t')) {
                return v.substring(0, i);
            }
        }
        return v;
    }

    public String[] parseIni(String text) {
        String section = "";
        TreeMap<String, String> data = new TreeMap<>();
        for (String raw : text.split("\n", -1)) {
            String line = trim(raw);
            if (line.isEmpty() || line.charAt(0) == ';' || line.charAt(0) == '#') continue;
            if (line.charAt(0) == '[') {
                if (line.endsWith("]")) section = trim(line.substring(1, line.length() - 1)).replace("\r", "");
                continue;
            }
            int eq = line.indexOf('=');
            if (eq < 0) continue;
            String key = trim(line.substring(0, eq));
            if (key.isEmpty()) continue;
            String value = trim(stripComment(line.substring(eq + 1)));
            if (value.length() >= 2 && value.charAt(0) == '"' && value.charAt(value.length() - 1) == '"') {
                value = value.substring(1, value.length() - 1);
            }
            data.put(section.isEmpty() ? key : section + "." + key, value);
        }
        List<String> out = new ArrayList<>();
        for (Map.Entry<String, String> e : data.entrySet()) out.add(e.getKey() + "=" + e.getValue());
        return out.toArray(new String[0]);
    }
}

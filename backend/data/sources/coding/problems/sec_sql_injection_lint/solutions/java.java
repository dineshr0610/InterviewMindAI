import java.util.*;
import java.util.regex.Pattern;

class Solution {
    private static final Pattern[] SQL = {
        Pattern.compile("\\bselect\\b.*\\bfrom\\b", Pattern.CASE_INSENSITIVE),
        Pattern.compile("\\binsert\\s+into\\b", Pattern.CASE_INSENSITIVE),
        Pattern.compile("\\bupdate\\b.*\\bset\\b", Pattern.CASE_INSENSITIVE),
        Pattern.compile("\\bdelete\\s+from\\b", Pattern.CASE_INSENSITIVE),
        Pattern.compile("\\bwhere\\b", Pattern.CASE_INSENSITIVE),
        Pattern.compile("\\border\\s+by\\b", Pattern.CASE_INSENSITIVE),
    };
    private static final String QUOTES = "'\"`";
    private static final String PREFIX = "fFrRbBuU";

    private static boolean isIdent(char c) {
        return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_';
    }

    private static boolean literalStart(String line, int q) {
        for (int k = 0; k < 3; k++) {
            if (q + k >= line.length()) return false;
            char c = line.charAt(q + k);
            if (QUOTES.indexOf(c) >= 0) return true;
            if (PREFIX.indexOf(c) < 0) return false;
        }
        return false;
    }

    private static boolean unsafe(String line, int start, int end, String prefix, char quote, String body) {
        int n = line.length();
        if (prefix.toLowerCase().indexOf('f') >= 0 && body.indexOf('{') >= 0) return true;
        if (quote == '`' && body.contains("${")) return true;
        int p = end;
        while (p < n && line.charAt(p) == ' ') p++;
        if (p < n && line.charAt(p) == '%') return true;
        if (line.startsWith(".format(", p)) return true;
        if (p < n && line.charAt(p) == '+') {
            int q = p + 1;
            while (q < n && line.charAt(q) == ' ') q++;
            if (!literalStart(line, q)) return true;
        }
        p = start - 1;
        while (p >= 0 && line.charAt(p) == ' ') p--;
        if (p >= 0 && line.charAt(p) == '+') {
            int q = p - 1;
            while (q >= 0 && line.charAt(q) == ' ') q--;
            if (q < 0 || QUOTES.indexOf(line.charAt(q)) < 0) return true;
        }
        return false;
    }

    public int[] findSqliLines(String[] lines) {
        List<Integer> flagged = new ArrayList<>();
        for (int number = 1; number <= lines.length; number++) {
            String line = lines[number - 1];
            String head = line.replaceAll("^\\s+", "");
            if (head.startsWith("#") || head.startsWith("//")) continue;
            int n = line.length(), i = 0;
            boolean hit = false;
            while (i < n && !hit) {
                char c = line.charAt(i);
                if (QUOTES.indexOf(c) < 0) { i++; continue; }
                int k = i;
                while (k > 0 && i - k < 2 && PREFIX.indexOf(line.charAt(k - 1)) >= 0) k--;
                if (k < i && k > 0 && isIdent(line.charAt(k - 1))) k = i;
                int j = i + 1;
                while (j < n && line.charAt(j) != c) j += line.charAt(j) == '\\' ? 2 : 1;
                String body = line.substring(i + 1, Math.min(j, n));
                int end = Math.min(j + 1, n);
                boolean sql = false;
                for (Pattern pat : SQL) if (pat.matcher(body).find()) { sql = true; break; }
                if (sql) hit = unsafe(line, k, end, line.substring(k, i), c, body);
                i = end;
            }
            if (hit) flagged.add(number);
        }
        int[] out = new int[flagged.size()];
        for (int k = 0; k < out.length; k++) out[k] = flagged.get(k);
        return out;
    }
}

import java.util.*;

class Solution {
    private static final String[] ARCHIVES = {".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz"};

    private static String rstrip(String s) {
        int e = s.length();
        while (e > 0 && Character.isWhitespace(s.charAt(e - 1))) e--;
        return s.substring(0, e);
    }

    private static boolean hasYes(String[] tokens) {
        for (String t : tokens) {
            if (t.equals("--yes") || t.equals("--assume-yes")) return true;
            if (t.startsWith("-") && !t.startsWith("--") && t.substring(1).indexOf('y') >= 0) return true;
        }
        return false;
    }

    public String[] lintDockerfile(String[] lines) {
        List<Object[]> instrs = new ArrayList<>();
        int i = 0;
        while (i < lines.length) {
            String stripped = lines[i].trim();
            if (stripped.isEmpty() || stripped.startsWith("#")) { i++; continue; }
            int start = i + 1;
            StringBuilder sb = new StringBuilder();
            String text = lines[i];
            while (true) {
                String t = rstrip(text);
                i++;
                if (!t.endsWith("\\")) { sb.append(t).append(' '); break; }
                sb.append(t, 0, t.length() - 1).append(' ');
                while (i < lines.length && lines[i].trim().startsWith("#")) i++;
                if (i >= lines.length) break;
                text = lines[i];
            }
            String full = String.join(" ", sb.toString().trim().split("\\s+"));
            int sp = full.indexOf(' ');
            String keyword = (sp < 0 ? full : full.substring(0, sp)).toUpperCase(Locale.ROOT);
            String args = sp < 0 ? "" : full.substring(sp + 1);
            instrs.add(new Object[]{start, keyword, args});
        }

        List<int[]> findings = new ArrayList<>();
        Set<String> aliases = new HashSet<>();
        int lastFrom = -1, userLine = -1;
        String userName = null;
        for (Object[] ins : instrs) {
            int lineNo = (Integer) ins[0];
            String keyword = (String) ins[1], args = (String) ins[2];
            String[] tokens = args.isEmpty() ? new String[0] : args.split(" ");
            if (keyword.equals("FROM")) {
                List<String> rest = new ArrayList<>();
                for (String t : tokens) if (!t.startsWith("--")) rest.add(t);
                String image = rest.isEmpty() ? "" : rest.get(0);
                if (!aliases.contains(image.toLowerCase(Locale.ROOT)) && !image.equals("scratch") && !image.contains("@")) {
                    int slash = image.lastIndexOf('/'), colon = image.lastIndexOf(':');
                    String tag = colon > slash ? image.substring(colon + 1) : null;
                    if (tag == null || tag.equals("latest")) findings.add(new int[]{lineNo, 1});
                }
                if (rest.size() >= 3 && rest.get(1).equalsIgnoreCase("as")) aliases.add(rest.get(2).toLowerCase(Locale.ROOT));
                lastFrom = lineNo;
                userLine = -1;
                userName = null;
            } else if (keyword.equals("RUN") && args.contains("apt-get install")) {
                if (!hasYes(tokens)) findings.add(new int[]{lineNo, 2});
                if (!args.contains("rm -rf /var/lib/apt/lists")) findings.add(new int[]{lineNo, 3});
            } else if (keyword.equals("ADD")) {
                List<String> rest = new ArrayList<>();
                for (String t : tokens) if (!t.startsWith("--")) rest.add(t);
                for (int k = 0; k < rest.size() - 1; k++) {
                    String src = rest.get(k);
                    boolean ok = src.startsWith("http://") || src.startsWith("https://");
                    for (String suffix : ARCHIVES) if (src.endsWith(suffix)) ok = true;
                    if (!ok) { findings.add(new int[]{lineNo, 4}); break; }
                }
            } else if (keyword.equals("USER")) {
                userLine = lineNo;
                userName = tokens.length > 0 ? tokens[0].split(":", -1)[0] : "";
            } else if (keyword.equals("MAINTAINER")) {
                findings.add(new int[]{lineNo, 6});
            }
        }
        if (lastFrom >= 0) {
            if (userLine < 0) findings.add(new int[]{lastFrom, 5});
            else if (userName.equals("root") || userName.equals("0")) findings.add(new int[]{userLine, 5});
        }
        findings.sort((a, b) -> a[0] != b[0] ? Integer.compare(a[0], b[0]) : Integer.compare(a[1], b[1]));
        String[] out = new String[findings.size()];
        for (int k = 0; k < out.length; k++) out[k] = findings.get(k)[0] + ":DL00" + findings.get(k)[1];
        return out;
    }
}

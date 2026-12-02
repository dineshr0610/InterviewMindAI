import java.util.*;

class Solution {
    private static boolean tchar(char c) {
        return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || "!#$%&'*+-.^_`|~".indexOf(c) >= 0;
    }

    public String[] parseRequest(String raw) {
        int end = raw.indexOf("\r\n\r\n");
        if (end < 0) return new String[]{"400 incomplete head"};
        String head = raw.substring(0, end), body = raw.substring(end + 4);
        String[] lines = head.split("\r\n", -1);
        String[] rl = lines[0].split(" ", -1);
        if (rl.length != 3) return new String[]{"400 bad request line"};
        String method = rl[0], target = rl[1], version = rl[2];
        boolean ok = !method.isEmpty() && method.chars().allMatch(c -> c >= 'A' && c <= 'Z')
                && !target.isEmpty() && target.chars().noneMatch(c -> c <= ' ' || c == 127)
                && (target.startsWith("/") || (target.equals("*") && method.equals("OPTIONS")))
                && version.length() == 8 && version.startsWith("HTTP/") && Character.isDigit(version.charAt(5))
                && version.charAt(6) == '.' && Character.isDigit(version.charAt(7));
        if (!ok) return new String[]{"400 bad request line"};
        if (!version.equals("HTTP/1.0") && !version.equals("HTTP/1.1")) return new String[]{"505 version not supported"};
        TreeMap<String, List<String>> headers = new TreeMap<>();
        for (int i = 1; i < lines.length; i++) {
            int colon = lines[i].indexOf(':');
            if (colon <= 0) return new String[]{"400 bad header"};
            String name = lines[i].substring(0, colon);
            for (char c : name.toCharArray()) if (!tchar(c)) return new String[]{"400 bad header"};
            String v = lines[i].substring(colon + 1).replaceAll("^[ \\t]+|[ \\t]+$", "");
            headers.computeIfAbsent(name.toLowerCase(Locale.ROOT), k -> new ArrayList<>()).add(v);
        }
        if (headers.containsKey("transfer-encoding")) return new String[]{"501 not implemented"};
        List<String> hosts = headers.getOrDefault("host", Collections.emptyList());
        if (hosts.size() > 1) return new String[]{"400 duplicate host"};
        if (version.equals("HTTP/1.1") && hosts.isEmpty()) return new String[]{"400 missing host"};
        List<String> cl = headers.get("content-length");
        if (cl != null) {
            for (String v : cl) if (!v.matches("[0-9]+") || !v.equals(cl.get(0))) return new String[]{"400 bad content-length"};
            long n = Long.parseLong(cl.get(0));
            if (body.length() < n) return new String[]{"400 incomplete body"};
            if (body.length() > n) return new String[]{"400 unexpected data"};
            headers.put("content-length", List.of(cl.get(0)));
        } else if (!body.isEmpty()) return new String[]{"400 unexpected data"};
        List<String> out = new ArrayList<>();
        out.add(method + " " + target + " " + version);
        for (Map.Entry<String, List<String>> e : headers.entrySet()) out.add(e.getKey() + ": " + String.join(", ", e.getValue()));
        out.add("body: " + body.length());
        return out.toArray(new String[0]);
    }
}

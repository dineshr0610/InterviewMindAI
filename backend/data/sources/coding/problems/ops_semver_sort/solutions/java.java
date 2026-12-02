import java.util.*;

class Solution {
    private static boolean isIdent(String s) {
        if (s.isEmpty()) return false;
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            boolean ok = (c >= '0' && c <= '9') || (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || c == '-';
            if (!ok) return false;
        }
        return true;
    }

    private static boolean isDigits(String s) {
        if (s.isEmpty()) return false;
        for (int i = 0; i < s.length(); i++) if (s.charAt(i) < '0' || s.charAt(i) > '9') return false;
        return true;
    }

    private static boolean isNumber(String s) {
        return isDigits(s) && (s.length() == 1 || s.charAt(0) != '0');
    }

    private static int cmpNumber(String a, String b) {
        if (a.length() != b.length()) return Integer.compare(a.length(), b.length());
        return Integer.signum(a.compareTo(b));
    }

    private static Object[] parse(String version) {
        String s = version.startsWith("v") ? version.substring(1) : version;
        int plus = s.indexOf('+');
        if (plus >= 0) {
            for (String id : s.substring(plus + 1).split("\\.", -1)) if (!isIdent(id)) return null;
            s = s.substring(0, plus);
        }
        List<String> pre = new ArrayList<>();
        int dash = s.indexOf('-');
        if (dash >= 0) {
            for (String id : s.substring(dash + 1).split("\\.", -1)) {
                if (!isIdent(id) || (isDigits(id) && !isNumber(id))) return null;
                pre.add(id);
            }
            s = s.substring(0, dash);
        }
        String[] core = s.split("\\.", -1);
        if (core.length != 3) return null;
        for (String c : core) if (!isNumber(c)) return null;
        return new Object[]{core, pre, version};
    }

    @SuppressWarnings("unchecked")
    private static int compare(Object[] x, Object[] y) {
        String[] cx = (String[]) x[0], cy = (String[]) y[0];
        for (int i = 0; i < 3; i++) {
            int c = cmpNumber(cx[i], cy[i]);
            if (c != 0) return c;
        }
        List<String> px = (List<String>) x[1], py = (List<String>) y[1];
        if (px.isEmpty() || py.isEmpty()) return Boolean.compare(px.isEmpty(), py.isEmpty());
        for (int i = 0; i < Math.min(px.size(), py.size()); i++) {
            String a = px.get(i), b = py.get(i);
            boolean an = isDigits(a), bn = isDigits(b);
            int c;
            if (an && bn) c = cmpNumber(a, b);
            else if (an) c = -1;
            else if (bn) c = 1;
            else c = Integer.signum(a.compareTo(b));
            if (c != 0) return c;
        }
        return Integer.compare(px.size(), py.size());
    }

    public String[] sortVersions(String[] versions) {
        List<Object[]> items = new ArrayList<>();
        for (String v : versions) {
            Object[] p = parse(v);
            if (p != null) items.add(p);
        }
        items.sort(Solution::compare);
        String[] out = new String[items.size()];
        for (int i = 0; i < out.length; i++) out[i] = (String) items.get(i)[2];
        return out;
    }
}

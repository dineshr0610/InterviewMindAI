import java.util.*;
import java.util.regex.Pattern;

class Solution {
    private static final Pattern LOCAL = Pattern.compile("[A-Za-z0-9._%+-]{1,64}");
    private static final Pattern LABEL = Pattern.compile("[A-Za-z0-9]([A-Za-z0-9-]{0,61}[A-Za-z0-9])?");
    private static final Pattern TLD = Pattern.compile("[A-Za-z]{2,63}");

    private static String email(String v) {
        int at = v.indexOf('@');
        if (at < 0 || v.indexOf('@', at + 1) >= 0) return null;
        String local = v.substring(0, at), domain = v.substring(at + 1);
        if (!LOCAL.matcher(local).matches() || local.startsWith(".") || local.endsWith(".") || local.contains("..")) return null;
        String[] labels = domain.split("\\.", -1);
        if (labels.length < 2) return null;
        for (String l : labels) if (!LABEL.matcher(l).matches()) return null;
        if (!TLD.matcher(labels[labels.length - 1]).matches()) return null;
        domain = domain.toLowerCase(Locale.ROOT);
        if (domain.equals("gmail.com") || domain.equals("googlemail.com")) {
            int plus = local.indexOf('+');
            if (plus >= 0) local = local.substring(0, plus);
            local = local.replace(".", "").toLowerCase(Locale.ROOT);
            domain = "gmail.com";
            if (local.isEmpty()) return null;
        }
        String result = local + "@" + domain;
        return result.length() <= 254 ? result : null;
    }

    private static String phone(String v, String cc) {
        String s = v.replaceAll("[ .()-]", "");
        if (s.startsWith("00")) s = "+" + s.substring(2);
        if (s.startsWith("+")) {
            String digits = s.substring(1);
            return digits.matches("[1-9][0-9]{7,14}") ? "+" + digits : null;
        }
        if (!s.matches("[0-9]+")) return null;
        if (s.startsWith("0")) s = s.substring(1);
        if (!s.matches("[1-9][0-9]{5,11}")) return null;
        String full = cc + s;
        return full.length() >= 8 && full.length() <= 15 ? "+" + full : null;
    }

    private static String strip(String s) {
        int a = 0, b = s.length();
        while (a < b && (s.charAt(a) == ' ' || s.charAt(a) == '\t')) a++;
        while (b > a && (s.charAt(b - 1) == ' ' || s.charAt(b - 1) == '\t')) b--;
        return s.substring(a, b);
    }

    public String[] normalizeContacts(String[] entries, String defaultCountryCode) {
        String[] out = new String[entries.length];
        for (int i = 0; i < entries.length; i++) {
            int colon = entries[i].indexOf(':');
            String kind = colon >= 0 ? entries[i].substring(0, colon) : entries[i];
            String value = colon >= 0 ? strip(entries[i].substring(colon + 1)) : "";
            String r = null;
            if (kind.equals("email")) r = email(value);
            else if (kind.equals("phone")) r = phone(value, defaultCountryCode);
            out[i] = r == null ? "INVALID" : r;
        }
        return out;
    }
}

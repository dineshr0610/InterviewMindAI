import java.util.*;

class Solution {
    private static String weak(String pw, String user, int minLen) {
        if (pw.length() < minLen) return "length";
        if (pw.chars().noneMatch(c -> c >= 'a' && c <= 'z')) return "lower";
        if (pw.chars().noneMatch(c -> c >= 'A' && c <= 'Z')) return "upper";
        if (pw.chars().noneMatch(c -> c >= '0' && c <= '9')) return "digit";
        if (pw.chars().allMatch(c -> (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9'))) return "symbol";
        if (pw.toLowerCase(Locale.ROOT).contains(user.toLowerCase(Locale.ROOT))) return "username";
        return null;
    }

    public String[] authEvents(int minLen, int maxFailures, int window, int lockout, String[][] events) {
        Map<String, String> passwords = new HashMap<>();
        Map<String, ArrayDeque<Long>> fails = new HashMap<>();
        Map<String, Long> lockedUntil = new HashMap<>();
        String[] out = new String[events.length];
        for (int i = 0; i < events.length; i++) {
            String kind = events[i][0], user = events[i][2], pw = events[i][3];
            long t = Long.parseLong(events[i][1]);
            if (kind.equals("register")) {
                if (passwords.containsKey(user)) { out[i] = "exists"; continue; }
                String rule = weak(pw, user, minLen);
                if (rule != null) { out[i] = "weak " + rule; continue; }
                passwords.put(user, pw); fails.put(user, new ArrayDeque<>());
                out[i] = "created"; continue;
            }
            if (!passwords.containsKey(user)) { out[i] = "invalid"; continue; }
            ArrayDeque<Long> f = fails.get(user);
            Long until = lockedUntil.get(user);
            if (until != null) {
                if (t < until) { out[i] = "locked"; continue; }
                lockedUntil.remove(user); f.clear();
            }
            if (passwords.get(user).equals(pw)) { f.clear(); out[i] = "ok"; continue; }
            f.addLast(t);
            while (!f.isEmpty() && f.peekFirst() <= t - window) f.pollFirst();
            if (f.size() >= maxFailures) { lockedUntil.put(user, t + lockout); out[i] = "locked"; }
            else out[i] = "invalid";
        }
        return out;
    }
}

import java.util.*;

class Solution {
    private static boolean matches(String pattern, String perm) {
        if (pattern.equals("*")) return true;
        String[] p = pattern.split(":", 2);
        String[] q = perm.split(":", 2);
        return (p[0].equals("*") || p[0].equals(q[0])) && (p[1].equals("*") || p[1].equals(q[1]));
    }

    public boolean[] checkPermissions(String[][] policies, String[] userRoles, String[] requests) {
        Map<String, List<String>> parents = new HashMap<>();
        Map<String, List<String>> allows = new HashMap<>();
        Map<String, List<String>> denies = new HashMap<>();
        for (String[] p : policies) {
            Map<String, List<String>> target = p[1].equals("inherits") ? parents : p[1].equals("allow") ? allows : denies;
            target.computeIfAbsent(p[0], k -> new ArrayList<>()).add(p[2]);
        }
        Set<String> effective = new HashSet<>();
        Deque<String> stack = new ArrayDeque<>(Arrays.asList(userRoles));
        while (!stack.isEmpty()) {
            String role = stack.pop();
            if (!effective.add(role)) continue;
            for (String parent : parents.getOrDefault(role, Collections.emptyList())) stack.push(parent);
        }
        List<String> allow = new ArrayList<>(), deny = new ArrayList<>();
        for (String role : effective) {
            allow.addAll(allows.getOrDefault(role, Collections.emptyList()));
            deny.addAll(denies.getOrDefault(role, Collections.emptyList()));
        }
        boolean[] out = new boolean[requests.length];
        for (int i = 0; i < requests.length; i++) {
            boolean denied = false, allowed = false;
            for (String p : deny) if (matches(p, requests[i])) { denied = true; break; }
            if (!denied) for (String p : allow) if (matches(p, requests[i])) { allowed = true; break; }
            out[i] = allowed && !denied;
        }
        return out;
    }
}

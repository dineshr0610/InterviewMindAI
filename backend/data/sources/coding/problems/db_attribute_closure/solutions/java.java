import java.util.*;

class Solution {
    private static Set<String> parts(String s) {
        Set<String> out = new HashSet<>();
        for (String a : s.split(",")) if (!a.isEmpty()) out.add(a);
        return out;
    }

    public String[] attributeClosure(String[] fds, String[] attrs) {
        List<Set<String>> lhs = new ArrayList<>(), rhs = new ArrayList<>();
        for (String fd : fds) {
            int arrow = fd.indexOf("->");
            lhs.add(parts(fd.substring(0, arrow)));
            rhs.add(parts(fd.substring(arrow + 2)));
        }
        Set<String> closure = new HashSet<>(Arrays.asList(attrs));
        boolean changed = true;
        while (changed) {
            changed = false;
            for (int i = 0; i < lhs.size(); i++) {
                if (closure.containsAll(lhs.get(i)) && !closure.containsAll(rhs.get(i))) {
                    closure.addAll(rhs.get(i));
                    changed = true;
                }
            }
        }
        List<String> out = new ArrayList<>(closure);
        Collections.sort(out);
        return out.toArray(new String[0]);
    }
}

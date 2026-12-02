import java.util.*;

class Solution {
    public String[] replayTransactions(String[] commands) {
        TreeMap<String, String> committed = new TreeMap<>();
        TreeMap<String, String> tx = null;
        List<String> spNames = new ArrayList<>();
        List<TreeMap<String, String>> spSnaps = new ArrayList<>();
        List<String> out = new ArrayList<>();
        for (String cmd : commands) {
            String[] p = cmd.split(" ");
            String op = p[0];
            TreeMap<String, String> view = tx == null ? committed : tx;
            switch (op) {
                case "SET": view.put(p[1], p[2]); break;
                case "DELETE": view.remove(p[1]); break;
                case "GET": out.add(view.getOrDefault(p[1], "NULL")); break;
                case "BEGIN":
                    if (tx != null) out.add("ERROR");
                    else { tx = new TreeMap<>(committed); spNames.clear(); spSnaps.clear(); }
                    break;
                case "COMMIT":
                    if (tx == null) out.add("ERROR");
                    else { committed = tx; tx = null; spNames.clear(); spSnaps.clear(); }
                    break;
                case "SAVEPOINT":
                    if (tx == null) out.add("ERROR");
                    else { spNames.add(p[1]); spSnaps.add(new TreeMap<>(tx)); }
                    break;
                case "ROLLBACK":
                case "RELEASE": {
                    if (op.equals("ROLLBACK") && p.length == 1) {
                        if (tx == null) out.add("ERROR");
                        else { tx = null; spNames.clear(); spSnaps.clear(); }
                        break;
                    }
                    String name = op.equals("ROLLBACK") ? p[2] : p[1];
                    int pos = -1;
                    if (tx != null) for (int i = spNames.size() - 1; i >= 0; i--) if (spNames.get(i).equals(name)) { pos = i; break; }
                    if (pos < 0) { out.add("ERROR"); break; }
                    if (op.equals("ROLLBACK")) {
                        tx = new TreeMap<>(spSnaps.get(pos));
                        while (spNames.size() > pos + 1) { spNames.remove(spNames.size() - 1); spSnaps.remove(spSnaps.size() - 1); }
                    } else {
                        while (spNames.size() > pos) { spNames.remove(spNames.size() - 1); spSnaps.remove(spSnaps.size() - 1); }
                    }
                    break;
                }
                default: break;
            }
        }
        StringBuilder sb = new StringBuilder("FINAL ");
        boolean first = true;
        for (Map.Entry<String, String> e : committed.entrySet()) {
            if (!first) sb.append(',');
            sb.append(e.getKey()).append('=').append(e.getValue());
            first = false;
        }
        out.add(sb.toString());
        return out.toArray(new String[0]);
    }
}

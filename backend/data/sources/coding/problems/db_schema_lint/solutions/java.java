import java.util.*;

class Solution {
    static final class Col {
        String name, type, fk;
        boolean pk, nullable, unique;
    }

    public String[] lintSchema(String[] tables) {
        Map<String, List<Col>> defs = new LinkedHashMap<>();
        List<String> issues = new ArrayList<>();
        for (String spec : tables) {
            int open = spec.indexOf('(');
            String name = spec.substring(0, open);
            String body = spec.substring(open + 1, spec.lastIndexOf(')'));
            List<Col> cols = new ArrayList<>();
            Set<String> seen = new HashSet<>();
            for (String raw : body.split(",")) {
                String[] p = raw.trim().split("\\s+");
                Col c = new Col();
                c.name = p[0];
                c.type = p[1].toUpperCase();
                for (int i = 2; i < p.length; i++) {
                    String w = p[i].toUpperCase();
                    if (w.equals("PK")) c.pk = true;
                    else if (w.equals("NULL")) c.nullable = true;
                    else if (w.equals("UNIQUE")) c.unique = true;
                    else if (w.equals("FK")) c.fk = p[++i];
                }
                if (!seen.add(c.name)) { issues.add(name + "." + c.name + ": DUPLICATE_COLUMN"); continue; }
                cols.add(c);
            }
            defs.put(name, cols);
        }
        for (Map.Entry<String, List<Col>> e : defs.entrySet()) {
            String name = e.getKey();
            int pkCount = 0;
            for (Col c : e.getValue()) if (c.pk) {
                pkCount++;
                if (c.nullable) issues.add(name + "." + c.name + ": NULLABLE_PK");
            }
            if (pkCount == 0) issues.add(name + ": NO_PK");
            for (Col c : e.getValue()) {
                if (c.fk == null) continue;
                String where = name + "." + c.name;
                int dot = c.fk.indexOf('.');
                String tName = c.fk.substring(0, dot), cName = c.fk.substring(dot + 1);
                List<Col> target = defs.get(tName);
                if (target == null) { issues.add(where + ": FK_UNKNOWN_TABLE"); continue; }
                Col t = null;
                int tPks = 0;
                for (Col x : target) { if (x.name.equals(cName)) t = x; if (x.pk) tPks++; }
                if (t == null) { issues.add(where + ": FK_UNKNOWN_COLUMN"); continue; }
                if (!(t.unique || (t.pk && tPks == 1))) issues.add(where + ": FK_NOT_UNIQUE");
                if (!t.type.equals(c.type)) issues.add(where + ": FK_TYPE_MISMATCH");
            }
        }
        Collections.sort(issues);
        return issues.toArray(new String[0]);
    }
}

import java.util.*;

class Solution {
    public String[] classifyPredicates(String[] indexedColumns, String[] predicates) {
        Set<String> indexed = new HashSet<>(Arrays.asList(indexedColumns));
        String[] out = new String[predicates.length];
        for (int k = 0; k < predicates.length; k++) {
            String p = predicates[k];
            int sp = p.indexOf(' ');
            String lhs = p.substring(0, sp);
            String rest = p.substring(sp + 1);
            String op, rhs;
            if (rest.startsWith("NOT LIKE ")) { op = "NOT LIKE"; rhs = rest.substring(9); }
            else { int s2 = rest.indexOf(' '); op = rest.substring(0, s2); rhs = rest.substring(s2 + 1); }
            String column;
            boolean bare;
            int paren = lhs.indexOf('(');
            if (paren > 0 && lhs.endsWith(")")) {
                column = lhs.substring(paren + 1, lhs.length() - 1);
                bare = false;
            } else {
                int e = 0;
                while (e < lhs.length() && (Character.isLetterOrDigit(lhs.charAt(e)) || lhs.charAt(e) == '_')) e++;
                column = lhs.substring(0, e);
                bare = e == lhs.length();
            }
            if (!indexed.contains(column)) out[k] = "NO_INDEX";
            else if (!bare || op.equals("<>") || op.equals("!=") || op.equals("NOT LIKE")) out[k] = "NON_SARGABLE";
            else if (op.equals("LIKE") && (rhs.length() < 3 || rhs.charAt(1) == '%' || rhs.charAt(1) == '_')) out[k] = "NON_SARGABLE";
            else out[k] = "SEEK";
        }
        return out;
    }
}

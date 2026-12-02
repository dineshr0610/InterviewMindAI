import java.time.LocalDate;
import java.util.*;

class Solution {
    public String[][] reconcileBank(String[][] bank, String[][] ledger, int toleranceDays) {
        Map<String, List<String[]>> byAmount = new HashMap<>();
        for (String[] l : ledger) byAmount.computeIfAbsent(l[2], k -> new ArrayList<>()).add(l);
        String[][] order = bank.clone();
        Arrays.sort(order, (a, b) -> a[1].equals(b[1]) ? a[0].compareTo(b[0]) : a[1].compareTo(b[1]));
        Set<String> used = new HashSet<>(), matchedBank = new HashSet<>();
        List<String> matches = new ArrayList<>();
        for (String[] b : order) {
            long d = LocalDate.parse(b[1]).toEpochDay();
            String[] best = null;
            long bestDiff = 0, bestDay = 0;
            for (String[] l : byAmount.getOrDefault(b[2], Collections.emptyList())) {
                if (used.contains(l[0])) continue;
                long ld = LocalDate.parse(l[1]).toEpochDay();
                long diff = Math.abs(ld - d);
                if (diff > toleranceDays) continue;
                boolean better = best == null || diff < bestDiff || (diff == bestDiff && (ld < bestDay || (ld == bestDay && l[0].compareTo(best[0]) < 0)));
                if (better) { best = l; bestDiff = diff; bestDay = ld; }
            }
            if (best != null) { used.add(best[0]); matchedBank.add(b[0]); matches.add(b[0] + "=" + best[0]); }
        }
        List<String> ub = new ArrayList<>(), ul = new ArrayList<>();
        for (String[] b : bank) if (!matchedBank.contains(b[0])) ub.add(b[0]);
        for (String[] l : ledger) if (!used.contains(l[0])) ul.add(l[0]);
        Collections.sort(ub);
        Collections.sort(ul);
        return new String[][]{matches.toArray(new String[0]), ub.toArray(new String[0]), ul.toArray(new String[0])};
    }
}

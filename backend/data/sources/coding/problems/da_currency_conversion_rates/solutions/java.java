import java.util.*;

class Solution {
    private static long scaled(String text, int places) {
        int dot = text.indexOf('.');
        String whole = dot < 0 ? text : text.substring(0, dot);
        String frac = dot < 0 ? "" : text.substring(dot + 1);
        frac = (frac + "000000").substring(0, places);
        long p = 1;
        for (int i = 0; i < places; i++) p *= 10;
        return Long.parseLong(whole) * p + (places == 0 ? 0 : Long.parseLong(frac));
    }

    public String[][] convertToUsd(String[][] transactions, String[][] rates) {
        Map<String, TreeMap<String, Long>> table = new HashMap<>();
        for (String[] r : rates) table.computeIfAbsent(r[1], k -> new TreeMap<>()).put(r[0], scaled(r[2], 6));
        String[][] out = new String[transactions.length][];
        for (int i = 0; i < transactions.length; i++) {
            String[] t = transactions[i];
            long cents = scaled(t[2], 2);
            Long micro = null;
            if (t[3].equals("USD")) micro = 1000000L;
            else if (table.containsKey(t[3])) {
                Map.Entry<String, Long> e = table.get(t[3]).floorEntry(t[1]);
                if (e != null) micro = e.getValue();
            }
            if (micro == null) { out[i] = new String[]{t[0], "NO_RATE"}; continue; }
            long usd = (2 * cents * micro + 1000000L) / 2000000L;
            out[i] = new String[]{t[0], String.format("%d.%02d", usd / 100, usd % 100)};
        }
        return out;
    }
}

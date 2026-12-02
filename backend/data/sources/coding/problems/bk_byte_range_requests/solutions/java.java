import java.util.*;

class Solution {
    public String[] rangeResponses(long length, int maxSpecs, String[] headers) {
        String[] out = new String[headers.length];
        for (int i = 0; i < headers.length; i++) {
            String h = headers[i];
            if (!h.startsWith("bytes=")) { out[i] = "200"; continue; }
            String[] specs = h.substring(6).split(",", -1);
            boolean ok = specs.length <= maxSpecs;
            List<long[]> ranges = new ArrayList<>();
            for (int k = 0; ok && k < specs.length; k++) {
                String s = specs[k].replaceAll("^ +| +$", "");
                int dash = s.indexOf('-');
                if (dash < 0 || s.indexOf('-', dash + 1) >= 0) { ok = false; break; }
                String a = s.substring(0, dash), b = s.substring(dash + 1);
                if (!(a + b).matches("\\d+") || (a.isEmpty() && b.isEmpty())) { ok = false; break; }
                if (!a.isEmpty() && !b.isEmpty() && Long.parseLong(a) > Long.parseLong(b)) { ok = false; break; }
                if (a.isEmpty()) {
                    long n = Long.parseLong(b);
                    if (n > 0 && length > 0) ranges.add(new long[]{length - Math.min(n, length), length - 1});
                } else {
                    long st = Long.parseLong(a);
                    if (st < length) ranges.add(new long[]{st, b.isEmpty() ? length - 1 : Math.min(Long.parseLong(b), length - 1)});
                }
            }
            if (!ok) { out[i] = "200"; continue; }
            if (ranges.isEmpty()) { out[i] = "416 */" + length; continue; }
            ranges.sort((x, y) -> x[0] != y[0] ? Long.compare(x[0], y[0]) : Long.compare(x[1], y[1]));
            List<long[]> merged = new ArrayList<>();
            for (long[] r : ranges) {
                if (!merged.isEmpty() && r[0] <= merged.get(merged.size() - 1)[1] + 1) {
                    long[] last = merged.get(merged.size() - 1);
                    last[1] = Math.max(last[1], r[1]);
                } else merged.add(new long[]{r[0], r[1]});
            }
            if (merged.size() == 1) out[i] = "206 bytes " + merged.get(0)[0] + "-" + merged.get(0)[1] + "/" + length;
            else {
                StringBuilder sb = new StringBuilder("206 multipart ");
                for (int k = 0; k < merged.size(); k++) { if (k > 0) sb.append(','); sb.append(merged.get(k)[0]).append('-').append(merged.get(k)[1]); }
                out[i] = sb.toString();
            }
        }
        return out;
    }
}

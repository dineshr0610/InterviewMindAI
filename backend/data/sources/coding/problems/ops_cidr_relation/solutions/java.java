class Solution {
    private static long[] parse(String cidr) {
        int slash = cidr.indexOf('/');
        String addr = slash >= 0 ? cidr.substring(0, slash) : cidr;
        int length = 32;
        if (slash >= 0) {
            String p = cidr.substring(slash + 1);
            if (!p.matches("0|[1-9][0-9]?")) return null;
            length = Integer.parseInt(p);
            if (length > 32) return null;
        }
        String[] parts = addr.split("\\.", -1);
        if (parts.length != 4) return null;
        long ip = 0;
        for (String part : parts) {
            if (!part.matches("0|[1-9][0-9]{0,2}")) return null;
            int v = Integer.parseInt(part);
            if (v > 255) return null;
            ip = ip * 256 + v;
        }
        long mask = length == 0 ? 0 : ((1L << length) - 1) << (32 - length);
        if ((ip & ~mask & 0xFFFFFFFFL) != 0) return null;
        return new long[]{ip, length};
    }

    public String[] cidrRelations(String[][] pairs) {
        String[] out = new String[pairs.length];
        for (int i = 0; i < pairs.length; i++) {
            long[] a = parse(pairs[i][0]), b = parse(pairs[i][1]);
            if (a == null || b == null) { out[i] = "invalid"; continue; }
            int shorter = (int) Math.min(a[1], b[1]);
            long mask = shorter == 0 ? 0 : ((1L << shorter) - 1) << (32 - shorter);
            if ((a[0] & mask) != (b[0] & mask)) out[i] = "disjoint";
            else if (a[1] == b[1]) out[i] = "equal";
            else out[i] = a[1] < b[1] ? "a_contains_b" : "b_contains_a";
        }
        return out;
    }
}

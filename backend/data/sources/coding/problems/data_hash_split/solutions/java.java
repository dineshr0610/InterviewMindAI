class Solution {
    public boolean[] hashSplit(String[] ids, int validationPercent) {
        boolean[] out = new boolean[ids.length];
        for (int i = 0; i < ids.length; i++) {
            int h = (int) 2166136261L;
            for (int j = 0; j < ids[i].length(); j++) {
                h ^= ids[i].charAt(j);
                h *= 16777619;
            }
            out[i] = Integer.toUnsignedLong(h) % 100 < validationPercent;
        }
        return out;
    }
}

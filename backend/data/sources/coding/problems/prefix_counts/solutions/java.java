class Solution {
    private static final class Node {
        Node[] next = new Node[26];
        int count;
    }

    public int[] prefixCounts(String[] words, String[] queries) {
        Node root = new Node();
        for (String w : words) {
            Node node = root;
            for (int i = 0; i < w.length(); i++) {
                int c = w.charAt(i) - 'a';
                if (node.next[c] == null) node.next[c] = new Node();
                node = node.next[c];
                node.count++;
            }
        }
        int[] out = new int[queries.length];
        for (int q = 0; q < queries.length; q++) {
            Node node = root;
            String s = queries[q];
            for (int i = 0; i < s.length() && node != null; i++) node = node.next[s.charAt(i) - 'a'];
            out[q] = node == null ? 0 : node.count;
        }
        return out;
    }
}

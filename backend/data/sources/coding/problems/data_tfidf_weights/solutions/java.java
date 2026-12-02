import java.util.*;

class Solution {
    private static List<String> tokenize(String s) {
        List<String> out = new ArrayList<>();
        StringBuilder cur = new StringBuilder();
        for (char ch : s.toLowerCase().toCharArray()) {
            if ((ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9')) cur.append(ch);
            else if (cur.length() > 0) { out.add(cur.toString()); cur.setLength(0); }
        }
        if (cur.length() > 0) out.add(cur.toString());
        return out;
    }

    public double[][] tfidfWeights(String[] docs) {
        int n = docs.length;
        List<Map<String, Integer>> counts = new ArrayList<>();
        int[] lengths = new int[n];
        TreeMap<String, Integer> df = new TreeMap<>();
        for (int i = 0; i < n; i++) {
            List<String> toks = tokenize(docs[i]);
            lengths[i] = toks.size();
            Map<String, Integer> c = new HashMap<>();
            for (String t : toks) c.merge(t, 1, Integer::sum);
            for (String t : c.keySet()) df.merge(t, 1, Integer::sum);
            counts.add(c);
        }
        List<String> vocab = new ArrayList<>(df.keySet());
        double[][] out = new double[n][vocab.size()];
        for (int j = 0; j < vocab.size(); j++) {
            double idf = Math.log((1.0 + n) / (1.0 + df.get(vocab.get(j)))) + 1;
            for (int i = 0; i < n; i++) {
                if (lengths[i] == 0) continue;
                out[i][j] = (double) counts.get(i).getOrDefault(vocab.get(j), 0) / lengths[i] * idf;
            }
        }
        return out;
    }
}

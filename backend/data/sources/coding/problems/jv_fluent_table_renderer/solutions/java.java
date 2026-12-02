import java.util.*;

enum Align { LEFT, RIGHT, CENTER }

class TableRenderer {
    private final List<String> headers = new ArrayList<>();
    private final List<Align> aligns = new ArrayList<>();
    private final List<String[]> rows = new ArrayList<>();

    private static String clean(String s) {
        if (s == null) return "";
        StringBuilder sb = new StringBuilder(s.length());
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '|') sb.append("\\|");
            else if (c == '\n') sb.append(' ');
            else sb.append(c);
        }
        return sb.toString();
    }

    TableRenderer column(String header, Align align) {
        if (!rows.isEmpty()) throw new IllegalStateException("columns must be declared before rows");
        headers.add(clean(header));
        aligns.add(Objects.requireNonNull(align));
        return this;
    }

    TableRenderer row(String... cells) {
        if (headers.isEmpty() || cells == null || cells.length != headers.size()) {
            throw new IllegalArgumentException("expected " + headers.size() + " cells");
        }
        String[] r = new String[cells.length];
        for (int i = 0; i < cells.length; i++) r[i] = clean(cells[i]);
        rows.add(r);
        return this;
    }

    private static void pad(StringBuilder sb, String text, int width, Align align) {
        int gap = width - text.length();
        int left = align == Align.RIGHT ? gap : align == Align.CENTER ? gap / 2 : 0;
        sb.append(" ".repeat(left)).append(text).append(" ".repeat(gap - left));
    }

    private void line(StringBuilder sb, List<String> cells, int[] w) {
        sb.append('|');
        for (int i = 0; i < w.length; i++) {
            sb.append(' ');
            pad(sb, cells.get(i), w[i], aligns.get(i));
            sb.append(" |");
        }
    }

    String render() {
        int n = headers.size();
        if (n == 0) return "";
        int[] w = new int[n];
        for (int i = 0; i < n; i++) w[i] = headers.get(i).length();
        for (String[] r : rows) for (int i = 0; i < n; i++) w[i] = Math.max(w[i], r[i].length());
        StringBuilder sb = new StringBuilder();
        line(sb, headers, w);
        sb.append("\n|");
        for (int i = 0; i < n; i++) {
            switch (aligns.get(i)) {
                case LEFT -> sb.append(':').append("-".repeat(w[i] + 1));
                case RIGHT -> sb.append("-".repeat(w[i] + 1)).append(':');
                case CENTER -> sb.append(':').append("-".repeat(w[i])).append(':');
            }
            sb.append('|');
        }
        for (String[] r : rows) {
            sb.append('\n');
            line(sb, Arrays.asList(r), w);
        }
        return sb.toString();
    }
}

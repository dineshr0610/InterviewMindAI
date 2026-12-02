import java.util.*;

interface TextFilter {
    String apply(String s);
}

abstract class FilterDecorator implements TextFilter {
    protected final TextFilter inner;

    FilterDecorator(TextFilter inner) {
        if (inner == null) throw new IllegalArgumentException("inner filter is required");
        this.inner = inner;
    }

    @Override
    public final String apply(String s) {
        return transform(inner.apply(s));
    }

    protected abstract String transform(String s);
}

class Trim extends FilterDecorator {
    Trim(TextFilter inner) { super(inner); }

    protected String transform(String s) { return s.strip(); }
}

class Upper extends FilterDecorator {
    Upper(TextFilter inner) { super(inner); }

    protected String transform(String s) { return s.toUpperCase(Locale.ROOT); }
}

class CollapseSpaces extends FilterDecorator {
    CollapseSpaces(TextFilter inner) { super(inner); }

    protected String transform(String s) { return s.replaceAll("\\s+", " "); }
}

class Mask extends FilterDecorator {
    private final String word;

    Mask(TextFilter inner, String word) {
        super(inner);
        if (word == null || word.isEmpty()) throw new IllegalArgumentException("word is required");
        this.word = word;
    }

    protected String transform(String s) {
        StringBuilder sb = new StringBuilder(s.length());
        int n = word.length();
        int i = 0;
        while (i < s.length()) {
            if (s.regionMatches(true, i, word, 0, n)) {
                sb.append("*".repeat(n));
                i += n;
            } else {
                sb.append(s.charAt(i++));
            }
        }
        return sb.toString();
    }
}

class Truncate extends FilterDecorator {
    private final int max;

    Truncate(TextFilter inner, int max) {
        super(inner);
        if (max < 1) throw new IllegalArgumentException("max must be >= 1");
        this.max = max;
    }

    protected String transform(String s) { return s.length() > max ? s.substring(0, max) + "~" : s; }
}

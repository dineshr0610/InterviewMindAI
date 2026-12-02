import java.util.*;

class Solution {
    private static final String[] SMALL = {"zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
        "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"};
    private static final String[] TENS = {"", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"};

    private String belowThousand(int n) {
        List<String> words = new ArrayList<>();
        if (n >= 100) {
            words.add(SMALL[n / 100] + " hundred");
            n %= 100;
        }
        if (n >= 20) words.add(TENS[n / 10] + (n % 10 != 0 ? "-" + SMALL[n % 10] : ""));
        else if (n > 0) words.add(SMALL[n]);
        return String.join(" ", words);
    }

    public String sayNumber(long number) {
        if (number == 0) return "zero";
        long[] scales = {1_000_000_000L, 1_000_000L, 1_000L, 1L};
        String[] names = {"billion", "million", "thousand", ""};
        List<String> parts = new ArrayList<>();
        for (int i = 0; i < scales.length; i++) {
            int group = (int) (number / scales[i] % 1000);
            if (group != 0) parts.add(belowThousand(group) + (names[i].isEmpty() ? "" : " " + names[i]));
        }
        return String.join(" ", parts);
    }
}

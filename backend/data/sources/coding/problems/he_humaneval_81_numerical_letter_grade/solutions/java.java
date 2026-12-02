class Solution {
    private static final double[] LIMITS = {3.7, 3.3, 3.0, 2.7, 2.3, 2.0, 1.7, 1.3, 1.0, 0.7, 0.0};
    private static final String[] LETTERS = {"A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D+", "D", "D-"};

    public String[] numericalLetterGrade(double[] grades) {
        String[] out = new String[grades.length];
        for (int i = 0; i < grades.length; i++) {
            double g = grades[i];
            String letter = "E";
            if (g == 4.0) {
                letter = "A+";
            } else {
                for (int j = 0; j < LIMITS.length; j++) {
                    if (g > LIMITS[j]) { letter = LETTERS[j]; break; }
                }
            }
            out[i] = letter;
        }
        return out;
    }
}

class Solution {
    public String raindrops(int number) {
        StringBuilder sb = new StringBuilder();
        if (number % 3 == 0) sb.append("Pling");
        if (number % 5 == 0) sb.append("Plang");
        if (number % 7 == 0) sb.append("Plong");
        return sb.length() > 0 ? sb.toString() : Integer.toString(number);
    }
}

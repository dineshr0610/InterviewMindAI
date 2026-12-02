class Solution {
    public boolean textLowercaseUnderscore(String text) {
        return text.matches("[a-z]+(_[a-z]+)+");
    }
}

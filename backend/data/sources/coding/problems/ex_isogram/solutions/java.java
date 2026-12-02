import java.util.*;

class Solution {
    public boolean isIsogram(String phrase) {
        boolean[] seen = new boolean[26];
        for (char ch : phrase.toLowerCase().toCharArray()) {
            if (ch < 'a' || ch > 'z') continue;
            if (seen[ch - 'a']) return false;
            seen[ch - 'a'] = true;
        }
        return true;
    }
}

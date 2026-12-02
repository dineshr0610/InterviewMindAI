import java.util.*;

class Solution {
    public String[] secretHandshake(int number) {
        String[] names = {"wink", "double blink", "close your eyes", "jump"};
        List<String> actions = new ArrayList<>();
        for (int i = 0; i < 4; i++) if ((number & (1 << i)) != 0) actions.add(names[i]);
        if ((number & 16) != 0) Collections.reverse(actions);
        return actions.toArray(new String[0]);
    }
}

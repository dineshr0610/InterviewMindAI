import java.util.*;

class Solution {
    public String[] processBookings(int buffer, String[] ops) {
        Map<String, TreeMap<Long, String>> rooms = new HashMap<>();   // room -> start -> id
        Map<String, long[]> span = new HashMap<>();                    // id -> {start, end}
        Map<String, String> roomOf = new HashMap<>();
        String[] out = new String[ops.length];
        for (int k = 0; k < ops.length; k++) {
            String[] p = ops[k].split(" ");
            if (p[0].equals("cancel")) {
                if (!span.containsKey(p[1])) { out[k] = "not found"; continue; }
                rooms.get(roomOf.get(p[1])).remove(span.get(p[1])[0]);
                span.remove(p[1]); roomOf.remove(p[1]);
                out[k] = "ok"; continue;
            }
            boolean book = p[0].equals("book");
            String id = p[1];
            long s = Long.parseLong(book ? p[3] : p[2]), e = Long.parseLong(book ? p[4] : p[3]);
            if (s >= e || s % 15 != 0 || e % 15 != 0) { out[k] = "invalid"; continue; }
            if (book && span.containsKey(id)) { out[k] = "duplicate"; continue; }
            if (!book && !span.containsKey(id)) { out[k] = "not found"; continue; }
            String room = book ? p[2] : roomOf.get(id);
            TreeMap<Long, String> tm = rooms.computeIfAbsent(room, x -> new TreeMap<>());
            long[] old = book ? null : span.get(id);
            if (old != null) tm.remove(old[0]);
            String conflict = null;
            // candidate: the booking starting at or before s (it may still be running), else the next one
            Map.Entry<Long, String> before = tm.floorEntry(s);
            if (before != null && span.get(before.getValue())[1] + buffer > s) conflict = before.getValue();
            if (conflict == null) {
                Map.Entry<Long, String> after = tm.higherEntry(s);
                if (after != null && after.getKey() < e + buffer) conflict = after.getValue();
            }
            if (conflict != null) {
                if (old != null) tm.put(old[0], id);
                out[k] = "conflict " + conflict;
                continue;
            }
            tm.put(s, id);
            span.put(id, new long[]{s, e});
            roomOf.put(id, room);
            out[k] = "ok";
        }
        return out;
    }
}

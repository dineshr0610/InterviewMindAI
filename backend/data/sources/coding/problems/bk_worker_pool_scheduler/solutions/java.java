import java.util.*;

class Solution {
    static final class Job {
        final String id; final long ready; final long dur; final int pri; final int att;
        Job(String id, long ready, long dur, int pri, int att) { this.id = id; this.ready = ready; this.dur = dur; this.pri = pri; this.att = att; }
    }

    public String[] scheduleJobs(int workers, int timeout, String[][] jobs) {
        PriorityQueue<Job> pending = new PriorityQueue<>(Comparator.comparingLong((Job j) -> j.ready));
        for (String[] j : jobs) pending.add(new Job(j[0], Long.parseLong(j[1]), Long.parseLong(j[2]), Integer.parseInt(j[3]), 1));
        PriorityQueue<Job> ready = new PriorityQueue<>((a, b) -> a.pri != b.pri ? Integer.compare(b.pri, a.pri)
                : a.ready != b.ready ? Long.compare(a.ready, b.ready) : a.id.compareTo(b.id));
        PriorityQueue<Integer> free = new PriorityQueue<>();
        for (int w = 0; w < workers; w++) free.add(w);
        // running: {end, worker, jobIndex}
        PriorityQueue<long[]> running = new PriorityQueue<>((a, b) -> Long.compare(a[0], b[0]));
        List<Job> runJobs = new ArrayList<>();
        List<Object[]> lines = new ArrayList<>();
        long makespan = 0, maxWait = 0;
        while (!pending.isEmpty() || !running.isEmpty()) {
            long t = Long.MAX_VALUE;
            if (!pending.isEmpty()) t = pending.peek().ready;
            if (!running.isEmpty()) t = Math.min(t, running.peek()[0]);
            while (!running.isEmpty() && running.peek()[0] == t) {
                long[] r = running.poll();
                free.add((int) r[1]);
                Job j = runJobs.get((int) r[2]);
                if (j.dur > timeout && j.att == 1) pending.add(new Job(j.id, t, j.dur, j.pri, 2));
            }
            while (!pending.isEmpty() && pending.peek().ready == t) ready.add(pending.poll());
            while (!free.isEmpty() && !ready.isEmpty()) {
                Job j = ready.poll();
                int w = free.poll();
                long run = Math.min(j.dur, timeout);
                lines.add(new Object[]{t, w, j.id + "#" + j.att + " w" + w + " " + t + "-" + (t + run) + " " + (j.dur > timeout ? "timeout" : "done")});
                maxWait = Math.max(maxWait, t - j.ready);
                makespan = Math.max(makespan, t + run);
                runJobs.add(j);
                running.add(new long[]{t + run, w, runJobs.size() - 1});
            }
        }
        lines.sort((a, b) -> !a[0].equals(b[0]) ? Long.compare((Long) a[0], (Long) b[0]) : Integer.compare((Integer) a[1], (Integer) b[1]));
        List<String> out = new ArrayList<>();
        for (Object[] l : lines) out.add((String) l[2]);
        out.add("makespan=" + makespan);
        out.add("max_wait=" + maxWait);
        return out.toArray(new String[0]);
    }
}

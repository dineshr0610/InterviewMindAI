bool can_reach_last(const std::vector<int>& jumps) {
    // Backwards greedy: track the leftmost index known to reach the end.
    int goal = (int) jumps.size() - 1;
    for (int i = (int) jumps.size() - 2; i >= 0; i--) {
        if ((long long) i + jumps[i] >= goal) goal = i;
    }
    return goal == 0;
}

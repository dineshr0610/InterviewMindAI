int min_meeting_rooms(const std::vector<std::vector<int>>& meetings) {
    std::vector<int> starts, ends;
    for (const auto& m : meetings) {
        starts.push_back(m[0]);
        ends.push_back(m[1]);
    }
    std::sort(starts.begin(), starts.end());
    std::sort(ends.begin(), ends.end());
    int rooms = 0, best = 0;
    size_t j = 0;
    for (size_t i = 0; i < starts.size(); i++) {
        while (j < ends.size() && ends[j] <= starts[i]) { j++; rooms--; }
        rooms++;
        best = std::max(best, rooms);
    }
    return best;
}

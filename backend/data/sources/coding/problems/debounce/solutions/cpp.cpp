std::vector<int> debounce_fire_times(const std::vector<int>& events, int delay) {
    std::vector<int> fires;
    for (size_t i = 0; i < events.size(); i++) {
        if (i + 1 == events.size() || (long long) events[i + 1] - events[i] >= delay) fires.push_back(events[i] + delay);
    }
    return fires;
}

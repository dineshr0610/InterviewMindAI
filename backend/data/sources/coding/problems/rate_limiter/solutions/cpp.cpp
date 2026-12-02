#include <deque>

std::vector<bool> allowed_requests(const std::vector<int>& timestamps, int limit, int window) {
    std::deque<long long> recent;
    std::vector<bool> out;
    for (int ts : timestamps) {
        long long t = ts;
        while (!recent.empty() && recent.front() <= t - window) recent.pop_front();
        if ((int) recent.size() < limit) {
            recent.push_back(t);
            out.push_back(true);
        } else {
            out.push_back(false);
        }
    }
    return out;
}

#include <deque>

std::vector<int> window_maximums(const std::vector<int>& nums, int k) {
    std::deque<int> window;
    std::vector<int> out;
    for (int i = 0; i < (int) nums.size(); i++) {
        while (!window.empty() && nums[window.back()] <= nums[i]) window.pop_back();
        window.push_back(i);
        if (window.front() <= i - k) window.pop_front();
        if (i >= k - 1) out.push_back(nums[window.front()]);
    }
    return out;
}

std::vector<int> wait_for_warmer(const std::vector<int>& readings) {
    std::vector<int> answer(readings.size(), 0), stack;
    for (int i = 0; i < (int) readings.size(); i++) {
        while (!stack.empty() && readings[stack.back()] < readings[i]) {
            answer[stack.back()] = i - stack.back();
            stack.pop_back();
        }
        stack.push_back(i);
    }
    return answer;
}

#include <array>

std::vector<int> prefix_counts(const std::vector<std::string>& words, const std::vector<std::string>& queries) {
    std::vector<std::array<int, 26>> next(1);
    std::vector<int> count(1, 0);
    next[0].fill(-1);
    for (const auto& w : words) {
        int node = 0;
        for (char ch : w) {
            int c = ch - 'a';
            if (next[node][c] < 0) {
                next[node][c] = (int) next.size();
                next.emplace_back();
                next.back().fill(-1);
                count.push_back(0);
            }
            node = next[node][c];
            count[node]++;
        }
    }
    std::vector<int> out;
    for (const auto& q : queries) {
        int node = 0;
        for (char ch : q) {
            node = next[node][ch - 'a'];
            if (node < 0) break;
        }
        out.push_back(node < 0 ? 0 : count[node]);
    }
    return out;
}

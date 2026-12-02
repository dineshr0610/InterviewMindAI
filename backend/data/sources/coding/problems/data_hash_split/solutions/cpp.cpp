#include <cstdint>

std::vector<bool> hash_split(const std::vector<std::string>& ids, int validation_percent) {
    std::vector<bool> out;
    for (const auto& s : ids) {
        uint32_t h = 2166136261u;
        for (unsigned char b : s) {
            h ^= b;
            h *= 16777619u;
        }
        out.push_back((int) (h % 100) < validation_percent);
    }
    return out;
}

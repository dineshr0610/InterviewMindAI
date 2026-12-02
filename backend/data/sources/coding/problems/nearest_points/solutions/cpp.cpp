#include <tuple>

std::vector<std::vector<int>> nearest_points(std::vector<std::vector<int>> points, int k) {
    auto key = [](const std::vector<int>& p) {
        return std::make_tuple((long long) p[0] * p[0] + (long long) p[1] * p[1], p[0], p[1]);
    };
    std::partial_sort(points.begin(), points.begin() + k, points.end(),
                      [&](const std::vector<int>& a, const std::vector<int>& b) { return key(a) < key(b); });
    points.resize(k);
    return points;
}

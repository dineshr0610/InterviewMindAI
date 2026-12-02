#include <list>

std::vector<int> run_lru(int capacity, const std::vector<std::vector<std::string>>& operations) {
    std::list<std::pair<int, int>> order;  // front = most recently used
    std::unordered_map<int, std::list<std::pair<int, int>>::iterator> where;
    std::vector<int> results;
    for (const auto& op : operations) {
        int key = std::stoi(op[1]);
        auto it = where.find(key);
        if (op[0] == "get") {
            if (it == where.end()) {
                results.push_back(-1);
            } else {
                order.splice(order.begin(), order, it->second);
                results.push_back(it->second->second);
            }
        } else {
            int value = std::stoi(op[2]);
            if (it != where.end()) {
                it->second->second = value;
                order.splice(order.begin(), order, it->second);
            } else {
                order.push_front({key, value});
                where[key] = order.begin();
                if ((int) order.size() > capacity) {
                    where.erase(order.back().first);
                    order.pop_back();
                }
            }
        }
    }
    return results;
}

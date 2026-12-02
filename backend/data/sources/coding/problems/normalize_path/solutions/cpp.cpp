std::string simplify_path(const std::string& path) {
    std::vector<std::string> parts;
    std::string cur;
    auto flush = [&]() {
        if (cur == "..") {
            if (!parts.empty()) parts.pop_back();
        } else if (!cur.empty() && cur != ".") {
            parts.push_back(cur);
        }
        cur.clear();
    };
    for (char c : path) {
        if (c == '/') flush(); else cur += c;
    }
    flush();
    std::string out;
    for (const auto& p : parts) out += "/" + p;
    return out.empty() ? "/" : out;
}

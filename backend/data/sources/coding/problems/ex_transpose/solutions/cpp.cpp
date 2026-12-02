std::vector<std::string> transpose(const std::vector<std::string>& lines) {
    std::vector<std::string> padded(lines.size());
    size_t width = 0;
    for (int r = (int) lines.size() - 1; r >= 0; r--) {
        width = std::max(width, lines[r].size());
        padded[r] = lines[r] + std::string(width - lines[r].size(), ' ');
    }
    std::vector<std::string> out(width);
    for (size_t c = 0; c < width; c++)
        for (const std::string& row : padded)
            if (c < row.size()) out[c] += row[c];
    return out;
}

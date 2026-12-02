static const char* SMALL[] = {"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"};
static const char* TENS[] = {"", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"};

static std::string below_thousand(int n) {
    std::string out;
    if (n >= 100) {
        out = std::string(SMALL[n / 100]) + " hundred";
        n %= 100;
    }
    std::string rest;
    if (n >= 20) {
        rest = TENS[n / 10];
        if (n % 10) rest += std::string("-") + SMALL[n % 10];
    } else if (n > 0) {
        rest = SMALL[n];
    }
    if (!rest.empty()) out += (out.empty() ? "" : " ") + rest;
    return out;
}

std::string say_number(long long number) {
    if (number == 0) return "zero";
    const long long scales[] = {1000000000LL, 1000000LL, 1000LL, 1LL};
    const char* names[] = {"billion", "million", "thousand", ""};
    std::string out;
    for (int i = 0; i < 4; i++) {
        int group = (int) (number / scales[i] % 1000);
        if (!group) continue;
        std::string part = below_thousand(group);
        if (names[i][0]) part += std::string(" ") + names[i];
        out += (out.empty() ? "" : " ") + part;
    }
    return out;
}

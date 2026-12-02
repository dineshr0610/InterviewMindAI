from math import gcd


def gcd_lcm(nums):
    g, l = 0, 1
    for x in nums:
        g = gcd(g, x)
        l = l // gcd(l, x) * x
    return [g, l]

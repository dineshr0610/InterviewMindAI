class Solution {
    public String exchange(int[] lst1, int[] lst2) {
        int odd = 0, even = 0;
        for (int x : lst1) if (x % 2 != 0) odd++;
        for (int x : lst2) if (x % 2 == 0) even++;
        return even >= odd ? "YES" : "NO";
    }
}

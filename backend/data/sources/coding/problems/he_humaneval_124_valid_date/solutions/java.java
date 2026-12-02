class Solution {
    public boolean validDate(String date) {
        if (!date.matches("[0-9]{2}-[0-9]{2}-[0-9]{4}")) return false;
        int month = Integer.parseInt(date.substring(0, 2));
        int day = Integer.parseInt(date.substring(3, 5));
        if (month < 1 || month > 12) return false;
        int limit;
        if (month == 2) limit = 29;
        else if (month == 4 || month == 6 || month == 9 || month == 11) limit = 30;
        else limit = 31;
        return day >= 1 && day <= limit;
    }
}

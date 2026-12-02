import java.util.*;

class Solution {
    public long[] orderTotal(String[][] items, String[] coupons) {
        long gross = 0, lineDiscount = 0;
        for (String[] item : items) {
            long price = Long.parseLong(item[2]);
            long qty = Long.parseLong(item[3]);
            long line = price * qty;
            gross += line;
            if (item[1].equals("bulk") && qty >= 10) lineDiscount += line * 10 / 100;
            else if (item[1].equals("books")) lineDiscount += (qty / 3) * price;
        }
        long merchandise = gross - lineDiscount;
        Set<String> codes = new HashSet<>(Arrays.asList(coupons));
        long coupon = 0;
        if (codes.contains("SAVE15") && merchandise >= 5000) coupon = Math.max(coupon, Math.min(merchandise * 15 / 100, 2000));
        if (codes.contains("WELCOME5") && merchandise >= 2000) coupon = Math.max(coupon, 500);
        long discounted = merchandise - coupon;
        long shipping = (items.length == 0 || discounted >= 3000 || codes.contains("FREESHIP")) ? 0 : 499;
        long tax = (discounted * 8 + 50) / 100;
        return new long[]{gross, lineDiscount + coupon, shipping, tax, discounted + shipping + tax};
    }
}

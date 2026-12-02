import java.util.*;
import java.util.regex.Pattern;

final class Money {
    private static final Pattern AMOUNT = Pattern.compile("-?[0-9]+(\\.[0-9]{1,2})?");
    private static final Pattern CURRENCY = Pattern.compile("[A-Z]{3}");

    private final long cents;
    private final String currency;

    Money(String amount, String currency) {
        if (amount == null || currency == null || !AMOUNT.matcher(amount).matches()) {
            throw new IllegalArgumentException("bad amount: " + amount);
        }
        String cur = currency.trim().toUpperCase(Locale.ROOT);
        if (!CURRENCY.matcher(cur).matches()) throw new IllegalArgumentException("bad currency: " + currency);
        boolean negative = amount.startsWith("-");
        String digits = negative ? amount.substring(1) : amount;
        int dot = digits.indexOf('.');
        long units = Long.parseLong(dot < 0 ? digits : digits.substring(0, dot));
        long fraction = 0;
        if (dot >= 0) {
            String f = digits.substring(dot + 1);
            fraction = Long.parseLong(f.length() == 1 ? f + "0" : f);
        }
        long value = units * 100 + fraction;
        this.cents = negative ? -value : value;
        this.currency = cur;
    }

    private Money(long cents, String currency, boolean internal) {
        this.cents = cents;
        this.currency = currency;
    }

    long cents() { return cents; }

    String currency() { return currency; }

    Money plus(Money other) {
        if (!currency.equals(other.currency)) throw new IllegalArgumentException("currency mismatch");
        return new Money(Math.addExact(cents, other.cents), currency, true);
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof Money)) return false;
        Money m = (Money) o;
        return cents == m.cents && currency.equals(m.currency);
    }

    @Override
    public int hashCode() { return Objects.hash(cents, currency); }

    @Override
    public String toString() {
        long abs = Math.abs(cents);
        return currency + " " + (cents < 0 ? "-" : "") + (abs / 100) + "." + String.format("%02d", abs % 100);
    }
}

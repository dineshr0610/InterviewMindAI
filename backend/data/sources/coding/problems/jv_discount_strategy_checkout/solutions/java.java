import java.util.*;

record Item(String sku, String category, long unitCents, int qty) {}

record Cart(List<Item> items) {
    long subtotal() {
        long s = 0;
        for (Item i : items) s += i.unitCents() * i.qty();
        return s;
    }
}

interface DiscountRule {
    long discount(Cart cart);

    String name();
}

class PercentOffCategory implements DiscountRule {
    private final String category;
    private final int percent;

    PercentOffCategory(String category, int percent) {
        if (category == null || percent < 1 || percent > 100) throw new IllegalArgumentException("bad percent rule");
        this.category = category;
        this.percent = percent;
    }

    public long discount(Cart cart) {
        long total = 0;
        for (Item i : cart.items()) if (i.category().equals(category)) total += i.unitCents() * i.qty();
        return total * percent / 100;
    }

    public String name() { return "PercentOff(" + category + "," + percent + ")"; }
}

class BuyXGetYFree implements DiscountRule {
    private final String sku;
    private final int x, y;

    BuyXGetYFree(String sku, int x, int y) {
        if (sku == null || x < 1 || y < 1) throw new IllegalArgumentException("bad bundle rule");
        this.sku = sku;
        this.x = x;
        this.y = y;
    }

    public long discount(Cart cart) {
        long qty = 0;
        long cheapest = Long.MAX_VALUE;
        for (Item i : cart.items()) {
            if (i.sku().equals(sku)) {
                qty += i.qty();
                cheapest = Math.min(cheapest, i.unitCents());
            }
        }
        if (qty == 0) return 0;
        return (qty / (x + y)) * y * cheapest;
    }

    public String name() { return "BuyXGetY(" + sku + "," + x + "," + y + ")"; }
}

class SpendThreshold implements DiscountRule {
    private final long threshold, off;

    SpendThreshold(long threshold, long off) {
        if (threshold < 0 || off < 1) throw new IllegalArgumentException("bad threshold rule");
        this.threshold = threshold;
        this.off = off;
    }

    public long discount(Cart cart) { return cart.subtotal() >= threshold ? off : 0; }

    public String name() { return "Threshold(" + threshold + "," + off + ")"; }
}

record Receipt(long subtotal, long discount, long total, String applied) {}

class Checkout {
    private final List<DiscountRule> exclusive = new ArrayList<>();
    private final List<DiscountRule> stackable = new ArrayList<>();

    Checkout add(DiscountRule rule) {
        exclusive.add(Objects.requireNonNull(rule));
        return this;
    }

    Checkout addStackable(DiscountRule rule) {
        stackable.add(Objects.requireNonNull(rule));
        return this;
    }

    Receipt checkout(Cart cart) {
        long subtotal = cart.subtotal();
        DiscountRule best = null;
        long bestValue = 0;
        for (DiscountRule r : exclusive) {
            long d = r.discount(cart);
            if (d > bestValue) {
                best = r;
                bestValue = d;
            }
        }
        long sum = bestValue;
        StringJoiner applied = new StringJoiner("+");
        if (best != null) applied.add(best.name());
        for (DiscountRule r : stackable) {
            long d = r.discount(cart);
            if (d > 0) {
                sum += d;
                applied.add(r.name());
            }
        }
        long discount = Math.min(sum, subtotal);
        return new Receipt(subtotal, discount, subtotal - discount, applied.length() == 0 ? "none" : applied.toString());
    }
}

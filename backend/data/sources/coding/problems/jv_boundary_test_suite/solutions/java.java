import java.util.*;

final class ShippingFeeTests {
    private ShippingFeeTests() {}

    static List<long[]> cases() {
        List<long[]> c = new ArrayList<>();
        c.add(new long[] {0, 10, -1});        // below minimum weight
        c.add(new long[] {1, 0, 499});        // minimum weight, zero distance
        c.add(new long[] {1000, 100, 499});   // base boundary, distance boundary
        c.add(new long[] {1001, 101, 849});   // first started 500 g, first distance tier
        c.add(new long[] {1500, 500, 849});   // still one step, still first tier
        c.add(new long[] {1501, 501, 1299});  // second step, both distance tiers
        c.add(new long[] {20000, 50, 6199});  // not bulky yet: 38 steps
        c.add(new long[] {20001, 50, 7349});  // bulky, 39 steps
        c.add(new long[] {30000, 50, 10199}); // maximum weight
        c.add(new long[] {30001, 50, -1});    // above maximum weight
        c.add(new long[] {500, -1, -1});      // negative distance
        return c;
    }
}

import java.time.LocalDate;
import java.util.*;

interface RowMapper<T> {
    T mapRow(Row row, int rowNum);
}

final class Rows {
    private Rows() {}

    static <T> List<T> mapAll(List<Row> rows, RowMapper<? extends T> mapper) {
        List<T> out = new ArrayList<>(rows.size());
        int n = 0;
        for (Row r : rows) out.add(mapper.mapRow(r, n++));
        return out;
    }
}

record OrderLine(String sku, int qty, long priceCents) {}

record Order(long id, String customer, LocalDate created, List<OrderLine> lines) {}

class OrderExtractor {
    private static final class Builder {
        final long id;
        final String customer;
        final LocalDate created;
        final List<OrderLine> lines = new ArrayList<>();

        Builder(long id, String customer, LocalDate created) {
            this.id = id;
            this.customer = customer;
            this.created = created;
        }
    }

    List<Order> extract(List<Row> rows) {
        Map<Long, Builder> byId = new LinkedHashMap<>();
        for (Row r : rows) {
            long id = r.getLong("order_id");
            Builder b = byId.get(id);
            if (b == null) {
                String customer = r.getString("customer");
                if (customer == null) throw new IllegalStateException("customer is null for order " + id);
                b = new Builder(id, customer, LocalDate.parse(r.getString("created")));
                byId.put(id, b);
            }
            String sku = r.getString("line_sku");
            if (sku == null) continue;
            long qty = r.getLong("line_qty");
            if (r.wasNull()) throw new IllegalStateException("incomplete line in order " + id);
            long price = r.getLong("line_price");
            if (r.wasNull()) throw new IllegalStateException("incomplete line in order " + id);
            b.lines.add(new OrderLine(sku, Math.toIntExact(qty), price));
        }
        List<Order> out = new ArrayList<>();
        for (Builder b : byId.values()) out.add(new Order(b.id, b.customer, b.created, List.copyOf(b.lines)));
        return out;
    }
}

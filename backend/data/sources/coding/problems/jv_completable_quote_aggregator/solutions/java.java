import java.util.*;
import java.util.concurrent.*;

class NoQuoteException extends RuntimeException {
    NoQuoteException(String sku) {
        super("no quote for " + sku);
    }
}

class PriceAggregator {
    private final QuoteService primary;
    private final QuoteService secondary;

    PriceAggregator(QuoteService primary, QuoteService secondary) {
        this.primary = primary;
        this.secondary = secondary;
    }

    private static CompletableFuture<Optional<Long>> safe(CompletableFuture<Long> f) {
        return f.handle((v, e) -> e == null ? Optional.of(v) : Optional.<Long>empty());
    }

    CompletableFuture<Long> bestPrice(String sku) {
        return safe(primary.quote(sku))
                .thenCombine(safe(secondary.quote(sku)), (a, b) -> {
                    if (a.isPresent() && b.isPresent()) return Optional.of(Math.min(a.get(), b.get()));
                    return a.isPresent() ? a : b;
                })
                .thenCompose(o -> o.map(CompletableFuture::completedFuture)
                        .orElseGet(() -> CompletableFuture.failedFuture(new NoQuoteException(sku))));
    }

    CompletableFuture<SortedMap<String, Long>> bestPrices(List<String> skus) {
        Map<String, CompletableFuture<Optional<Long>>> all = new LinkedHashMap<>();
        for (String s : skus) all.put(s, safe(bestPrice(s)));
        return CompletableFuture.allOf(all.values().toArray(new CompletableFuture[0])).thenApply(ignored -> {
            SortedMap<String, Long> out = new TreeMap<>();
            all.forEach((s, f) -> f.getNow(Optional.empty()).ifPresent(v -> out.put(s, v)));
            return out;
        });
    }

    CompletableFuture<Long> totalWithTax(List<String> skus, CompletableFuture<Integer> taxPercent) {
        return bestPrices(skus).thenCombine(taxPercent, (m, pct) -> {
            long total = 0;
            for (long v : m.values()) total += v;
            return total + total * pct / 100;
        });
    }
}

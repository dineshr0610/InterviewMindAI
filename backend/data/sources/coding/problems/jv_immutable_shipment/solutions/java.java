import java.util.*;

final class Shipment {
    private final String id;
    private final List<String> parcels;
    private final Map<String, Integer> weights;

    Shipment(String id, List<String> parcels, Map<String, Integer> weights) {
        if (id == null || id.isBlank()) throw new IllegalArgumentException("id is required");
        List<String> ps = List.copyOf(parcels);
        if (new HashSet<>(ps).size() != ps.size()) throw new IllegalArgumentException("duplicate parcel");
        Map<String, Integer> ws = new LinkedHashMap<>();
        for (String p : ps) {
            Integer w = weights.get(p);
            if (w == null || w <= 0) throw new IllegalArgumentException("bad weight for " + p);
            ws.put(p, w);
        }
        this.id = id;
        this.parcels = ps;
        this.weights = Collections.unmodifiableMap(ws);
    }

    String id() { return id; }

    List<String> parcels() { return parcels; }

    Map<String, Integer> weights() { return weights; }

    int totalWeight() {
        int t = 0;
        for (int w : weights.values()) t += w;
        return t;
    }

    Shipment withParcel(String parcel, int weight) {
        List<String> ps = new ArrayList<>(parcels);
        ps.add(parcel);
        Map<String, Integer> ws = new HashMap<>(weights);
        ws.put(parcel, weight);
        return new Shipment(id, ps, ws);
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof Shipment)) return false;
        Shipment s = (Shipment) o;
        return id.equals(s.id) && parcels.equals(s.parcels) && weights.equals(s.weights);
    }

    @Override
    public int hashCode() { return Objects.hash(id, parcels, weights); }
}

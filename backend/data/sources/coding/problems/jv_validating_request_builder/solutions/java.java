import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.*;

final class ApiRequest {
    private static final Set<String> METHODS = Set.of("GET", "POST", "PUT", "PATCH", "DELETE");

    private final String method;
    private final String url;
    private final SortedMap<String, String> headers;
    private final Optional<String> body;
    private final int timeoutMillis;

    private ApiRequest(String method, String url, SortedMap<String, String> headers, String body, int timeoutMillis) {
        this.method = method;
        this.url = url;
        this.headers = Collections.unmodifiableSortedMap(new TreeMap<>(headers));
        this.body = Optional.ofNullable(body);
        this.timeoutMillis = timeoutMillis;
    }

    static Builder builder(String method, String url) {
        return new Builder(method, url);
    }

    String method() { return method; }

    String url() { return url; }

    SortedMap<String, String> headers() { return headers; }

    Optional<String> body() { return body; }

    int timeoutMillis() { return timeoutMillis; }

    static final class Builder {
        private final String method;
        private final String url;
        private final TreeMap<String, String> headers = new TreeMap<>();
        private final List<String[]> query = new ArrayList<>();
        private String body;
        private int timeout = 30000;

        private Builder(String method, String url) {
            this.method = method == null ? "" : method.toUpperCase(Locale.ROOT);
            this.url = url == null ? "" : url;
        }

        Builder header(String name, String value) {
            if (name == null || name.isBlank()) throw new IllegalArgumentException("header name is blank");
            headers.put(name.trim().toLowerCase(Locale.ROOT), value);
            return this;
        }

        Builder query(String name, String value) {
            query.add(new String[] {name, value});
            return this;
        }

        Builder body(String body) {
            this.body = body;
            return this;
        }

        Builder timeoutMillis(int ms) {
            this.timeout = ms;
            return this;
        }

        private static String enc(String s) { return URLEncoder.encode(s, StandardCharsets.UTF_8); }

        ApiRequest build() {
            if (!METHODS.contains(method)) throw new IllegalStateException("unsupported method: " + method);
            if (!url.startsWith("http://") && !url.startsWith("https://")) throw new IllegalStateException("url must be absolute");
            boolean noBody = method.equals("GET") || method.equals("DELETE");
            if (noBody && body != null) throw new IllegalStateException(method + " must not have a body");
            if (!noBody && body == null) throw new IllegalStateException(method + " requires a body");
            if (timeout < 1 || timeout > 60000) throw new IllegalStateException("timeout out of range");
            StringBuilder full = new StringBuilder(url);
            for (int i = 0; i < query.size(); i++) {
                full.append(i == 0 ? (url.contains("?") ? '&' : '?') : '&');
                full.append(enc(query.get(i)[0])).append('=').append(enc(query.get(i)[1]));
            }
            return new ApiRequest(method, full.toString(), headers, body, timeout);
        }
    }
}

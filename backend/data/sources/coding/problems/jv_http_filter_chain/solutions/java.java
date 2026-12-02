import java.util.*;
import java.util.function.*;

interface Chain {
    Response proceed(Request request);
}

interface Filter {
    Response handle(Request request, Chain chain);
}

class Pipeline {
    private final List<Filter> filters;
    private final Function<Request, Response> handler;

    Pipeline(List<Filter> filters, Function<Request, Response> handler) {
        this.filters = List.copyOf(filters);
        this.handler = Objects.requireNonNull(handler);
    }

    private Chain chainAt(int index) {
        return new Chain() {
            private boolean used = false;

            @Override
            public Response proceed(Request request) {
                if (used) throw new IllegalStateException("proceed called twice");
                used = true;
                if (index < filters.size()) return filters.get(index).handle(request, chainAt(index + 1));
                return handler.apply(request);
            }
        };
    }

    Response dispatch(Request request) {
        try {
            return chainAt(0).proceed(request);
        } catch (RuntimeException e) {
            return new Response(500, "internal error");
        }
    }
}

class AuthFilter implements Filter {
    private final Map<String, String> tokenToUser;

    AuthFilter(Map<String, String> tokenToUser) {
        this.tokenToUser = Map.copyOf(tokenToUser);
    }

    public Response handle(Request request, Chain chain) {
        if (request.path().startsWith("/public")) return chain.proceed(request);
        String h = request.header("Authorization");
        if (h == null || h.length() < 7 || !h.regionMatches(true, 0, "Bearer ", 0, 7)) return new Response(401, "missing token");
        String user = tokenToUser.get(h.substring(7));
        if (user == null) return new Response(401, "invalid token");
        return chain.proceed(request.withAttribute("user", user));
    }
}

class RateLimitFilter implements Filter {
    private final int maxPerUser;
    private final Map<String, Integer> counts = new HashMap<>();

    RateLimitFilter(int maxPerUser) {
        if (maxPerUser < 1) throw new IllegalArgumentException("maxPerUser must be >= 1");
        this.maxPerUser = maxPerUser;
    }

    public Response handle(Request request, Chain chain) {
        String user = request.attribute("user");
        String key = user == null ? "anonymous" : user;
        int n = counts.merge(key, 1, Integer::sum);
        if (n > maxPerUser) return new Response(429, "too many requests");
        return chain.proceed(request);
    }
}

import java.util.*;
import java.util.regex.Pattern;

record User(long id, String name, String email, int age) {}

class UserController {
    private static final Pattern EMAIL = Pattern.compile("[^@\\s]+@[^@\\s]+\\.[A-Za-z]{2,}");

    private final Map<Long, User> users = new LinkedHashMap<>();
    private final Set<String> emails = new HashSet<>();
    private long nextId = 1;

    private static String dto(User u) {
        return "id=" + u.id() + ";name=" + u.name() + ";email=" + u.email();
    }

    private static HttpResponse invalid(String fields) { return new HttpResponse(400, "invalid: " + fields); }

    private static Long parseId(String s) {
        try {
            long id = Long.parseLong(s);
            return id > 0 ? id : null;
        } catch (NumberFormatException e) {
            return null;
        }
    }

    HttpResponse handle(HttpRequest request) {
        List<String> seg = new ArrayList<>();
        for (String s : request.path().split("/")) if (!s.isEmpty()) seg.add(s);
        if (seg.isEmpty() || !seg.get(0).equals("users") || seg.size() > 2) return new HttpResponse(404, "not found");
        String m = request.method();
        if (seg.size() == 1) {
            if (m.equals("POST")) return create(request);
            if (m.equals("GET")) return list(request);
            return new HttpResponse(405, "method not allowed");
        }
        if (m.equals("GET")) {
            Long id = parseId(seg.get(1));
            if (id == null) return invalid("id");
            User u = users.get(id);
            return u == null ? new HttpResponse(404, "not found") : new HttpResponse(200, dto(u));
        }
        if (m.equals("DELETE")) {
            if (!"admin".equals(request.header("X-Role"))) return new HttpResponse(403, "forbidden");
            Long id = parseId(seg.get(1));
            if (id == null) return invalid("id");
            User u = users.remove(id);
            if (u == null) return new HttpResponse(404, "not found");
            emails.remove(u.email());
            return new HttpResponse(204, "");
        }
        return new HttpResponse(405, "method not allowed");
    }

    private HttpResponse create(HttpRequest request) {
        Map<String, String> body = request.json();
        if (body == null) return invalid("body");
        TreeSet<String> bad = new TreeSet<>();
        String name = body.get("name") == null ? null : body.get("name").trim();
        if (name == null || name.isEmpty() || name.length() > 50) bad.add("name");
        String email = body.get("email");
        if (email == null || !EMAIL.matcher(email).matches()) bad.add("email");
        int age = 0;
        try {
            age = Integer.parseInt(String.valueOf(body.get("age")));
            if (age < 13 || age > 120) bad.add("age");
        } catch (NumberFormatException e) {
            bad.add("age");
        }
        if (!bad.isEmpty()) return invalid(String.join(",", bad));
        String normalized = email.toLowerCase(Locale.ROOT);
        if (emails.contains(normalized)) return new HttpResponse(409, "conflict: email");
        User u = new User(nextId++, name, normalized, age);
        users.put(u.id(), u);
        emails.add(normalized);
        return new HttpResponse(201, dto(u));
    }

    private HttpResponse list(HttpRequest request) {
        int minAge = 0;
        String raw = request.query("minAge");
        if (raw != null) {
            try {
                minAge = Integer.parseInt(raw);
            } catch (NumberFormatException e) {
                return invalid("minAge");
            }
        }
        String sort = request.query("sort") == null ? "id" : request.query("sort");
        Comparator<User> order;
        if (sort.equals("id")) order = Comparator.comparingLong(User::id);
        else if (sort.equals("name")) order = Comparator.comparing(User::name).thenComparingLong(User::id);
        else return invalid("sort");
        StringJoiner j = new StringJoiner("|");
        final int min = minAge;
        users.values().stream().filter(u -> u.age() >= min).sorted(order).forEach(u -> j.add(dto(u)));
        return new HttpResponse(200, j.toString());
    }
}

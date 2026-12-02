import java.util.*;

enum Permission { READ, WRITE, DELETE, EXPORT, MANAGE_USERS }

enum Role {
    VIEWER(Permission.READ),
    EDITOR(Permission.READ, Permission.WRITE, Permission.EXPORT),
    MANAGER(Permission.READ, Permission.WRITE, Permission.DELETE, Permission.EXPORT),
    ADMIN(Permission.values());

    private final Set<Permission> grants;

    Role(Permission... ps) {
        EnumSet<Permission> set = EnumSet.noneOf(Permission.class);
        set.addAll(Arrays.asList(ps));
        this.grants = Collections.unmodifiableSet(set);
    }

    static Role parse(String s) {
        if (s == null) throw new IllegalArgumentException("role is null");
        try {
            return valueOf(s.trim().toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException e) {
            throw new IllegalArgumentException("unknown role: " + s, e);
        }
    }

    boolean can(Permission p) { return grants.contains(p); }

    Set<Permission> grants() { return grants; }

    boolean outranks(Role other) { return ordinal() > other.ordinal(); }
}

final class AccessPolicy {
    private AccessPolicy() {}

    static EnumMap<Permission, Integer> holders(List<Role> roles) {
        EnumMap<Permission, Integer> m = new EnumMap<>(Permission.class);
        for (Permission p : Permission.values()) m.put(p, 0);
        for (Role r : roles) for (Permission p : r.grants()) m.merge(p, 1, Integer::sum);
        return m;
    }

    static Role minimalRoleFor(Set<Permission> needed) {
        for (Role r : Role.values()) if (r.grants().containsAll(needed)) return r;
        return null;
    }
}

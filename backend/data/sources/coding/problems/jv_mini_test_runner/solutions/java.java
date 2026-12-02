import java.util.*;

@FunctionalInterface
interface ThrowingRunnable {
    void run() throws Throwable;
}

record TestCase(String name, ThrowingRunnable body, Class<? extends Throwable> expected) {}

final class Assert {
    private Assert() {}

    static void assertEquals(Object expected, Object actual) {
        if (!Objects.equals(expected, actual)) throw new AssertionError("expected " + expected + " but was " + actual);
    }

    static void assertTrue(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }

    static <T extends Throwable> T assertThrows(Class<T> type, ThrowingRunnable r) {
        try {
            r.run();
        } catch (Throwable t) {
            if (type.isInstance(t)) return type.cast(t);
            throw new AssertionError("expected " + type.getSimpleName() + " but got " + t.getClass().getSimpleName());
        }
        throw new AssertionError("expected " + type.getSimpleName() + " to be thrown");
    }
}

class TestRunner {
    private final List<ThrowingRunnable> before = new ArrayList<>();
    private final List<ThrowingRunnable> after = new ArrayList<>();

    TestRunner beforeEach(ThrowingRunnable hook) {
        before.add(hook);
        return this;
    }

    TestRunner afterEach(ThrowingRunnable hook) {
        after.add(hook);
        return this;
    }

    private static String describe(Throwable t) {
        return t.getClass().getSimpleName() + ": " + t.getMessage();
    }

    List<String> run(List<TestCase> tests) {
        List<String> out = new ArrayList<>();
        int passed = 0, failed = 0, errors = 0, skipped = 0;
        for (TestCase tc : tests) {
            String name = tc.name();
            if (name.startsWith("disabled_")) {
                out.add("SKIP " + name);
                skipped++;
                continue;
            }
            String result = null;
            char kind = 'P';
            for (ThrowingRunnable h : before) {
                try {
                    h.run();
                } catch (Throwable t) {
                    result = "ERROR " + name + ": before: " + describe(t);
                    kind = 'E';
                    break;
                }
            }
            if (result == null) {
                Class<? extends Throwable> exp = tc.expected();
                try {
                    tc.body().run();
                    if (exp != null) {
                        result = "FAIL " + name + ": expected " + exp.getSimpleName();
                        kind = 'F';
                    } else {
                        result = "PASS " + name;
                    }
                } catch (Throwable t) {
                    if (exp != null && exp.isInstance(t)) {
                        result = "PASS " + name;
                    } else if (t instanceof AssertionError) {
                        result = "FAIL " + name + ": " + t.getMessage();
                        kind = 'F';
                    } else {
                        result = "ERROR " + name + ": " + describe(t);
                        kind = 'E';
                    }
                }
            }
            for (ThrowingRunnable h : after) {
                try {
                    h.run();
                } catch (Throwable t) {
                    if (kind == 'P') {
                        result = "ERROR " + name + ": after: " + describe(t);
                        kind = 'E';
                    }
                }
            }
            out.add(result);
            if (kind == 'P') passed++;
            else if (kind == 'F') failed++;
            else errors++;
        }
        out.add("tests=" + tests.size() + " passed=" + passed + " failed=" + failed + " errors=" + errors + " skipped=" + skipped);
        return out;
    }
}

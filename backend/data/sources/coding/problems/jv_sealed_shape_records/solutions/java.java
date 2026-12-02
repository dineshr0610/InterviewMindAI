import java.util.*;

sealed interface Shape permits Circle, Rect, Triangle {
    double area();

    double perimeter();

    static Shape parse(String spec) {
        String[] p = spec.trim().split("\\s+");
        double[] v = new double[p.length - 1];
        for (int i = 1; i < p.length; i++) v[i - 1] = Double.parseDouble(p[i]);
        return switch (p[0]) {
            case "circle" -> { need(v, 1); yield new Circle(v[0]); }
            case "rect" -> { need(v, 2); yield new Rect(v[0], v[1]); }
            case "square" -> { need(v, 1); yield new Rect(v[0], v[0]); }
            case "tri" -> { need(v, 3); yield new Triangle(v[0], v[1], v[2]); }
            default -> throw new IllegalArgumentException("unknown shape " + p[0]);
        };
    }

    private static void need(double[] v, int n) {
        if (v.length != n) throw new IllegalArgumentException("expected " + n + " values");
    }
}

record Circle(double r) implements Shape {
    Circle {
        if (!(r > 0)) throw new IllegalArgumentException("radius must be positive");
    }

    public double area() { return Math.PI * r * r; }

    public double perimeter() { return 2 * Math.PI * r; }
}

record Rect(double w, double h) implements Shape {
    Rect {
        if (!(w > 0) || !(h > 0)) throw new IllegalArgumentException("sides must be positive");
    }

    public double area() { return w * h; }

    public double perimeter() { return 2 * (w + h); }
}

record Triangle(double a, double b, double c) implements Shape {
    Triangle {
        if (!(a > 0) || !(b > 0) || !(c > 0) || a >= b + c || b >= a + c || c >= a + b) {
            throw new IllegalArgumentException("not a triangle");
        }
    }

    public double area() {
        double s = (a + b + c) / 2;
        return Math.sqrt(s * (s - a) * (s - b) * (s - c));
    }

    public double perimeter() { return a + b + c; }
}

final class Shapes {
    private Shapes() {}

    private static String f(double x) { return String.format(Locale.ROOT, "%.2f", x); }

    static String describe(Shape s) {
        if (s instanceof Circle c) return "circle r=" + f(c.r());
        if (s instanceof Rect r) return r.w() == r.h() ? "square side=" + f(r.w()) : "rect " + f(r.w()) + "x" + f(r.h());
        if (s instanceof Triangle t) {
            String kind = t.a() == t.b() && t.b() == t.c() ? "equilateral"
                    : (t.a() == t.b() || t.b() == t.c() || t.a() == t.c()) ? "isosceles" : "scalene";
            return "triangle " + kind;
        }
        throw new IllegalStateException();
    }

    static Shape scale(Shape s, double k) {
        if (!(k > 0)) throw new IllegalArgumentException("factor must be positive");
        if (s instanceof Circle c) return new Circle(c.r() * k);
        if (s instanceof Rect r) return new Rect(r.w() * k, r.h() * k);
        Triangle t = (Triangle) s;
        return new Triangle(t.a() * k, t.b() * k, t.c() * k);
    }

    static double totalArea(List<? extends Shape> shapes) {
        double sum = 0;
        for (Shape s : shapes) sum += s.area();
        return sum;
    }
}

import java.util.*;

record Employee(int id, String name, String dept, int salary) implements Comparable<Employee> {
    @Override
    public int compareTo(Employee other) {
        return Integer.compare(id, other.id);
    }
}

final class EmployeeOrders {
    private EmployeeOrders() {}

    static Comparator<Employee> byDepartment() {
        return Comparator.comparing(Employee::dept, String.CASE_INSENSITIVE_ORDER)
                .thenComparing(Comparator.comparingInt(Employee::salary).reversed())
                .thenComparing(Employee::name)
                .thenComparing(Comparator.naturalOrder());
    }

    static Comparator<Employee> bySalaryBand(int bandSize) {
        if (bandSize <= 0) throw new IllegalArgumentException("bandSize must be positive");
        Comparator<Employee> band = Comparator.comparingInt(e -> e.salary() / bandSize);
        return band.reversed()
                .thenComparing(Employee::name, String.CASE_INSENSITIVE_ORDER)
                .thenComparing(Comparator.naturalOrder());
    }

    static Comparator<Employee> natural() {
        return Comparator.naturalOrder();
    }
}

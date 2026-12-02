import java.time.*;
import java.util.*;

class BusinessCalendar {
    private static final LocalTime OPEN = LocalTime.of(9, 0);
    private static final LocalTime CLOSE = LocalTime.of(17, 0);
    private final Set<LocalDate> holidays;

    BusinessCalendar(Set<LocalDate> holidays) {
        this.holidays = new HashSet<>(holidays);
    }

    boolean isBusinessDay(LocalDate d) {
        DayOfWeek w = d.getDayOfWeek();
        return w != DayOfWeek.SATURDAY && w != DayOfWeek.SUNDAY && !holidays.contains(d);
    }

    LocalDate addBusinessDays(LocalDate start, int n) {
        int step = n >= 0 ? 1 : -1;
        int left = Math.abs(n);
        LocalDate d = start;
        while (left > 0) {
            d = d.plusDays(step);
            if (isBusinessDay(d)) left--;
        }
        return d;
    }

    int businessDaysBetween(LocalDate from, LocalDate to) {
        if (to.isBefore(from)) return -businessDaysBetween(to, from);
        int n = 0;
        for (LocalDate d = from.plusDays(1); !d.isAfter(to); d = d.plusDays(1)) if (isBusinessDay(d)) n++;
        return n;
    }

    private LocalDateTime nextOpening(LocalDate d) {
        LocalDate x = d.plusDays(1);
        while (!isBusinessDay(x)) x = x.plusDays(1);
        return x.atTime(OPEN);
    }

    LocalDateTime slaDeadline(LocalDateTime opened, Duration sla) {
        if (sla.isNegative()) throw new IllegalArgumentException("negative SLA");
        LocalDateTime t = opened;
        if (!isBusinessDay(t.toLocalDate()) || !t.toLocalTime().isBefore(CLOSE)) t = nextOpening(t.toLocalDate());
        else if (t.toLocalTime().isBefore(OPEN)) t = t.toLocalDate().atTime(OPEN);
        Duration left = sla;
        while (true) {
            Duration today = Duration.between(t, t.toLocalDate().atTime(CLOSE));
            if (left.compareTo(today) <= 0) return t.plus(left);
            left = left.minus(today);
            t = nextOpening(t.toLocalDate());
        }
    }
}

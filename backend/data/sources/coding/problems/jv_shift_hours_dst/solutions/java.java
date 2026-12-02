import java.time.*;
import java.util.*;

class ShiftCalculator {
    private final ZoneId zone;

    ShiftCalculator(ZoneId zone) {
        this.zone = Objects.requireNonNull(zone);
    }

    private ZonedDateTime[] bounds(LocalDate date, LocalTime start, LocalTime end) {
        LocalDateTime s = date.atTime(start);
        LocalDateTime e = (end.isAfter(start) ? date : date.plusDays(1)).atTime(end);
        return new ZonedDateTime[] {ZonedDateTime.of(s, zone), ZonedDateTime.of(e, zone)};
    }

    Duration worked(LocalDate date, LocalTime start, LocalTime end) {
        ZonedDateTime[] b = bounds(date, start, end);
        Duration d = Duration.between(b[0], b[1]);
        if (d.isNegative() || d.isZero()) throw new IllegalArgumentException("shift has no positive length");
        return d;
    }

    Duration paid(Duration worked) {
        if (worked.compareTo(Duration.ofHours(9)) > 0) return worked.minusMinutes(45);
        if (worked.compareTo(Duration.ofHours(6)) > 0) return worked.minusMinutes(30);
        return worked;
    }

    boolean crossesOffsetChange(LocalDate date, LocalTime start, LocalTime end) {
        ZonedDateTime[] b = bounds(date, start, end);
        return !b[0].getOffset().equals(b[1].getOffset());
    }
}

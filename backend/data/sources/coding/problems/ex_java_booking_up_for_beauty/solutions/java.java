import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.Month;
import java.time.format.DateTimeFormatter;
import java.util.Locale;

class AppointmentScheduler {
    private static final DateTimeFormatter INPUT = DateTimeFormatter.ofPattern("MM/dd/yyyy HH:mm:ss");
    private static final DateTimeFormatter OUTPUT =
            DateTimeFormatter.ofPattern("EEEE, MMMM d, yyyy, 'at' h:mm a", Locale.ENGLISH);

    LocalDateTime schedule(String appointmentDateDescription) {
        return LocalDateTime.parse(appointmentDateDescription, INPUT);
    }

    boolean hasPassed(LocalDateTime appointmentDate) {
        return appointmentDate.isBefore(LocalDateTime.now());
    }

    boolean isAfternoonAppointment(LocalDateTime appointmentDate) {
        LocalTime t = appointmentDate.toLocalTime();
        return !t.isBefore(LocalTime.NOON) && t.isBefore(LocalTime.of(18, 0));
    }

    String getDescription(LocalDateTime appointmentDate) {
        return "You have an appointment on " + appointmentDate.format(OUTPUT) + ".";
    }

    LocalDate getAnniversaryDate() {
        return LocalDate.of(LocalDate.now().getYear(), Month.SEPTEMBER, 15);
    }
}

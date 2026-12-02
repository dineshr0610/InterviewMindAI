import java.util.*;

abstract class ExportJob {
    private int accepted;
    private int rejected;

    public final String run() {
        accepted = 0;
        rejected = 0;
        try {
            open();
            List<String> rows = new ArrayList<>();
            for (String r : fetch()) {
                if (accept(r)) {
                    accepted++;
                    rows.add(transform(r));
                } else {
                    rejected++;
                }
            }
            return write(rows);
        } catch (Exception e) {
            return onFailure(e);
        } finally {
            close();
        }
    }

    protected void open() throws Exception {}

    protected abstract List<String> fetch() throws Exception;

    protected boolean accept(String record) { return true; }

    protected abstract String transform(String record) throws Exception;

    protected abstract String write(List<String> rows) throws Exception;

    protected String onFailure(Exception e) { return "FAILED: " + e.getMessage(); }

    protected void close() {}

    int accepted() { return accepted; }

    int rejected() { return rejected; }
}

class CsvExportJob extends ExportJob {
    private final List<String> source;

    CsvExportJob(List<String> source) {
        this.source = List.copyOf(source);
    }

    @Override
    protected List<String> fetch() { return source; }

    @Override
    protected boolean accept(String record) { return !record.isBlank() && !record.startsWith("#"); }

    @Override
    protected String transform(String record) {
        StringJoiner j = new StringJoiner(";");
        for (String f : record.split(",", -1)) j.add(f.trim());
        return j.toString();
    }

    @Override
    protected String write(List<String> rows) {
        return "wrote " + rows.size() + " rows" + (rows.isEmpty() ? "" : ": " + String.join("|", rows));
    }
}

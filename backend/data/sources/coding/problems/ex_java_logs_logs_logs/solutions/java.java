enum LogLevel {
    TRACE("TRC", 1), DEBUG("DBG", 2), INFO("INF", 4), WARNING("WRN", 5), ERROR("ERR", 6), FATAL("FTL", 42),
    UNKNOWN("", 0);

    private final String tag;
    private final int code;

    LogLevel(String tag, int code) {
        this.tag = tag;
        this.code = code;
    }

    int getCode() {
        return code;
    }

    static LogLevel fromTag(String tag) {
        for (LogLevel level : values()) {
            if (!level.tag.isEmpty() && level.tag.equals(tag)) {
                return level;
            }
        }
        return UNKNOWN;
    }
}

class LogLine {
    private final LogLevel level;
    private final String message;

    LogLine(String logLine) {
        int close = logLine.indexOf("]: ");
        this.level = LogLevel.fromTag(logLine.substring(1, close));
        this.message = logLine.substring(close + 3);
    }

    LogLevel getLogLevel() {
        return level;
    }

    String getOutputForShortLog() {
        return level.getCode() + ":" + message;
    }
}

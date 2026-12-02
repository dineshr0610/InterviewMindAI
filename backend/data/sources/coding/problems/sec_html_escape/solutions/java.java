import java.util.Locale;

class Solution {
    private static String escape(String s, boolean quotes) {
        StringBuilder sb = new StringBuilder(s.length() + 16);
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '&': sb.append("&amp;"); break;
                case '<': sb.append("&lt;"); break;
                case '>': sb.append("&gt;"); break;
                case '"': sb.append(quotes ? "&quot;" : "\""); break;
                case '\'': sb.append(quotes ? "&#x27;" : "'"); break;
                default: sb.append(c);
            }
        }
        return sb.toString();
    }

    public String escapeHtml(String text, String context) {
        switch (context) {
            case "text":
                return escape(text, false);
            case "attr":
                return escape(text, true);
            case "url_attr": {
                StringBuilder compact = new StringBuilder();
                for (int i = 0; i < text.length(); i++) if (text.charAt(i) > 0x20) compact.append(text.charAt(i));
                String c = compact.toString().toLowerCase(Locale.ROOT);
                if (c.startsWith("javascript:") || c.startsWith("vbscript:") || c.startsWith("data:")) return "#";
                return escape(text, true);
            }
            default:
                return "";
        }
    }
}

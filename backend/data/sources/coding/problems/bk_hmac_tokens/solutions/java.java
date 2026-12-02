import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

class Solution {
    private static String hmacHex(String secret, String msg) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            byte[] d = mac.doFinal(msg.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : d) sb.append(String.format("%02x", b & 0xff));
            return sb.toString();
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    public String[] tokenOps(String[] keys, int skew, String[] ops) {
        LinkedHashMap<String, String> table = new LinkedHashMap<>();
        for (String k : keys) { int i = k.indexOf(':'); table.put(k.substring(0, i), k.substring(i + 1)); }
        String firstKid = keys[0].substring(0, keys[0].indexOf(':'));
        String[] out = new String[ops.length];
        for (int n = 0; n < ops.length; n++) {
            String[] p = ops[n].split(" ");
            if (p[0].equals("sign")) {
                long now = Long.parseLong(p[2]), ttl = Long.parseLong(p[3]);
                String claims = p[1] + "|" + now + "|" + (now + ttl);
                String payload = Base64.getUrlEncoder().withoutPadding().encodeToString(claims.getBytes(StandardCharsets.UTF_8));
                out[n] = firstKid + "." + payload + "." + hmacHex(table.get(firstKid), firstKid + "." + payload);
                continue;
            }
            long now = Long.parseLong(p[2]);
            String[] segs = p[1].split("\\.", -1);
            if (segs.length != 3 || segs[0].isEmpty() || !segs[1].matches("[A-Za-z0-9_-]+") || segs[1].length() % 4 == 1
                    || !segs[2].matches("[0-9a-f]{64}")) { out[n] = "malformed"; continue; }
            if (!table.containsKey(segs[0])) { out[n] = "unknown key"; continue; }
            byte[] expected = hmacHex(table.get(segs[0]), segs[0] + "." + segs[1]).getBytes(StandardCharsets.US_ASCII);
            if (!MessageDigest.isEqual(expected, segs[2].getBytes(StandardCharsets.US_ASCII))) { out[n] = "bad signature"; continue; }
            String text;
            try {
                byte[] raw = Base64.getUrlDecoder().decode(segs[1]);
                text = StandardCharsets.UTF_8.newDecoder().decode(java.nio.ByteBuffer.wrap(raw)).toString();
            } catch (Exception e) { out[n] = "malformed"; continue; }
            String[] f = text.split("\\|", -1);
            if (f.length != 3 || f[0].isEmpty() || !f[1].matches("[0-9]+") || !f[2].matches("[0-9]+")) { out[n] = "malformed"; continue; }
            long iat = Long.parseLong(f[1]), exp = Long.parseLong(f[2]);
            if (now >= exp + skew) out[n] = "expired";
            else if (iat > now + skew) out[n] = "not yet valid";
            else out[n] = "valid " + f[0];
        }
        return out;
    }
}

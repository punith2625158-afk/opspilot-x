package io.opspilot;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.List;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Per-incident authenticated chain; no external anchor or timestamp authentication. */
final class AuditIntegrity {
    static final String GENESIS = "opspilot-audit-v1";
    record Entry(String previous, String current, String actor, String tag) {}
    record Check(boolean valid, int signed, int unsigned, String tail) {}

    static boolean configured(String key) {
        return key != null && key.getBytes(StandardCharsets.UTF_8).length >= 32;
    }

    static String sign(String key, long incident, int ordinal, String tail, Entry e) {
        if (!configured(key)) throw new IllegalArgumentException("Audit key not configured");
        if (e.actor() == null || !e.actor().matches("[A-Za-z0-9_.@:-]{1,100}"))
            throw new IllegalArgumentException("Invalid audit actor");
        String message = GENESIS + "\n" + incident + "\n" + ordinal + "\n" + tail + "\n"
            + e.previous() + "\n" + e.current() + "\n" + e.actor();
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(key.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            return HexFormat.of().formatHex(mac.doFinal(message.getBytes(StandardCharsets.UTF_8)));
        } catch (java.security.GeneralSecurityException ex) {
            throw new IllegalStateException("Audit signing unavailable", ex);
        }
    }

    static Check verify(String key, long incident, List<Entry> entries, String state) {
        String current = "open", tail = GENESIS;
        int signed = 0, unsigned = 0;
        for (Entry e : entries) {
            String next = current.equals("open") ? "acknowledged" : current.equals("acknowledged") ? "resolved" : "";
            if (!current.equals(e.previous()) || next.isEmpty() || !next.equals(e.current()))
                return new Check(false, signed, unsigned, tail);
            if (e.tag() == null) {
                if (signed > 0) return new Check(false, signed, unsigned, tail);
                unsigned++;
            } else {
                if (!configured(key) || e.actor() == null || !e.actor().matches("[A-Za-z0-9_.@:-]{1,100}"))
                    return new Check(false, signed, unsigned, tail);
                String expected = sign(key, incident, signed + unsigned + 1, tail, e);
                if (!MessageDigest.isEqual(expected.getBytes(StandardCharsets.US_ASCII), e.tag().getBytes(StandardCharsets.US_ASCII)))
                    return new Check(false, signed, unsigned, tail);
                signed++;
                tail = e.tag();
            }
            current = next;
        }
        return new Check(current.equals(state), signed, unsigned, tail);
    }
}

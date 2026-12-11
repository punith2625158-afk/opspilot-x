package io.opspilot;

import java.util.HashMap;
import java.util.Map;
import java.util.function.LongSupplier;

/** Bounded, process-local admission control for verified JWT subjects. */
final class SubjectRateLimit {
    private static final long IDLE_NANOS = 900_000_000_000L;
    private final int maxSubjects;
    private final double burst;
    private final double rate;
    private final LongSupplier clock;
    private final Map<String, Entry> subjects = new HashMap<>();
    private long lastSweep;
    private static final class Entry {
        double tokens;
        long last;
        Entry(double tokens, long last) { this.tokens = tokens; this.last = last; }
    }
    SubjectRateLimit() { this(1024, 100, 20, System::nanoTime); }
    SubjectRateLimit(int maxSubjects, double burst, double rate, LongSupplier clock) {
        this.maxSubjects = maxSubjects;
        this.burst = burst;
        this.rate = rate;
        this.clock = clock;
        this.lastSweep = clock.getAsLong();
    }
    synchronized boolean allow(String subject) {
        long now = clock.getAsLong();
        if (now - lastSweep >= 60_000_000_000L || subjects.size() >= maxSubjects) {
            subjects.entrySet().removeIf(e -> now - e.getValue().last >= IDLE_NANOS);
            lastSweep = now;
        }
        Entry entry = subjects.get(subject);
        if (entry == null) {
            if (subjects.size() >= maxSubjects) return false;
            entry = new Entry(burst, now);
            subjects.put(subject, entry);
        }
        entry.tokens = Math.min(burst, entry.tokens + Math.max(0, now - entry.last) / 1_000_000_000.0 * rate);
        entry.last = now;
        if (entry.tokens < 1) return false;
        entry.tokens -= 1;
        return true;
    }
}

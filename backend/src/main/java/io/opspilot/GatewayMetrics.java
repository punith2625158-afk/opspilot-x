package io.opspilot;

import java.util.LinkedHashMap;
import java.util.Map;

/** Fixed-memory, aggregate metrics. No request contents, identifiers or credentials. */
final class GatewayMetrics {
    private static final long[] BOUNDS_MS = {5, 10, 25, 50, 100, 250, 500, 1000, 5000};
    private final long[] histogram = new long[BOUNDS_MS.length];
    private long total, clientErrors, serverErrors, throttled, elapsedNanos;
    synchronized void record(int status, long durationNanos) {
        total++;
        if (status >= 400 && status < 500) clientErrors++;
        if (status >= 500) serverErrors++;
        if (status == 429) throttled++;
        long duration = Math.max(0, durationNanos);
        elapsedNanos += duration;
        for (int i = 0; i < histogram.length; i++) {
            if (duration <= BOUNDS_MS[i] * 1_000_000L) histogram[i]++;
        }
    }
    synchronized Map<String, Object> snapshot() {
        var buckets = new LinkedHashMap<String, Long>();
        for (int i = 0; i < histogram.length; i++) buckets.put(Long.toString(BOUNDS_MS[i]), histogram[i]);
        buckets.put("+Inf", total);
        return Map.of("requests", total, "client_errors", clientErrors, "server_errors", serverErrors,
            "throttled", throttled, "mean_latency_ms", total == 0 ? 0.0 : elapsedNanos / 1_000_000.0 / total,
            "latency_le_ms", buckets, "scope", "single process since startup");
    }
}

package io.opspilot;
import java.util.Map;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class GatewayMetricsTest {
 @Test void boundedCumulativeBucketsAndStatusCounts(){
  var m=new GatewayMetrics();
  m.record(200,5_000_000);m.record(429,10_000_000);m.record(503,50_000_000);
  var s=m.snapshot();
  assertEquals(3L,s.get("requests"));assertEquals(1L,s.get("client_errors"));
  assertEquals(1L,s.get("server_errors"));assertEquals(1L,s.get("throttled"));
  var buckets=(Map<?,?>)s.get("latency_le_ms");
  assertEquals(1L,buckets.get("5"));assertEquals(2L,buckets.get("10"));assertEquals(3L,buckets.get("+Inf"));
 }
}

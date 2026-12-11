package io.opspilot;
import java.util.Map;
import org.springframework.http.CacheControl;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
public final class MetricsController {
    private final ApiRateLimit gateway;
    private final JwtAccess auth;
    public MetricsController(ApiRateLimit gateway, JwtAccess auth) {
        this.gateway = gateway; this.auth = auth;
    }
    @GetMapping("/api/metrics")
    public ResponseEntity<Map<String,Object>> metrics(@RequestHeader(value="Authorization", defaultValue="") String header) {
        auth.require(header, JwtAccess.Permission.OPERATE);
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(gateway.metrics.snapshot());
    }
}

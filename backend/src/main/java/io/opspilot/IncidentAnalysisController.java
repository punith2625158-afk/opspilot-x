package io.opspilot;

import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.List;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api/incidents")
public final class IncidentAnalysisController {
    private static final int MAX_HISTORY = 128;
    private final JdbcTemplate database;
    private final RestClient analyzer;
    private final String operatorToken;
    private final String analyzerToken;

    public IncidentAnalysisController(JdbcTemplate database,
            @Value("${OPS_TOKEN:}") String operatorToken,
            @Value("${OPS_ANALYZER_TOKEN:}") String analyzerToken,
            @Value("${OPS_ANALYZER_URL:http://analyzer:8001}") URI analyzerUrl) {
        this.database = database;
        this.operatorToken = operatorToken;
        this.analyzerToken = analyzerToken;
        // The destination is operator configuration, never request input.
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(1000);
        factory.setReadTimeout(4000);
        this.analyzer = RestClient.builder().baseUrl(analyzerUrl.toString()).requestFactory(factory).build();
    }

    public record Point(double latency, double errors) {}
    public record ScoringRequest(Point current, List<Point> history) {}
    private record Incident(String service, Point sample) {}

    @GetMapping("/{id}/analysis")
    public Map<String, Object> analysis(@PathVariable long id,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, defaultValue = "") String authorization) {
        if (operatorToken.isBlank()) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
        if (!MessageDigest.isEqual(("Bearer " + operatorToken).getBytes(StandardCharsets.UTF_8),
                authorization.getBytes(StandardCharsets.UTF_8))) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        }
        var current = database.query(
            "SELECT service,latency,errors FROM telemetry WHERE id=? AND incident=TRUE",
            (row, idx) -> new Incident(row.getString(1), new Point(row.getDouble(2), row.getDouble(3))), id)
            .stream().findFirst().orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));

        if (analyzerToken.length() < 32) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
        var history = database.query(
            "SELECT latency,errors FROM telemetry WHERE service=? AND incident=FALSE AND id<? ORDER BY id DESC LIMIT ?",
            (row, idx) -> new Point(row.getDouble(1), row.getDouble(2)), current.service(), id, MAX_HISTORY);
        try {
            var result = analyzer.post().uri("/v1/analysis")
                .headers(headers -> headers.setBearerAuth(analyzerToken))
                .body(new ScoringRequest(current.sample(), history))
                .retrieve().body(new ParameterizedTypeReference<Map<String, Object>>() {});
            if (result == null || !result.containsKey("status")) {
                throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
            }
            return result;
        } catch (RestClientException error) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
        }
    }
}

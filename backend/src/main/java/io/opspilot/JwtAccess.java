package io.opspilot;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Set;
import javax.crypto.spec.SecretKeySpec;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.jwt.JwtException;
import org.springframework.security.oauth2.jwt.JwtValidators;
import org.springframework.security.oauth2.jwt.NimbusJwtDecoder;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;

@Component
public final class JwtAccess {
    private static final Set<String> ROLES = Set.of("viewer", "operator", "admin");
    private static final Duration MAX_LIFETIME = Duration.ofMinutes(15);
    public enum Permission { READ, OPERATE }
    private final NimbusJwtDecoder decoder;
    private final String audience;
    private final SubjectRateLimit subjectLimits = new SubjectRateLimit();

    public JwtAccess(@Value("${OPS_JWT_SECRET:}") String secret,
                     @Value("${OPS_JWT_ISSUER:https://opspilot.local}") String issuer,
                     @Value("${OPS_JWT_AUDIENCE:opspilot-gateway}") String audience) {
        this.audience = audience;
        byte[] bytes = secret.getBytes(StandardCharsets.UTF_8);
        if (bytes.length < 32 || issuer.isBlank() || audience.isBlank()) {
            decoder = null;
            return;
        }
        decoder = NimbusJwtDecoder.withSecretKey(new SecretKeySpec(bytes, "HmacSHA256"))
            .macAlgorithm(MacAlgorithm.HS256).build();
        decoder.setJwtValidator(JwtValidators.createDefaultWithIssuer(issuer));
    }

    public String require(String header, Permission permission) {
        if (decoder == null) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
        if (header == null || !header.startsWith("Bearer ") || header.length() > 4096) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        }
        Jwt jwt;
        try {
            jwt = decoder.decode(header.substring(7));
        } catch (JwtException | IllegalArgumentException error) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        }
        Instant now = Instant.now();
        Instant issued = jwt.getIssuedAt();
        Instant expires = jwt.getExpiresAt();
        String subject = jwt.getSubject();
        List<String> claimAudience = jwt.getAudience();
        if (subject == null || !subject.matches("[A-Za-z0-9_.@:-]{1,100}")
                || issued == null || expires == null || !expires.isAfter(now)
                || !expires.isAfter(issued) || issued.isAfter(now.plusSeconds(15))
                || Duration.between(issued, expires).compareTo(MAX_LIFETIME) > 0
                || claimAudience == null || !claimAudience.contains(audience)) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        }
        Object claim = jwt.getClaims().get("roles");
        if (!(claim instanceof List<?> roles) || roles.isEmpty()
                || roles.stream().anyMatch(r -> !(r instanceof String role) || !ROLES.contains(role))) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN);
        }
        if (permission == Permission.OPERATE && !roles.contains("operator") && !roles.contains("admin")) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN);
        }
        if (!subjectLimits.allow(subject)) throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS);
        return subject;
    }
}

package io.opspilot;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Base64;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;
import static io.opspilot.JwtAccess.Permission.*;
import static org.junit.jupiter.api.Assertions.*;

class JwtAccessTest {
    private static final String SECRET = "fixture-only-local-test-secret-abcdefgh";
    private static final String ISSUER = "https://opspilot.local";
    private static final String AUDIENCE = "opspilot-gateway";
    private final JwtAccess auth = new JwtAccess(SECRET, ISSUER, AUDIENCE);

    private static String jwt(String role, String iss, String aud, long iat, long exp, String secret)
            throws Exception {
        var encoder = Base64.getUrlEncoder().withoutPadding();
        var header = encoder.encodeToString("{\"alg\":\"HS256\",\"typ\":\"JWT\"}".getBytes(StandardCharsets.UTF_8));
        String claims = String.format("{\"sub\":\"test-user\",\"iss\":\"%s\",\"aud\":[\"%s\"],\"iat\":%d,\"exp\":%d,\"roles\":[\"%s\"]}", iss, aud, iat, exp, role);
        String input = header + "." + encoder.encodeToString(claims.getBytes(StandardCharsets.UTF_8));
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(secret.getBytes(StandardCharsets.UTF_8),"HmacSHA256"));
        return "Bearer " + input + "." + encoder.encodeToString(mac.doFinal(input.getBytes(StandardCharsets.UTF_8)));
    }
    @Test void viewerCannotOperateAndOperatorCan() throws Exception {
        long now = Instant.now().getEpochSecond();
        String viewer = jwt("viewer",ISSUER,AUDIENCE,now,now+60,SECRET);
        assertEquals("test-user",auth.require(viewer,READ));
        assertEquals(403,assertThrows(ResponseStatusException.class,()->auth.require(viewer,OPERATE)).getStatusCode().value());
        assertEquals("test-user",auth.require(jwt("operator",ISSUER,AUDIENCE,now,now+60,SECRET),OPERATE));
        assertEquals("test-user",auth.require(jwt("admin",ISSUER,AUDIENCE,now,now+60,SECRET),OPERATE));
    }
    @Test void rejectsWrongAudienceExpiredLifetimeAndInvalidSignature() throws Exception {
        long now = Instant.now().getEpochSecond();
        for (String header : new String[]{
            jwt("operator",ISSUER,"not-this-api",now,now+60,SECRET),
            jwt("operator","https://other.local",AUDIENCE,now,now+60,SECRET),
            jwt("operator",ISSUER,AUDIENCE,now-90,now-1,SECRET),
            jwt("operator",ISSUER,AUDIENCE,now,now+901,SECRET),
            jwt("operator",ISSUER,AUDIENCE,now,now+60,SECRET+"-wrong")
        }) {
            assertEquals(401,assertThrows(ResponseStatusException.class,()->auth.require(header,READ)).getStatusCode().value());
        }
    }
}

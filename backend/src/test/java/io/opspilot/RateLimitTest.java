package io.opspilot;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class RateLimitTest {
 @Test void permitsInitialRequest(){assertTrue(new ApiRateLimit.Bucket().allow());}
 @Test void limitsRapidBurst(){var b=new ApiRateLimit.Bucket();int rejected=0;for(int i=0;i<10000;i++)if(!b.allow())rejected++;assertTrue(rejected>0);}
}

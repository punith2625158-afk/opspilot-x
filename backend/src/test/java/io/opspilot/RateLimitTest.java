package io.opspilot;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class RateLimitTest {
 @Test void permitsInitialRequest(){assertTrue(new ApiRateLimit.Bucket().allow());}
 @Test void limitsRapidBurst(){var b=new ApiRateLimit.Bucket();int rejected=0;for(int i=0;i<10000;i++)if(!b.allow())rejected++;assertTrue(rejected>0);}
 @Test void subjectsHaveIndependentBudgetsAndRefill(){
  var clock=new java.util.concurrent.atomic.AtomicLong();
  var b=new SubjectRateLimit(2,2,1,clock::get);
  assertTrue(b.allow("alice"));assertTrue(b.allow("alice"));assertFalse(b.allow("alice"));
  assertTrue(b.allow("bob"));assertFalse(b.allow("charlie"));
  clock.addAndGet(1_000_000_000L);assertTrue(b.allow("alice"));
  clock.addAndGet(900_000_000_000L);assertTrue(b.allow("charlie"));
 }
}

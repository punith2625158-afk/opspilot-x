package io.opspilot;
import java.util.List;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
class AuditIntegrityTest {
    static final String KEY="test-only-audit-secret-0123456789";
    @Test void authenticatesTransitionAndDetectsTampering(){
        var a=new AuditIntegrity.Entry("open","acknowledged","alice",null);
        String first=AuditIntegrity.sign(KEY,1,1,AuditIntegrity.GENESIS,a);
        a=new AuditIntegrity.Entry("open","acknowledged","alice",first);
        var b=new AuditIntegrity.Entry("acknowledged","resolved","bob",null);
        String second=AuditIntegrity.sign(KEY,1,2,first,b);
        b=new AuditIntegrity.Entry("acknowledged","resolved","bob",second);
        var rows=List.of(a,b);
        assertTrue(AuditIntegrity.verify(KEY,1,rows,"resolved").valid());
        assertFalse(AuditIntegrity.verify(KEY,2,rows,"resolved").valid());
        assertFalse(AuditIntegrity.verify(KEY,1,List.of(a),"resolved").valid());
        assertFalse(AuditIntegrity.verify(KEY,1,List.of(a,new AuditIntegrity.Entry("acknowledged","resolved","mallory",second)),"resolved").valid());
        assertFalse(AuditIntegrity.verify(KEY,1,List.of(a,new AuditIntegrity.Entry("acknowledged","resolved","bob",null)),"resolved").valid());
    }
    @Test void preservesUnsignedLegacyRecords(){
        var a=new AuditIntegrity.Entry("open","acknowledged",null,null);
        var b=new AuditIntegrity.Entry("acknowledged","resolved","bob",null);
        String tag=AuditIntegrity.sign(KEY,1,2,AuditIntegrity.GENESIS,b);
        var check=AuditIntegrity.verify(KEY,1,List.of(a,new AuditIntegrity.Entry("acknowledged","resolved","bob",tag)),"resolved");
        assertTrue(check.valid());assertEquals(1,check.unsigned());assertEquals(1,check.signed());
    }
}

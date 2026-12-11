package io.opspilot;
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import java.io.IOException;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;
@Component
public class ApiRateLimit extends OncePerRequestFilter {
 private final Bucket bucket=new Bucket();
 final GatewayMetrics metrics=new GatewayMetrics();
 static final class Bucket {
  private double tokens=240;
  private long last=System.nanoTime();
  synchronized boolean allow(){
   long now=System.nanoTime();
   tokens=Math.min(240,tokens+Math.max(0,now-last)/1_000_000_000.0*40);
   last=now;
   if(tokens<1)return false;
   tokens-=1;return true;
  }
 }
 @Override protected void doFilterInternal(HttpServletRequest req,HttpServletResponse res,FilterChain chain)throws ServletException,IOException{
  if(!req.getRequestURI().startsWith("/api/")){chain.doFilter(req,res);return;}
  long start=System.nanoTime();
  boolean failed=false;
  try {
   if(!req.getRequestURI().equals("/api/health")&&!bucket.allow()){
    res.setStatus(429);res.setHeader("Retry-After","1");return;
   }
   chain.doFilter(req,res);
  } catch(IOException|ServletException|RuntimeException error) {
   failed=true;throw error;
  } finally {
   metrics.record(failed?500:res.getStatus(),System.nanoTime()-start);
  }
 }
}

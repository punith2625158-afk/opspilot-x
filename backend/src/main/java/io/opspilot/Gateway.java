package io.opspilot;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.scheduling.annotation.EnableScheduling;
@SpringBootApplication
@EnableScheduling
public class Gateway {
 public static void main(String[] args){SpringApplication.run(Gateway.class,args);}
}

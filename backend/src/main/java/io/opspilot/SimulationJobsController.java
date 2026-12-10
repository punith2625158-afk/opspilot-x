package io.opspilot;

import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import static io.opspilot.JwtAccess.Permission.*;

@RestController
@RequestMapping("/api/incidents/{incidentId}/simulation-jobs")
public final class SimulationJobsController {
    private final JwtAccess auth;
    private final SimulationQueue queue;

    public SimulationJobsController(JwtAccess auth, SimulationQueue queue) {
        this.auth = auth;
        this.queue = queue;
    }

    public record EnqueueRequest(String requestKey) {}

    @PostMapping
    @ResponseStatus(HttpStatus.ACCEPTED)
    public SimulationQueue.Job enqueue(@PathVariable long incidentId, @RequestBody EnqueueRequest body,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, defaultValue = "") String header) {
        String subject = auth.require(header, OPERATE);
        return queue.enqueue(incidentId, body.requestKey(), subject);
    }

    @GetMapping("/{jobId}")
    public SimulationQueue.Job read(@PathVariable long incidentId, @PathVariable long jobId,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, defaultValue = "") String header) {
        auth.require(header, READ);
        return queue.find(incidentId, jobId).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
    }
}

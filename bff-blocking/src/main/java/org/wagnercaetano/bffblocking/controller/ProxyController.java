package org.wagnercaetano.bffblocking.controller;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;

/**
 * Blocking proxy controller that forwards requests to the mock backend.
 * Uses RestClient (blocking) to call the downstream service.
 * Returns raw JSON string to force full memory allocation per request.
 */
@RestController
public class ProxyController {

    private static final Logger log = LoggerFactory.getLogger(ProxyController.class);

    private final RestClient restClient;

    public ProxyController(RestClient restClient) {
        this.restClient = restClient;
    }

    @GetMapping(value = "/api/data", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<String> proxyData() {
        String responseBody = restClient.get()
                .uri("/api/data")
                .accept(MediaType.APPLICATION_JSON)
                .retrieve()
                .body(String.class);

        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_JSON)
                .body(responseBody);
    }

    /**
     * Slow page made of three backend calls in sequence. The first responses stay in memory
     * while the last call is pending, so they are alive when a young GC happens.
     */
    @GetMapping(value = "/api/aggregate", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<String> aggregate() {
        try {
            String first = part(1);
            String second = part(2);
            String third = part(3);
            return ResponseEntity.ok("{\"parts\":[" + first + "," + second + "," + third + "]}");
        } catch (ResourceAccessException e) {
            return ResponseEntity.status(HttpStatus.GATEWAY_TIMEOUT).body("{\"error\":\"backend timeout\"}");
        }
    }

    private String part(int number) {
        return restClient.get().uri("/api/part/{number}", number).retrieve().body(String.class);
    }

    @GetMapping("/health")
    public ResponseEntity<String> health() {
        return ResponseEntity.ok("{\"status\":\"UP\"}");
    }
}

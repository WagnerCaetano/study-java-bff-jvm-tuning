package org.wagnercaetano.bffreactive.controller;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.reactive.function.client.WebClientRequestException;
import reactor.core.publisher.Mono;

/**
 * Reactive proxy controller that forwards requests to the mock backend.
 * Uses WebClient (non-blocking) to call the downstream service.
 * Returns raw JSON string to force full memory allocation per request.
 */
@RestController
public class ProxyController {

    private static final Logger log = LoggerFactory.getLogger(ProxyController.class);

    private final WebClient webClient;

    public ProxyController(WebClient webClient) {
        this.webClient = webClient;
    }

    @GetMapping(value = "/api/data", produces = MediaType.APPLICATION_JSON_VALUE)
    public Mono<ResponseEntity<String>> proxyData() {
        return webClient.get()
                .uri("/api/data")
                .accept(MediaType.APPLICATION_JSON)
                .retrieve()
                .bodyToMono(String.class)
                .map(body -> ResponseEntity.ok()
                        .contentType(MediaType.APPLICATION_JSON)
                        .body(body));
    }

    /**
     * Slow page made of three backend calls in sequence. The first responses stay in memory
     * while the last call is pending, so they are alive when a young GC happens.
     */
    @GetMapping(value = "/api/aggregate", produces = MediaType.APPLICATION_JSON_VALUE)
    public Mono<ResponseEntity<String>> aggregate() {
        return part(1)
                .flatMap(first -> part(2)
                        .flatMap(second -> part(3)
                                .map(third -> "{\"parts\":[" + first + "," + second + "," + third + "]}")))
                .map(ResponseEntity::ok)
                .onErrorResume(WebClientRequestException.class, e -> Mono.just(ResponseEntity
                        .status(HttpStatus.GATEWAY_TIMEOUT).body("{\"error\":\"backend timeout\"}")));
    }

    private Mono<String> part(int number) {
        return webClient.get().uri("/api/part/{number}", number).retrieve().bodyToMono(String.class);
    }

    @GetMapping("/health")
    public Mono<ResponseEntity<String>> health() {
        return Mono.just(ResponseEntity.ok("{\"status\":\"UP\"}"));
    }
}

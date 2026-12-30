package org.wagnercaetano.bffreactive.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.reactive.ReactorClientHttpConnector;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.netty.http.client.HttpClient;
import reactor.netty.resources.ConnectionProvider;

import java.time.Duration;

@Configuration
public class WebClientConfig {

    @Bean
    public WebClient webClient(WebClient.Builder builder,
                               @Value("${OUTBOUND_POOL_SIZE:200}") int poolSize,
                               @Value("${MOCK_BACKEND_URL:http://mock-backend:8081}") String backendUrl,
                               @Value("${OUTBOUND_TIMEOUT_MS:0}") int timeoutMs) {
        // OUTBOUND_POOL_SIZE=0 reproduces the small pool: 2 * CPUs connections and only
        // 4 * CPUs queued requests; everything beyond that is rejected with a 5xx.
        int cpus = Runtime.getRuntime().availableProcessors();
        ConnectionProvider provider = ConnectionProvider.builder("mock-backend")
                .maxConnections(poolSize > 0 ? poolSize : 2 * cpus)
                .pendingAcquireMaxCount(poolSize > 0 ? -1 : 4 * cpus) // -1 = unbounded queue
                .pendingAcquireTimeout(Duration.ofSeconds(45))
                .metrics(true) // without this no reactor_netty_connection_provider_* metrics exist
                .build();

        HttpClient httpClient = HttpClient.create(provider)
                .responseTimeout(timeoutMs > 0 ? Duration.ofMillis(timeoutMs) : Duration.ofSeconds(10));

        return builder
                .baseUrl(backendUrl)
                .clientConnector(new ReactorClientHttpConnector(httpClient))
                .build();
    }
}

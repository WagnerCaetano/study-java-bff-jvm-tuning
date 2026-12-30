package org.wagnercaetano.bffblocking.config;

import io.micrometer.core.instrument.Gauge;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.binder.MeterBinder;
import org.apache.hc.client5.http.config.RequestConfig;
import org.apache.hc.client5.http.impl.io.PoolingHttpClientConnectionManager;
import org.apache.hc.client5.http.impl.io.PoolingHttpClientConnectionManagerBuilder;
import org.apache.hc.core5.util.Timeout;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.web.client.RestClientCustomizer;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.HttpComponentsClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

@Configuration
public class RestClientConfig {

    @Bean
    public PoolingHttpClientConnectionManager connectionManager(
            @Value("${OUTBOUND_POOL_SIZE:200}") int poolSize) {
        // OUTBOUND_POOL_SIZE=0 keeps the library defaults (maxTotal=25, maxPerRoute=5),
        // which caps this service at 5 concurrent calls to the single backend route.
        var builder = PoolingHttpClientConnectionManagerBuilder.create();
        if (poolSize > 0) {
            builder.setMaxConnTotal(poolSize).setMaxConnPerRoute(poolSize);
        }
        return builder.build();
    }

    @Bean
    public RestClient restClient(RestClient.Builder builder, PoolingHttpClientConnectionManager connectionManager,
                                 @Value("${MOCK_BACKEND_URL:http://mock-backend:8081}") String backendUrl,
                                 @Value("${OUTBOUND_TIMEOUT_MS:0}") int timeoutMs) {
        var clientBuilder = org.apache.hc.client5.http.impl.classic.HttpClients.custom()
                .setConnectionManager(connectionManager);
        if (timeoutMs > 0) { // 0 = no response timeout
            clientBuilder.setDefaultRequestConfig(RequestConfig.custom()
                    .setResponseTimeout(Timeout.ofMilliseconds(timeoutMs))
                    .build());
        }
        var httpClient = clientBuilder.build();

        HttpComponentsClientHttpRequestFactory factory = new HttpComponentsClientHttpRequestFactory(httpClient);

        return builder
                .baseUrl(backendUrl)
                .requestFactory(factory)
                .build();
    }

    /**
     * Expose Apache HttpClient5 connection pool stats as Micrometer gauges.
     * Metrics registered:
     *   httpclient.pool.active   — connections with active requests (leased)
     *   httpclient.pool.idle     — idle connections available for reuse
     *   httpclient.pool.pending  — requests waiting for a connection
     *   httpclient.pool.max      — max connections allowed in the pool
     */
    @Bean
    public MeterBinder connectionPoolMetrics(PoolingHttpClientConnectionManager cm) {
        return registry -> {
            Gauge.builder("httpclient.pool.active", cm, c -> c.getTotalStats().getLeased())
                    .description("Active connections in the pool")
                    .register(registry);
            Gauge.builder("httpclient.pool.idle", cm, c -> c.getTotalStats().getAvailable())
                    .description("Idle connections in the pool")
                    .register(registry);
            Gauge.builder("httpclient.pool.pending", cm, c -> c.getTotalStats().getPending())
                    .description("Pending requests waiting for a connection")
                    .register(registry);
            Gauge.builder("httpclient.pool.max", cm, c -> (double) c.getTotalStats().getMax())
                    .description("Max connections allowed in the pool")
                    .register(registry);
        };
    }
}

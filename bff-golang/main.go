package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
	"os"
	"runtime"
	"strconv"
	"time"

	"github.com/prometheus/client_golang/prometheus"
	"github.com/prometheus/client_golang/prometheus/collectors"
	"github.com/prometheus/client_golang/prometheus/promhttp"
)

const listenAddr = ":8080"

var (
	backendBaseURL = envOr("MOCK_BACKEND_URL", "http://mock-backend:8081")
	mockBackendURL = backendBaseURL + "/api/data"
	httpClient     = newHTTPClient()

	registry = prometheus.NewRegistry()

	// Prometheus metrics
	requestDuration = prometheus.NewHistogramVec(
		prometheus.HistogramOpts{
			Name:    "bff_request_duration_seconds",
			Help:    "Duration of proxy requests to mock backend",
			Buckets: []float64{.005, .01, .02, .025, .03, .04, .05, .075, .1, .15, .2, .3, .35, .4, .45, .5, .55, .6, .7, .8, 1, 2.5, 5, 10},
		},
		[]string{"status"},
	)
	requestTotal = prometheus.NewCounterVec(
		prometheus.CounterOpts{
			Name: "bff_requests_total",
			Help: "Total number of proxy requests",
		},
		[]string{"status"},
	)
)

func envOr(key, fallback string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return fallback
}

// newHTTPClient sizes the outbound pool like the Java variants do.
// OUTBOUND_POOL_SIZE=0 keeps Go's defaults (only 2 idle connections per host).
func newHTTPClient() *http.Client {
	size, err := strconv.Atoi(envOr("OUTBOUND_POOL_SIZE", "200"))
	if err != nil {
		log.Fatalf("Invalid OUTBOUND_POOL_SIZE: %v", err)
	}
	transport := http.DefaultTransport.(*http.Transport).Clone()
	if size > 0 {
		transport.MaxConnsPerHost = size
		transport.MaxIdleConnsPerHost = size
		transport.MaxIdleConns = size
	}
	timeout := 30 * time.Second
	if ms, err := strconv.Atoi(envOr("OUTBOUND_TIMEOUT_MS", "0")); err != nil {
		log.Fatalf("Invalid OUTBOUND_TIMEOUT_MS: %v", err)
	} else if ms > 0 {
		timeout = time.Duration(ms) * time.Millisecond
	}
	return &http.Client{Timeout: timeout, Transport: transport}
}

func init() {
	// Same "application" label the Java services set, so dashboards and the analyzer work.
	labelled := prometheus.WrapRegistererWith(prometheus.Labels{"application": "bff-golang"}, registry)
	labelled.MustRegister(
		requestDuration,
		requestTotal,
		collectors.NewGoCollector(),
		collectors.NewProcessCollector(collectors.ProcessCollectorOpts{}),
	)
}

func proxyHandler(w http.ResponseWriter, r *http.Request) {
	start := time.Now()

	// Call mock backend
	resp, err := httpClient.Get(mockBackendURL)
	if err != nil {
		log.Printf("Error calling mock backend: %v", err)
		http.Error(w, "Backend unavailable", http.StatusBadGateway)
		requestTotal.WithLabelValues("error").Inc()
		requestDuration.WithLabelValues("error").Observe(time.Since(start).Seconds())
		return
	}
	defer resp.Body.Close()

	// Read full response body into memory (forces allocation)
	buf, err := io.ReadAll(resp.Body)
	if err != nil {
		log.Printf("Error reading mock backend response: %v", err)
		http.Error(w, "Backend read failed", http.StatusBadGateway)
		requestTotal.WithLabelValues("error").Inc()
		requestDuration.WithLabelValues("error").Observe(time.Since(start).Seconds())
		return
	}

	// Set headers and write response
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(resp.StatusCode)
	w.Write(buf)

	outcome := "success"
	if resp.StatusCode >= 400 {
		outcome = "error"
	}
	requestTotal.WithLabelValues(outcome).Inc()
	requestDuration.WithLabelValues(outcome).Observe(time.Since(start).Seconds())
}

func fetchPart(number int) ([]byte, error) {
	resp, err := httpClient.Get(fmt.Sprintf("%s/api/part/%d", backendBaseURL, number))
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("part %d: status %d", number, resp.StatusCode)
	}
	return io.ReadAll(resp.Body)
}

// aggregateHandler builds a slow page from three backend calls in sequence. The first
// responses stay in memory while the last call is pending.
func aggregateHandler(w http.ResponseWriter, r *http.Request) {
	start := time.Now()
	outcome := "success"
	defer func() {
		requestTotal.WithLabelValues(outcome).Inc()
		requestDuration.WithLabelValues(outcome).Observe(time.Since(start).Seconds())
	}()

	parts := make([][]byte, 0, 3)
	for number := 1; number <= 3; number++ {
		part, err := fetchPart(number)
		if err != nil {
			outcome = "error"
			http.Error(w, `{"error":"backend timeout"}`, http.StatusGatewayTimeout)
			return
		}
		parts = append(parts, part)
	}

	body := append([]byte(`{"parts":[`), bytes.Join(parts, []byte(","))...)
	body = append(body, "]}"...)
	w.Header().Set("Content-Type", "application/json")
	w.Write(body)
}

func healthHandler(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(map[string]string{"status": "UP"})
}

func main() {
	// Limit to 2 CPUs to match container resource limit
	runtime.GOMAXPROCS(2)

	mux := http.NewServeMux()
	mux.HandleFunc("/api/data", proxyHandler)
	mux.HandleFunc("/api/aggregate", aggregateHandler)
	mux.HandleFunc("/health", healthHandler)
	mux.Handle("/metrics", promhttp.HandlerFor(registry, promhttp.HandlerOpts{}))

	log.Printf("BFF Golang starting on %s", listenAddr)
	log.Printf("GOMAXPROCS=%d, NumCPU=%d", runtime.GOMAXPROCS(0), runtime.NumCPU())
	log.Printf("Mock backend URL: %s", mockBackendURL)

	server := &http.Server{
		Addr:         listenAddr,
		Handler:      mux,
		ReadTimeout:  10 * time.Second,
		WriteTimeout: 30 * time.Second,
		IdleTimeout:  60 * time.Second,
	}

	if err := server.ListenAndServe(); err != nil {
		fmt.Fprintf(os.Stderr, "Server error: %v\n", err)
		os.Exit(1)
	}
}

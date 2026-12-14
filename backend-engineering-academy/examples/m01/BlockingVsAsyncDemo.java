import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/**
 * Module 1 / Topic 5 - what to do while you wait.
 *
 * Simulates 200 requests that each spend 100 ms WAITING (think: a database or HTTP call).
 * The waiting uses no CPU, so the question is only: how many requests can wait at the same time?
 */
public class BlockingVsAsyncDemo {

    static final int REQUESTS = 200;
    static final int WAIT_MS = 100;

    static void blockingCall() {
        try {
            Thread.sleep(WAIT_MS);                      // the thread is parked; the CPU is idle
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    static double timeOnPlatformThreads(int poolSize) throws InterruptedException {
        ExecutorService pool = Executors.newFixedThreadPool(poolSize);
        long t0 = System.nanoTime();
        for (int i = 0; i < REQUESTS; i++) {
            pool.submit(BlockingVsAsyncDemo::blockingCall);
        }
        pool.shutdown();
        pool.awaitTermination(1, TimeUnit.MINUTES);
        return (System.nanoTime() - t0) / 1e6;
    }

    static double timeOnVirtualThreads() {
        long t0 = System.nanoTime();
        try (ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor()) {   // close() waits for all tasks
            for (int i = 0; i < REQUESTS; i++) {
                pool.submit(BlockingVsAsyncDemo::blockingCall);
            }
        }
        return (System.nanoTime() - t0) / 1e6;
    }

    /** No thread is blocked: a timer completes each future after WAIT_MS and nothing sits in between. */
    static double timeNonBlocking() {
        long t0 = System.nanoTime();
        List<CompletableFuture<Void>> futures = new ArrayList<>();
        for (int i = 0; i < REQUESTS; i++) {
            futures.add(CompletableFuture
                    .supplyAsync(() -> "io-result", CompletableFuture.delayedExecutor(WAIT_MS, TimeUnit.MILLISECONDS))
                    .thenAccept(result -> { /* handle the result */ }));
        }
        CompletableFuture.allOf(futures.toArray(new CompletableFuture[0])).join();
        return (System.nanoTime() - t0) / 1e6;
    }

    public static void main(String[] args) throws Exception {
        timeNonBlocking();                              // warm-up so class loading does not skew the first row
        System.out.printf("%d requests, each waits %d ms%n", REQUESTS, WAIT_MS);
        System.out.printf("ideal if all could wait at once      : %6d ms%n", WAIT_MS);
        System.out.printf("platform threads, pool of  10        : %6.0f ms%n", timeOnPlatformThreads(10));
        System.out.printf("platform threads, pool of 200        : %6.0f ms%n", timeOnPlatformThreads(200));
        System.out.printf("virtual threads (1 per request)      : %6.0f ms%n", timeOnVirtualThreads());
        System.out.printf("non-blocking CompletableFuture chain : %6.0f ms%n", timeNonBlocking());
    }
}

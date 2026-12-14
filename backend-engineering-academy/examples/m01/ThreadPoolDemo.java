import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

/**
 * Module 1 / Topic 4 - a thread pool reuses a fixed number of threads and queues the rest.
 *
 * Part 1: 8 tasks, 3 threads  -> watch tasks wait in the queue and threads get reused.
 * Part 2: a pool that is deliberately too small and has a bounded queue -> overload is REJECTED, not hidden.
 */
public class ThreadPoolDemo {

    static void log(long t0, String message) {
        System.out.printf("[%4d ms] %s%n", (System.nanoTime() - t0) / 1_000_000, message);
    }

    static void sleep(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }

    public static void main(String[] args) throws Exception {
        System.out.println("--- Part 1: 8 tasks (300 ms each) on a pool of 3 threads ---");
        ExecutorService pool = Executors.newFixedThreadPool(3);
        long t0 = System.nanoTime();
        for (int i = 1; i <= 8; i++) {
            int id = i;
            pool.submit(() -> {
                log(t0, "task-" + id + " start on " + Thread.currentThread().getName());
                sleep(300);
                log(t0, "task-" + id + " done");
            });
            sleep(5);                                   // keeps the log order readable
        }
        pool.shutdown();
        pool.awaitTermination(10, TimeUnit.SECONDS);

        System.out.println();
        System.out.println("--- Part 2: 2 threads + queue of 2 + 6 tasks (500 ms each) ---");
        ThreadPoolExecutor small = new ThreadPoolExecutor(
                2, 2, 0, TimeUnit.SECONDS,
                new ArrayBlockingQueue<>(2),            // bounded queue: at most 2 tasks may wait
                new ThreadPoolExecutor.AbortPolicy());  // when full -> throw RejectedExecutionException
        for (int i = 1; i <= 6; i++) {
            int id = i;
            try {
                small.submit(() -> sleep(500));
                System.out.println("task-" + id + " accepted  (running=" + small.getActiveCount()
                        + ", queued=" + small.getQueue().size() + ")");
            } catch (RejectedExecutionException e) {
                System.out.println("task-" + id + " REJECTED  (pool is saturated)");
            }
        }
        small.shutdown();
        small.awaitTermination(10, TimeUnit.SECONDS);
    }
}

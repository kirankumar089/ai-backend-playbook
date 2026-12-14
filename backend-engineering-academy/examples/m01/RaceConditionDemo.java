import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.LongAdder;

/**
 * Module 1 / Topic 4 - why shared mutable state is dangerous.
 *
 * 4 threads each increment a shared counter 1,000,000 times. The right answer is 4,000,000.
 * "count++" looks like one step but is three: READ the value, ADD one, WRITE it back.
 * Two threads can read the same value, and one of the two increments is lost.
 */
public class RaceConditionDemo {

    static final int THREADS = 4;
    static final int PER_THREAD = 1_000_000;

    interface Counter {
        void increment();
        long get();
    }

    static class UnsafeCounter implements Counter {
        private int count;
        public void increment() { count++; }
        public long get() { return count; }
    }

    /** volatile guarantees VISIBILITY of writes, not ATOMICITY of read-modify-write. A very common misunderstanding. */
    static class VolatileCounter implements Counter {
        private volatile int count;
        public void increment() { count++; }
        public long get() { return count; }
    }

    static class SynchronizedCounter implements Counter {
        private int count;
        public synchronized void increment() { count++; }
        public synchronized long get() { return count; }
    }

    static class AtomicCounter implements Counter {
        private final AtomicInteger count = new AtomicInteger();
        public void increment() { count.incrementAndGet(); }
        public long get() { return count.get(); }
    }

    static class AdderCounter implements Counter {
        private final LongAdder count = new LongAdder();
        public void increment() { count.increment(); }
        public long get() { return count.sum(); }
    }

    static void run(String name, Counter counter) throws InterruptedException {
        Thread[] threads = new Thread[THREADS];
        long t0 = System.nanoTime();
        for (int i = 0; i < THREADS; i++) {
            threads[i] = new Thread(() -> {
                for (int n = 0; n < PER_THREAD; n++) {
                    counter.increment();
                }
            });
            threads[i].start();
        }
        for (Thread t : threads) {
            t.join();
        }
        double ms = (System.nanoTime() - t0) / 1e6;
        long expected = (long) THREADS * PER_THREAD;
        long actual = counter.get();
        System.out.printf("%-14s expected=%,d  actual=%,10d  lost=%,9d  %7.1f ms%n",
                name, expected, actual, expected - actual, ms);
    }

    public static void main(String[] args) throws Exception {
        run("unsafe", new UnsafeCounter());
        run("volatile", new VolatileCounter());
        run("synchronized", new SynchronizedCounter());
        run("AtomicInteger", new AtomicCounter());
        run("LongAdder", new AdderCounter());
    }
}

import java.lang.management.ManagementFactory;
import java.util.Comparator;

/**
 * Module 1 / Topic 2 - a running Java program is ONE operating-system process containing MANY threads.
 *
 * Prints what Java can see, then sleeps so you can compare with what the OS sees:
 *   macOS : ps -M <pid>
 *   Linux : ps -L -p <pid>      (or: ls /proc/<pid>/task)
 */
public class JvmAnatomyDemo {

    public static void main(String[] args) throws Exception {
        for (int i = 1; i <= 3; i++) {
            Thread worker = new Thread(() -> sleepQuietly(6000), "worker-" + i);
            worker.start();
        }

        System.out.println("PID                : " + ProcessHandle.current().pid());
        System.out.println("CPU cores          : " + Runtime.getRuntime().availableProcessors());
        System.out.println("Max heap           : " + Runtime.getRuntime().maxMemory() / (1024 * 1024) + " MiB");
        System.out.println("Threads (Java view): " + ManagementFactory.getThreadMXBean().getThreadCount());
        Thread.getAllStackTraces().keySet().stream()
                .sorted(Comparator.comparing(Thread::getName))
                .forEach(t -> System.out.printf("  %-20s daemon=%-5s state=%s%n", t.getName(), t.isDaemon(), t.getState()));
        System.out.flush();

        sleepQuietly(6000);
    }

    static void sleepQuietly(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}

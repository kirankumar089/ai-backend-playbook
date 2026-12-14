import java.io.BufferedOutputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;

/**
 * Module 1 / Topic 2 - a system call is a trip into the operating system, and trips are not free.
 *
 * Writes the same 1,000,000 bytes to a file two ways:
 *   - FileOutputStream.write(int)   -> one write() system call PER BYTE
 *   - BufferedOutputStream          -> collects 8 KiB in memory, then one write() system call
 */
public class SyscallCostDemo {

    static final int BYTES = 1_000_000;

    interface IoTask {
        void run() throws IOException;
    }

    static double millis(IoTask task) throws IOException {
        long t0 = System.nanoTime();
        task.run();
        return (System.nanoTime() - t0) / 1e6;
    }

    public static void main(String[] args) throws IOException {
        Path file = Files.createTempFile("syscall-demo", ".bin");
        try {
            double unbuffered = millis(() -> {
                try (OutputStream out = new FileOutputStream(file.toFile())) {
                    for (int i = 0; i < BYTES; i++) {
                        out.write(i);                       // 1 byte -> 1 system call
                    }
                }
            });

            double buffered = millis(() -> {
                try (OutputStream out = new BufferedOutputStream(new FileOutputStream(file.toFile()), 8192)) {
                    for (int i = 0; i < BYTES; i++) {
                        out.write(i);                       // lands in an 8 KiB buffer; ~122 system calls in total
                    }
                }
            });

            System.out.printf("unbuffered (%,d write() calls)  : %8.1f ms%n", BYTES, unbuffered);
            System.out.printf("buffered   (~%d write() calls)      : %8.1f ms%n", BYTES / 8192 + 1, buffered);
            System.out.printf("buffering made it %.0fx faster%n", unbuffered / buffered);
        } finally {
            Files.deleteIfExists(file);
        }
    }
}

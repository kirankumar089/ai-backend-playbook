import java.util.ArrayList;
import java.util.List;

/**
 * Module 1 / Topic 3 - garbage collection in action.
 *
 *   churn : allocates ~3 GiB of short-lived objects inside a 64 MiB heap. Works fine,
 *           because almost everything dies young and the collector reclaims it cheaply.
 *   leak  : keeps a reference to every object it creates. The collector cannot free
 *           what is still reachable, so the heap fills up and the JVM throws OutOfMemoryError.
 *
 * Run with GC logging to watch the collector work:
 *   java -Xmx64m -Xlog:gc GcDemo churn
 *   java -Xmx64m -Xlog:gc -XX:+HeapDumpOnOutOfMemoryError GcDemo leak
 */
public class GcDemo {

    // A static field is a "GC root": everything reachable from here can never be collected.
    static final List<byte[]> LEAKED = new ArrayList<>();

    public static void main(String[] args) {
        String mode = args.length > 0 ? args[0] : "churn";
        switch (mode) {
            case "churn" -> churn();
            case "leak" -> leak();
            default -> throw new IllegalArgumentException("usage: GcDemo churn|leak");
        }
    }

    static void churn() {
        byte[][] liveSet = new byte[64][];              // small live set: 64 x 16 KiB = 1 MiB
        for (int i = 0; i < 200_000; i++) {             // 200,000 x 16 KiB = ~3 GiB allocated in total
            liveSet[i % 64] = new byte[16 * 1024];      // overwriting a slot makes the old array garbage
        }
        System.out.println("churn finished: allocated ~3 GiB in a 64 MiB heap");
    }

    static void leak() {
        int mib = 0;
        try {
            while (true) {
                LEAKED.add(new byte[1024 * 1024]);      // 1 MiB, never released
                mib++;
            }
        } catch (OutOfMemoryError e) {
            LEAKED.clear();                             // free the memory so we can print the report
            System.out.println("OutOfMemoryError after holding " + mib + " MiB -> " + e.getMessage());
        }
    }
}

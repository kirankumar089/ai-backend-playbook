/**
 * Module 1 / Topic 3 - the stack is small, fixed-size memory used for method calls.
 *
 * Recurses until the thread's stack is exhausted, for three different stack sizes.
 * Every method call pushes one "frame" (parameters, local variables, return address).
 */
public class StackDepthDemo {

    static int depth;

    static void recurse() {
        depth++;
        recurse();
    }

    static int overflowDepthWithStackOf(long stackBytes) throws InterruptedException {
        int[] result = new int[1];
        Thread t = new Thread(null, () -> {
            depth = 0;
            try {
                recurse();
            } catch (StackOverflowError e) {
                result[0] = depth;
            }
        }, "stack-test", stackBytes);          // 4th constructor argument = requested stack size
        t.start();
        t.join();
        return result[0];
    }

    public static void main(String[] args) throws Exception {
        for (long kib : new long[] {256, 1024, 8192}) {
            System.out.printf("stack = %5d KiB -> StackOverflowError after ~%,d calls%n",
                    kib, overflowDepthWithStackOf(kib * 1024));
        }
    }
}

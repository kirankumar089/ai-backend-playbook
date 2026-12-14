/**
 * Module 1 / Topic 1 - the same amount of work can run at very different speeds.
 *
 * Adds up every number in a 4096 x 4096 int matrix (64 MiB) twice:
 *   - row by row     -> neighbouring memory addresses, the CPU cache helps
 *   - column by column -> jumps 16 KiB between reads, the CPU cache cannot help
 * Both loops do exactly the same number of additions.
 */
public class CacheLocalityDemo {

    static final int N = 4096;

    static long sumRowMajor(int[][] grid) {
        long sum = 0;
        for (int r = 0; r < N; r++) {
            for (int c = 0; c < N; c++) {
                sum += grid[r][c];
            }
        }
        return sum;
    }

    static long sumColumnMajor(int[][] grid) {
        long sum = 0;
        for (int c = 0; c < N; c++) {
            for (int r = 0; r < N; r++) {
                sum += grid[r][c];
            }
        }
        return sum;
    }

    public static void main(String[] args) {
        int[][] grid = new int[N][N];
        for (int r = 0; r < N; r++) {
            for (int c = 0; c < N; c++) {
                grid[r][c] = (r + c) & 0xFF;
            }
        }

        // Warm-up: let the JIT compiler optimise both methods before we time them.
        for (int i = 0; i < 3; i++) {
            sumRowMajor(grid);
            sumColumnMajor(grid);
        }

        long rowBest = Long.MAX_VALUE;
        long colBest = Long.MAX_VALUE;
        long rowSum = 0;
        long colSum = 0;
        for (int i = 0; i < 5; i++) {
            long t0 = System.nanoTime();
            rowSum = sumRowMajor(grid);
            rowBest = Math.min(rowBest, System.nanoTime() - t0);

            t0 = System.nanoTime();
            colSum = sumColumnMajor(grid);
            colBest = Math.min(colBest, System.nanoTime() - t0);
        }

        System.out.printf("matrix: %d x %d ints (%d MiB)%n", N, N, (long) N * N * 4 / (1024 * 1024));
        System.out.printf("row-major    (sequential): %6.1f ms   sum=%d%n", rowBest / 1e6, rowSum);
        System.out.printf("column-major (strided)   : %6.1f ms   sum=%d%n", colBest / 1e6, colSum);
        System.out.printf("column-major is %.1fx slower for identical work%n", (double) colBest / rowBest);
    }
}

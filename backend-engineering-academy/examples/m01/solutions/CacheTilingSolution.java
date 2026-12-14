/**
 * Module 1 / Topic 1, exercise solution - try the exercise yourself before reading this.
 *
 * Sweeps the matrix size and compares three ways of summing the same grid:
 *   row-major, column-major, and column-major done in 16 x 16 tiles.
 * Tiling keeps the 16 rows it touches in cache while it walks 16 columns, so each fetched
 * cache line is used several times before it is evicted.
 */
public class CacheTilingSolution {

    static final int TILE = 16;

    static long rowMajor(int[][] g, int n) {
        long s = 0;
        for (int r = 0; r < n; r++) for (int c = 0; c < n; c++) s += g[r][c];
        return s;
    }

    static long columnMajor(int[][] g, int n) {
        long s = 0;
        for (int c = 0; c < n; c++) for (int r = 0; r < n; r++) s += g[r][c];
        return s;
    }

    /** n must be a multiple of TILE. */
    static long tiledColumnMajor(int[][] g, int n) {
        long s = 0;
        for (int rb = 0; rb < n; rb += TILE) {
            for (int cb = 0; cb < n; cb += TILE) {
                for (int c = cb; c < cb + TILE; c++) {
                    for (int r = rb; r < rb + TILE; r++) {
                        s += g[r][c];
                    }
                }
            }
        }
        return s;
    }

    interface Sum { long run(); }

    static double bestMillis(Sum sum) {
        double best = Double.MAX_VALUE;
        for (int i = 0; i < 7; i++) {
            long t0 = System.nanoTime();
            sum.run();
            best = Math.min(best, System.nanoTime() - t0);
        }
        return best / 1e6;
    }

    public static void main(String[] args) {
        System.out.printf("%6s %9s %10s %10s %10s %9s%n", "N", "MiB", "row ms", "column ms", "tiled ms", "col/row");
        for (int n : new int[] {256, 512, 1024, 2048, 4096, 8192}) {
            int[][] g = new int[n][n];
            for (int r = 0; r < n; r++) for (int c = 0; c < n; c++) g[r][c] = (r + c) & 0xFF;

            for (int i = 0; i < 3; i++) {                        // warm-up for the JIT compiler
                rowMajor(g, n); columnMajor(g, n); tiledColumnMajor(g, n);
            }
            if (rowMajor(g, n) != columnMajor(g, n) || rowMajor(g, n) != tiledColumnMajor(g, n)) {
                throw new IllegalStateException("the three sums disagree for n=" + n);
            }
            double row = bestMillis(() -> rowMajor(g, n));
            double col = bestMillis(() -> columnMajor(g, n));
            double tiled = bestMillis(() -> tiledColumnMajor(g, n));
            System.out.printf("%6d %9.1f %10.3f %10.3f %10.3f %9.1f%n", n, n * (double) n * 4 / 1048576, row, col, tiled, col / row);
        }
    }
}

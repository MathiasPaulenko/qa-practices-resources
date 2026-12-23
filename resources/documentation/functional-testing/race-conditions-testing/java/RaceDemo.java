import java.util.concurrent.CountDownLatch;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Two experiments that force race-condition interleavings on purpose.
 *
 *   javac *.java
 *   java RaceDemo unsafe
 *   java RaceDemo safe
 *   java RaceDemo csv 10
 *
 * Java 17+. No dependencies.
 */
public class RaceDemo {

    static final int THREADS = 8;
    static final int INCREMENTS_PER_THREAD = 50_000;
    static final int OVERSELL_ROUNDS = 20_000;

    public static void main(String[] args) throws InterruptedException {
        String mode = args.length == 0 ? "unsafe" : args[0];
        switch (mode) {
            case "unsafe" -> printRun("unsafe", runExperiment(false, false));
            case "safe" -> printRun("safe", runExperiment(true, true));
            case "inventory-safe" -> printRun("inventory-safe", runExperiment(false, true));
            case "csv" -> printCsv(args.length > 1 ? Integer.parseInt(args[1]) : 10);
            default -> throw new IllegalArgumentException("Unknown mode: " + mode + " (use unsafe, safe, inventory-safe or csv)");
        }
    }

    static void printRun(String mode, RunResult result) {
        System.out.println("Mode: " + mode);
        System.out.printf("Counter: expected %d, got %d -> %d lost updates%n",
                result.expected(), result.counterActual(), result.lostUpdates());
        System.out.printf("Oversell: %d rounds out of %d sold the same unit twice%n",
                result.oversells(), OVERSELL_ROUNDS);
        if ("safe".equals(mode)) {
            System.out.println("Both invariants held: atomic counter plus atomic inventory.");
        } else if ("inventory-safe".equals(mode)) {
            System.out.println("The inventory invariant held, but the counter still lost updates: fixing one shared variable does not fix another.");
        } else if (result.oversells() == 0) {
            System.out.println("The counter invariant failed; no oversell appeared in this sample. No failure observed is not proof of safety.");
        } else {
            System.out.println("The invariants failed without any exception: wrong state is the only signal.");
        }
    }

    static void printCsv(int runs) throws InterruptedException {
        System.out.println("run,expected,actual,lost_updates,oversells");
        for (int run = 1; run <= runs; run++) {
            RunResult result = runExperiment(false, false);
            System.out.printf("%d,%d,%d,%d,%d%n", run, result.expected(), result.counterActual(), result.lostUpdates(), result.oversells());
        }
    }

    static RunResult runExperiment(boolean safeCounter, boolean safeInventory) throws InterruptedException {
        CounterResult counter = counterExperiment(safeCounter);
        int oversells = oversellExperiment(safeInventory);
        return new RunResult(counter.expected(), counter.actual(), counter.lostUpdates(), oversells);
    }

    /** A counter shared by 8 threads loses updates unless increments are atomic. */
    static CounterResult counterExperiment(boolean safe) throws InterruptedException {
        Counter counter = safe ? new SafeCounter() : new UnsafeCounter();
        CountDownLatch ready = new CountDownLatch(THREADS);
        CountDownLatch gate = new CountDownLatch(1);
        Thread[] workers = new Thread[THREADS];

        for (int i = 0; i < THREADS; i++) {
            workers[i] = new Thread(() -> {
                try {
                    ready.countDown();
                    gate.await();
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                }
                for (int j = 0; j < INCREMENTS_PER_THREAD; j++) {
                    counter.increment();
                    if ((j & 511) == 0) Thread.yield(); // scheduler pressure without timing assertions
                }
            });
            workers[i].start();
        }
        ready.await();
        gate.countDown(); // all threads fire at the same instant
        for (Thread t : workers) t.join();

        long expected = (long) THREADS * INCREMENTS_PER_THREAD;
        return new CounterResult(expected, counter.value(), expected - counter.value());
    }

    /** Two buyers race for the last unit across repeated rounds. */
    static int oversellExperiment(boolean safe) throws InterruptedException {
        int oversells = 0;

        for (int round = 0; round < OVERSELL_ROUNDS; round++) {
            Inventory inventory = safe ? new SafeInventory(1) : new UnsafeInventory(1);
            CountDownLatch ready = new CountDownLatch(2);
            CountDownLatch gate = new CountDownLatch(1);
            CountDownLatch done = new CountDownLatch(2);
            AtomicInteger winners = new AtomicInteger();

            Runnable buyer = () -> {
                try {
                    ready.countDown();
                    gate.await();
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                }
                if (inventory.tryBuy()) winners.incrementAndGet();
                done.countDown();
            };
            new Thread(buyer).start();
            new Thread(buyer).start();
            ready.await();
            gate.countDown();
            done.await();

            if (winners.get() > 1) oversells++;
        }
        return oversells;
    }

    interface Counter {
        void increment();
        long value();
    }

    static class UnsafeCounter implements Counter {
        private int value;
        @Override public void increment() { value++; } // read-modify-write, not atomic
        @Override public long value() { return value; }
    }

    static class SafeCounter implements Counter {
        private final AtomicInteger value = new AtomicInteger();
        @Override public void increment() { value.incrementAndGet(); }
        @Override public long value() { return value.get(); }
    }

    record CounterResult(long expected, long actual, long lostUpdates) { }
    record RunResult(long expected, long counterActual, long lostUpdates, int oversells) { }
}

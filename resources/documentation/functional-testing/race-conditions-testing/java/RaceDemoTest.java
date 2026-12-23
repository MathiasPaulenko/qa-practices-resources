/**
 * Zero-dependency regression checks for the race evidence pack.
 *
 * The unsafe branch is the discrimination case: if someone "fixes"
 * UnsafeCounter or UnsafeInventory accidentally, this test fails because the
 * evidence no longer demonstrates a race. The safe branch proves that the
 * same workload passes when both operations are atomic.
 */
public class RaceDemoTest {

    public static void main(String[] args) throws InterruptedException {
        RaceDemo.RunResult safe = RaceDemo.runExperiment(true, true);
        assertTrue(safe.counterActual() == safe.expected(), "safe counter must preserve every increment");
        assertTrue(safe.oversells() == 0, "safe inventory must not oversell");

        RaceDemo.RunResult unsafe = RaceDemo.runExperiment(false, false);
        assertTrue(unsafe.lostUpdates() > 0, "unsafe counter must expose lost updates");
        assertTrue(unsafe.counterActual() < unsafe.expected(), "unsafe counter must end below the expected value");
        assertTrue(unsafe.oversells() > 0, "unsafe inventory must expose oversell rounds");

        System.out.printf("PASS safe counter=%d/%d oversells=%d; unsafe counter=%d/%d lost=%d oversells=%d%n",
                safe.counterActual(), safe.expected(), safe.oversells(),
                unsafe.counterActual(), unsafe.expected(), unsafe.lostUpdates(), unsafe.oversells());
    }

    private static void assertTrue(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
}

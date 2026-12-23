import java.util.concurrent.atomic.AtomicInteger;

/**
 * Same contract as UnsafeInventory, but check-and-decrement is atomic.
 */
public class SafeInventory implements Inventory {

    private final AtomicInteger stock;

    public SafeInventory(int stock) {
        this.stock = new AtomicInteger(stock);
    }

    @Override
    public boolean tryBuy() {
        while (true) {
            int current = stock.get();
            if (current <= 0) {
                return false;
            }
            if (stock.compareAndSet(current, current - 1)) {
                return true;
            }
        }
    }

    @Override
    public int stock() {
        return stock.get();
    }
}

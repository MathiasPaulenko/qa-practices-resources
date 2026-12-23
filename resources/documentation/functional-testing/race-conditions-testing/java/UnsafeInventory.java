/**
 * Inventory with a check-then-act race: the stock check and the decrement
 * are not atomic, so two buyers can both pass the check for the last unit.
 */
public class UnsafeInventory implements Inventory {

    private int stock;

    public UnsafeInventory(int stock) {
        this.stock = stock;
    }

    @Override
    public boolean tryBuy() {
        if (stock > 0) {
            Thread.yield(); // scheduler hint: widens the check-then-act window for the stress run
            stock--;
            return true;
        }
        return false;
    }

    @Override
    public int stock() {
        return stock;
    }
}

import java.util.*;

class Account {
    private final String id;
    private long balance;

    Account(String id, long balance) {
        this.id = id;
        this.balance = balance;
    }

    String id() { return id; }

    long balance() { return balance; }

    void deposit(long amount) { balance += amount; }

    void withdraw(long amount) {
        if (amount > balance) throw new IllegalStateException("insufficient funds");
        balance -= amount;
    }
}

interface Command {
    void execute();

    void undo();

    String label();
}

abstract class AmountCommand implements Command {
    protected final long amount;

    AmountCommand(long amount) {
        if (amount <= 0) throw new IllegalArgumentException("amount must be positive");
        this.amount = amount;
    }
}

class Deposit extends AmountCommand {
    private final Account a;

    Deposit(Account a, long amount) { super(amount); this.a = a; }

    public void execute() { a.deposit(amount); }

    public void undo() { a.withdraw(amount); }

    public String label() { return "deposit " + amount + " to " + a.id(); }
}

class Withdraw extends AmountCommand {
    private final Account a;

    Withdraw(Account a, long amount) { super(amount); this.a = a; }

    public void execute() { a.withdraw(amount); }

    public void undo() { a.deposit(amount); }

    public String label() { return "withdraw " + amount + " from " + a.id(); }
}

class Transfer extends AmountCommand {
    private final Account from, to;

    Transfer(Account from, Account to, long amount) { super(amount); this.from = from; this.to = to; }

    public void execute() {
        from.withdraw(amount);
        to.deposit(amount);
    }

    public void undo() {
        to.withdraw(amount);
        from.deposit(amount);
    }

    public String label() { return "transfer " + amount + " " + from.id() + "->" + to.id(); }
}

class MacroCommand implements Command {
    private final String label;
    private final List<Command> steps;

    MacroCommand(String label, List<Command> steps) {
        this.label = label;
        this.steps = List.copyOf(steps);
    }

    public void execute() {
        Deque<Command> done = new ArrayDeque<>();
        try {
            for (Command c : steps) {
                c.execute();
                done.push(c);
            }
        } catch (RuntimeException e) {
            while (!done.isEmpty()) done.pop().undo();
            throw e;
        }
    }

    public void undo() {
        for (int i = steps.size() - 1; i >= 0; i--) steps.get(i).undo();
    }

    public String label() { return label; }
}

class CommandHistory {
    private final int capacity;
    private final Deque<Command> undo = new ArrayDeque<>();
    private final Deque<Command> redo = new ArrayDeque<>();

    CommandHistory(int capacity) {
        if (capacity < 1) throw new IllegalArgumentException("capacity must be >= 1");
        this.capacity = capacity;
    }

    private void remember(Command c) {
        undo.push(c);
        while (undo.size() > capacity) undo.removeLast();
    }

    void execute(Command c) {
        c.execute();
        remember(c);
        redo.clear();
    }

    boolean undo() {
        Command c = undo.poll();
        if (c == null) return false;
        c.undo();
        redo.push(c);
        return true;
    }

    boolean redo() {
        Command c = redo.poll();
        if (c == null) return false;
        c.execute();
        remember(c);
        return true;
    }

    List<String> undoLabels() {
        List<String> out = new ArrayList<>();
        for (Command c : undo) out.add(c.label());
        return out;
    }
}

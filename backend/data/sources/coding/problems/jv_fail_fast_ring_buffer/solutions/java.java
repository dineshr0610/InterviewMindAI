import java.util.*;

class RingBuffer<E> implements Iterable<E> {
    private final Object[] items;
    private int head = 0;
    private int size = 0;
    private int modCount = 0;

    RingBuffer(int capacity) {
        if (capacity < 1) throw new IllegalArgumentException("capacity must be >= 1");
        items = new Object[capacity];
    }

    private int slot(int i) { return (head + i) % items.length; }

    void add(E e) {
        if (size == items.length) {
            items[head] = null;
            head = (head + 1) % items.length;
            size--;
        }
        items[slot(size)] = e;
        size++;
        modCount++;
    }

    @SuppressWarnings("unchecked")
    E removeOldest() {
        if (size == 0) throw new NoSuchElementException();
        E e = (E) items[head];
        items[head] = null;
        head = (head + 1) % items.length;
        size--;
        modCount++;
        return e;
    }

    @SuppressWarnings("unchecked")
    E get(int i) {
        if (i < 0 || i >= size) throw new IndexOutOfBoundsException("index " + i);
        return (E) items[slot(i)];
    }

    int size() { return size; }

    private void removeAt(int i) {
        for (int k = i; k < size - 1; k++) items[slot(k)] = items[slot(k + 1)];
        items[slot(size - 1)] = null;
        size--;
        modCount++;
    }

    @Override
    public Iterator<E> iterator() {
        return new Iterator<E>() {
            private int cursor = 0;
            private int lastReturned = -1;
            private int expected = modCount;

            @Override
            public boolean hasNext() { return cursor < size; }

            @Override
            public E next() {
                if (expected != modCount) throw new ConcurrentModificationException();
                if (cursor >= size) throw new NoSuchElementException();
                E e = get(cursor);
                lastReturned = cursor++;
                return e;
            }

            @Override
            public void remove() {
                if (lastReturned < 0) throw new IllegalStateException();
                if (expected != modCount) throw new ConcurrentModificationException();
                removeAt(lastReturned);
                cursor = lastReturned;
                lastReturned = -1;
                expected = modCount;
            }
        };
    }
}

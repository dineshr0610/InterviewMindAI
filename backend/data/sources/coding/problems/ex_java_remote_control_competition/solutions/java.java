import java.util.*;

interface RemoteControlCar {
    void drive();

    int getDistanceTravelled();
}

class ProductionRemoteControlCar implements RemoteControlCar, Comparable<ProductionRemoteControlCar> {
    private int distance;
    private int victories;

    public void drive() {
        distance += 10;
    }

    public int getDistanceTravelled() {
        return distance;
    }

    public int getNumberOfVictories() {
        return victories;
    }

    public void setNumberOfVictories(int numberOfVictories) {
        victories = numberOfVictories;
    }

    @Override
    public int compareTo(ProductionRemoteControlCar other) {
        return Integer.compare(victories, other.victories);
    }
}

class ExperimentalRemoteControlCar implements RemoteControlCar {
    private int distance;

    public void drive() {
        distance += 20;
    }

    public int getDistanceTravelled() {
        return distance;
    }
}

class TestTrack {
    static void race(RemoteControlCar car) {
        car.drive();
    }

    static List<ProductionRemoteControlCar> getRankedCars(List<ProductionRemoteControlCar> cars) {
        List<ProductionRemoteControlCar> ranked = new ArrayList<>(cars);
        ranked.sort(Comparator.reverseOrder());
        return ranked;
    }
}

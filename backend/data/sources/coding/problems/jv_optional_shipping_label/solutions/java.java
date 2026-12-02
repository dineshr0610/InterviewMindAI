import java.util.*;

record City(String name, String countryCode) {}

record Address(String street, City city) {}

record User(String id, Address address) {}

interface UserDirectory {
    Optional<User> find(String id);
}

class ShippingLabels {
    private final UserDirectory directory;

    ShippingLabels(UserDirectory directory) {
        this.directory = directory;
    }

    private Optional<City> city(String userId) {
        return directory.find(userId).map(User::address).map(Address::city);
    }

    Optional<String> cityName(String userId) {
        return city(userId).map(City::name).map(String::trim).filter(s -> !s.isEmpty());
    }

    private Optional<String> country(String userId) {
        return city(userId).map(City::countryCode).map(String::trim).filter(s -> !s.isEmpty())
                .map(s -> s.toUpperCase(Locale.ROOT));
    }

    String label(String userId) {
        if (directory.find(userId).isEmpty()) return "UNKNOWN USER";
        return cityName(userId)
                .map(n -> n.toUpperCase(Locale.ROOT) + country(userId).map(c -> ", " + c).orElse(""))
                .orElse("NO CITY");
    }

    String countryOr(String userId, String fallback) {
        return country(userId).orElse(fallback);
    }

    Optional<String> firstWithCity(List<String> userIds) {
        return userIds.stream().flatMap(id -> cityName(id).map(c -> id).stream()).findFirst();
    }
}

def generate_seat_letters(number):
    for i in range(number):
        yield "ABCD"[i % 4]


def generate_seats(number):
    letters = generate_seat_letters(number)
    for i in range(number):
        row = i // 4 + 1
        if row >= 13:
            row += 1
        yield f"{row}{next(letters)}"


def assign_seats(passengers):
    return dict(zip(passengers, generate_seats(len(passengers))))


def generate_codes(seat_numbers, flight_id):
    for seat in seat_numbers:
        yield f"{seat}{flight_id}".ljust(12, "0")[:12]

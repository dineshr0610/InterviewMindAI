import math
from abc import ABC, abstractmethod


class Shape(ABC):
    @abstractmethod
    def area(self):
        ...

    @abstractmethod
    def perimeter(self):
        ...

    @abstractmethod
    def scaled(self, factor):
        ...

    def describe(self):
        return f"{type(self).__name__}(area={self.area():.2f}, perimeter={self.perimeter():.2f})"

    def __lt__(self, other):
        if not isinstance(other, Shape):
            return NotImplemented
        return self.area() < other.area()


def _positive(*values):
    for v in values:
        if not isinstance(v, (int, float)) or v <= 0:
            raise ValueError("dimensions must be positive")


class Circle(Shape):
    sides = 0

    def __init__(self, radius):
        _positive(radius)
        self.radius = radius

    def area(self):
        return math.pi * self.radius ** 2

    def perimeter(self):
        return 2 * math.pi * self.radius

    def scaled(self, factor):
        _positive(factor)
        return Circle(self.radius * factor)


class Rectangle(Shape):
    sides = 4

    def __init__(self, width, height):
        _positive(width, height)
        self.width, self.height = width, height

    def area(self):
        return self.width * self.height

    def perimeter(self):
        return 2 * (self.width + self.height)

    def scaled(self, factor):
        _positive(factor)
        return Rectangle(self.width * factor, self.height * factor)


class Square(Rectangle):
    def __init__(self, side):
        super().__init__(side, side)

    def scaled(self, factor):
        _positive(factor)
        return Square(self.width * factor)

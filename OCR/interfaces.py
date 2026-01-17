from abc import ABC, abstractmethod



# Define the interface
class Shape(ABC):
    """Interface for shapes"""

    @abstractmethod
    def area(self) -> float:
        """Calculate the area of the shape"""
        pass

    @abstractmethod
    def perimeter(self) -> float:
        """Calculate the perimeter of the shape"""
        pass

    @abstractmethod
    def describe(self) -> str:
        """Return a description of the shape"""
        pass


# Implement the interface with concrete classes
class Circle(Shape):
    def __init__(self, radius: float):
        self.radius = radius

    def area(self) -> float:
        return 3.14159 * self.radius ** 2

    def perimeter(self) -> float:
        return 2 * 3.14159 * self.radius

    def describe(self) -> str:
        return f"Circle with radius {self.radius}"

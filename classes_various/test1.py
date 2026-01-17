"""
Simple example demonstrating two classes that comply with the same interface
"""

from abc import ABC, abstractmethod
from typing import List


# ============================================================================
# INTERFACE (Abstract Base Class)
# ============================================================================

class AnimalInterface(ABC):
    """Interface that defines what methods all animals must have"""

    @abstractmethod
    def speak(self) -> str:
        """Return the sound the animal makes"""
        pass

    @abstractmethod
    def move(self) -> str:
        """Return how the animal moves"""
        pass

    @abstractmethod
    def get_info(self) -> dict:
        """Return information about the animal"""
        pass


# ============================================================================
# CONCRETE CLASSES (Implementations)
# ============================================================================

class Dog(AnimalInterface):
    """Dog class implementing AnimalInterface"""

    def __init__(self, name: str, breed: str):
        self.name, self.breed = name, breed

    def speak(self) -> str:
        return "Woof! Woof!"

    def move(self) -> str:
        return "runs on four legs"

    def get_info(self) -> dict:
        return {
            "type": "Dog",
            "name": self.name,
            "breed": self.breed
        }


class Cat(AnimalInterface):
    """Cat class implementing AnimalInterface"""

    def __init__(self, name: str, color: str):
        self.name, self.color = name, color

    def speak(self) -> str:
        return "Meow!"

    def move(self) -> str:
        return "walks gracefully"

    def get_info(self) -> dict:
        return {
            "type": "Cat",
            "name": self.name,
            "color": self.color
        }


# ============================================================================
# FACTORY CLASS (Creates instances of animals)
# ============================================================================

class AnimalFactory:
    """Factory class to create animal instances"""

    @staticmethod
    def create_animal(animal_type: str, **kwargs) -> AnimalInterface:
        """
        Create an animal based on the type

        Args:
            animal_type: Type of animal to create ("dog" or "cat")
            **kwargs: Arguments specific to each animal type
                - For Dog: name, breed
                - For Cat: name, color

        Returns:
            AnimalInterface: Instance of the requested animal

        Raises:
            ValueError: If animal_type is not recognized
        """
        animal_type = animal_type.lower()

        if animal_type == "dog":
            return Dog(kwargs.get("name", "Unknown"), kwargs.get("breed", "Mixed"))

        elif animal_type == "cat":
            return Cat(kwargs.get("name", "Unknown"), kwargs.get("color", "Gray"))

        raise ValueError(f"Unknown animal type")


# ============================================================================
# DEMONSTRATION - Using both classes through the same interface
# ============================================================================

def interact_with_animal(animal: AnimalInterface):
    """
    This function works with ANY animal that implements AnimalInterface
    This demonstrates polymorphism - treating different objects the same way
    """
    print(f"{animal.speak()} - {animal.move()} - {animal.get_info()}")


def main():
    """Main demonstration"""
    dog = AnimalFactory.create_animal("dog", name="Buddy", breed="Golden Retriever")
    cat = AnimalFactory.create_animal("cat", name="Whiskers", color="Orange")
    for animal in [dog, cat]:
        interact_with_animal(animal)


if __name__ == "__main__":
    main()


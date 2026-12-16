"""Commonly defined colors"""
from typing import TypeAlias

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
ORANGE = (255, 140, 0)
GOLDEN = (255, 150, 0)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)
CYAN = (0, 255, 255)
BLUE = (0, 0, 255)
INDIGO = (75, 0, 130)
VIOLET = (148, 0, 211)
PURPLE = (180, 0, 255)
MAGENTA = (255, 0, 255)


# Rainbow colors in order of the spectrum (Red, Orange, Yellow, Green, Blue, Indigo, Violet)
ROYGBIV = [RED, ORANGE, YELLOW, GREEN, BLUE, INDIGO, VIOLET]

# Defines what colors things like Pixelbuf takes
# Note this is _effectively_ the same as the Adafruit `ColorUnion`
PixelColor: TypeAlias = int | tuple[int, int, int] | tuple[int, int, int, int]

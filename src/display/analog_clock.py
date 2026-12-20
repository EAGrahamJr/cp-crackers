import math
import time

import displayio
from adafruit_display_shapes.circle import Circle
from adafruit_display_shapes.line import Line


class Clock:
    """A clock drawn within a diameter-sized area at the group's x/y position."""

    def __init__(self, radius: int = 16, x: int = 0, y: int = 0, color: int = 0xFFFFFF):
        self._center = radius

        self._tick = radius / 8
        self._hl = radius / 2
        self._ml = radius - 2 * self._tick

        # Create a group to hold clock elements
        clock_group = displayio.Group(x=x, y=y)

        # Draw the clock face (circle)
        self._color = color

        clock_face = Circle(radius, radius, radius - 1, outline=self._color)
        clock_group.append(clock_face)

        # Draw tick marks (every 5 minutes)
        for minute in range(0, 60, 5):
            angle = (minute / 60) * 2 * 3.14159
            x1 = radius + int(self._ml * math.cos(angle))
            y1 = radius + int(self._ml * math.sin(angle))
            x2 = radius + int((radius - self._tick) * math.cos(angle))
            y2 = radius + int((radius - self._tick) * math.sin(angle))
            tick_mark = Line(x1, y1, x2, y2, color=self._color)
            clock_group.append(tick_mark)

        self._group = clock_group
        self._hour_hand = None
        self._last_hour = -1
        self._minute_hand = None
        self._last_minute = -1

    def get_group(self):
        return self._group

    def update(self):
        current_time = time.localtime()
        hour = current_time.tm_hour
        minute = current_time.tm_min
        group = self._group

        # Draw hour hand if needed
        if hour != self._last_hour:
            self._last_hour = hour
            if self._hour_hand is not None:
                self._group.remove(self._hour_hand)
                self._hour_hand = None

            hour_angle = (hour % 12 + minute / 60) * 30
            hour_x = int(self._hl * math.cos(math.radians(hour_angle - 90)))
            hour_y = int(self._hl * math.sin(math.radians(hour_angle - 90)))
            self._hour_hand = Line(
                self._center,
                self._center,
                self._center + hour_x,
                self._center + hour_y,
                color=self._color,
            )
            group.append(self._hour_hand)


        # Draw minute hand if needed
        if minute != self._last_minute:
            self._last_minute = minute
            if self._minute_hand is not None:
                group.remove(self._minute_hand)
                self._minute_hand = None


            minute_angle = minute * 6
            minute_x = int(self._ml * math.cos(math.radians(minute_angle - 90)))
            minute_y = int(self._ml * math.sin(math.radians(minute_angle - 90)))
            self._minute_hand = Line(
                self._center,
                self._center,
                self._center + minute_x,
                self._center + minute_y,
                color=self._color,
            )
            group.append(self._minute_hand)

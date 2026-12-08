"""
@file ledBlink.py
@brief Blinks an LED connected to BCM GPIO 23 using the gpiozero library.
@details Circuit: BCM GPIO 23 (physical pin 16) -> resistor -> LED -> GND.
         Run: python3 ledBlink.py
@author Treyton
@date 2026-12-06
"""

from gpiozero import LED
from time import sleep


try:
    # Context manager (`with`) automatically releases/cleans up the GPIO pin on exit
    with LED(23) as led:  # BCM GPIO 23 (physical pin 16)
        # Blink the LED 5 times (1s on, 1s off)
        for r in range(5):
            led.on()   # Drive high (LED on)
            sleep(1)
            led.off()  # Drive low (LED off)
            sleep(1)
except KeyboardInterrupt:
    # Gracefully handle Ctrl+C without printing a traceback
    print("Program interrupted")



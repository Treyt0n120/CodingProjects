"""
@file ledButtonToggle.py
@brief Toggles two LEDs (BCM GPIO 23 & 24) using a button (BCM GPIO 5).
@details Uses gpiozero's LED and Button classes with software debouncing.
         Run: python3 ledButtonToggle.py
@author Treyton
@date 2026-12-08
"""

from gpiozero import LED, Button
from time import sleep

run = True
try:
    # Context manager (`with`) automatically releases all GPIO pins on exit.
    # pull_up=False configures GPIO 5 as active-high (outputs HIGH when pressed).
    with LED(23) as led, LED(24) as led2, Button(5, pull_up=False) as button:
        while (run == True):
            sleep(0.1) # Small polling delay to reduce CPU usage
            if button.is_pressed:
                print("Button pressed")
                led.toggle()  # Flip LED 1 state (ON <-> OFF)
                led2.toggle() # Flip LED 2 state (ON <-> OFF)
                sleep(0.5)    # Debounce delay to avoid multiple toggles from a single press
except KeyboardInterrupt:
    # Gracefully handle Ctrl+C without printing a traceback
    print("Program interrupted")
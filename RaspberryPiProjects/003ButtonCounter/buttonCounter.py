"""
@file buttonCounter.py
@brief Counts button presses (BCM GPIO 5) and displays the count on a 4-digit 7-segment display.
@details Uses gpiozero with time-division multiplexing (3ms per digit) and edge-detected button input.
         Run: python3 buttonCounter.py
@author Treyton
@date 2026-12-10


@pinInfo 
    pin 1 - left lower
    pin 2 - center bottom
    pin 3 - dot
    pin 4 - right lower
    pin 5 - center middle
    pin 6 - DIGIT - Outer Right
    pin 7 - Right upper
    pin 8 - DIGIT - Center Right
    pin 9 - DIGIT - Center Left
    pin 10 - left upper
    pin 11 - center upper
    pin 12 - DIGIT - Outer Left
"""

from gpiozero import LED, Button
from time import sleep, monotonic

# Constants
DIGITAL_INTERVAL = 0.003 # 3ms per digit (~83Hz full 4-digit refresh rate)
BUTTON_PIN = 5
# Digit order left-to-right: [D1, D2, D3, D4] -> Display pins [12, 9, 8, 6]
DIGIT_PINS = [20, 21, 22, 26]           

# Common-anode display: active_high=False means led.on() drives pin LOW to light segment
# Segment order: [a, b, c, d, e, f, g] -> Display pins [11, 7, 4, 2, 1, 10, 5]
SEGMENT_PINS = [6, 12, 13, 16, 17, 18, 19]

# Segment bitmasks for digits 0-9 in [a, b, c, d, e, f, g] order (1 = ON, 0 = OFF)
DIGIT_PATTERNS = {
    0: [1, 1, 1, 1, 1, 1, 0],  
    1: [0, 1, 1, 0, 0, 0, 0],  
    2: [1, 1, 0, 1, 1, 0, 1],  
    3: [1, 1, 1, 1, 0, 0, 1],  
    4: [0, 1, 1, 0, 0, 1, 1],  
    5: [1, 0, 1, 1, 0, 1, 1],  
    6: [1, 0, 1, 1, 1, 1, 1],  
    7: [1, 1, 1, 0, 0, 0, 0], 
    8: [1, 1, 1, 1, 1, 1, 1],  
    9: [1, 1, 1, 1, 0, 1, 1],  
}




def extractDigits(countVal):
    """Clamp countVal to 0-9999 and return [thousands, hundreds, tens, ones]."""
    clampedValue = max(0, min(countVal, 9999))
    return [clampedValue // 1000 % 10, clampedValue // 100 % 10, clampedValue // 10 % 10, clampedValue % 10]

def main():
    pressCount = 0
    isPressed = False
    activeDigitIndex = 0
    lastDigitSwitch = monotonic()

    # Common-anode segments sink current (active_high=False); digit anodes source power (active_high=True)
    segmentLeds = [LED(pin, active_high=False) for pin in SEGMENT_PINS]
    digitLeds = [LED(pin, active_high=True) for pin in DIGIT_PINS]

    try:
        # Context manager (`with`) automatically releases the button pin on exit.
        # pull_up=False configures GPIO 5 as active-high; bounce_time=0.02s (20ms) debounces hardware noise.
        with Button(BUTTON_PIN, pull_up=False, bounce_time=0.02) as button:
            while (True):
                # Edge detection: increment only on the rising edge (not-pressed -> pressed)
                if button.is_pressed and not isPressed:
                    isPressed = True
                    pressCount += 1
                elif not button.is_pressed and isPressed:
                    isPressed = False
                
                # Non-blocking multiplexing timer: switch to the next digit every DIGITAL_INTERVAL
                currentTime = monotonic()
                if currentTime - lastDigitSwitch >= DIGITAL_INTERVAL:
                    lastDigitSwitch = currentTime

                    # Turn all digits off before changing segments to prevent ghosting
                    for digitLed in digitLeds:
                        digitLed.off()

                    digits = extractDigits(pressCount)
                    pattern = DIGIT_PATTERNS[digits[activeDigitIndex]]

                    for segLed, bitState in zip(segmentLeds, pattern):
                        if bitState:
                            segLed.on()
                        else:
                            segLed.off()

                    # Enable only the current digit, then advance to the next (0 -> 1 -> 2 -> 3 -> 0)
                    digitLeds[activeDigitIndex].on()
                    activeDigitIndex = (activeDigitIndex + 1) % len(digitLeds)

                sleep(0.0005) # Small polling delay to reduce CPU usage
    except KeyboardInterrupt:
        # Gracefully handle Ctrl+C without printing a traceback
        print("Program interrupted")

if __name__ == "__main__":
    main()
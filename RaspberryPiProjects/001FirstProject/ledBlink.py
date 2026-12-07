from gpiozero import LED
from time import sleep


try:
    with LED(23) as led:
        for r in range(5):
            led.on()
            sleep(1)
            led.off()
            sleep(1)
except KeyboardInterrupt:
    print("Program interrupted")



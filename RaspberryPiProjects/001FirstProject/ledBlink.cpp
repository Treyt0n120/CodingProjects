/**
 * @file ledBlink.cpp
 * @brief Blinks an LED connected to BCM GPIO 23 using the Linux GPIO v2 API.
 * @details Circuit: BCM GPIO 23 (physical pin 16) -> resistor -> LED -> GND.
 *          Compile: g++ -std=c++17 ledBlink.cpp -o ledBlink
 * @author Treyton
 * @date 2026-12-06
 */

#include <linux/gpio.h>
#include <chrono>
#include <thread>
#include <iostream>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <cstdio>

// RAII wrapper for a Linux GPIO character device (/dev/gpiochipN)
struct gpioChip {
    int chipFD = -1;
    gpioChip(const char* chipPath) {
        chipFD = open(chipPath, O_RDWR); // O_RDWR required for ioctl line requests
        if (chipFD < 0) {
            std::cerr << "Failed to open GPIO chip: " << chipPath << std::endl;
        }
    }

    ~gpioChip() {
        if (chipFD >= 0) {
            close(chipFD);
            // Reset to -1 (invalid FD) to prevent accidental reuse or double-close
            this->chipFD = -1;
        }
    }

    // Disable copying to prevent double-closing the file descriptor
    gpioChip(const gpioChip&) = delete;
    gpioChip& operator=(const gpioChip&) = delete;
};

// RAII wrapper for a requested GPIO line using the Linux GPIO v2 API
struct gpioLine{
    int lineFD = -1;
    gpioLine(int chipFD, __u32 lineOffset, const char* consumerLabel) {
        struct gpio_v2_line_request lineRequest{};
        lineRequest.offsets[0] = lineOffset;
        lineRequest.num_lines = 1;
        lineRequest.config.flags = GPIO_V2_LINE_FLAG_OUTPUT;
        // Consumer label helps identify which process owns the pin (visible via `gpioinfo`)
        std::snprintf(lineRequest.consumer, sizeof(lineRequest.consumer), "%s", consumerLabel);

        // ioctl() passes lineRequest to the kernel, which validates the pin, configures it
        // as an output, and populates lineRequest.fd with a new FD for this specific line.
        if (ioctl(chipFD, GPIO_V2_GET_LINE_IOCTL, &lineRequest) < 0) {
            std::cerr << "Failed to request GPIO line." << std::endl;
            return;
        }
        lineFD = lineRequest.fd;
    }

    ~gpioLine() {
        if (lineFD >= 0) {
            close(lineFD);
            // Reset to -1 (invalid FD) to prevent accidental reuse or double-close
            lineFD = -1;
        }
    }

    // Disable copying to prevent double-closing the line file descriptor
    gpioLine(const gpioLine&) = delete;
    gpioLine& operator=(const gpioLine&) = delete;
};

int main() {
    gpioChip chip("/dev/gpiochip0"); // Main GPIO controller on Raspberry Pi
    if (chip.chipFD < 0) {
        return 1;
    }
    else {
        std::cout << "GPIO chip opened successfully." << std::endl;
    }

    gpioLine ledLine(chip.chipFD, 23, "ledBlink"); // BCM GPIO 23 (physical pin 16)
    if (ledLine.lineFD < 0) {
        return 1;
    }
    else {
        std::cout << "GPIO line requested successfully." << std::endl;
    }

    struct gpio_v2_line_values lineValues{};
    // Linux GPIO v2 supports updating up to 64 lines in one ioctl call via 64-bit bitmasks.
    // `mask` selects which indices in offsets[] to update (bit 0 = offsets[0]),
    // and `bits` sets the high (1) or low (0) state for those selected lines.
    lineValues.mask = 1ULL;
    lineValues.bits = 1ULL;
    std::chrono::milliseconds duration(1000);
    // Blink the LED 5 times (1s on, 1s off)
    for (int i = 0; i < 5; ++i){
        lineValues.bits = 1ULL; // Drive high (LED on)
        ioctl(ledLine.lineFD, GPIO_V2_LINE_SET_VALUES_IOCTL, &lineValues);
        std::this_thread::sleep_for(duration);
        lineValues.bits = 0ULL; // Drive low (LED off)
        ioctl(ledLine.lineFD, GPIO_V2_LINE_SET_VALUES_IOCTL, &lineValues);
        std::this_thread::sleep_for(duration);
    }

    return 0;
};
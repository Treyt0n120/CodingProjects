/**
 * @file ledButtonToggle.cpp
 * @brief Toggles an LED on BCM GPIO 23 using a capacitive touch button on BCM GPIO 5.
 * @details Uses the Linux GPIO v2 API with software debouncing and graceful SIGINT shutdown.
 *          Compile: g++ -std=c++17 ledButtonToggle.cpp -o ledButtonToggle
 * @author Treyton
 * @date 2026-12-07
 */

#include <linux/gpio.h>
#include <chrono>
#include <thread>
#include <iostream>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <cstdio>
#include <csignal>

// Signal-safe flag: `volatile` prevents compiler caching, `sig_atomic_t` guarantees atomic access
volatile std::sig_atomic_t keepRunning = 1;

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
    gpioLine(int chipFD, __u32 lineOffset, const char* consumerLabel, __u64 flags) {
        struct gpio_v2_line_request lineRequest{};
        lineRequest.offsets[0] = lineOffset;
        lineRequest.num_lines = 1;
        lineRequest.config.flags = flags; // e.g. GPIO_V2_LINE_FLAG_OUTPUT or INPUT
        // Consumer label helps identify which process owns the pin (visible via `gpioinfo`)
        std::snprintf(lineRequest.consumer, sizeof(lineRequest.consumer), "%s", consumerLabel);

        // ioctl() passes lineRequest to the kernel, which validates the pin, applies flags,
        // and populates lineRequest.fd with a new FD for this specific line.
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

// SIGINT (Ctrl+C) handler: sets keepRunning to 0 so the main loop exits cleanly
void handleSigint(int signal) {
    (void)signal; // Suppress unused parameter warning
    keepRunning = 0;
}

int main() {
    gpioChip chip("/dev/gpiochip0"); // Main GPIO controller on Raspberry Pi
    if (chip.chipFD < 0) {
        return 1;
    }
    else {
        std::cout << "GPIO chip opened successfully." << std::endl;
    }

    gpioLine ledLine(chip.chipFD, 23, "ledBlink", GPIO_V2_LINE_FLAG_OUTPUT); // BCM GPIO 23 (output)
    if (ledLine.lineFD < 0) {
        return 1;
    }
    else {
        std::cout << "GPIO line requested successfully." << std::endl;
    }

    gpioLine cdc1Line(chip.chipFD, 5, "cdc1Input", GPIO_V2_LINE_FLAG_INPUT); // BCM GPIO 5 (capacitive touch input)
    if (cdc1Line.lineFD < 0) {
        return 1;
    }
    else {
        std::cout << "GPIO line requested successfully." << std::endl;
    }


    struct gpio_v2_line_values lineValues{};
    struct gpio_v2_line_values inputValues{};
    // Linux GPIO v2 uses 64-bit bitmasks: `mask` selects which indices in offsets[] to
    // read/write (bit 0 = offsets[0]), and `bits` holds the high (1) or low (0) state.
    lineValues.mask = 1ULL;
    lineValues.bits = 0ULL;
    inputValues.mask = 1ULL;
    bool stateSwitch = false;
    int stateCounter = 0;    // Counts consecutive HIGH reads to filter noise
    int debounceCounter = 0; // Cooldown ticks after a toggle to prevent rapid re-triggering
    std::signal(SIGINT, handleSigint); // Register Ctrl+C handler for graceful shutdown

    while (keepRunning) {
        stateSwitch = false; // Reset stateSwitch at the beginning of each loop iteration
        if (debounceCounter > 0) {
            debounceCounter--;
        }
        // Poll the input line state from the kernel
        if (ioctl(cdc1Line.lineFD, GPIO_V2_LINE_GET_VALUES_IOCTL, &inputValues) < 0) {
            std::cerr << "Failed to get GPIO input values." << std::endl;
            return 1;
        }
        else {
            if ((inputValues.bits & 1ULL) != 0ULL) {
                stateCounter++; 
            }
            else { 
                stateCounter = 0; 
            }
        }
        
        if (stateCounter >= 5 && debounceCounter == 0) { // If the button is held for 5 consecutive reads (~250ms)
            stateSwitch = true;
        }

        if (stateSwitch) {
            if(lineValues.bits == 0ULL) {
                lineValues.bits = 1ULL; // Drive high (LED on)
                stateCounter = 0;
                debounceCounter = 50; // Set debounce counter to ignore further input for a short period
                std::cout << "debounce counter set to 50" << std::endl;
            }
            else {
                lineValues.bits = 0ULL; // Drive low (LED off)
                stateCounter = 0;
                debounceCounter = 50; // Set debounce counter to ignore further input for a short period
                std::cout << "debounce counter set to 50" << std::endl;
            }
        }

        // Apply the current LED state to the output line
        if (ioctl(ledLine.lineFD, GPIO_V2_LINE_SET_VALUES_IOCTL, &lineValues) < 0) {
            std::cerr << "Failed to set GPIO output values." << std::endl;
            return 1;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(50));
        // next lines are to test cdc1Input state for debugging purposes
        //std::printf("State of GPIO 23 (ledLine): %s\n", (lineValues.bits == 1ULL) ? "HIGH" : "LOW");
        //std::printf("State of GPIO 5 (cdc1Input): %s\n", (inputValues.bits & 1ULL) ? "HIGH" : "LOW");
        //std::cout << "State counter: " << stateCounter << std::endl;
        //std::cout << "Debounce counter: " << debounceCounter << std::endl;

    }

    std::cout << "\nSIGINT received. Exiting program..." << std::endl;
    lineValues.bits = 0ULL; // Drive low (LED off) before exiting
    if (ioctl(ledLine.lineFD, GPIO_V2_LINE_SET_VALUES_IOCTL, &lineValues) < 0) {
        std::cerr << "Failed to set GPIO output values on exit." << std::endl;
        return 1;
    }
    else {
        std::cout << "LED turned off on exit." << std::endl;
    }

    return 0;
};
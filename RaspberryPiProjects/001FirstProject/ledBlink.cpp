#include <linux/gpio.h>
#include <chrono>
#include <thread>
#include <iostream>
#include <fcntl.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <cstdio>

struct gpioChip {
    int chipFD = -1;
    gpioChip(const char* chipPath) {
        chipFD = open(chipPath, O_RDWR);
        if (chipFD < 0) {
            std::cerr << "Failed to open GPIO chip: " << chipPath << std::endl;
        }
    }

    ~gpioChip() {
        if (chipFD >= 0) {
            close(chipFD);
            this->chipFD = -1;
        }
    }

    gpioChip(const gpioChip&) = delete;
    gpioChip& operator=(const gpioChip&) = delete;
};

struct gpioLine{
    int lineFD = -1;
    gpioLine(int chipFD, __u32 lineOffset, const char* consumerLabel) {
        struct gpio_v2_line_request lineRequest{};
        lineRequest.offsets[0] = lineOffset;
        lineRequest.num_lines = 1;
        lineRequest.config.flags = GPIO_V2_LINE_FLAG_OUTPUT;
        std::snprintf(lineRequest.consumer, sizeof(lineRequest.consumer), "%s", consumerLabel);

        if (ioctl(chipFD, GPIO_V2_GET_LINE_IOCTL, &lineRequest) < 0) {
            std::cerr << "Failed to request GPIO line." << std::endl;
            return;
        }
        lineFD = lineRequest.fd;
    }

    ~gpioLine() {
        if (lineFD >= 0) {
            close(lineFD);
            lineFD = -1;
        }
    }

    gpioLine(const gpioLine&) = delete;
    gpioLine& operator=(const gpioLine&) = delete;
};

int main() {
    gpioChip chip("/dev/gpiochip0");
    if (chip.chipFD < 0) {
        return 1;
    }
    else {
        std::cout << "GPIO chip opened successfully." << std::endl;
    }

    gpioLine ledLine(chip.chipFD, 23, "ledBlink");
    if (ledLine.lineFD < 0) {
        return 1;
    }
    else {
        std::cout << "GPIO line requested successfully." << std::endl;
    }

    struct gpio_v2_line_values lineValues{};
    lineValues.mask = 1ULL; // Set the mask to indicate which lines to modify 
    lineValues.bits = 1ULL;
    std::chrono::milliseconds duration(1000);
    for (int i = 0; i < 5; ++i){
        lineValues.bits = 1ULL;
        ioctl(ledLine.lineFD, GPIO_V2_LINE_SET_VALUES_IOCTL, &lineValues);
        std::this_thread::sleep_for(duration);
        lineValues.bits = 0ULL;
        ioctl(ledLine.lineFD, GPIO_V2_LINE_SET_VALUES_IOCTL, &lineValues);
        std::this_thread::sleep_for(duration);
    }

    return 0;
};
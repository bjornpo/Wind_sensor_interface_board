/*
 * Power modes and pin states per mode (docs/firmware.md, chapters 1, 3 and 8).
 */
#ifndef POWER_H
#define POWER_H

#include <stdbool.h>

/* Call once after the CubeMX init functions. */
void power_init(void);

/* VIN_DET (PA0) level: true when the logger supplies VIN. */
bool power_vin_present(void);

/* VIN present: VIO_COMM on, UART pins to AF, HSI16 on, USART2 and LPUART1 on. */
void power_comm_enable(void);

/* VIN gone: UARTs off, HSI16 off, UART pins analog, VIO_COMM and SDI12_OE low. */
void power_comm_disable(void);

/* Wait for the next interrupt: Sleep while comm is on (variant A), else Stop.
 * Call with interrupts disabled (PRIMASK set). WFI still wakes on a pending
 * interrupt, and the handler runs when the caller enables interrupts again. */
void power_wait(bool comm_on);

#endif /* POWER_H */

/*
 * Application entry and interrupt hooks. main.c calls app_run() after the CubeMX
 * init functions; stm32l0xx_it.c calls the *_isr() hooks from its USER CODE blocks.
 */
#ifndef APP_H
#define APP_H

/* Never returns. */
void app_run(void);

/* RTC wake-up timer, every 0.25 s (RTC_IRQn, priority 0). */
void app_rtc_wakeup_isr(void);

/* VIN_DET edge on PA0 (EXTI0_1_IRQn). The EXTI flag is already cleared by the caller. */
void app_vin_isr(void);

#endif /* APP_H */

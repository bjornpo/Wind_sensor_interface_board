/*
 * Main loop (docs/firmware.md, chapters 4, 8 and 10).
 *
 * Trinn 1: RTC tick every 0.25 s, Stop between ticks, pin states with and
 * without VIN, IWDG refresh. Sampling (LPTIM1, ADC) comes in trinn 2 and 3.
 */
#include "app.h"

#include <stdbool.h>
#include <stdint.h>

#include "main.h"
#include "power.h"
#include "sampling.h"
#include "stm32l0xx_ll_exti.h"
#include "stm32l0xx_ll_iwdg.h"
#include "stm32l0xx_ll_rtc.h"

#define EV_TICK (1u << 0)
#define EV_VIN  (1u << 1)

static volatile uint32_t events;   /* set in interrupts, taken in the main loop */
static tick_state_t tick;          /* only touched by the RTC interrupt after init */

void app_rtc_wakeup_isr(void)
{
    LL_RTC_ClearFlag_WUT(RTC);
    LL_EXTI_ClearFlag_0_31(LL_EXTI_LINE_20);

    /* Trinn 2: read LPTIM1 and push the speed sample here.
     * Trinn 3: start the direction measurement when TICK_DO_DIR is set. */
    (void)tick_advance(&tick);
    events |= EV_TICK;
}

void app_vin_isr(void)
{
    events |= EV_VIN;
}

void app_run(void)
{
    bool comm_on;
    bool vin_fall_pending = false;

    tick_init(&tick);
    power_init();

    /* VIN may already be present when the MCU starts (firmware.md 8). */
    comm_on = power_vin_present();
    if (comm_on) {
        power_comm_enable();
    } else {
        power_comm_disable();
    }

    for (;;) {
        uint32_t ev;

        __disable_irq();
        ev = events;
        events = 0u;
        if (ev == 0u) {
            power_wait(comm_on); /* returns on any interrupt, handler runs below */
        }
        __enable_irq();

        if (ev == 0u) {
            continue;
        }

        if (ev & EV_TICK) {
            if (vin_fall_pending) {
                vin_fall_pending = false;
                if (comm_on && !power_vin_present()) {
                    power_comm_disable();
                    comm_on = false;
                }
            }
            /* Refresh only when a tick has been handled: a hung loop or a lost
             * tick (LSE stopped) gives a reset after ~4 s (firmware.md 10). */
            LL_IWDG_ReloadCounter(IWDG);
        }

        /* After the tick, so a falling edge is always confirmed by a later tick. */
        if (ev & EV_VIN) {
            if (power_vin_present()) {
                vin_fall_pending = false;
                if (!comm_on) {
                    power_comm_enable();
                    comm_on = true;
                }
            } else {
                vin_fall_pending = true; /* confirmed at the next tick */
            }
        }
    }
}

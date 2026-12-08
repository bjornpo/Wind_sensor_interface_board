/*
 * Pure helpers for the background sampling (docs/firmware.md, chapter 4).
 * The interrupt handlers in sw/app read the hardware and call these.
 */
#ifndef SAMPLING_H
#define SAMPLING_H

#include <stdint.h>

#define SAMPLING_SPD_MAX     255u    /* pulses per 0.25 s, = 100 m/s */
#define SAMPLING_DIR_FULL    65534u  /* ratio value for SIG == EXC */

/* ADC full scale after oversampling x8 without shift (12 bit + 3 bit). */
#define SAMPLING_ADC_FULL    32760u
/* EXC below half of full scale means the excitation did not come up. */
#define SAMPLING_EXC_MIN     (SAMPLING_ADC_FULL / 2u)

/* Pulses since the previous reading of the free-running 16-bit LPTIM1 counter,
 * saturated at SAMPLING_SPD_MAX. Handles counter wrap-around. */
uint8_t sampling_spd_delta(uint16_t now, uint16_t prev);

/* Direction ratio 65534 * sig / exc, clamped to 65534.
 * Returns 0xFFFF (invalid) when exc < SAMPLING_EXC_MIN. */
uint16_t sampling_dir_ratio(uint16_t sig, uint16_t exc);

/* What has to be done on a tick. */
enum {
    TICK_DO_DIR = 1u << 0, /* start a direction measurement (every 4th tick, 1 Hz) */
    TICK_DO_VDD = 1u << 1, /* measure VDD with VREFINT (every 240th tick, 1/min) */
};

#define TICKS_PER_DIR 4u
#define TICKS_PER_VDD 240u

typedef struct {
    uint32_t count; /* ticks since start */
} tick_state_t;

void tick_init(tick_state_t *t);

/* Advance one tick (0.25 s) and return the TICK_DO_* flags for it.
 * The first direction measurement is on tick 4 (1 s), the first VDD on tick 240 (60 s). */
uint32_t tick_advance(tick_state_t *t);

#endif /* SAMPLING_H */

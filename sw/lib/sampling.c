#include "sampling.h"

uint8_t sampling_spd_delta(uint16_t now, uint16_t prev)
{
    uint16_t d = (uint16_t)(now - prev); /* modulo 2^16 */
    return d > SAMPLING_SPD_MAX ? (uint8_t)SAMPLING_SPD_MAX : (uint8_t)d;
}

uint16_t sampling_dir_ratio(uint16_t sig, uint16_t exc)
{
    if (exc < SAMPLING_EXC_MIN) {
        return 0xFFFFu;
    }
    if (sig >= exc) {
        return (uint16_t)SAMPLING_DIR_FULL; /* dead band is clamped to EXC (forstudie 5.2) */
    }
    /* 65534 * 32760 < 2^31, so this fits in 32 bits. */
    return (uint16_t)(((uint32_t)SAMPLING_DIR_FULL * sig) / exc);
}

void tick_init(tick_state_t *t)
{
    t->count = 0u;
}

uint32_t tick_advance(tick_state_t *t)
{
    uint32_t flags = 0u;
    t->count++;
    if ((t->count % TICKS_PER_DIR) == 0u) {
        flags |= TICK_DO_DIR;
    }
    if ((t->count % TICKS_PER_VDD) == 0u) {
        flags |= TICK_DO_VDD;
    }
    return flags;
}

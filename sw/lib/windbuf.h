/*
 * Ring buffers for wind speed (4 Hz) and wind direction (1 Hz).
 *
 * Plain arrays plus one monotonic counter each (docs/firmware.md, chapter 5).
 * The writer (tick / DMA interrupt) stores the sample first and then increments
 * the counter. A reader takes the counters once (windbuf_freeze) and works
 * backwards from there, while the writer keeps going.
 *
 * No hardware dependencies: builds for the target and for the PC tests.
 */
#ifndef WINDBUF_H
#define WINDBUF_H

#include <stdint.h>

#define WINDBUF_SPD_LEN     3600u    /* 15 min at 4 Hz */
#define WINDBUF_DIR_LEN     900u     /* 15 min at 1 Hz */
#define WINDBUF_DIR_INVALID 0xFFFFu  /* direction sample could not be measured */

typedef struct {
    uint8_t  spd[WINDBUF_SPD_LEN];   /* pulses per 0.25 s, saturated at 255 */
    uint16_t dir[WINDBUF_DIR_LEN];   /* 65534 * SIG / EXC, or WINDBUF_DIR_INVALID */
    volatile uint32_t n;             /* speed samples written since start (wraps after 34 years) */
    volatile uint32_t m;             /* direction samples written since start */
} windbuf_t;

/* Counters taken at one instant. Index 0 is the newest sample at that instant. */
typedef struct {
    uint32_t n;
    uint32_t m;
} windbuf_mark_t;

void windbuf_init(windbuf_t *wb);

/* Writer side, called from one interrupt each. */
void windbuf_push_spd(windbuf_t *wb, uint8_t pulses);
void windbuf_push_dir(windbuf_t *wb, uint16_t ratio);

/* Reader side. */
windbuf_mark_t windbuf_freeze(const windbuf_t *wb);

/* Number of samples that can be read back from the mark (at most the buffer length). */
uint32_t windbuf_spd_avail(const windbuf_mark_t *mk);
uint32_t windbuf_dir_avail(const windbuf_mark_t *mk);

/* Sample k back from the mark: k = 0 is the newest. k must be < avail. */
uint8_t  windbuf_spd_back(const windbuf_t *wb, const windbuf_mark_t *mk, uint32_t k);
uint16_t windbuf_dir_back(const windbuf_t *wb, const windbuf_mark_t *mk, uint32_t k);

#endif /* WINDBUF_H */

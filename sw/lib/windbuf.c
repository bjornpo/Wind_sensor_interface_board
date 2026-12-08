#include "windbuf.h"

#include <string.h>

/* Keeps the compiler from moving the sample store past the counter update.
 * The Cortex-M0+ is single core and in order, so no hardware barrier is needed. */
#define WINDBUF_COMPILER_BARRIER() __asm__ volatile("" ::: "memory")

void windbuf_init(windbuf_t *wb)
{
    memset(wb->spd, 0, sizeof wb->spd);
    memset(wb->dir, 0xFF, sizeof wb->dir);
    wb->n = 0u;
    wb->m = 0u;
}

void windbuf_push_spd(windbuf_t *wb, uint8_t pulses)
{
    uint32_t n = wb->n;
    wb->spd[n % WINDBUF_SPD_LEN] = pulses;
    WINDBUF_COMPILER_BARRIER();
    wb->n = n + 1u;
}

void windbuf_push_dir(windbuf_t *wb, uint16_t ratio)
{
    uint32_t m = wb->m;
    wb->dir[m % WINDBUF_DIR_LEN] = ratio;
    WINDBUF_COMPILER_BARRIER();
    wb->m = m + 1u;
}

windbuf_mark_t windbuf_freeze(const windbuf_t *wb)
{
    windbuf_mark_t mk;
    mk.n = wb->n; /* aligned 32-bit reads are atomic on the M0+ */
    mk.m = wb->m;
    WINDBUF_COMPILER_BARRIER();
    return mk;
}

uint32_t windbuf_spd_avail(const windbuf_mark_t *mk)
{
    return mk->n < WINDBUF_SPD_LEN ? mk->n : WINDBUF_SPD_LEN;
}

uint32_t windbuf_dir_avail(const windbuf_mark_t *mk)
{
    return mk->m < WINDBUF_DIR_LEN ? mk->m : WINDBUF_DIR_LEN;
}

uint8_t windbuf_spd_back(const windbuf_t *wb, const windbuf_mark_t *mk, uint32_t k)
{
    return wb->spd[(mk->n - 1u - k) % WINDBUF_SPD_LEN];
}

uint16_t windbuf_dir_back(const windbuf_t *wb, const windbuf_mark_t *mk, uint32_t k)
{
    return wb->dir[(mk->m - 1u - k) % WINDBUF_DIR_LEN];
}

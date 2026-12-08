#include "unit.h"
#include "windbuf.h"

static windbuf_t wb;

static void empty_after_init(void)
{
    windbuf_init(&wb);
    windbuf_mark_t mk = windbuf_freeze(&wb);
    CHECK_EQ(mk.n, 0);
    CHECK_EQ(mk.m, 0);
    CHECK_EQ(windbuf_spd_avail(&mk), 0);
    CHECK_EQ(windbuf_dir_avail(&mk), 0);
}

static void newest_first(void)
{
    windbuf_init(&wb);
    for (unsigned i = 1; i <= 10; i++) {
        windbuf_push_spd(&wb, (uint8_t)i);
        windbuf_push_dir(&wb, (uint16_t)(1000u + i));
    }
    windbuf_mark_t mk = windbuf_freeze(&wb);
    CHECK_EQ(windbuf_spd_avail(&mk), 10);
    CHECK_EQ(windbuf_dir_avail(&mk), 10);
    CHECK_EQ(windbuf_spd_back(&wb, &mk, 0), 10);
    CHECK_EQ(windbuf_spd_back(&wb, &mk, 9), 1);
    CHECK_EQ(windbuf_dir_back(&wb, &mk, 0), 1010);
    CHECK_EQ(windbuf_dir_back(&wb, &mk, 9), 1001);
}

static void wraps_after_full_buffer(void)
{
    windbuf_init(&wb);
    /* 2.5 buffer lengths: the oldest available sample is number 1.5 lengths + 1. */
    uint32_t total = WINDBUF_SPD_LEN * 5u / 2u;
    for (uint32_t i = 1; i <= total; i++) {
        windbuf_push_spd(&wb, (uint8_t)(i % 251u));
    }
    windbuf_mark_t mk = windbuf_freeze(&wb);
    CHECK_EQ(mk.n, total);
    CHECK_EQ(windbuf_spd_avail(&mk), WINDBUF_SPD_LEN);
    CHECK_EQ(windbuf_spd_back(&wb, &mk, 0), total % 251u);
    uint32_t oldest = total - WINDBUF_SPD_LEN + 1u;
    CHECK_EQ(windbuf_spd_back(&wb, &mk, WINDBUF_SPD_LEN - 1u), oldest % 251u);
}

static void mark_stays_valid_while_writer_continues(void)
{
    windbuf_init(&wb);
    for (unsigned i = 0; i < 100; i++) {
        windbuf_push_dir(&wb, (uint16_t)i);
    }
    windbuf_mark_t mk = windbuf_freeze(&wb);
    /* The writer adds 5 more samples after the freeze. */
    for (unsigned i = 100; i < 105; i++) {
        windbuf_push_dir(&wb, (uint16_t)i);
    }
    CHECK_EQ(windbuf_dir_back(&wb, &mk, 0), 99);
    CHECK_EQ(windbuf_dir_back(&wb, &mk, 99), 0);
}

void test_windbuf(void)
{
    empty_after_init();
    newest_first();
    wraps_after_full_buffer();
    mark_stays_valid_while_writer_continues();
}

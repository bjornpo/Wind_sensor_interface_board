#include "sampling.h"
#include "unit.h"

static void spd_delta(void)
{
    CHECK_EQ(sampling_spd_delta(0, 0), 0);
    CHECK_EQ(sampling_spd_delta(10, 3), 7);
    CHECK_EQ(sampling_spd_delta(2, 0xFFFE), 4);         /* counter wrapped */
    CHECK_EQ(sampling_spd_delta(255, 0), 255);
    CHECK_EQ(sampling_spd_delta(256, 0), 255);          /* saturates */
    CHECK_EQ(sampling_spd_delta(0x1000, 0x0F00), 255);
}

static void dir_ratio(void)
{
    const uint16_t exc = 32000;
    CHECK_EQ(sampling_dir_ratio(0, exc), 0);
    CHECK_EQ(sampling_dir_ratio(exc / 2, exc), 32767);
    CHECK_EQ(sampling_dir_ratio(exc, exc), 65534);
    CHECK_EQ(sampling_dir_ratio(exc + 10, exc), 65534);  /* noise above EXC is clamped */
    CHECK_EQ(sampling_dir_ratio(32760, 32760), 65534);
    CHECK_EQ(sampling_dir_ratio(1000, SAMPLING_EXC_MIN - 1u), 0xFFFF);
    CHECK_EQ(sampling_dir_ratio(1000, SAMPLING_EXC_MIN), 65534u * 1000u / SAMPLING_EXC_MIN);
}

static void tick_schedule(void)
{
    tick_state_t t;
    tick_init(&t);
    unsigned dir = 0, vdd = 0;
    uint32_t first_dir = 0, first_vdd = 0;
    for (uint32_t i = 1; i <= 2400; i++) { /* 10 min */
        uint32_t f = tick_advance(&t);
        if (f & TICK_DO_DIR) {
            dir++;
            if (first_dir == 0) first_dir = i;
        }
        if (f & TICK_DO_VDD) {
            vdd++;
            if (first_vdd == 0) first_vdd = i;
        }
    }
    CHECK_EQ(dir, 600);   /* 1 Hz */
    CHECK_EQ(vdd, 10);    /* once a minute */
    CHECK_EQ(first_dir, 4);
    CHECK_EQ(first_vdd, 240);
}

void test_sampling(void)
{
    spd_delta();
    dir_ratio();
    tick_schedule();
}

/*
 * Minimal test helpers for the PC tests. No external framework.
 */
#ifndef UNIT_H
#define UNIT_H

#include <stdio.h>

extern int unit_checks;
extern int unit_failures;

#define CHECK(cond)                                                          \
    do {                                                                     \
        unit_checks++;                                                       \
        if (!(cond)) {                                                       \
            unit_failures++;                                                 \
            printf("%s:%d: CHECK(%s) failed\n", __FILE__, __LINE__, #cond); \
        }                                                                    \
    } while (0)

#define CHECK_EQ(a, b)                                                       \
    do {                                                                     \
        long long unit_a_ = (long long)(a);                                  \
        long long unit_b_ = (long long)(b);                                  \
        unit_checks++;                                                       \
        if (unit_a_ != unit_b_) {                                            \
            unit_failures++;                                                 \
            printf("%s:%d: CHECK_EQ(%s, %s) failed: %lld != %lld\n",         \
                   __FILE__, __LINE__, #a, #b, unit_a_, unit_b_);            \
        }                                                                    \
    } while (0)

#endif /* UNIT_H */

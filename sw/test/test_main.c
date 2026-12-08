#include "unit.h"

int unit_checks;
int unit_failures;

void test_windbuf(void);
void test_sampling(void);

int main(void)
{
    test_windbuf();
    test_sampling();

    printf("%d checks, %d failed\n", unit_checks, unit_failures);
    return unit_failures == 0 ? 0 : 1;
}

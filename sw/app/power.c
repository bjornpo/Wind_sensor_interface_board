#include "power.h"

#include "main.h" /* CubeMX pin labels and LL headers */
#include "stm32l0xx_ll_bus.h"
#include "stm32l0xx_ll_cortex.h"
#include "stm32l0xx_ll_gpio.h"
#include "stm32l0xx_ll_lpuart.h"
#include "stm32l0xx_ll_pwr.h"
#include "stm32l0xx_ll_rcc.h"
#include "stm32l0xx_ll_system.h"
#include "stm32l0xx_ll_usart.h"

/* Set to 0 to keep VREFINT on in Stop (trinn 1 measures both). */
#ifndef POWER_ULP
#define POWER_ULP 1
#endif

typedef struct {
    GPIO_TypeDef *port;
    uint32_t pin;
} pin_t;

/* Pins that are AF with VIN and analog without. The AF number set by CubeMX stays
 * in AFR while the pin is analog, so only the mode has to change. */
static const pin_t comm_pins[] = {
    {SDI12_TX_GPIO_Port, SDI12_TX_Pin},
    {SDI12_RX_GPIO_Port, SDI12_RX_Pin},
    {RS485_DE_GPIO_Port, RS485_DE_Pin},
    {RS485_TX_GPIO_Port, RS485_TX_Pin},
    {RS485_RX_GPIO_Port, RS485_RX_Pin},
};

#define N_COMM_PINS (sizeof comm_pins / sizeof comm_pins[0])

static void comm_pins_mode(uint32_t mode)
{
    for (unsigned i = 0; i < N_COMM_PINS; i++) {
        LL_GPIO_SetPinMode(comm_pins[i].port, comm_pins[i].pin, mode);
    }
}

void power_init(void)
{
    /* LSE started on high drive (CubeMX). Medium-low is enough once it runs
     * (forstudie 8.7). LSEDRV may be lowered while the LSE is running. */
    LL_RCC_LSE_SetDriveCapability(LL_RCC_LSEDRIVE_MEDIUMLOW);

    /* Stop: regulator in low-power mode, wake up on MSI (same range as before). */
    LL_PWR_SetRegulModeLP(LL_PWR_REGU_LPMODES_LOW_POWER);
    LL_PWR_SetPowerMode(LL_PWR_MODE_STOP);
    LL_RCC_SetClkAfterWakeFromStop(LL_RCC_STOP_WAKEUPCLOCK_MSI);

#if POWER_ULP
    /* VREFINT off in Stop, and do not wait for it on wake-up (firmware.md 10). */
    LL_PWR_EnableUltraLowPower();
    LL_PWR_EnableFastWakeUp();
#else
    LL_PWR_DisableUltraLowPower();
#endif

    /* Flash off while in Sleep. DMA buffers must be in RAM, not const in flash. */
    LL_FLASH_EnableSleepPowerDown();

#ifdef DEBUG
    /* Keep the debugger connected in Sleep/Stop and stop the IWDG at breakpoints.
     * This raises the Stop current: measure current on a Release build without probe. */
    LL_APB2_GRP1_EnableClock(LL_APB2_GRP1_PERIPH_DBGMCU);
    LL_DBGMCU_EnableDBGSleepMode();
    LL_DBGMCU_EnableDBGStopMode();
    LL_DBGMCU_APB1_GRP1_FreezePeriph(LL_DBGMCU_APB1_GRP1_IWDG_STOP);
#endif
}

bool power_vin_present(void)
{
    return LL_GPIO_IsInputPinSet(VIN_DET_GPIO_Port, VIN_DET_Pin) != 0u;
}

void power_comm_enable(void)
{
    LL_RCC_HSI_Enable();
    while (LL_RCC_HSI_IsReady() == 0u) {
    }

    LL_GPIO_SetOutputPin(VIO_EN_GPIO_Port, VIO_EN_Pin);
    comm_pins_mode(LL_GPIO_MODE_ALTERNATE);

    LL_USART_Enable(USART2);
    LL_LPUART_Enable(LPUART1);
}

void power_comm_disable(void)
{
    LL_USART_Disable(USART2);
    LL_LPUART_Disable(LPUART1);

    comm_pins_mode(LL_GPIO_MODE_ANALOG);
    LL_GPIO_ResetOutputPin(SDI12_OE_GPIO_Port, SDI12_OE_Pin);
    LL_GPIO_ResetOutputPin(VIO_EN_GPIO_Port, VIO_EN_Pin);

    LL_RCC_HSI_Disable();
}

void power_wait(bool comm_on)
{
    if (comm_on) {
        LL_LPM_EnableSleep();
        __WFI();
        return;
    }
    LL_PWR_ClearFlag_WU();
    LL_LPM_EnableDeepSleep();
    __WFI();
    LL_LPM_EnableSleep();
}

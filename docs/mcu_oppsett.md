# MCU-oppsett

Generert av `sw/tools/ioc_view.py` fra [WindBoard.ioc](../sw/WindBoard/WindBoard.ioc). Ikke rediger for hånd: endre .ioc-filen i CubeMX og kjør skriptet.

- **MCU:** STM32L071CZTx (LQFP48)
- **CubeMX:** 6.19.0, STM32Cube FW_L0 V1.12.4
- **Ubrukte pinner analog:** true

![Pinner](img/mcu_pinout.png)

![Klokker](img/mcu_klokker.png)

## Pinner

| Pinne | Nr | Navn | Signal | Oppsett |
|---|---|---|---|---|
| PA0 | 10 | VIN_DET | GPXTI0 | avbrudd rising_falling |
| PA1 | 11 | WD_EXC_SENSE | ADC_IN1 | – |
| PA2 | 12 | SDI12_TX | USART2_TX | – |
| PA3 | 13 | SDI12_RX | USART2_RX | – |
| PA4 | 14 | WD_SIG | ADC_IN4 | – |
| PA6 | 16 | WD_EXC_DRV | GPIO_Output | start lav, nopull |
| PA7 | 17 | VIN_SENSE | ADC_IN7 | – |
| PA13 | 34 | – | SYS_SWDIO | – |
| PA14 | 37 | – | SYS_SWCLK | – |
| PB0 | 18 | SDI12_OE | GPIO_Output | start lav, nopull |
| PB1 | 19 | RS485_DE | LPUART1_DE | – |
| PB2 | 20 | VIO_EN | GPIO_Output | start lav, nopull |
| PB5 | 41 | COMP_OUT | LPTIM1_IN1 | – |
| PB10 | 21 | RS485_TX | LPUART1_TX | – |
| PB11 | 22 | RS485_RX | LPUART1_RX | – |
| PC14 | 3 | – | RCC_OSC32_IN | – |
| PC15 | 4 | – | RCC_OSC32_OUT | – |

Ubrukt (20), satt til analog: PA5, PA8, PA9, PA10, PA11, PA12, PA15, PB3, PB4, PB6, PB7, PB8, PB9, PB12, PB13, PB14, PB15, PC13, PH0, PH1.

## Klokker

| Klokke | Frekvens |
|---|---|
| LSE | 32.768 kHz |
| SYSCLK (MSI) | 2.097 MHz |
| AHB (CPU, DMA) | 2.097 MHz |
| APB1 (TIM6, LPUART1-register, USART2-register) | 2.097 MHz |
| APB2 (ADC) | 2.097 MHz |
| MSI | 2.097 MHz |
| HSI16 | 16 MHz |
| LSI | 37 kHz |
| RTC | 32.768 kHz |
| LPTIM1 | 32.768 kHz |
| USART2 kjerneklokke | 16 MHz |
| LPUART1 kjerneklokke | 16 MHz |
| IWDG | 37 kHz |

| Valg | Verdi |
|---|---|
| LSE_Drive_Capability | `RCC_LSEDRIVE_HIGH` |
| LptimClockSelection | `RCC_LPTIM1CLKSOURCE_LSE` |
| Lpuart1ClockSelection | `RCC_LPUART1CLKSOURCE_HSI` |
| MSIClockRange | `RCC_MSIRANGE_5` |
| PWR_Regulator_Voltage_Scale | `PWR_REGULATOR_VOLTAGE_SCALE3` |
| RTCClockSelection | `RCC_RTCCLKSOURCE_LSE` |
| RTCClockSelectionVirtual | `RCC_RTCCLKSOURCE_LSE` |
| Usart2ClockSelection | `RCC_USART2CLKSOURCE_HSI` |

## Periferi

**ADC**

| Parameter | Verdi |
|---|---|
| ClockPrescaler | `ADC_CLOCK_SYNC_PCLK_DIV1` |
| ScanConvMode | `ADC_SCAN_DIRECTION_BACKWARD` |
| Overrun | `ADC_OVR_DATA_OVERWRITTEN` |
| LowPowerFrequencyMode | `ENABLE` |
| LowPowerAutoPowerOff | `ENABLE` |
| OversamplingMode | `ENABLE` |
| Ratio | `ADC_OVERSAMPLING_RATIO_8` |
| RightBitShift | `ADC_RIGHTBITSHIFT_NONE` |
| SamplingTime | `ADC_SAMPLETIME_7CYCLES_5` |
| ExternalTrigConv | `ADC_EXTERNALTRIGCONV_T6_TRGO` |
| ExternalTrigConvEdge | `ADC_EXTERNALTRIGCONVEDGE_RISING` |

**IWDG**

| Parameter | Verdi |
|---|---|
| Prescaler | `IWDG_PRESCALER_64` |
| Reload | `2312` |

**LPTIM1**

| Parameter | Verdi |
|---|---|
| ULPClockPolarity | `LPTIM_CLOCKPOLARITY_RISING` |
| ULPClockSampleTime | `LPTIM_CLOCKSAMPLETIME_2TRANSITIONS` |
| UpdateMode | `LPTIM_UPDATE_ENDOFPERIOD` |

**LPUART1**

| Parameter | Verdi |
|---|---|
| BaudRate | `19200` |
| WordLength | `UART_WORDLENGTH_9B` |
| Parity | `UART_PARITY_EVEN` |
| UART_DEPolarity | `UART_DE_POLARITY_HIGH` |
| UART_DEAssertionTime | `8` |
| UART_DEDeassertionTime | `8` |

**RTC**

| Parameter | Verdi |
|---|---|
| WakeUpClock | `RTC_WAKEUPCLOCK_RTCCLK_DIV2` |
| WakeUpCounter | `4095` |

**TIM6**

| Parameter | Verdi |
|---|---|
| Prescaler | `0` |
| Period | `104` |
| TIM_MasterOutputTrigger | `TIM_TRGO_UPDATE` |
| AutoReloadPreload | `TIM_AUTORELOAD_PRELOAD_DISABLE` |

**USART2**

| Parameter | Verdi |
|---|---|
| VirtualMode-Asynchronous | `VM_ASYNC` |
| BaudRate | `1200` |
| WordLength | `WORDLENGTH_8B` |
| Parity | `PARITY_EVEN` |
| TxPinLevelInvertParam | `ADVFEATURE_TXINV_ENABLE` |
| RxPinLevelInvertParam | `ADVFEATURE_RXINV_ENABLE` |

## DMA

| Forespørsel | Kanal | Retning | Modus | Bredde |
|---|---|---|---|---|
| ADC | DMA1_Channel1 | PERIPH_TO_MEMORY | NORMAL | MDATAALIGN_HALFWORD |
| LPUART1_TX | DMA1_Channel2 | MEMORY_TO_PERIPH | NORMAL | MDATAALIGN_BYTE |
| LPUART1_RX | DMA1_Channel3 | PERIPH_TO_MEMORY | CIRCULAR | MDATAALIGN_BYTE |
| USART2_TX | DMA1_Channel4 | MEMORY_TO_PERIPH | NORMAL | MDATAALIGN_BYTE |
| USART2_RX | DMA1_Channel5 | PERIPH_TO_MEMORY | CIRCULAR | MDATAALIGN_BYTE |

## Avbrudd

| Avbrudd | Prioritet (0 høyest) |
|---|---|
| HardFault_IRQn | 0 |
| NonMaskableInt_IRQn | 0 |
| PendSV_IRQn | 0 |
| RTC_IRQn | 0 |
| SVC_IRQn | 0 |
| DMA1_Channel1_IRQn | 1 |
| DMA1_Channel2_3_IRQn | 2 |
| DMA1_Channel4_5_6_7_IRQn | 2 |
| EXTI0_1_IRQn | 2 |
| LPUART1_IRQn | 2 |
| USART2_IRQn | 2 |
| SysTick_IRQn | 3 |

## Endres av fastvaren

.ioc-filen gir oppstartstilstanden. Fastvaren endrer dette underveis:

| Hva | Endring | Hvor |
|---|---|---|
| PA2, PA3, PB1, PB10, PB11 | AF med VIN. Analog uten VIN | power_comm_enable/disable (power.c) |
| PB2 VIO_EN | Høy med VIN, lav uten | power.c |
| PB0 SDI12_OE | Lav, høy bare mens kortet sender på SDI-12 | trinn 5 |
| PA4 WD_SIG | Kort utgang høy (forlading) før hver retningsmåling | trinn 3 |
| HSI16 | På med VIN (UART-klokke), av uten | power.c |
| LSE | Starter på high drive, settes til medium-low etter start | power_init (power.c) |
| PWR | ULP og FWU på. Regulator i lavstrøm i Stop. Vekking på MSI | power_init (power.c) |
| Flash | Av i Sleep (SLEEP_PD) | power_init (power.c) |
| CPU | Stop uten VIN, Sleep med VIN (variant A) | power_wait (power.c) |
| RTC vekketimer | Teller 4095, avbrudd og EXTI-linje 20 settes i USER CODE | rtc.c |
| ADC | Interne kanaler og ADC-regulator av til måling | adc.c, trinn 3 |
| LPTIM1 | ARR = 0xFFFF og start av telleren | trinn 2 |
| LPUART1 | Slås på i power_comm_enable (malen gjør det ikke) | power.c |

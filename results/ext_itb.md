# External project 8: vishalagar/india-trading-bot - S1 ORB and S3 EMA trend, 2015 - Nov 2026

External project 8 - github.com/vishalagar/india-trading-bot: its three strategies, rules and parameters taken from
config/strategies.yaml + src/tradingbot/strategies/*.py, nothing tuned.

## S1 ORB_15

| Test | Trades | Total Rs | Avg | Win % | Profit factor | Avg win / loss | Max drawdown | t | Years + |
|---|---|---|---|---|---|---|---|---|---|
| NIFTY, 1 futures lot | 2113 | -1,181,344 | -559 | 36% | 0.70 | +3,664 / -2,941 | -1,211,027 | -6.3 | 0/12 |
| NIFTY, 1 futures lot, 2015-22 | 1551 | -629,136 | -406 | 36% | 0.73 | +2,967 / -2,327 | -642,156 | -5.0 | 0/8 |
| NIFTY, 1 futures lot, 2023-26 | 562 | -552,208 | -983 | 35% | 0.67 | +5,638 / -4,612 | -605,351 | -4.0 | 0/4 |
| NIFTY, 1 ATM option lot | 2113 | -572,001 | -271 | 32% | 0.72 | +2,193 / -1,437 | -611,022 | -5.7 | 0/12 |
| NIFTY, 1 ATM option lot, 2015-22 | 1551 | -325,457 | -210 | 32% | 0.73 | +1,754 / -1,153 | -339,809 | -4.8 | 0/8 |
| NIFTY, 1 ATM option lot, 2023-26 | 562 | -246,543 | -439 | 31% | 0.71 | +3,448 / -2,211 | -288,511 | -3.3 | 0/4 |
| BANKNIFTY, 1 futures lot | 1509 | -1,012,670 | -671 | 35% | 0.72 | +5,002 / -3,769 | -1,066,634 | -4.9 | 1/12 |
| BANKNIFTY, 1 futures lot, 2015-22 | 1015 | -524,027 | -516 | 35% | 0.73 | +3,998 / -2,923 | -552,490 | -4.1 | 1/8 |
| BANKNIFTY, 1 futures lot, 2023-26 | 494 | -488,642 | -989 | 36% | 0.72 | +6,971 / -5,552 | -538,184 | -3.0 | 0/4 |
| BANKNIFTY, 1 ATM option lot | 1509 | -878,160 | -582 | 29% | 0.59 | +2,900 / -2,034 | -905,150 | -8.0 | 0/12 |
| BANKNIFTY, 1 ATM option lot, 2015-22 | 1015 | -473,423 | -466 | 29% | 0.59 | +2,264 / -1,596 | -489,731 | -6.9 | 0/8 |
| BANKNIFTY, 1 ATM option lot, 2023-26 | 494 | -404,737 | -819 | 30% | 0.60 | +4,184 / -2,939 | -422,129 | -4.7 | 0/4 |

| Year | NIFTY 1 futures lot | NIFTY 1 ATM option lot | BANKNIFTY 1 futures lot | BANKNIFTY 1 ATM option lot |
|---|---|---|---|---|
| 2015 | -29,926 | -10,023 | -19,676 | -14,962 |
| 2016 | -55,168 | -27,218 | -61,233 | -47,254 |
| 2017 | -41,363 | -13,186 | -87,199 | -61,553 |
| 2018 | -33,894 | -2,508 | -106,952 | -79,910 |
| 2019 | -123,848 | -52,604 | -59,300 | -51,082 |
| 2020 | -73,848 | -44,898 | -24,811 | -15,712 |
| 2021 | -210,103 | -101,988 | +47,208 | -5,559 |
| 2022 | -60,987 | -73,033 | -212,064 | -197,390 |
| 2023 | -66,115 | -41,350 | -51,107 | -58,885 |
| 2024 | -156,813 | -63,668 | -151,579 | -125,300 |
| 2025 | -188,879 | -97,695 | -250,105 | -171,270 |
| 2026 | -140,401 | -43,830 | -35,852 | -49,282 |

Option money per trade avg Rs 8,237; exits: STOP 1799, TIME 1199, TARGET 624

## S3 EMA_TREND

| Test | Trades | Total Rs | Avg | Win % | Profit factor | Avg win / loss | Max drawdown | t | Years + |
|---|---|---|---|---|---|---|---|---|---|
| NIFTY, 1 futures lot | 18 | +44,964 | +2,498 | 56% | 1.22 | +24,810 / -25,392 | -107,060 | +0.4 | 5/10 |
| NIFTY, 1 futures lot, 2015-22 | 9 | +31,572 | +3,508 | 56% | 1.32 | +26,182 / -24,835 | -86,233 | +0.3 | 3/6 |
| NIFTY, 1 futures lot, 2023-26 | 9 | +13,392 | +1,488 | 56% | 1.13 | +23,438 / -25,950 | -78,815 | +0.2 | 2/4 |
| BANKNIFTY, 1 futures lot | 25 | +267,929 | +10,717 | 52% | 1.69 | +50,645 / -32,538 | -153,125 | +0.9 | 7/11 |
| BANKNIFTY, 1 futures lot, 2015-22 | 14 | +193,923 | +13,852 | 57% | 1.87 | +52,216 / -37,300 | -118,874 | +0.8 | 5/7 |
| BANKNIFTY, 1 futures lot, 2023-26 | 11 | +74,006 | +6,728 | 45% | 1.44 | +48,132 / -27,776 | -106,102 | +0.4 | 2/4 |

| Year | NIFTY 1 futures lot | BANKNIFTY 1 futures lot |
|---|---|---|
| 2015 | -13,107 | +0 |
| 2016 | +0 | +49,951 |
| 2017 | +66,821 | +123,407 |
| 2018 | +29,699 | +11,863 |
| 2019 | -14,376 | -73,537 |
| 2020 | +0 | +153,698 |
| 2021 | -61,180 | -79,991 |
| 2022 | +23,715 | +8,533 |
| 2023 | -5,159 | +7,088 |
| 2024 | +7,424 | -31,878 |
| 2025 | -46,807 | -56,877 |
| 2026 | +57,934 | +155,673 |

Margin: 1 NIFTY futures lot (65) ~Rs 1.6-1.9 lakh, BANKNIFTY (30) ~Rs 1.3-1.5 lakh - the futures form does not fit the real fund of Rs 31,155.

## Verdict: REJECT all three
- S1 ORB_15: gross edge ~+2 index points a trade - costs turn it into -Rs 560 (NIFTY futures) / -Rs 270 (ATM option)
  per trade, 0 of 12 years positive on either index, in- and out-of-sample.
- S3 EMA_TREND: 18-25 trades in 12 years, t 0.4-0.9 (indistinguishable from luck), single trades of +-Rs 25-50k, and
  a futures lot needs Rs 1.3-1.9 lakh margin. Not tradable with Rs 31k and not a daily-profit system.
- S2 RSI2 dip-buy (results/ext_itb_rsi2.md, run in Actions): +0.02% a trade after delivery costs, -Rs 48k over 3,318
  trades, 1 of 4 recent years positive (2024-26 all negative).

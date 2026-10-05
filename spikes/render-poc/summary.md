| target | f0 (Hz) | DSP-init loss | DSP+CMA @250 | DSP+CMA @1500 | random+CMA @250 | random+CMA @1500 | log-mel L1 dB: init → DSP+CMA | f0 err (cents) DSP+CMA | wall (s) |
|---|---|---|---|---|---|---|---|---|---|
| sung_vocadito_4 | 117 | 2.80 | 2.06 | 1.85 | 2.20 | 1.85 | 9.9 → 6.8 | 10 | 34 |
| sung_vocadito_39 | 168 | 2.70 | 1.96 | 1.82 | 2.08 | 1.83 | 9.9 → 6.3 | 35 | 36 |
| sung_vocadito_2 | 394 | 2.41 | 1.86 | 1.67 | 1.87 | 1.78 | 9.3 → 8.4 | 10 | 36 |
| sung_vocadito_37 | 366 | 1.84 | 1.62 | 1.45 | 1.61 | 1.50 | 8.6 → 9.5 | 20 | 36 |
| hum_F01_0143_0002_1 | 520 | 2.77 | 2.40 | 2.33 | 2.67 | 2.38 | 12.7 → 11.6 | 20 | 35 |
| hum_F01_0195_0002_1_D | 392 | 2.77 | 2.41 | 2.25 | 2.42 | 2.30 | 13.7 → 10.6 | 20 | 36 |
| beatbox_Kick | 175 | 2.40 | 1.74 | 1.44 | 1.75 | 1.47 | 13.8 → 7.8 | 70 | 18 |
| beatbox_Snare | 188 | 2.72 | 2.21 | 2.05 | 2.49 | 2.29 | 13.4 → 8.5 | 30 | 18 |
| beatbox_HHclosed | 1000 | 3.86 | 2.82 | 2.40 | 2.49 | 2.22 | 18.8 → 9.4 | – | 19 |
| beatbox_HHopened | 213 | 3.16 | 2.54 | 2.21 | 2.50 | 2.26 | 15.6 → 8.4 | 60 | 18 |

mean loss reduction DSP-init -> DSP+CMA: 29% (range 16-40%); share of that reached by 250 renders: mean 73%
DSP+CMA beats random+CMA at 1500: 9 / 10 ; at 250: 7 / 10

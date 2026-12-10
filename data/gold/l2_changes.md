# Level 2 changes vs Level 1

| Ticker | Change | Gold input |
|---|---|---|
| TMDX | balance sheet rescaled from thousands to millions (1 decimal), 55 cells | cash, STI, preferred, NCI rounded to 0.1M |
| NET | balance sheet rescaled from thousands to millions (1 decimal), 68 cells | cash, STI, preferred, NCI rounded to 0.1M |
| ALKT | convert ITM -> OTM (C 32.82 -> 35.13 vs offer 34.605) | `converts.0.rate_per_1000`: 30.4681 -> 28.4681 |
| PD | balance sheet rescaled from thousands to millions (1 decimal), 64 cells | cash, STI, preferred, NCI rounded to 0.1M |
| CMRC | balance sheet rescaled from thousands to millions (1 decimal), 63 cells | cash, STI, preferred, NCI rounded to 0.1M |
| BL | balance sheet rescaled from thousands to millions (1 decimal), 68 cells | cash, STI, preferred, NCI rounded to 0.1M |
| ADTN | option band ITM -> OTM ($12.10 -> $13.10 vs offer 13.035) | `option_rows.2.strike`: 12.1 -> 13.1 |
| SMCI | option band ITM -> OTM ($36.17 -> $44.17 vs offer 43.995); totals updated | `option_rows.5.strike`: 36.17 -> 44.17 |
| RBRK | balance sheet rescaled from thousands to millions (1 decimal), 54 cells | cash, STI, preferred, NCI rounded to 0.1M |
| BMRN | options ITM -> OTM on overall average ($81.77 -> $89.45 vs offer 89.145) | `option_rows.0.strike`: 81.77 -> 89.45 |
| LMAT | convert ITM -> OTM (C 119.51 -> 122.43 vs offer 121.65) | `converts.0.rate_per_1000`: 8.3676 -> 8.1676 |
| TNDM | convert OTM -> ITM (C 34.56 -> 31.31 vs offer 32.97) | `converts.0.rate_per_1000`: 28.9361 -> 31.9361 |
| GH | balance sheet rescaled from thousands to millions (1 decimal), 57 cells | cash, STI, preferred, NCI rounded to 0.1M |
| HALO | balance sheet rescaled from thousands to millions (1 decimal), 48 cells | cash, STI, preferred, NCI rounded to 0.1M |

## Gold fields that moved

| Ticker | Field | L1 | L2 |
|---|---|---|---|
| TMDX | cash_and_sti_musd | 488.37 | 488.4 |
| TMDX | ev_musd | 7191.33 | 7191.3 |
| NET | cash_and_sti_musd | 4101.25 | 4101.2 |
| NET | ev_musd | 108925.99 | 108926.04 |
| ALKT | convert_dilution_m | 0.542 | 0.0 |
| ALKT | fully_diluted_shares_m | 113.246 | 112.705 |
| ALKT | ev_musd | 4179.8 | 4161.05 |
| PD | cash_and_sti_musd | 469.84 | 469.8 |
| PD | ev_musd | 1433.12 | 1433.19 |
| BL | cash_and_sti_musd | 778.21 | 778.2 |
| BL | ev_musd | 5613.21 | 5613.2 |
| ADTN | option_dilution_m | 0.738 | 0.703 |
| ADTN | fully_diluted_shares_m | 85.398 | 85.363 |
| ADTN | ev_musd | 1581.87 | 1581.41 |
| SMCI | option_dilution_m | 16.859 | 16.761 |
| SMCI | fully_diluted_shares_m | 692.035 | 691.936 |
| SMCI | ev_musd | 35932.17 | 35927.84 |
| RBRK | cash_and_sti_musd | 1675.78 | 1675.8 |
| RBRK | ev_musd | 18743.91 | 18743.88 |
| BMRN | option_dilution_m | 0.467 | 0.0 |
| BMRN | fully_diluted_shares_m | 198.999 | 198.532 |
| BMRN | ev_musd | 16779.14 | 16737.51 |
| LMAT | convert_dilution_m | 0.025 | 0.0 |
| LMAT | fully_diluted_shares_m | 23.29 | 23.265 |
| LMAT | ev_musd | 2646.62 | 2643.53 |
| TNDM | convert_dilution_m | 0.0 | 0.508 |
| TNDM | fully_diluted_shares_m | 71.982 | 72.49 |
| TNDM | ev_musd | 2401.54 | 2418.28 |
| HALO | cash_and_sti_musd | 142.82 | 142.8 |
| HALO | ev_musd | 15174.63 | 15174.65 |

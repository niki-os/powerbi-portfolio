# Validation results

Synthetic demonstration data. These figures were recomputed from entry price, exit price, stop price, direction, quantity, and `DimInstrument` point values and commission rates. Stored P&L columns were checked, then ignored as inputs.

The population is the full, unfiltered journal. Future DAX totals with no slicer applied should match this file. Slicer totals should match the slice with the same members.

**Status:** All checks passed.

## Portfolio expected values

| Metric | Value |
| --- | --- |
| Trades | 536 |
| Wins / losses / breakeven | 258 / 278 / 0 |
| Total gross P&L | $40,061.00 |
| Total commission | $5,724.38 |
| Total net P&L | $34,336.62 |
| Win rate | 48.1% |
| Average win | $653.92 |
| Average loss | -$483.36 |
| Payoff ratio | 1.353 |
| Expectancy | $64.06 |
| Profit factor | 1.256 |
| Average R | 0.1189 |
| Realized R (net / initial risk) | 0.1192 |
| Median net P&L | -$114.04 |
| Median R | -0.2112 |
| Population standard deviation of trade net P&L | $641.32 |
| Average initial risk | $537.48 |
| Average hold (minutes) | 41.4 |
| Rule adherence | 81.7% |
| Net P&L, adherent trades | $39,473.16 |
| Net P&L, broken trades | -$5,136.54 |
| Expectancy, adherent | $90.12 |
| Expectancy, broken | -$52.41 |
| Average R, adherent | 0.1809 |
| Average R, broken | -0.1580 |
| Max drawdown | $9,871.31 |
| Max drawdown as % of reference-equity peak | 8.8% |
| Ending reference equity | $134,336.62 |
| Simple return on $100,000 reference equity | 34.3% |
| Longest winning streak | 13 |
| Longest losing streak | 14 |

Definitions: win rate uses wins divided by wins plus losses and excludes breakeven trades. Average loss is a negative number. Profit factor is the sum of positive net P&L divided by the absolute sum of negative net P&L. Average R weights each trade equally. Realized R divides total net P&L by total initial risk. Simple return divides total net P&L by the $100,000 reference equity and is not a time-weighted return.

## Drawdown and streaks

Trade-level drawdown is the largest peak-to-trough decline in cumulative net P&L, ordered by exit timestamp and then TradeId. Dollar drawdown from a zero base is $9,871.31. The same decline on a curve that starts at $100,000 is $9,871.31.

Peak label: SYN-2025-0124 at 2025-03-12 14:15:00. Cumulative net at that peak: $12,268.40.

Trough: SYN-2025-0165 at 2025-04-02 15:46:00. Cumulative net at the trough: $2,397.09.

Longest winning streak: 13 trades, SYN-2025-0233 through SYN-2025-0245, in exit order. A loss or breakeven resets the streak.

Longest losing streak: 14 trades, SYN-2025-0034 through SYN-2025-0046, in exit order.

## Worked examples

These cases are calculated by hand in this script. They do not come from the generated journal. One case also checks that ticks times tick value equals points times point value.

| Example | Status | Net | Initial risk | R | Outcome |
| --- | --- | --- | --- | --- | --- |
| Long ES, 2-point winner, 8-point stop, 1 contract | pass | 95.50 | 400.00 | 0.2388 | Win |
| Short MNQ, 10-point loss, 40-point stop, 5 contracts | pass | -106.20 | 400.00 | -0.2655 | Loss |
| Long MES, 5 ticks, tick value matches point value | pass | 50.10 | 200.00 | 0.2505 | Win |
| MES tick-value identity (5 ticks x $1.25 x 10) | pass |  |  |  |  |
| Short NQ, 20-point winner, 25-point stop, 1 contract | pass | 395.50 | 500.00 | 0.7910 | Win |

## Cross-checks

Expectancy from the average is $64.06. The win-rate form is $64.06.

Winning net $168,711.12 plus losing net -$134,374.50 equals total net $34,336.62.

## Slices

Win rate, profit factor, expectancy, and average R use the same definitions as the portfolio section. Adherence is the share of trades in the slice marked Adherent.

### By instrument

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ES | 118 | $18,675.50 | 55.1% | $158.27 | 1.765 | 0.2752 | $528.81 | 83.1% |
| MES | 189 | $2,196.02 | 46.0% | $11.62 | 1.044 | 0.0173 | $531.80 | 83.6% |
| NQ | 35 | $2,625.00 | 48.6% | $75.00 | 1.243 | 0.0898 | $694.29 | 74.3% |
| MNQ | 194 | $10,840.10 | 45.9% | $55.88 | 1.223 | 0.1281 | $520.00 | 80.4% |

### By strategy

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Opening Drive | 100 | $11,742.42 | 53.0% | $117.42 | 1.435 | 0.2098 | $541.85 | 80.0% |
| VWAP Reversion | 111 | $7,326.74 | 57.7% | $66.01 | 1.315 | 0.0770 | $548.60 | 75.7% |
| Trend Continuation | 153 | $6,746.61 | 39.9% | $44.10 | 1.168 | 0.0941 | $527.22 | 80.4% |
| Opening Range Breakout | 66 | $1,710.42 | 42.4% | $25.92 | 1.097 | 0.0445 | $524.85 | 86.4% |
| Afternoon Continuation | 106 | $6,810.43 | 49.1% | $64.25 | 1.260 | 0.1592 | $544.39 | 88.7% |

### By entry session

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Asia Overnight | 57 | $3,138.77 | 43.9% | $55.07 | 1.180 | 0.0645 | $524.04 | 77.2% |
| London | 39 | $3,504.97 | 43.6% | $89.87 | 1.306 | 0.2029 | $527.95 | 89.7% |
| Pre-Market | 45 | $1,229.26 | 55.6% | $27.32 | 1.137 | 0.0878 | $540.44 | 86.7% |
| RTH Open | 130 | $8,069.45 | 46.2% | $62.07 | 1.226 | 0.1173 | $535.88 | 80.0% |
| RTH Midday | 95 | $7,091.64 | 51.6% | $74.65 | 1.306 | 0.1259 | $539.21 | 77.9% |
| RTH Afternoon | 132 | $11,960.45 | 51.5% | $90.61 | 1.411 | 0.1709 | $548.26 | 84.1% |
| After Hours | 38 | -$657.92 | 36.8% | -$17.31 | 0.924 | -0.0411 | $527.63 | 81.6% |

### By direction

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Long | 305 | $10,861.93 | 47.2% | $35.61 | 1.136 | 0.0894 | $531.02 | 82.6% |
| Short | 231 | $23,474.69 | 49.4% | $101.62 | 1.428 | 0.1579 | $546.02 | 80.5% |

### By rule adherence

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Adherent | 438 | $39,473.16 | 49.8% | $90.12 | 1.416 | 0.1809 | $496.48 | 100.0% |
| Broken | 98 | -$5,136.54 | 40.8% | -$52.41 | 0.870 | -0.1580 | $720.71 | 0.0% |

### By rule-break reason

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| None | 438 | $39,473.16 | 49.8% | $90.12 | 1.416 | 0.1809 | $496.48 | 100.0% |
| Oversized | 23 | $9,099.50 | 56.5% | $395.63 | 2.002 | 0.4041 | $1,020.87 | 0.0% |
| Stop not honored | 33 | -$7,126.13 | 30.3% | -$215.94 | 0.487 | -0.4950 | $481.82 | 0.0% |
| No valid setup | 24 | -$426.37 | 50.0% | -$17.77 | 0.904 | -0.0406 | $474.58 | 0.0% |
| Revenge entry | 18 | -$6,683.54 | 27.8% | -$371.31 | 0.443 | -0.4149 | $1,103.33 | 0.0% |

### By exit reason

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Target | 183 | $138,870.04 | 100.0% | $758.85 | n/a | 1.4136 | $534.73 | 85.2% |
| Stop | 164 | -$92,031.99 | 0.0% | -$561.17 | 0.000 | -1.0351 | $542.26 | 87.8% |
| Early scratch | 27 | -$36.58 | 63.0% | -$1.35 | 0.958 | 0.0043 | $559.63 | 77.8% |
| Time stop | 139 | $1,418.21 | 41.7% | $10.20 | 1.051 | 0.0312 | $542.52 | 84.2% |
| Stop exceeded | 23 | -$13,883.06 | 0.0% | -$603.61 | 0.000 | -1.2887 | $468.91 | 0.0% |

### By underlying

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S&P 500 | 307 | $20,871.52 | 49.5% | $67.99 | 1.279 | 0.1164 | $530.65 | 83.4% |
| Nasdaq-100 | 229 | $13,465.10 | 46.3% | $58.80 | 1.226 | 0.1222 | $546.64 | 79.5% |

### By product size

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E-mini | 153 | $21,300.50 | 53.6% | $139.22 | 1.605 | 0.2328 | $566.67 | 81.0% |
| Micro E-mini | 383 | $13,036.12 | 46.0% | $34.04 | 1.131 | 0.0734 | $525.82 | 82.0% |

### By entry day of week

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Monday | 96 | -$2,981.33 | 40.6% | -$31.06 | 0.894 | -0.0619 | $552.71 | 79.2% |
| Tuesday | 120 | $9,787.14 | 51.7% | $81.56 | 1.353 | 0.1521 | $525.50 | 82.5% |
| Wednesday | 101 | $6,691.51 | 46.5% | $66.25 | 1.251 | 0.1471 | $525.25 | 76.2% |
| Thursday | 91 | $16,559.57 | 59.3% | $181.97 | 1.950 | 0.3623 | $544.62 | 86.8% |
| Friday | 103 | -$1,460.11 | 41.7% | -$14.18 | 0.947 | -0.0431 | $537.23 | 85.4% |
| Sunday | 25 | $5,739.84 | 52.0% | $229.59 | 1.868 | 0.3218 | $561.00 | 76.0% |

### By entry hour

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 02 | 8 | -$307.02 | 25.0% | -$38.38 | 0.901 | -0.1665 | $507.50 | 100.0% |
| 03 | 6 | $2,212.63 | 66.7% | $368.77 | 3.539 | 0.7142 | $466.67 | 100.0% |
| 04 | 10 | $320.82 | 40.0% | $32.08 | 1.109 | 0.0719 | $479.00 | 100.0% |
| 05 | 5 | $2,410.62 | 80.0% | $482.12 | 5.663 | 0.8054 | $569.00 | 80.0% |
| 06 | 6 | -$793.64 | 33.3% | -$132.27 | 0.708 | 0.1402 | $690.00 | 66.7% |
| 07 | 4 | -$338.44 | 25.0% | -$84.61 | 0.739 | -0.1567 | $488.75 | 75.0% |
| 08 | 34 | $980.36 | 55.9% | $28.83 | 1.138 | 0.0867 | $540.00 | 85.3% |
| 09 | 68 | $1,885.80 | 47.1% | $27.73 | 1.100 | 0.0814 | $533.60 | 82.4% |
| 10 | 73 | $6,432.55 | 46.6% | $88.12 | 1.347 | 0.1468 | $538.90 | 79.5% |
| 11 | 36 | $4,628.92 | 50.0% | $128.58 | 1.511 | 0.1423 | $551.67 | 80.6% |
| 12 | 29 | $1,554.21 | 51.7% | $53.59 | 1.191 | 0.1418 | $533.10 | 82.8% |
| 13 | 30 | $908.51 | 53.3% | $30.28 | 1.153 | 0.0908 | $530.17 | 70.0% |
| 14 | 70 | $7,905.95 | 55.7% | $112.94 | 1.493 | 0.2553 | $526.50 | 90.0% |
| 15 | 62 | $4,054.50 | 46.8% | $65.40 | 1.311 | 0.0755 | $572.82 | 77.4% |
| 16 | 38 | -$657.92 | 36.8% | -$17.31 | 0.924 | -0.0411 | $527.63 | 81.6% |
| 18 | 6 | -$1,629.50 | 16.7% | -$271.58 | 0.369 | -0.5790 | $473.33 | 50.0% |
| 19 | 7 | $158.06 | 42.9% | $22.58 | 1.079 | 0.1047 | $462.86 | 85.7% |
| 20 | 11 | -$1,670.12 | 36.4% | -$151.83 | 0.596 | -0.2014 | $547.73 | 90.9% |
| 21 | 13 | $3,622.24 | 53.8% | $278.63 | 2.163 | 0.3646 | $544.62 | 92.3% |
| 22 | 13 | -$2,979.37 | 23.1% | -$229.18 | 0.470 | -0.4247 | $517.31 | 61.5% |
| 23 | 7 | $5,637.46 | 100.0% | $805.35 | n/a | 1.3454 | $565.71 | 71.4% |

### By exit month

| Slice | Trades | Net P&L | Win rate | Expectancy | Profit factor | Average R | Avg initial risk | Adherence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2025-01 | 58 | -$3,179.77 | 36.2% | -$54.82 | 0.827 | -0.0832 | $564.40 | 82.8% |
| 2025-02 | 49 | $14,246.54 | 63.3% | $290.75 | 2.731 | 0.5344 | $524.18 | 83.7% |
| 2025-03 | 53 | -$6,582.06 | 39.6% | -$124.19 | 0.597 | -0.2053 | $540.75 | 77.4% |
| 2025-04 | 40 | $2,155.48 | 45.0% | $53.89 | 1.244 | 0.0746 | $525.88 | 67.5% |
| 2025-05 | 33 | $2,873.85 | 57.6% | $87.09 | 1.389 | 0.1791 | $478.94 | 81.8% |
| 2025-06 | 37 | $5,776.14 | 56.8% | $156.11 | 1.830 | 0.3127 | $516.76 | 86.5% |
| 2025-07 | 31 | $3,433.34 | 54.8% | $110.75 | 1.544 | 0.2351 | $490.16 | 96.8% |
| 2025-08 | 45 | -$2,330.52 | 37.8% | -$51.79 | 0.848 | -0.0415 | $595.22 | 77.8% |
| 2025-09 | 44 | $6,205.09 | 50.0% | $141.02 | 1.609 | 0.2757 | $572.16 | 88.6% |
| 2025-10 | 55 | $7,728.15 | 52.7% | $140.51 | 1.594 | 0.1455 | $546.36 | 76.4% |
| 2025-11 | 54 | $171.30 | 42.6% | $3.17 | 1.011 | 0.0087 | $528.24 | 87.0% |
| 2025-12 | 37 | $3,839.08 | 51.4% | $103.76 | 1.469 | 0.1830 | $522.16 | 78.4% |

## Data-quality checks

| Category | Check | Status | Detail |
| --- | --- | --- | --- |
| formula | Worked example: Long ES, 2-point winner, 8-point stop, 1 contract | pass | passed |
| formula | Worked example: Short MNQ, 10-point loss, 40-point stop, 5 contracts | pass | passed |
| formula | Worked example: Long MES, 5 ticks, tick value matches point value | pass | passed |
| formula | Worked example: MES tick-value identity (5 ticks x $1.25 x 10) | pass | passed |
| formula | Worked example: Short NQ, 20-point winner, 25-point stop, 1 contract | pass | passed |
| schema | Fact column order | pass | FactTrades headers match the data dictionary. |
| schema | Parameter row count | pass | One parameter row. |
| schema | Manifest seed | pass | Manifest seed is 20251207. |
| schema | Manifest classification | pass | Manifest carries the synthetic disclaimer. |
| schema | Model parameters | pass | Reference equity, risk budget, seed, timezone, and disclaimer match the locked assumptions. |
| schema | Instrument specs | pass | ES, MES, NQ, and MNQ match public multipliers and the synthetic commission. |
| schema | Strategy catalog | pass | Five teaching setups are present in key order. |
| schema | Session catalog | pass | Seven entry sessions are present in sort order. |
| schema | Date calendar | pass | 365 continuous 2025 dates, holiday flags, futures flags, and the July 14–18 time-off flag match. |
| schema | Sunday before a Monday holiday | pass | January 19 is closed because January 20 is a holiday. January 5 is an open Sunday evening. |
| consistency | Reference path coverage | pass | The audit path has one synthetic reference level per calendar day. |
| integrity | Row integrity and recomputed P&L | pass | All 536 rows recomputed exactly from prices and contract specs. |
| coverage | Entry span | pass | 2025-01-02 through 2025-12-30. |
| coverage | Trade count near 500 | pass | 536 closed trades. |
| integrity | Trade ids are contiguous | pass | Ids run from 1 through the row count. |
| formula | Expectancy identity | pass | Average 64.06 and component form 64.06. |
| formula | Net equals gross minus commission | pass | Net 34336.62. |
| formula | Drawdown dollar identity | pass | Zero-base drawdown 9871.31 and equity-base drawdown 9871.31. |
| coverage | Entry and exit dates can differ | pass | 7 trades exit on a later calendar date. |
| formula | Instrument slices reconcile | pass | Slice net 34336.62 versus portfolio net 34336.62. |
| formula | Strategy slices reconcile | pass | Slice net 34336.62 versus portfolio net 34336.62. |
| formula | Exit-month slices reconcile | pass | Slice net 34336.62 versus portfolio net 34336.62. |
| coverage | All four instruments are used | pass | Smallest instrument count is 35. |
| coverage | All five strategies are used | pass | Smallest strategy count is 66. |
| coverage | All seven sessions are used | pass | Smallest session count is 38. |
| coverage | Both directions are used | pass | Long 305, Short 231 |
| realism | Monthly results vary in sign | pass | 9 positive exit months and 3 negative exit months. |
| coverage | January and December both have trades | pass | January exits 58, December exits 37. |
| realism | Imperfect rule adherence | pass | 98 of 536 trades break a rule. |
| realism | Adherent trades have higher expectancy than broken trades | pass | Adherent 90.12 versus broken -52.41. |
| realism | A visible losing streak and winning streak | pass | Winning streak 13, losing streak 14. |
| realism | Drawdown is material | pass | Max drawdown 9871.31. |
| realism | Sample is net profitable with a modest profit factor | pass | Net $34,336.62, profit factor 1.256. |
| realism | At least one session is a net drag | pass | After Hours |

## File fingerprints

SHA-256 of the files this run read. A regenerated sample with the same seed should reproduce these hashes on CPython.

| File | SHA-256 |
| --- | --- |
| sample-data/DimDate.csv | 9815b2e0c17dac98f52d0d9cfb3a27b9d75f948e4448a5e2b475ba90c4d99baf |
| sample-data/DimInstrument.csv | 0ef4576bb85948484c80d80e235829baa19ec14e0208b093bd63e3c0ef02857e |
| sample-data/DimSession.csv | d950a88ddcd5a2ad3f1851990269e699429c7d7a12c05a35b8aaa930c215be7e |
| sample-data/DimStrategy.csv | f98763601bde24ebdd03fdb3db769acd5e22dc9d071d618fb3a9aaa01a5d5101 |
| sample-data/FactTrades.csv | 8a863ea57f368f292e349ef7417d1975c8001b5f76379b2a5bd7e35fe5e7ac65 |
| sample-data/ModelParameters.csv | 7edf9fc749c05020f2395220924bf3de59fc1b79a4d756c7e0e0adf337e2bd65 |
| sample-data/generation_manifest.json | 8e4604144c1d88b12b6d30292eb170e1c555c26f18db9e9dc33a4f8925f3fece |
| validation/underlying_reference_path.json | cefdfe869b1ae5b530bd342e2c864109157391128456544da1fc7c67755f8321 |

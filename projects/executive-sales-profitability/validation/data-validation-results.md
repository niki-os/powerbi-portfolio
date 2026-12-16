# Dataset validation results

Independent CSV validation for Harborline Supply. This file does not test DAX, calculation groups, report visuals, or interactions.

Seed `20251215`. Generator version `1.0.0`. Lines `12000`. Orders `4008`. Budget rows `575`.

## Hand-worked examples

A quantity of 1 at $19.99 with a 7.5% discount rounds the discount half up from $1.49925 to $1.50. Net revenue is $18.49. At an $8.00 unit cost, gross profit is $10.49.

A rate difference of 0.38 minus 0.40 is -0.02. The percentage-point measure is -2.0 and displays as -2.0 pp. The same scaling returns 2.0, 0.0, and blank.

## January–November 2026

- Net revenue $1,237,645.15 versus budget $1,078,794.58. Attainment 114.72%.
- Prior-year net revenue $944,789.76. Revenue growth 31.00%.
- Gross profit $334,554.80 versus prior $348,471.46. Gross profit growth -3.99%.
- Gross margin 27.03% versus budget margin 40.79%. Margin gap -13.76 pp.

## Pattern results

- Pass: Net revenue exceeds budget
- Pass: Net revenue exceeds the prior-year period
- Pass: Gross margin is below the budget margin
- Pass: Gross profit growth is slower than revenue growth
- Pass: South exceeds its revenue plan
- Pass: Midwest is below its revenue plan
- Pass: Furniture discount rate is higher than the prior year
- Pass: Furniture margin is lower than the prior year
- Pass: Technology unit cost is higher than the prior year
- Pass: Technology revenue growth exceeds profit growth
- Pass: Partner discount rate is higher than Direct
- Pass: Partner margin is lower than Direct

## Budget coverage

The full grid is 576 month × category × region cells. The file contains 575. The only missing cell is West × Technology Accessories × January 2024.

A context that includes that cell is incomplete. Available budget can be identified, and variance and attainment stay blank. January–November 2026 does not include the cell, so its budget comparison is complete. December 2026 budget is complete and is outside that headline window.

Channel, product, account, and segment filters are unsupported budget grain. Their budget measures stay blank. No zero-valued budget row is present. A stored zero would count as coverage and would make attainment blank when the budget amount is zero.

## Gross profit bridge

For January–November 2026 versus the same dates in 2025, prior gross profit plus the gross-sales change, the discount effect, and the cost effect equals current gross profit to the cent.


# Synthetic test datasets

All datasets use an average reservoir pressure Pr = 2,000 psia and four
flowing bottom-hole pressures. Expected values were calculated outside the
application (closed-form equations and `numpy.polyfit`) and are stored as
literal numbers in `synthetic.py`.

| Test | Pwf (psia) | Δp² = Pr² − Pwf² (psia²) |
| --- | --- | --- |
| 1 | 1,800 | 760,000 |
| 2 | 1,600 | 1,440,000 |
| 3 | 1,400 | 2,040,000 |
| 4 | 1,200 | 2,560,000 |

## Dataset A: exact

Rates generated from q = 0.05 × (Δp²)^0.80 with no noise:
2,532.917, 4,223.378, 5,580.513 and 6,692.093 Mscf/d.

| Quantity | Expected | Tolerance |
| --- | --- | --- |
| n | 0.80 | relative 1e-9 |
| C | 0.05 Mscf/d/(psia²)^n | relative 1e-9 |
| R² (log scale) | 1 | absolute 1e-12 |
| RMSE (log scale) | 0 | absolute 1e-9 |
| AOF = 0.05 × 2000^1.6 | 9,563.525 Mscf/d | relative 1e-9 |
| Rate at Pwf = 1,000 psia | 7,597.435 Mscf/d | relative 1e-9 |

The tolerance only allows for floating-point rounding.

## Dataset B: realistic scatter

Dataset A rates multiplied by 1.03, 0.97, 1.02 and 0.99, then rounded to
0.1 Mscf/d: 2,608.9, 4,096.7, 5,692.1 and 6,625.2 Mscf/d.

| Quantity | Expected | Tolerance |
| --- | --- | --- |
| n | 0.778105 | relative 1e-6 |
| C | 0.0684616 | relative 1e-6 |
| R² (log scale) | 0.996336 | relative 1e-6 |
| RMSE (log scale, divide by N) | 0.021630 | relative 1e-6 |
| Standard error of n (N − 2) | 0.033365 | relative 1e-6 |
| 95% interval of n (t = 4.3027, 2 dof) | 0.6345 to 0.9217 | relative 1e-6 |
| AOF | 9,387.31 Mscf/d | relative 1e-6 |

R² is 0.996, yet n could be anywhere from 0.63 to 0.92. This is why the
application reports the confidence interval of n beside R².

## Boundary datasets

Built in the tests from exact rates: n = 0.5 and n = 1.0 (no range
warning), n = 0.45 and n = 1.10 (range warning), a three-point subset
(warning, very wide interval of n), and rates that fall as drawdown rises
(fitted n below zero, fit rejected).

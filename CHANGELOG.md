# Changelog

## 0.2.0 - 2026-11-28

- Electricity network charges and levies from Eurostat `nrg_pc_205_c` (Germany, 2025, band by the
  chain's annual electricity use): `bhlcoh.grid_charges`, `CostInputs.grid_charges`
  (`none` | `exempt_electrolyser` | `all`) and `grid_levies` (non-VAT taxes/levies, upper bound).
  The `exempt_electrolyser` case follows section 118(6) EnWG (electrolysers commissioned by August
  2029: no network access charges for 20 years).
- Dispatch results now carry the electrolyser's share of electricity (`electrolyser_mwh_per_mwh_heat`).
- New results `results/grid_charges.csv` (10 MW central and 100 MW integrated) and figure
  `07_grid_charges.png`; README section. Defaults unchanged: all v0.1 results reproduced exactly.
- 3 new tests (22).

## 0.1.0 - 2026-11-07

- First release: LCOH of six biomass gasification chains vs natural gas, break-even prices,
  tornado, Monte Carlo, scale sweep.

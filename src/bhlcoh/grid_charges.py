"""Electricity network charges and levies on top of the day-ahead price (v0.2.0).

Data: Eurostat ``nrg_pc_205_c`` *Electricity prices components for non-household
consumers* (annual, Germany, EUR/kWh, CC BY 4.0), bundled as
``data/sources/eurostat_nrg_pc_205_c_DE.json``. The consumption band is chosen
from the chain's annual electricity use (heat MW x FLH x MWh_el per MWh_heat).

Scenarios (``CostInputs.grid_charges``):

* ``"none"`` - day-ahead price only (v0.1 central case, unchanged);
* ``"exempt_electrolyser"`` - Eurostat network costs on all electricity *except*
  the electrolyser's: under section 118(6) EnWG, electrolysers commissioned within
  18 years of 4 August 2011 (i.e. by August 2029) are freed from network access
  charges for 20 years, and the re-injection condition of sentence 3 does not
  apply to water electrolysis (EnWG as published on gesetze-im-internet.de,
  read 2026-11-28);
* ``"all"`` - network costs on all electricity (no exemption, e.g. a plant
  commissioned after the window).

``CostInputs.grid_levies = True`` adds every non-VAT tax, fee and levy Eurostat
reports for the band (2025 band IG: 25.8 EUR/MWh, of which the standard
electricity tax 20.5). It is an **upper bound**: Eurostat's allowance fields
for Germany are zero, so reliefs such as reduced rates or refunds for
electrolysis and manufacturing are not netted out. VAT is excluded (recoverable).

On a day-ahead price the network-cost scenario is the electricity analogue of
the gas reference, whose Eurostat band-I4 price "excluding taxes and levies"
already contains gas network costs.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Dict

DATA = Path(__file__).resolve().parents[2] / "data" / "sources" / "eurostat_nrg_pc_205_c_DE.json"
MODES = ("none", "exempt_electrolyser", "all")
# Eurostat bands by annual consumption (MWh): lower bound inclusive
BANDS = (
    (0.0, "MWH_LT20"), (20.0, "MWH20-499"), (500.0, "MWH500-1999"), (2000.0, "MWH2000-19999"),
    (20000.0, "MWH20000-69999"), (70000.0, "MWH70000-149999"), (150000.0, "MWH_GE150000"),
)
BAND_SHORT = {"MWH_LT20": "IA", "MWH20-499": "IB", "MWH500-1999": "IC", "MWH2000-19999": "ID",
              "MWH20000-69999": "IE", "MWH70000-149999": "IF", "MWH_GE150000": "IG"}
DEFAULT_YEAR = "2025"


@lru_cache(maxsize=1)
def _data() -> dict:
    return json.loads(DATA.read_text())


def band_for(annual_mwh: float) -> str:
    """Eurostat non-household consumption band code for an annual consumption in MWh."""
    if annual_mwh < 0:
        raise ValueError("annual consumption must be >= 0")
    code = BANDS[0][1]
    for lo, c in BANDS:
        if annual_mwh >= lo:
            code = c
    return code


def components(annual_mwh: float, year: str = DEFAULT_YEAR) -> Dict[str, float]:
    """Network costs and non-VAT taxes/levies (EUR/MWh) for the band of ``annual_mwh``."""
    band = band_for(annual_mwh)
    v = _data()["values"][band][str(year)]
    if v["NETC"] is None or v["TAX_FEE_LEV_CHRG"] is None or v["VAT"] is None:
        raise ValueError(f"Eurostat has no {year} value for band {band}")
    return {
        "band": BAND_SHORT[band],
        "network_eur_mwh": 1000.0 * v["NETC"],
        "levies_non_vat_eur_mwh": 1000.0 * (v["TAX_FEE_LEV_CHRG"] - v["VAT"]),
        "electricity_tax_eur_mwh": 1000.0 * v["TAX_ENV"],
        "energy_supply_eur_mwh": 1000.0 * v["NRG_SUP"],
    }


def charges_per_mwh_heat(el_mwh_per_mwh_heat: float, electrolyser_mwh_per_mwh_heat: float,
                         heat_mw: float, flh: float, mode: str = "none", levies: bool = False,
                         year: str = DEFAULT_YEAR) -> Dict[str, float]:
    """Network and levy cost in EUR per MWh of heat for one chain."""
    if mode not in MODES:
        raise ValueError(f"grid_charges must be one of {MODES}")
    if electrolyser_mwh_per_mwh_heat > el_mwh_per_mwh_heat + 1e-9:
        raise ValueError("electrolyser electricity exceeds total electricity")
    annual = el_mwh_per_mwh_heat * heat_mw * flh
    if mode == "none" and not levies:
        return {"network": 0.0, "levies": 0.0, "band": BAND_SHORT[band_for(annual)], "annual_mwh": annual}
    comp = components(annual, year)
    charged = el_mwh_per_mwh_heat - (electrolyser_mwh_per_mwh_heat if mode == "exempt_electrolyser" else 0.0)
    network = 0.0 if mode == "none" else charged * comp["network_eur_mwh"]
    lev = el_mwh_per_mwh_heat * comp["levies_non_vat_eur_mwh"] if levies else 0.0
    return {"network": network, "levies": lev, "band": comp["band"], "annual_mwh": annual}

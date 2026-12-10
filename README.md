# OPCOM PZU for Home Assistant

Custom Home Assistant integration that reads OPCOM day-ahead market (PZU) prices and highlights the cheapest continuous charging window. It does not control chargers.

## Data and limits

Prices are requested from OPCOM's published PIP CSV export route:

`https://www.opcom.ro/rapoarte-pzu-raportPIP-export-csv/{day}/{month}/{year}/ro?resolution=60`

OPCOM announced the CSV export route on its website. The `resolution=60` query returns hourly CSV data (`PT60M`); this was checked against a live OPCOM response on 10 December 2026. Polling is intentionally conservative (30 minutes), and last good data remains available after temporary failures.

OPCOM prices are wholesale PZU prices in lei/MWh. They are not the amount billed by Hidroelectrica and the integration does not add taxes or represent the result as a guaranteed bill price. The current public *Viitor Hidro* offer for Delgaz Grid, low voltage, lists **1.27444 lei/kWh including VAT**, but this offer applies to new household customers contracting during 1–31 December 2026, and the customer's signed contract may have different terms. Enter the actual final price from your bill in the integration options if you want a separate flat-contract estimate. If left blank, contract cost stays unavailable. Since that offer is flat rather than hourly indexed, it cannot change the cheapest-hour ranking.

The recommended window is selected from the next delivery day's contiguous hourly PZU prices. Default duration is one hour and charger power is 2.2 kW. Both are configurable. The PZU energy-cost estimate is simply the wholesale price multiplied by energy used; it excludes network charges, taxes, supplier price, and other bill components.

Times are anchored to the OPCOM delivery calendar (`Europe/Berlin`) and converted to Home Assistant's configured timezone. The integration uses elapsed UTC hours to handle 23/25-hour DST days and repeated/missing local clock hours.

## Install

This project is hosted at [daniel-fedeles/opcompzu](https://github.com/daniel-fedeles/opcompzu). Add that repository as a custom Marketplace integration, or install `custom_components/opcom_pzu` manually and restart Home Assistant.

## Configure

Add **OPCOM PZU** under Settings → Devices & services → Add integration. Set required charging duration, charger power, and optionally the flat final price shown on your own electricity bill. This project is configured for the Hidroelectrica Viitor Hidro / Delgaz Grid use case, but it does not assume the public offer price matches an existing customer's contract.

## Entities

- **Încarcă acum** (binary sensor): `on` during the cheapest contiguous window for the current delivery day, based on the configured charging duration; `off` at other times. It is unavailable when today's PZU prices or a valid window are missing. This is advice only and never controls a charger.
- Current PZU wholesale price (lei/MWh), when a current-day series is available.
- Next available PZU interval (lei/MWh).
- Cheapest continuous window tomorrow (start time; price details and interval list in attributes).
- Estimated wholesale energy cost for that window at the configured charging power.
- Optional flat contract-price reference and flat cost for the same energy, only when configured by the user.
- Last successful data update.

Tomorrow's PZU results may not be available until OPCOM publishes them. Until then, recommendation entities remain unavailable; the integration does not substitute guesses.

The binary sensor evaluates today's prices. It may remain `off` if the day's cheapest window has already passed; it does not predict whether a later, unpublished delivery day will be cheaper.

## Development

Run the unit checks with `python -m unittest discover -s tests`. GitHub Actions also runs the Home Assistant Hassfest and HACS validation actions.

## Sources

- OPCOM announcement of the PIP CSV route: https://www.opcom.ro/anunturi-stiri-pp/ro/1
- OPCOM PIP and traded volume reports: https://www.opcom.ro/grafice-ip-raportPIP-si-volumTranzactionat/ro
- Home Assistant Marketplace integration publishing guide: https://contributors.home-assistant.io/marketplace/guides/integrations/
- Hidroelectrica / POSF Viitor Hidro December 2026 offer: https://posf.ro/comparator/files/furnizori/1795791682oferta_tip_casnic_VIITOR%20HIDRO_C3-0112-3112.pdf

This community integration is not affiliated with OPCOM, Hidroelectrica, Delgaz Grid, or the Home Assistant project.

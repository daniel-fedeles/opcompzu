# Changelog

## 0.1.4

- Fix the options flow on current Home Assistant versions and reload the integration after saving options.

## 0.1.3

- Add the “Charge now” / “Încarcă acum” binary sensor, on only during the cheapest configured charging window for the current delivery day.
- Refresh the sensor state every minute so its on/off boundary is not delayed by price polling.

## 0.1.2

- Fix Home Assistant 2026 config form schema serialization for the optional contract price.

## 0.1.1

- Prevent an unfinished setup form from blocking later configuration attempts.

## 0.1.0

- Initial local implementation of OPCOM PZU price ingestion and cheapest charging-window sensors.
- Add config flow, options, diagnostics, English and Romanian translations, GitHub validation workflows, and unit tests.

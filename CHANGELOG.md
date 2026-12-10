# Changelog

## 0.1.7

- Use Home Assistant's supported `any` step for the optional contract price selector.
- Fix selector validation that prevented the integration from loading on Home Assistant 2026.12.

## 0.1.6

- Fix the integration manifest so Home Assistant Hassfest accepts it.
- Keep the minimum Home Assistant version in the HACS repository metadata.

## 0.1.5

- Rebuild setup and options forms with Home Assistant's current Probatio schema and number selectors.
- Prefill saved settings through Home Assistant's suggested-values helper and reload after saving options.

## 0.1.4

- Fix the options flow on current Home Assistant versions and reload the integration after saving options.

# Passive Privacy Visor

An eye-safe, entirely passive wearable mask designed to disrupt automated facial landmark detection and create cyberpunk aesthetic effects in consumer camera recordings without active electronics.

![Front layout of the passive privacy visor](assets/visor-layout.svg)

This is **not** an invisibility device and does not guarantee anonymity or defeat every face-recognition system. A camera may still identify someone from exposed features, body shape, clothing, voice, location, or gait. The effect depends on the camera, distance, focus, compression, and lighting.

The sourced design is complete, but it has not yet been physically built or safety-certified. This repository contains no real safety or camera results: the files in `tests/fixtures/` are invented test data. Validate the first unit while seated and with a helper, following [the safety rules](docs/safety.md), before considering any further use.

## Highlights

- **100% Passive & Eye-Safe:** No LEDs, lasers, or batteries near the eyes; combines steel mesh, angled tulle screens, and retroreflective accents
- **Modular Overlay:** Removable external components mount on the outside of an adjustable mesh faceguard without cutting or drilling it
- **Checked Bill of Materials:** Polish component sourcing and delivered-price calculations in `data/bom.json` (prices checked 2026-08-30; they can change)
- **Testing & Safety Suite:** Automated safety gate checks and structured evaluation protocols for camera testing

## Quick Start

Calculate bill of materials and verify test suites:

```bash
python3 scripts/budget.py --profile all
python3 -m unittest discover -s tests
```

## Documentation

- [Design Specification](docs/design.md)
- [Safety Rules](docs/safety.md)
- [Build Guide](docs/build.md)
- [Polish Bill of Materials](docs/bom-pl.md)
- [Camera Test Plan](docs/test-plan.md)

## License

MIT. This is an experimental art/privacy prototype, not certified personal protective equipment, medical advice, or a promise of anonymity.

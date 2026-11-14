# Passive Privacy Visor

An eye-safe, entirely passive wearable mask designed to disrupt automated facial landmark detection and create cyberpunk aesthetic effects in consumer camera recordings without active electronics.

![Front layout of the passive privacy visor](assets/visor-layout.svg)

## Highlights

- **100% Passive & Eye-Safe:** No LEDs, lasers, or batteries near the eyes; combines steel mesh, angled tulle screens, and retroreflective accents
- **Modular Overlay:** Removable external components mount securely onto standard protective faceguards
- **Verified Bill of Materials:** Real-world verified component sourcing and local pricing calculations in `data/bom.json`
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

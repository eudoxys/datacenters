# Package

- [x] Eudoxys package conventions: packaging, CLI, tests, CI, docs (see `MANIFEST.md`)

- [x] County loads by state, county, and year (see `datacenters.datacenters.Datacenters`)

- [x] Review notebook by BA, state, county, and year (see `datacenters/_review/README.md`)

- [x] Weather-dependent cooling load, #8 part 2 (see `datacenters.cooling` and `DESIGN.md`)

- [x] Regenerate the inventories with Epoch AI facility power (`python3 -m datacenters._history`)

- [x] Curate cooling types for Google's sites, #21 (`datacenters/data/facilities.csv`)

- [x] Load years 2018-2025 from the yearly inventories, #6 (see `Datacenters.inventory_path`)

- [x] Lower the cutoff to 40 MW and add sites that Epoch AI does not track, #25 (`datacenters/data/supplement.csv`)

- [x] Cache of the hourly county loads, #30 (see `datacenters.datacenters`)

- [x] Data center energy in EIA-861 industrial sales by state, eudoxys/loads#94 (see `Datacenters.industrial_MWh`)

- [ ] Fill the gaps of `datacenters/data/supplement.csv` (list in `datacenters/data/README.md`)

- [ ] Curate cooling types for the other 65 facilities (`datacenters/data/README.md`)

- [x] First release (`26.12.0`, 2026-12-27)

- [ ] Release with the load years from 2018, the 40 MW cutoff and the sites that Epoch AI does not track (not in `26.12.0`)

# Data and model

These items are tracked as [issues](https://github.com/eudoxys/datacenters/issues).

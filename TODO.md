# Package

- [x] Eudoxys package conventions: packaging, CLI, tests, CI, docs (see `MANIFEST.md`)

- [x] County loads by state, county, and year (see `datacenters.datacenters.Datacenters`)

- [x] Review notebook by BA, state, county, and year (see `datacenters/_review/README.md`)

- [x] Weather-dependent cooling load, #8 part 2 (see `datacenters.cooling` and `DESIGN.md`)

- [x] Regenerate the inventories with Epoch AI facility power (`python3 -m datacenters._history`)

- [x] Curate cooling types for Google's sites, #21 (`datacenters/data/facilities.csv`)

- [x] Load years 2018-2025 from the yearly inventories, #6 (see `Datacenters.inventory_path`)

- [x] Add data centers missing from the 2018 inventory, #25 (`datacenters/data/supplement.csv`)

- [ ] Extend `datacenters/data/supplement.csv` to 2019 and later without double counting the Epoch AI buildings

- [ ] Curate cooling types for the other 41 facilities (`datacenters/data/README.md`)

- [ ] First release (`26.12.0` or later) after repository settings: GitHub Pages from Actions, delete branches on merge

# Data and model

These items are tracked as [issues](https://github.com/eudoxys/datacenters/issues).

# Package

- [x] Eudoxys package conventions: packaging, CLI, tests, CI, docs (see `MANIFEST.md`)

- [x] County loads by state, county, and year (see `datacenters.datacenters.Datacenters`)

- [ ] First release (`26.12.0` or later) after repository settings: GitHub Pages from Actions, delete branches on merge

# Data

- [ ] Record the source URL and retrieval date of `datacenters/data/us_2026.csv`

- [ ] Resolve the county of Meta Hyperion and CoreWeave Helios (coordinates fall outside the reported county)

- [ ] Put reported power on one basis (IT load or total facility power)

- [ ] Inventory vintages other than 2026, or construction history for earlier years

# Model

- [ ] Load factor and completion ramp from a documented source instead of the 1.0 and step assumptions

- [ ] Hourly load shape (`loadshape`, as in `loads.industry.Industry`)

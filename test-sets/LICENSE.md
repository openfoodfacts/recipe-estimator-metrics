# Licence of the test sets and results

The test sets in `test-sets/input` and the results in `test-sets/results` are built from the [Open Food Facts](https://world.openfoodfacts.org) database.
Like the database, they are made available under the [Open Database License (ODbL) v1.0](https://opendatacommons.org/licenses/odbl/1-0/), and their individual contents
under the [Database Contents License (DbCL) v1.0](https://opendatacommons.org/licenses/dbcl/1-0/). See https://world.openfoodfacts.org/data.

Exceptions:

- `efsa-rpc-*`: derived from the disaggregation table of the EFSA Raw Primary Commodity (RPC) model 2, published under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
  (Di Piazza et al., 2026, *EFSA Supporting Publications*, EN-10066, https://doi.org/10.2903/sp.efsa.2026.EN-10066; annexes: https://zenodo.org/records/19455832).
  The recipes are adapted (ingredients parsed with Open Food Facts, nutrition facts computed from the recipes); this adaptation is not endorsed by EFSA.
- `uk-fooddb-2019-*`: built from the data published with Clark et al. (2022). These test sets are not redistributed (terms of the Oxford University Research Archive deposit),
  and are excluded from the repository.

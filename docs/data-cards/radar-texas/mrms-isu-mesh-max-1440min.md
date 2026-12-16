# Data card: MRMS MESH_Max_1440min, Iowa State mtarchive, 2019-09-28 to 2020-10-13

| Field | Value |
| --- | --- |
| Source | Iowa Environmental Mesonet mtarchive, `https://mtarchive.geol.iastate.edu/YYYY/MM/DD/mrms/ncep/MESH_Max_1440min/` (NOAA NSSL/NCEP MRMS products, archived by Iowa State University) |
| Fetched | 2026-12-13 ({'ok': 363, 'missing': 41, 'error': 3}; days without a file within 60 min of 12 UTC are missing) |
| Licence | NOAA product, public domain; archive by Iowa State University, attribution asked |
| Coverage | 2019-09-28 to 2020-10-13; Texas box 25.5-37 N, 107-93 W, >= 19 mm |
| Cut | one file per day, the one nearest 12 UTC; its offset in minutes is stored per day |

Known biases and limits:

- Window shifted by up to 60 minutes on some days (irregular file times).
- Before MRMS v12.0 (2020-10-14); MESH formula unchanged as far as the release notes say (checked #1).
- Retention risk: the Iowa Environmental Mesonet announced on 2026-08-09 that it is scaling back its MRMS archive and may reprocess it (run 3 check #65; still listed on 2026-12-13). The cached daily cuts under `data/cache/mrms-isu/` and their manifest are kept so that a rebuild does not depend on the server; they cannot be fetched again if the archive goes.

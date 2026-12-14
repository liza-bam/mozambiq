"""The censored-years sensitivity: how samples are formed and the neighbour check."""

import pandas as pd

from crc_lab.wind import censored_years as cy


def _table() -> tuple[pd.DataFrame, list[dict]]:
    rows = []
    for year in range(2000, 2020):
        cens = year < 2010  # station A: half its years at the floor
        rows.append(
            {"station": "A", "year": year, "T_ms": 13.25 if cens else 30.0, "T_censored": cens}
        )
        rows.append({"station": "B", "year": year, "T_ms": 28.0, "T_censored": False})
    stations = [
        {"station": "A", "name": "a", "latitude": 30.0, "longitude": -100.0},
        {"station": "B", "name": "b", "latitude": 30.1, "longitude": -100.0},
    ]
    return pd.DataFrame(rows), stations


def test_variants_drop_censored_years_or_stations():
    am, _ = _table()
    v = cy.variants(am, ["A", "B"])
    assert len(v["as_built"]["A"]) == 20 and min(v["as_built"]["A"]) == 13.25
    assert v["censored_as_missing"]["A"] == [30.0] * 10
    assert "A" not in v[f"limit_{cy.LIMIT:g}"] and "B" in v[f"limit_{cy.LIMIT:g}"]


def test_neighbour_check_reads_the_neighbour_in_censored_years():
    am, stations = _table()
    share = am["T_censored"].groupby(am["station"]).mean()
    (row,) = cy.neighbours(am, stations, share)
    assert row["neighbour"] == "B" and row["years_censored_here_only"] == 10
    assert row["neighbour_median_in_those_years_ms"] == 28.0
    assert row["median_ratio_both_measured"] == round(30.0 / 28.0, 2)


def test_build_leaves_censored_years_out_of_the_sample():
    from crc_lab.wind.build import t_values

    rows = [
        {"T_ms": 13.25, "T_censored": True},
        {"T_ms": 30.0, "T_censored": False},
        {"T_ms": None, "T_censored": False},
    ]
    assert t_values(rows) == [30.0]
    assert t_values(rows, at_floor=True) == [13.25, 30.0]


def test_region_samples_leave_censored_years_out(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq

    from crc_lab.wind.regions import samples_from

    path = tmp_path / "am.parquet"
    pq.write_table(
        pa.table(
            {
                "station": ["A", "A", "A", "B"],
                "T_ms": [13.25, 30.0, None, 25.0],
                "T_censored": [True, False, False, False],
            }
        ),
        path,
    )
    assert samples_from(path, ["A"]) == {"A": [30.0]}
    assert samples_from(path, ["A"], at_floor=True) == {"A": [13.25, 30.0]}

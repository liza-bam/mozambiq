"""JRC as a regression test: unchanged publisher files are used again, a cut download continues,
the profiles name what they cover, and a failed re-run fails the command."""

import hashlib
import io
import json
import sys
from pathlib import Path

import pytest

from data_source_check import build, monitor
from data_source_check.assessments import jrc_flood
from data_source_check.reference import jrc_flood as reference

URL = "https://example.org/efas/Europe_RP20_filled_depth.tif"
BYTES = b"publisher bytes " * 64


def held_copy(root: Path, name: str = "Europe_RP20_filled_depth.tif", data: bytes = BYTES,
              etag: str = '"a"') -> Path:  # fmt: skip
    path = root / "jrc-flood" / "original" / "efas" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    url = URL.rsplit("/", 1)[0] + "/" + name
    sidecar = {
        "url": url,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "retrieved_at": "2026-11-17T00:00:00Z",
        "last_modified": "Tue",
        "etag": etag,
    }
    path.with_name(name + ".json").write_text(json.dumps(sidecar))
    return path


def answer(etag: str = '"a"', length: int = len(BYTES)) -> dict:
    return {"status": 200, "etag": etag, "last_modified": "Tue", "length": length}


def staged(tmp_path: Path, name: str = "Europe_RP20_filled_depth.tif") -> Path:
    return tmp_path / "staging" / "jrc-flood" / "original" / "efas" / name


def test_an_unchanged_held_copy_is_linked_into_staging_and_says_so(tmp_path: Path) -> None:
    held = held_copy(tmp_path / "cache")
    asked = []
    count = monitor.refresh_copies(
        "jrc-flood",
        tmp_path / "staging",
        tmp_path / "cache",
        lambda url: asked.append(url) or answer(),
        "2026-12-12T10:00:00Z",
    )
    target = staged(tmp_path)
    assert count == {"kept": 0, "linked": 1, "dropped": 0} and asked == [URL]
    assert target.read_bytes() == BYTES and target.stat().st_ino == held.stat().st_ino
    note = json.loads(target.with_name(target.name + ".json").read_text())
    assert note["unchanged_per_head_at"] == "2026-12-12T10:00:00Z"
    assert note["retrieved_at"] == "2026-11-17T00:00:00Z"  # the copy keeps its own date


def test_answers_the_monitor_already_has_are_not_asked_again(tmp_path: Path) -> None:
    held_copy(tmp_path / "cache")

    def never(url: str) -> dict:
        raise AssertionError(url)

    count = monitor.refresh_copies("jrc-flood", tmp_path / "staging", tmp_path / "cache", never,
                                   "now", heads={URL: answer()})  # fmt: skip
    assert count["linked"] == 1


@pytest.mark.parametrize(
    "now",
    [answer(etag='"b"'), answer(length=len(BYTES) + 1), {"status": 404}, {"status": None}],
    ids=["new ETag", "new length", "gone", "no answer"],
)
def test_a_copy_the_publisher_may_have_changed_is_not_used(tmp_path: Path, now: dict) -> None:
    held_copy(tmp_path / "cache")
    count = monitor.refresh_copies("jrc-flood", tmp_path / "staging", tmp_path / "cache",
                                   lambda url: now, "now")  # fmt: skip
    assert count == {"kept": 0, "linked": 0, "dropped": 0}
    assert not staged(tmp_path).exists()


def test_a_held_copy_whose_bytes_changed_on_disk_is_not_used(tmp_path: Path) -> None:
    held = held_copy(tmp_path / "cache")
    held.write_bytes(BYTES[::-1])  # same length, other bytes
    count = monitor.refresh_copies("jrc-flood", tmp_path / "staging", tmp_path / "cache",
                                   lambda url: answer(), "now")  # fmt: skip
    assert count["linked"] == 0 and not staged(tmp_path).exists()


def test_a_staged_copy_is_kept_when_unchanged_and_dropped_when_changed(tmp_path: Path) -> None:
    held_copy(tmp_path / "staging")
    keep = monitor.refresh_copies("jrc-flood", tmp_path / "staging", tmp_path / "cache",
                                  lambda url: answer(), "now")  # fmt: skip
    assert keep == {"kept": 1, "linked": 0, "dropped": 0} and staged(tmp_path).exists()
    drop = monitor.refresh_copies("jrc-flood", tmp_path / "staging", tmp_path / "cache",
                                  lambda url: answer(etag='"b"'), "now")  # fmt: skip
    assert drop == {"kept": 0, "linked": 0, "dropped": 1} and not staged(tmp_path).exists()


def test_the_readme_is_always_fetched_again(tmp_path: Path) -> None:
    held_copy(tmp_path / "staging", name="README.txt")
    held_copy(tmp_path / "cache", name="README.txt")
    count = monitor.refresh_copies("jrc-flood", tmp_path / "staging", tmp_path / "cache",
                                   lambda url: answer(), "now")  # fmt: skip
    assert count == {"kept": 0, "linked": 0, "dropped": 1}
    assert not staged(tmp_path, "README.txt").exists()


def test_sources_without_held_originals_are_left_alone(tmp_path: Path) -> None:
    assert monitor.refresh_copies("ghcnh", tmp_path / "s", tmp_path / "c", None, "now") == {
        "kept": 0, "linked": 0, "dropped": 0}  # fmt: skip


class Served(io.BytesIO):
    def __init__(self, data: bytes, status: int, headers: dict[str, str]) -> None:
        super().__init__(data)
        self.status, self.headers = status, headers

    def __enter__(self) -> "Served":
        return self


class Cut(Served):
    """Serves 100 bytes, then the connection times out."""

    def read(self, size: int | None = -1) -> bytes:
        if self.tell():
            raise TimeoutError("cut")
        return super().read(100)


def test_a_cut_download_continues_from_where_it_stopped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    whole = {"content-length": str(len(BYTES)), "etag": '"a"', "last-modified": "Tue"}
    asked: list[dict | None] = []

    def first_cut(url: str, headers: dict | None = None) -> Served:
        asked.append(headers)
        if headers is None:
            served = Cut(BYTES, 200, whole)
            return served
        start = int(headers["Range"].split("=")[1].rstrip("-"))
        return Served(BYTES[start:], 206, {"content-length": str(len(BYTES) - start)})

    monkeypatch.setattr(reference, "_get", first_cut)
    monkeypatch.setattr(reference.time, "sleep", lambda s: None)
    path = tmp_path / "copy.tif"
    record = reference.fetch(URL, path, live=True)
    assert path.read_bytes() == BYTES and record["etag"] == '"a"'
    assert asked == [None, {"Range": "bytes=100-", "If-Range": '"a"'}]
    assert not list(tmp_path.glob("*.part*"))


def test_a_part_is_replaced_when_the_server_sends_the_whole_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "copy.tif"
    path.with_name("copy.tif.part").write_bytes(b"old bytes of another version")
    path.with_name("copy.tif.part.json").write_text(json.dumps({"etag": '"old"'}))
    whole = {"content-length": str(len(BYTES)), "etag": '"a"'}
    monkeypatch.setattr(reference, "_get", lambda url, headers=None: Served(BYTES, 200, whole))
    reference.fetch(URL, path, live=True)
    assert path.read_bytes() == BYTES


def test_a_download_shorter_than_stated_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    stated = {"content-length": str(len(BYTES) + 5), "etag": '"a"'}
    monkeypatch.setattr(reference, "_get", lambda url, headers=None: Served(BYTES, 200, stated))
    with pytest.raises(RuntimeError, match="publisher states"):
        reference.fetch(URL, tmp_path / "copy.tif", live=True)
    assert not (tmp_path / "copy.tif").exists()


def test_profiles_name_their_areas() -> None:
    ids = {name: [a.id for a in areas] for name, areas in jrc_flood.PROFILE_AREAS.items()}
    assert ids["full"] == ["glofas-houston", "glofas-austin", "glofas-fremont", "efas-rhine"]
    assert "glofas-tx" in ids["extended"] and "glofas-tx" not in ids["full"]
    assert set(ids["quick"]) < set(ids["full"])
    assert build.PROFILES == ("quick", "full", "extended")


def test_a_failed_rerun_fails_the_command(monkeypatch: pytest.MonkeyPatch) -> None:
    report = {"reruns": [{"source": "jrc-flood", "failed": "TimeoutError: cut"}],
              "sources": [], "needs_attention": False}  # fmt: skip
    monkeypatch.setattr(monitor, "run", lambda **kw: report)
    monkeypatch.setattr(sys, "argv", ["monitor", "--only", "jrc-flood"])
    with pytest.raises(SystemExit) as ended:
        monitor.main()
    assert ended.value.code == 1


@pytest.mark.parametrize("profile", ["full", "extended"])
def test_full_and_extended_runs_can_be_accepted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, profile: str
) -> None:
    staging, page = tmp_path / "staging", tmp_path / "page"
    (staging / "page-data" / "records").mkdir(parents=True)
    (page / "records").mkdir(parents=True)
    fresh = build.load_records("jrc-flood") | {"profile": profile}
    (staging / "page-data" / "records" / "jrc-flood.json").write_text(json.dumps(fresh))
    monkeypatch.setattr(monitor, "STAGING", staging)
    monkeypatch.setattr(build, "PAGE_DATA", page)
    monkeypatch.setattr(build, "build_inventory", lambda: None)
    monitor.accept("jrc-flood")
    assert json.loads((page / "records" / "jrc-flood.json").read_text())["profile"] == profile

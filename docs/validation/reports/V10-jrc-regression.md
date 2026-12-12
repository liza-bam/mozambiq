# Report V10: JRC flood as a regression test

Date: 2026-12-12 · crc-sdk 1.2.0, crc-framework 1.2.0 · branch `validation/jrc-regression` · awaiting review

Yuri asked on 12 December for the JRC re-run to become a regression test: small and run in minutes,
going forward as well as today. His choice: re-run the small boxes, use unchanged publisher files
again, and read the Texas box only on demand. The method's new section is "Regression runs and their
size" in [method.md](../method.md) §9.

## 1. Why

On 12 December two `--profile quick` re-runs on crc-sdk 1.2.0 both failed with
`TimeoutError: The read operation timed out`:

| Run | Ran for | Where it stopped |
| --- | --- | --- |
| first | 2 h 8 min (ended 02:01) | EFAS `Europe_RP30_filled_depth.tif`: 5,242,880 bytes of about 300 MB written, then nothing |
| second, under `caffeinate -i` | 2 h 38 min (ended 05:08) | the same file: 30,408,704 bytes written by 03:50, then nothing |

- **Sleep.** The machine's power log shows it entering "Maintenance Sleep" about every 18 minutes
  during both runs, on mains power, despite `caffeinate -i`.
- **Download speed.** With the machine held awake, a 20 MB range of the same file came at 430,548 B/s.
- **Size.** The reference reader holds each EFAS map whole: ten Europe-wide files of 272 to 350 MB. Each
  run downloaded them again into an empty staging folder, though copies fetched on 17 November sat in
  the published run's cache. A download cut part-way started again from the first byte.
- **Records.** Nothing was written to the staging records: `jrc-flood.json` there is still the run of
  25 November on 1.0.0.
- **Exit status.** The command ended with status 0 although its output said "re-run FAILED".

## 2. What changed

| Change | Where |
| --- | --- |
| Profiles `quick` (Houston, Rhine; cannot be published), `full` (the default: Houston, Austin, Fremont, Rhine and the box outside EFAS) and `extended` (`full` plus the Texas box; can be published). The records name their profile and, for `full`, what it leaves out | `assessments/jrc_flood.py` `PROFILE_AREAS`, `build.PROFILES`, `monitoring.ACCEPTABLE_PROFILES` |
| Unchanged publisher files used again: a copy held in staging or in the published cache is kept or linked only if a HEAD answer gives the same ETag (else Last-Modified) and length, and its SHA-256 still matches; any other staged copy is removed so the run fetches it. The README and tile index are always fetched again | `monitor.refresh_copies` |
| The records list every publisher file read, with ETag, Last-Modified, length and SHA-256 (`files`), and each check's provenance counts the copies used again (`reused_copies`, `checked_unchanged_at`) | `assessments/jrc_flood.py`, `reference/jrc_flood.py` `Copy.provenance` |
| A cut download continues with `Range` and `If-Range` (the ETag of the answer that began it); a 200 answer replaces the part; a file shorter than stated is refused | `reference/jrc_flood.py` `_download`, `fetch` |
| A failed re-run makes `monitor` exit 1 | `monitor.main` |

### Found while doing it

The monitor asked the publisher about none of JRC's files. Its list of files comes from a record's
`files` list or from per-file inputs that carry an ETag. JRC's records had neither: each check names the
dataset's address and a combined checksum. A JRC map rewritten at the publisher would therefore not have
made the assessment stale. From the next accepted JRC record the files are listed, so the monitor
checks them.

## 3. What it does not do

- The `full` profile no longer reads the Texas box. Its nine checks (`*[glofas-tx]`) will show as
  "no longer run" against the published records of 25 November. They come back only with
  `--profile extended`.
- CRC-022-JRC (time and memory of a state-sized read) is measured only by an `extended` run, and a
  `full` run leaves its status as it is.
- "Unchanged" rests on the publisher's headers. A file changed in place without a new ETag,
  Last-Modified or length would not be noticed. The checksum guards the copy on this disk, not the
  publisher's file.

## 4. Checks

- **New tests.** 17 offline tests in `tests/validation/test_data_source_check_jrc_regression.py` cover:
  - linking an unchanged copy, without a second HEAD request when the monitor already asked;
  - refusing a copy after a new ETag, a new length, "gone", no answer, or changed bytes on disk;
  - keeping or dropping a staged copy;
  - fetching the README again every time;
  - a download cut after 100 bytes continuing with a range request;
  - a part replaced when the server sends the whole file;
  - a short download refused;
  - the profiles' areas;
  - exit status 1 on a failed re-run;
  - `full` and `extended` runs accepted.
- **Existing tests.** All 166 earlier validation tests pass.
- **Live run** (12 December 2026, 09:58 to 10:02, crc-sdk 1.2.0 and crc-framework 1.2.0, under
  `caffeinate -dims`):
  - The run took 3 min 54 s and exited 0; the run's processes peaked at 1.36 GB of memory.
  - 54 publisher files were confirmed unchanged and used again. 4 were fetched again: the README and
    tile index (always), plus 2 that could not be confirmed. No EFAS map was downloaded.
  - All 39 checks were confirmed, in Houston, Austin, Fremont, the Rhine box and the box outside EFAS.
  - The record lists 35 publisher files.
  - Against the published records of 25 November (crc-sdk 1.0.0): the nine Texas-box checks show as
    no longer run, as intended, and no outcome moved.
  - Numbers moved in 21 checks, all in the way the 1.1.0 changes predict: pixels with one depth are now
    delivered and dry pixels are noted rather than requested. For example, Houston went from 252,578
    rows to 274,664, Rhine from 154,353 to 161,168, and Fremont from 9,369 to 9,828. In every area 0
    depths and 0 probabilities differ from the publisher's.
  - Staged in `data/cache/validation/staging/page-data/records/jrc-flood.json`; it awaits
    `just validation-accept jrc-flood`.

## 5. Next

Yuri reads the monitoring report and accepts the staged record. Later regression runs use the commands
below. It must run with the lid open, under
`caffeinate -dims` (with `-i` alone the machine slept), and with `SSL_CERT_FILE` set to certifi's bundle:

```sh
export SSL_CERT_FILE="$(env -u VIRTUAL_ENV uv run python -c 'import certifi; print(certifi.where())')"
caffeinate -dims env -u VIRTUAL_ENV just validation-monitor-rerun --only jrc-flood
# then, Yuri: just validation-accept jrc-flood
```

The ten EFAS copies of 17 November are held, so if JRC has not changed them none is downloaded.

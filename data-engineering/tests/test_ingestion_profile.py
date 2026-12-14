"""Offline checks using small files in pytest's temporary directory."""
import hashlib
from pathlib import Path
import sys
from zipfile import ZipFile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from download_datasets import INCIDENT_CSV, download, extract_incidents
from profile_data import profile, profile_file


def test_verified_download_and_offline_rerun(tmp_path):
    source = tmp_path / "published.csv"
    content = b"id,text\r\n1,test\r\n"
    source.write_bytes(content)
    raw = tmp_path / "raw" / "data.csv"
    digest = hashlib.sha256(content).hexdigest()
    download(source.as_uri(), raw, "sha256", digest)
    source.unlink()
    download(source.as_uri(), raw, "sha256", digest)
    assert raw.read_bytes() == content
    raw.write_bytes(b"existing file")
    with pytest.raises(ValueError, match="preserved"):
        download(source.as_uri(), raw, "sha256", digest)
    assert raw.read_bytes() == b"existing file"


def test_wrong_download_digest_leaves_no_raw_file(tmp_path):
    source = tmp_path / "source"
    source.write_bytes(b"unexpected")
    raw = tmp_path / "data.csv"
    with pytest.raises(ValueError, match="check"):
        download(source.as_uri(), raw, "md5", "0" * 32)
    assert not raw.exists()


def test_extract_preserves_member_and_rejects_conflicts(tmp_path):
    archive = tmp_path / "source.zip"
    content = b"number,status\r\n1,open\r\n"
    with ZipFile(archive, "w") as source:
        source.writestr(INCIDENT_CSV, content)
        source.writestr("other.txt", "extra")
    extract_incidents(archive)
    csv = tmp_path / INCIDENT_CSV
    assert csv.read_bytes() == content
    assert not (tmp_path / "other.txt").exists()
    csv.write_bytes(b"keep")
    with pytest.raises(ValueError, match="differs"):
        extract_incidents(archive)
    assert csv.read_bytes() == b"keep"


def test_profile_distinguishes_events_from_duplicates(tmp_path):
    path = tmp_path / "events.csv"
    original = b"number,count,state\nA,1,New\nA,2,?\nA,2,?\nB,3,\n"
    path.write_bytes(original)
    stats, _ = profile_file(path, "number", ["", "?"])
    assert stats["unique_nonmissing_ids"] == 2
    assert stats["duplicate_rows_after_first"] == 1
    assert stats["columns"]["state"]["missing_percent"] == 75
    assert stats["numeric_summary"]["count"]["mean"] == 2
    assert path.read_bytes() == original


def test_split_checks_detect_mismatches_and_shared_text(tmp_path):
    incidents = tmp_path / "raw/incidents"
    tickets = tmp_path / "raw/support_tickets"
    incidents.mkdir(parents=True)
    tickets.mkdir()
    (incidents / INCIDENT_CSV).write_text("number\nA\n")
    for split, ticket_id in [("train", 1), ("test", 2)]:
        (tickets / f"X_{split}.csv").write_text(f'id,text\n{ticket_id},"hello, world"\n')
        (tickets / f"y_{split}.csv").write_text("id,category_truth\n1,Support\n")
    report = profile(tmp_path)
    assert report["support_ticket_split_checks"]["train"]["text_and_label_ids_match_in_order"]
    assert report["support_ticket_split_checks"]["test"]["ids_only_in_labels"] == 1
    assert report["distinct_ids_in_both_splits"] == 0
    assert report["distinct_nonempty_texts_in_both_splits"] == 1

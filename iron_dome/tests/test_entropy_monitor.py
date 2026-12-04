#!/usr/bin/env python3

##########
# Import #
##########

import pytest

from unittest.mock import patch
from types import SimpleNamespace

from tests.conftest import entropy_monitor

###########
# Program #
###########

@pytest.mark.parametrize(
    "content, expected",
    [
        (b"", 0.0),
        (b"AAAA", 0.0),
        (b"ABAB", 1.0),
        (b"ABCD", 2.0),
        (b"ABCDEFGH", 3.0),
        (b"AAAB", 0.8112781244591328),
    ]
)

def test_calculate_entropy(entropy_monitor, tmp_path, content, expected):

    file_path = tmp_path / "test.txt"
    file_path.write_bytes(content)

    result = entropy_monitor.calculate_entropy(file_path)

    assert result == pytest.approx(expected)


def test_calculate_entropy_large_file(entropy_monitor, tmp_path):

    file_path = tmp_path / "large.txt"

    file_path.write_bytes(b"A" * (200 * 1024))

    result = entropy_monitor.calculate_entropy(file_path)

    assert result == pytest.approx(0.0)


def test_calculate_entropy_nonexistent_file(entropy_monitor, tmp_path):

    file_path = tmp_path / "nonexistent.txt"

    result = entropy_monitor.calculate_entropy(file_path)

    assert result is None


def test_calculate_entropy_directory(entropy_monitor, tmp_path):

    directory = tmp_path / "directory"
    directory.mkdir()

    result = entropy_monitor.calculate_entropy(directory)

    assert result is None


def test_register_file(entropy_monitor, tmp_path):

    file_path = tmp_path / "test.txt"
    file_path.write_bytes(b"AAAA")

    entropy_monitor.register_file(str(file_path))

    assert str(file_path) in entropy_monitor.file_entropies
    assert entropy_monitor.file_entropies[str(file_path)] == 0.0


def test_register_existing_file(entropy_monitor, tmp_path):

    file_path = tmp_path / "test.txt"
    file_path.write_bytes(b"AAAA")

    entropy_monitor.register_file(str(file_path))

    with patch.object(
        entropy_monitor,
        "calculate_entropy",
        return_value=2.0
    ) as mock_calculate:

        entropy_monitor.register_file(str(file_path))

        mock_calculate.assert_not_called()

    assert entropy_monitor.file_entropies[str(file_path)] == 0.0


def test_register_invalid_file(entropy_monitor, tmp_path):

    file_path = tmp_path / "nonexistent.txt"

    entropy_monitor.register_file(str(file_path))

    assert str(file_path) not in entropy_monitor.file_entropies


def test_remove_file(entropy_monitor):

    entropy_monitor.file_entropies["test.txt"] = 2.0

    entropy_monitor.remove_file("test.txt")

    assert "test.txt" not in entropy_monitor.file_entropies


def test_remove_nonexistent_file(entropy_monitor):

    entropy_monitor.remove_file("unknown.txt")

    assert entropy_monitor.file_entropies == {}


def test_remove_file_preserves_others(entropy_monitor):

    entropy_monitor.file_entropies = {
        "file1.txt": 1.0,
        "file2.txt": 2.0,
        "file3.txt": 3.0
    }

    entropy_monitor.remove_file("file2.txt")

    assert entropy_monitor.file_entropies == {
        "file1.txt": 1.0,
        "file3.txt": 3.0
    }


def test_remove_file_does_not_generate_event(entropy_monitor):

    entropy_monitor.file_entropies["test.txt"] = 2.0

    entropy_monitor.remove_file("test.txt")

    assert entropy_monitor.analysis_queue.empty()


def test_update_file(entropy_monitor):

    entropy_monitor.file_entropies["old.txt"] = 2.0

    entropy_monitor.update_file("old.txt", "new.txt")

    assert "old.txt" not in entropy_monitor.file_entropies
    assert entropy_monitor.file_entropies["new.txt"] == 2.0


def test_update_file_unknown_source(entropy_monitor, tmp_path):

    file_path = tmp_path / "new.txt"
    file_path.write_bytes(b"ABAB")

    entropy_monitor.update_file(
        "unknown.txt",
        str(file_path)
    )

    assert entropy_monitor.file_entropies[str(file_path)] == 1.0


def test_update_file_preserves_other_files(entropy_monitor):

    entropy_monitor.file_entropies = {
        "old.txt": 2.0,
        "other.txt": 3.0
    }

    entropy_monitor.update_file("old.txt", "new.txt")

    assert entropy_monitor.file_entropies == {
        "new.txt": 2.0,
        "other.txt": 3.0
    }


def test_update_entropy(entropy_monitor, tmp_path):

    file_path = tmp_path / "test.txt"
    file_path.write_bytes(b"ABAB")

    entropy_monitor.file_entropies[str(file_path)] = 0.0

    entropy_monitor.update_entropy(str(file_path))

    assert entropy_monitor.file_entropies[str(file_path)] == 1.0

    event = entropy_monitor.analysis_queue.get_nowait()

    assert event["type"] == "entropy_change"
    assert event["path"] == str(file_path)
    assert event["old_entropy"] == 0.0
    assert event["new_entropy"] == 1.0
    assert event["variation"] == 1.0


def test_update_entropy_unknown_file(entropy_monitor):

    entropy_monitor.update_entropy("unknown.txt")

    assert entropy_monitor.analysis_queue.empty()


def test_update_entropy_calculation_failure(entropy_monitor):

    entropy_monitor.file_entropies["test.txt"] = 2.0

    with patch.object(
        entropy_monitor,
        "calculate_entropy",
        return_value=None
    ):

        entropy_monitor.update_entropy("test.txt")

    assert entropy_monitor.file_entropies["test.txt"] == 2.0
    assert entropy_monitor.analysis_queue.empty()


def test_update_entropy_decrease(entropy_monitor):

    entropy_monitor.file_entropies["test.txt"] = 3.0

    with patch.object(
        entropy_monitor,
        "calculate_entropy",
        return_value=1.0
    ):

        entropy_monitor.update_entropy("test.txt")

    event = entropy_monitor.analysis_queue.get_nowait()

    assert event["variation"] == -2.0


def create_event(event_type, src_path, dest_path=None):

    event = SimpleNamespace(
        event_type=event_type,
        src_path=src_path,
        is_directory=False
    )

    if dest_path is not None:
        event.dest_path = dest_path

    return {"event": event}


def test_process_created_event(entropy_monitor, tmp_path):

    file_path = tmp_path / "created.txt"
    file_path.write_bytes(b"ABAB")

    event = create_event("created", str(file_path))

    entropy_monitor.process_event(event)

    assert entropy_monitor.file_entropies[str(file_path)] == 1.0


def test_process_deleted_event(entropy_monitor):

    entropy_monitor.file_entropies["test.txt"] = 2.0

    event = create_event("deleted", "test.txt")

    entropy_monitor.process_event(event)

    assert "test.txt" not in entropy_monitor.file_entropies


def test_process_modified_event(entropy_monitor, tmp_path):

    file_path = tmp_path / "modified.txt"
    file_path.write_bytes(b"ABAB")

    entropy_monitor.file_entropies[str(file_path)] = 0.0

    event = create_event("modified", str(file_path))

    entropy_monitor.process_event(event)

    assert entropy_monitor.file_entropies[str(file_path)] == 1.0
    assert not entropy_monitor.analysis_queue.empty()


def test_process_moved_event(entropy_monitor):

    entropy_monitor.file_entropies["old.txt"] = 2.0

    event = create_event("moved", "old.txt", "new.txt")

    entropy_monitor.process_event(event)

    assert "old.txt" not in entropy_monitor.file_entropies
    assert entropy_monitor.file_entropies["new.txt"] == 2.0


def test_process_opened_event(entropy_monitor, tmp_path):

    file_path = tmp_path / "opened.txt"
    file_path.write_bytes(b"AAAA")

    event = create_event("opened", str(file_path))

    entropy_monitor.process_event(event)

    assert entropy_monitor.file_entropies[str(file_path)] == 0.0

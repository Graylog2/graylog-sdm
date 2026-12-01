"""Snapshot tests: the build's plugin output matches tests/golden/.

Two source datasets are built:

- ``live``: the SDM in src/sdm. Snapshots in tests/golden/live/ make every change to the data
  or the tool that changes this output show up in review. MadcapHtmlOutput is left out, because
  the committed Content/SDM/ and ``build-sdm check-generated`` already cover it.
- ``fixture``: the small, fixed dataset in tests/fixtures/golden_sdm/ (follow-up F1). Snapshots
  in tests/golden/fixture/ test plugin behavior independently of the live data, so a tool change
  shows up there even when the live data doesn't exercise it. MadcapHtmlOutput is included.

Any intended change to this output must update the snapshots in the same commit:

    uv run pytest tests/test_golden_outputs.py --update-golden
"""

import shutil
from pathlib import Path
from typing import NamedTuple

import pytest

from build_sdm.cli import DEFAULT_CONFIG_DIR
from build_sdm.runner import run_build

CSV_JSON_PLUGINS = [
    "CategoryDataCSVOutput",
    "FieldMappingCSVOutput",
    "JsonFileOutput",
    "MessageSummariesOutput",
]


class Dataset(NamedTuple):
    """A source tree to build, and the plugins whose output is snapshotted."""

    source_dir: str
    plugins: list[str]


DATASETS = {
    "live": Dataset("src/sdm", CSV_JSON_PLUGINS),
    "fixture": Dataset("tests/fixtures/golden_sdm", [*CSV_JSON_PLUGINS, "MadcapHtmlOutput"]),
}

CASES = [(name, plugin) for name, dataset in DATASETS.items() for plugin in dataset.plugins]


def _files(directory: Path) -> set[Path]:
    """Return every file under directory, relative to it.

    Args:
        directory: Directory to list.

    Returns:
        Relative paths of all files, or an empty set if directory doesn't exist.
    """
    if not directory.is_dir():
        return set()
    return {p.relative_to(directory) for p in directory.rglob("*") if p.is_file()}


def _build(repo_root: Path, tmp: Path, dataset: Dataset) -> Path:
    """Build one dataset into tmp/out, one subdirectory per plugin.

    The package's configs are copied so the output directory can point outside the repository;
    the source directory stays repo-relative, as in a normal build. MadcapHtmlOutput is disabled
    unless the dataset snapshots it, in which case its output is redirected into tmp/out.

    Args:
        repo_root: Repository root.
        tmp: Empty temporary directory for the configs and the output.
        dataset: The dataset to build.

    Returns:
        The output directory.
    """
    config_dir = tmp / "configs"
    shutil.copytree(DEFAULT_CONFIG_DIR, config_dir)
    output_dir = tmp / "out"
    (config_dir / "build_sdm.toml").write_text(
        f'[global]\nsdm_source_dir = "{dataset.source_dir}"\noutput_dir = "{output_dir.as_posix()}"\n',
        encoding="utf-8",
    )
    overrides = {}
    if "MadcapHtmlOutput" in dataset.plugins:
        overrides["MadcapHtmlOutput"] = output_dir / "MadcapHtmlOutput"
    else:
        (config_dir / "madcap_html_output.toml").write_text(
            '[plugin]\nname = "MadcapHtmlOutput"\nenabled = 0\n', encoding="utf-8"
        )

    run_build(repo_root, config_dir, output_dir_overrides=overrides)
    return output_dir


@pytest.fixture(scope="module")
def build_outputs(repo_root: Path, tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """Build every dataset once per module.

    Returns:
        Output directory per dataset name.
    """
    return {
        name: _build(repo_root, tmp_path_factory.mktemp(f"golden-{name}"), dataset)
        for name, dataset in DATASETS.items()
    }


@pytest.mark.parametrize(("dataset", "plugin"), CASES, ids=[f"{d}-{p}" for d, p in CASES])
def test_plugin_output_matches_snapshot(
    dataset: str, plugin: str, build_outputs: dict[str, Path], repo_root: Path, update_golden: bool
) -> None:
    """Each plugin's output matches its snapshot: no changed, missing or extra files."""
    actual_dir = build_outputs[dataset] / plugin
    golden_dir = repo_root / "tests" / "golden" / dataset / plugin
    label = f"{dataset}/{plugin}"

    if update_golden:
        shutil.rmtree(golden_dir, ignore_errors=True)
        shutil.copytree(actual_dir, golden_dir)
        return

    actual, golden = _files(actual_dir), _files(golden_dir)
    assert actual, f"{label} produced no output"
    assert not golden - actual, f"{label}: snapshot files no longer produced: {sorted(golden - actual)}"
    assert not actual - golden, f"{label}: new files without a snapshot: {sorted(actual - golden)}"
    changed = sorted(
        str(rel) for rel in actual if (actual_dir / rel).read_bytes() != (golden_dir / rel).read_bytes()
    )
    assert not changed, (
        f"{label}: output differs from snapshot in {changed}. If the change is intended, run "
        "`uv run pytest tests/test_golden_outputs.py --update-golden` and commit tests/golden/."
    )


def test_every_snapshot_directory_is_checked(repo_root: Path) -> None:
    """Every directory under tests/golden/<dataset>/ belongs to a tested plugin, so none goes stale.

    Hidden directories, such as ones editors or tools create, are ignored.
    """
    golden_root = repo_root / "tests" / "golden"

    def subdirs(directory: Path) -> list[Path]:
        """Return the non-hidden subdirectories of directory."""
        return [p for p in directory.iterdir() if p.is_dir() and not p.name.startswith(".")]

    on_disk = {(d.name, p.name) for d in subdirs(golden_root) for p in subdirs(d)}
    assert on_disk == set(CASES)

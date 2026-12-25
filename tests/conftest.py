"""Shared fixtures.

The real dataset and its full evaluation are built once per session: enumerating the
17 outstanding fixtures exactly takes a few seconds, and several tests need it.
"""

import pytest

from wtc.data_loader import load_dataset
from wtc.qualification import evaluate


@pytest.fixture(scope="session")
def ds():
    """The source-verified dataset in data/."""
    return load_dataset()


@pytest.fixture(scope="session")
def live(ds):
    """Evaluation of the data as it stands, with the default method."""
    return evaluate(ds.series, ds.matches)

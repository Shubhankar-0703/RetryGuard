import pytest

from retryguard.lab.statistics import (
    summarize_values,
    percentage_reduction,
    compare_summaries
)


def test_mean():

    assert summarize_values([6, 7, 8])["mean"] == 7


def test_median():

    assert summarize_values([1, 2, 100])["median"] == 2


def test_standard_deviation():

    assert summarize_values([6, 7, 8])["stddev"] == 1


def test_single_observation():

    assert summarize_values([5])["stddev"] == 0


def test_minimum():

    assert summarize_values([3, 1, 8])["min"] == 1


def test_maximum():

    assert summarize_values([3, 1, 8])["max"] == 8


def test_sample_count():

    assert summarize_values([3, 1, 8])["samples"] == 3


def test_empty_observations():

    with pytest.raises(ValueError):

        summarize_values([])


def test_amplification_reduction():

    assert percentage_reduction(
        85, 7
    ) == pytest.approx(91.7647)


def test_no_reduction():

    assert percentage_reduction(7, 7) == 0


def test_complete_reduction():

    assert percentage_reduction(100, 0) == 100


def test_negative_reduction():

    assert percentage_reduction(10, 20) == -100


def test_zero_baseline():

    assert percentage_reduction(0, 10) is None


def test_compare_summaries():

    baseline = {
        "amplification": {"mean": 85}
    }

    protected = {
        "amplification": {"mean": 7}
    }

    result = compare_summaries(
        baseline,
        protected
    )

    assert result["amplification"]["baseline"] == 85

    assert result["amplification"]["protected"] == 7

    assert result["amplification"][
        "reduction_percent"
    ] == pytest.approx(91.7647)

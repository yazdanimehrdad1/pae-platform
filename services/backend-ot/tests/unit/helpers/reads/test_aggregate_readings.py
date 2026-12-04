"""
Unit tests for helpers.reads.aggregate_readings (the pure parts; the SQL is covered by the
integration tests of the heatmap and histogram endpoints).

Guards which points can be aggregated (stored magnitudes only), where a linked point's readings
come from (its source, scaled), how histogram edges are chosen, and how width_bucket's indexes
become per-bucket counts.
"""

from helpers.reads.aggregate_readings import (
    StoredSource,
    ValueRange,
    aggregate_problem,
    counts_from_buckets,
    histogram_bounds,
    stored_source,
)
from unit.site_fixtures import make_point

POWER = make_point(1, 1, "active_power")


class TestAggregateProblem:
    def test_a_native_magnitude_can_be_aggregated(self):
        assert aggregate_problem(POWER) is None

    def test_status_points_cannot(self):
        for data_type in ("enum16", "bitfield32", "bool", "status_word16"):
            point = POWER.model_copy(update={"data_type": data_type})
            assert aggregate_problem(point) is not None, data_type

    def test_a_virtual_point_is_computed_unless_its_profile_stores_it(self):
        virtual = POWER.model_copy(update={"category": "VIRTUAL"})
        assert "computed on read" in (aggregate_problem(virtual) or "")
        stored = virtual.model_copy(update={"profile_point_key": "fleet_soc"})
        assert aggregate_problem(stored) is None


class TestStoredSource:
    def test_a_native_point_is_its_own_source(self):
        assert stored_source(POWER) == StoredSource(stored_point_id=1, scale=1.0)

    def test_a_linked_point_reads_its_source_scaled(self):
        linked = POWER.model_copy(update={"id": 9, "category": "STANDARDIZED", "source_point_id": 1, "scale_factor": 0.001})
        assert stored_source(linked) == StoredSource(stored_point_id=1, scale=0.001)

    def test_an_unlinked_standardized_point_is_stored_itself(self):
        unlinked = POWER.model_copy(update={"id": 9, "category": "STANDARDIZED", "scale_factor": 10})
        assert stored_source(unlinked) == StoredSource(stored_point_id=9, scale=1.0)


class TestHistogramBounds:
    def test_given_edges_win(self):
        assert histogram_bounds([], 0, 10) == (0, 10)

    def test_missing_edges_come_from_all_points(self):
        ranges = [ValueRange(low=2, high=5, count=3), ValueRange(low=-1, high=4, count=2)]
        assert histogram_bounds(ranges, None, None) == (-1, 5)
        assert histogram_bounds(ranges, 0, None) == (0, 5)

    def test_no_readings_no_edges(self):
        assert histogram_bounds([ValueRange(low=None, high=None, count=0)], None, None) is None

    def test_a_single_value_gets_a_one_wide_range(self):
        assert histogram_bounds([ValueRange(low=60, high=60, count=9)], None, None) == (59.5, 60.5)


class TestCountsFromBuckets:
    def test_below_buckets_above_and_total(self):
        counts = counts_from_buckets({0: 2, 1: 5, 3: 1, 5: 4}, bins=4)
        assert (counts.counts, counts.below, counts.above, counts.total) == ([5, 0, 1, 0], 2, 4, 12)

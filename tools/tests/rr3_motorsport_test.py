#!/usr/bin/env python3
"""Unit tests for the isolated RR3 Motorsport session state machine."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from rr3_motorsport import MotorsportError, MotorsportSession, PHASE_GRID, PHASE_RACE, PHASE_RESULTS


CARS = {"Hypercar": [101, 102], "LMP2": [201], "GT3": [301, 302]}


def make_session(**kwargs):
    options = dict(room_id="imsa-test", allowed_cars=CARS,
                  qualifying_minutes=10, grid_delay_seconds=5,
                  race_mode="laps", race_laps=2, max_players=12)
    options.update(kwargs)
    return MotorsportSession(**options)


class MotorsportSessionTest(unittest.TestCase):
    def test_only_supported_qualifying_durations(self):
        for minutes in (10, 15, 20):
            self.assertEqual(make_session(qualifying_minutes=minutes).qualifying_minutes, minutes)
        for minutes in (5, 30, 0):
            with self.assertRaises(MotorsportError):
                make_session(qualifying_minutes=minutes)

    def test_car_must_be_in_selected_class_allow_list(self):
        session = make_session()
        with self.assertRaises(MotorsportError):
            session.join("p1", "Driver 1", "GT3", 101)
        session.join("p1", "Driver 1", "Hypercar", 101)

    def test_room_capacity_and_lobby_lock(self):
        session = make_session(max_players=1)
        session.join("p1", "Driver 1", "Hypercar", 101)
        with self.assertRaises(MotorsportError):
            session.join("p2", "Driver 2", "GT3", 301)
        session.start_qualifying(now_ms=1000)
        with self.assertRaises(MotorsportError):
            session.join("p2", "Driver 2", "GT3", 301)

    def test_qualifying_best_valid_lap_only_and_late_laps_ignored(self):
        session = make_session(qualifying_minutes=10)
        session.join("p1", "Driver 1", "Hypercar", 101)
        session.start_qualifying(now_ms=1000)
        self.assertTrue(session.record_qualifying_lap("p1", 100000, now_ms=2000))
        self.assertFalse(session.record_qualifying_lap("p1", 90000, valid=False, now_ms=3000))
        self.assertTrue(session.record_qualifying_lap("p1", 99000, now_ms=4000))
        self.assertFalse(session.record_qualifying_lap("p1", 80000, now_ms=601001))
        self.assertEqual(session.players["p1"]["qualifying_best_ms"], 99000)
        self.assertEqual(session.players["p1"]["qualifying_laps"], 2)

    def test_grid_blocks_classes_and_sorts_each_by_best_lap(self):
        session = make_session(grid_delay_seconds=5)
        session.join("h-slow", "Hypercar slow", "Hypercar", 101)
        session.join("h-fast", "Hypercar fast", "Hypercar", 102)
        session.join("l-no-time", "LMP2 no time", "LMP2", 201)
        session.join("g-fast", "GT3 fast", "GT3", 301)
        session.join("g-no-time", "GT3 no time", "GT3", 302)
        session.start_qualifying(now_ms=1000)
        session.record_qualifying_lap("h-slow", 100000, now_ms=2000)
        session.record_qualifying_lap("h-fast", 99000, now_ms=2000)
        session.record_qualifying_lap("g-fast", 110000, now_ms=2000)
        state = session.advance(now_ms=601000)
        self.assertEqual(state["phase"], PHASE_GRID)
        self.assertEqual(state["grid"], ["h-fast", "h-slow", "l-no-time", "g-fast", "g-no-time"])
        self.assertEqual(session.players["g-no-time"]["grid_position"], 5)

    def test_qualifying_to_grid_to_race_is_automatic_and_idempotent(self):
        session = make_session()
        session.join("p1", "Driver 1", "Hypercar", 101)
        session.start_qualifying(now_ms=1000)
        self.assertEqual(session.advance(now_ms=601000)["phase"], PHASE_GRID)
        self.assertEqual(session.advance(now_ms=605999)["phase"], PHASE_GRID)
        self.assertEqual(session.advance(now_ms=606000)["phase"], PHASE_RACE)
        self.assertEqual(session.advance(now_ms=606001)["phase"], PHASE_RACE)

    def test_lap_race_finishes_at_target_and_builds_overall_and_class_results(self):
        session = make_session(race_laps=2)
        session.join("h1", "Hypercar 1", "Hypercar", 101)
        session.join("g1", "GT3 1", "GT3", 301)
        session.start_qualifying(now_ms=1000)
        session.advance(now_ms=601000)
        session.advance(now_ms=606000)
        session.record_race_lap("h1", 90000, now_ms=700000)
        session.record_race_lap("g1", 100000, now_ms=701000)
        session.record_race_lap("h1", 91000, now_ms=790000)
        self.assertEqual(session.phase, PHASE_RACE)
        session.record_race_lap("g1", 101000, now_ms=801000)
        self.assertEqual(session.phase, PHASE_RESULTS)
        self.assertEqual(session.results["overall"][0]["player_id"], "h1")
        self.assertEqual(session.results["classes"]["GT3"][0]["player_id"], "g1")

    def test_timed_race_finishes_each_driver_on_first_crossing_after_time(self):
        session = make_session(race_mode="time", race_minutes=1)
        session.join("p1", "Driver 1", "Hypercar", 101)
        session.join("p2", "Driver 2", "GT3", 301)
        session.start_qualifying(now_ms=1000)
        session.advance(now_ms=601000)
        session.advance(now_ms=606000)
        race_start = 606000
        session.record_race_lap("p1", 90000, now_ms=race_start + 30000)
        session.advance(now_ms=race_start + 60000)
        self.assertTrue(session.race_time_expired)
        self.assertEqual(session.phase, PHASE_RACE)
        session.record_race_lap("p1", 91000, now_ms=race_start + 61000)
        self.assertTrue(session.players["p1"]["finished"])
        self.assertFalse(session.players["p2"]["finished"])
        session.record_race_lap("p2", 100000, now_ms=race_start + 62000)
        self.assertEqual(session.phase, PHASE_RESULTS)

    def test_empty_car_lists_disable_classes(self):
        session = make_session(allowed_cars={"Hypercar": [], "LMP2": [201], "GT3": []})
        with self.assertRaises(MotorsportError):
            session.join("p1", "Driver 1", "GT3", 301)
        session.join("p2", "Driver 2", "LMP2", 201)

    def test_no_drivers_cannot_start(self):
        with self.assertRaises(MotorsportError):
            make_session().start_qualifying(now_ms=1000)


if __name__ == "__main__":
    unittest.main(verbosity=2)

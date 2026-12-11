#!/usr/bin/env python3
"""Server-authoritative session state for RR3 Motorsport.

This module is deliberately isolated from the PRR packet handlers. It models
and tests the requested race-weekend rules before any game protocol is changed.
Qualifying lap times and race-lap events must be supplied by a trusted adapter
that has validated the game's timing/finish messages.
"""

import time

CLASS_ORDER = ("Hypercar", "LMP2", "GT3")
PHASE_LOBBY = "LOBBY"
PHASE_QUALIFYING = "QUALIFYING"
PHASE_GRID = "GRID_FORMATION"
PHASE_RACE = "RACE"
PHASE_RESULTS = "RESULTS"


class MotorsportError(ValueError):
    """Invalid session configuration or state transition."""


def _now_ms(value):
    return int(time.time() * 1000) if value is None else int(value)


def _positive_int(value, name):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise MotorsportError("%s must be a positive integer" % name)
    return value


class MotorsportSession:
    """A single room's lobby -> qualifying -> grid -> race -> results state."""

    def __init__(self, room_id, allowed_cars, qualifying_minutes=15,
                 grid_delay_seconds=30, race_mode="laps", race_laps=30,
                 race_minutes=30, max_players=22):
        if not isinstance(room_id, str) or not room_id.strip():
            raise MotorsportError("room_id is required")
        if qualifying_minutes not in (10, 15, 20):
            raise MotorsportError("qualifying_minutes must be 10, 15 or 20")
        if isinstance(grid_delay_seconds, bool) or not isinstance(grid_delay_seconds, int) or grid_delay_seconds < 0:
            raise MotorsportError("grid_delay_seconds must be a non-negative integer")
        if race_mode not in ("laps", "time"):
            raise MotorsportError("race_mode must be 'laps' or 'time'")
        if race_mode == "laps":
            race_laps = _positive_int(race_laps, "race_laps")
        else:
            race_minutes = _positive_int(race_minutes, "race_minutes")
        max_players = _positive_int(max_players, "max_players")

        if not isinstance(allowed_cars, dict):
            raise MotorsportError("allowed_cars must be a class-to-car-ids mapping")
        normalized = {}
        for class_name in CLASS_ORDER:
            values = allowed_cars.get(class_name, [])
            if not isinstance(values, (list, tuple, set)):
                raise MotorsportError("car allow-list for %s must be a list" % class_name)
            car_ids = []
            for car_id in values:
                if isinstance(car_id, bool) or not isinstance(car_id, (int, str)) or str(car_id).strip() == "":
                    raise MotorsportError("invalid car id in %s allow-list" % class_name)
                if car_id not in car_ids:
                    car_ids.append(car_id)
            normalized[class_name] = tuple(car_ids)
        if not any(normalized.values()):
            raise MotorsportError("at least one class must have an allowed car")

        self.room_id = room_id.strip()
        self.allowed_cars = normalized
        self.qualifying_minutes = qualifying_minutes
        self.grid_delay_seconds = grid_delay_seconds
        self.race_mode = race_mode
        self.race_laps = race_laps if race_mode == "laps" else None
        self.race_minutes = race_minutes if race_mode == "time" else None
        self.max_players = max_players
        self.phase = PHASE_LOBBY
        self.players = {}
        self.grid = []
        self.created_at_ms = None
        self.qualifying_deadline_ms = None
        self.grid_deadline_ms = None
        self.race_started_at_ms = None
        self.race_deadline_ms = None
        self.race_time_expired = False
        self.results = None

    def join(self, player_id, name, class_name, car_id):
        if self.phase != PHASE_LOBBY:
            raise MotorsportError("players can only join during the lobby")
        if not isinstance(player_id, (str, int)) or str(player_id).strip() == "":
            raise MotorsportError("player_id is required")
        if player_id in self.players:
            raise MotorsportError("player is already in this room")
        if len(self.players) >= self.max_players:
            raise MotorsportError("room is full")
        if class_name not in CLASS_ORDER or car_id not in self.allowed_cars[class_name]:
            raise MotorsportError("car is not allowed for the selected class")
        if not isinstance(name, str) or not name.strip():
            name = "Driver"
        self.players[player_id] = {
            "player_id": player_id,
            "name": name.strip()[:32],
            "class": class_name,
            "car_id": car_id,
            "qualifying_best_ms": None,
            "qualifying_laps": 0,
            "grid_position": None,
            "race_laps": 0,
            "best_race_lap_ms": None,
            "finished": False,
            "finish_time_ms": None,
        }
        return self.snapshot()

    def start_qualifying(self, now_ms=None):
        if self.phase != PHASE_LOBBY:
            raise MotorsportError("qualifying can only start from the lobby")
        if not self.players:
            raise MotorsportError("at least one driver is required")
        now = _now_ms(now_ms)
        self.phase = PHASE_QUALIFYING
        self.created_at_ms = now
        self.qualifying_deadline_ms = now + self.qualifying_minutes * 60 * 1000
        return self.snapshot(now)

    def record_qualifying_lap(self, player_id, lap_time_ms, valid=True, now_ms=None):
        now = _now_ms(now_ms)
        if self.phase != PHASE_QUALIFYING or now >= self.qualifying_deadline_ms:
            return False
        player = self.players.get(player_id)
        if player is None:
            raise MotorsportError("unknown player")
        if not valid:
            return False
        lap_time_ms = _positive_int(lap_time_ms, "lap_time_ms")
        player["qualifying_laps"] += 1
        best = player["qualifying_best_ms"]
        if best is None or lap_time_ms < best:
            player["qualifying_best_ms"] = lap_time_ms
        return True

    def _form_grid(self, now):
        ordered = []
        for class_name in CLASS_ORDER:
            members = [p for p in self.players.values() if p["class"] == class_name]
            members.sort(key=lambda p: (
                p["qualifying_best_ms"] is None,
                p["qualifying_best_ms"] if p["qualifying_best_ms"] is not None else float("inf"),
                str(p["player_id"]),
            ))
            ordered.extend(members)
        self.grid = [p["player_id"] for p in ordered]
        for position, player in enumerate(ordered, 1):
            player["grid_position"] = position
        self.phase = PHASE_GRID
        self.grid_deadline_ms = now + self.grid_delay_seconds * 1000

    def _start_race(self, now):
        if self.phase != PHASE_GRID:
            return False
        self.phase = PHASE_RACE
        self.race_started_at_ms = now
        if self.race_mode == "time":
            self.race_deadline_ms = now + self.race_minutes * 60 * 1000
        return True

    def advance(self, now_ms=None):
        """Advance timed phases. Safe to call repeatedly from the server tick."""
        now = _now_ms(now_ms)
        if self.phase == PHASE_QUALIFYING and now >= self.qualifying_deadline_ms:
            self._form_grid(now)
        if self.phase == PHASE_GRID and now >= self.grid_deadline_ms:
            self._start_race(now)
        if self.phase == PHASE_RACE and self.race_mode == "time" and now >= self.race_deadline_ms:
            self.race_time_expired = True
            self._finish_if_all_done(now)
        return self.snapshot(now)

    def record_race_lap(self, player_id, lap_time_ms, now_ms=None):
        now = _now_ms(now_ms)
        self.advance(now)
        if self.phase != PHASE_RACE:
            raise MotorsportError("race lap received outside the race")
        player = self.players.get(player_id)
        if player is None:
            raise MotorsportError("unknown player")
        if player["finished"]:
            return False
        lap_time_ms = _positive_int(lap_time_ms, "lap_time_ms")
        player["race_laps"] += 1
        best = player["best_race_lap_ms"]
        if best is None or lap_time_ms < best:
            player["best_race_lap_ms"] = lap_time_ms
        if self.race_mode == "laps" and player["race_laps"] >= self.race_laps:
            self._mark_finished(player, now)
        elif self.race_mode == "time" and self.race_time_expired:
            # A timed race ends for each driver at their first line crossing
            # after the server's time-expired flag.
            self._mark_finished(player, now)
        self._finish_if_all_done(now)
        return True

    def _mark_finished(self, player, now):
        if not player["finished"]:
            player["finished"] = True
            player["finish_time_ms"] = now

    def _finish_if_all_done(self, now):
        if self.phase == PHASE_RACE and self.players and all(p["finished"] for p in self.players.values()):
            self.phase = PHASE_RESULTS
            self.results = self.get_results()

    @staticmethod
    def _result_key(player):
        if player["finished"]:
            return (0, player["finish_time_ms"], -player["race_laps"], player["best_race_lap_ms"] or float("inf"), str(player["player_id"]))
        return (1, -player["race_laps"], player["best_race_lap_ms"] or float("inf"), str(player["player_id"]))

    def get_results(self):
        overall = sorted(self.players.values(), key=self._result_key)
        overall_rows = []
        for position, player in enumerate(overall, 1):
            overall_rows.append(self._result_row(player, position))
        by_class = {}
        for class_name in CLASS_ORDER:
            rows = sorted((p for p in self.players.values() if p["class"] == class_name), key=self._result_key)
            by_class[class_name] = [self._result_row(player, pos) for pos, player in enumerate(rows, 1)]
        return {"overall": overall_rows, "classes": by_class}

    @staticmethod
    def _result_row(player, position):
        return {
            "position": position,
            "player_id": player["player_id"],
            "name": player["name"],
            "class": player["class"],
            "car_id": player["car_id"],
            "laps": player["race_laps"],
            "best_lap_ms": player["best_race_lap_ms"],
            "finished": player["finished"],
            "finish_time_ms": player["finish_time_ms"],
        }

    def snapshot(self, now_ms=None):
        now = _now_ms(now_ms)
        return {
            "room_id": self.room_id,
            "phase": self.phase,
            "server_time_ms": now,
            "qualifying_deadline_ms": self.qualifying_deadline_ms,
            "grid_deadline_ms": self.grid_deadline_ms,
            "race_deadline_ms": self.race_deadline_ms,
            "race_time_expired": self.race_time_expired,
            "grid": list(self.grid),
            "players": [dict(p) for p in sorted(self.players.values(), key=lambda p: (p["grid_position"] is None, p["grid_position"] or 0, str(p["player_id"])))],
            "results": self.results,
        }

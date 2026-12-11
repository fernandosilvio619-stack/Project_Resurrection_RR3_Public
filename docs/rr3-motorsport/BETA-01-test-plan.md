# RR3 Motorsport — Private Multiplayer Beta 01 test plan

Status: planning document. This is not evidence that a 24-player multiclass room is already implemented or tested.

## 1. Beta objective

Run one private Android-only endurance event with a target of 24 simultaneous drivers in one room and one race:

- 8 Hypercar drivers
- 8 LMP2 drivers
- 8 GT3 drivers
- Qualifying: 10 minutes for the first full-grid test
- Grid: Hypercar, then LMP2, then GT3; within each class, best valid qualifying lap first
- First race: 10 laps as a short shakedown
- Follow-up race after a clean shakedown: 30 laps or a 30-minute timed race

The 24-driver figure is a target, not a current capability claim.

## 2. Repository constraints that shape the test

The PRR source currently documents these relevant limits and gaps:

- The multiplayer server's lobby reader has ROOM_MAX = 43 slots.
- Admin-defined custom-room entries accept a size from 2 to 43.
- The player-created Rooms API currently restricts the size to 2–22. For a 24-driver trial, the initial room must therefore be created by the server administrator, not through the current player-created room form.
- The track grid-spots table lists Bathurst (track id 24) with 44 grid spots/seats. This makes Bathurst a candidate for a 24-driver test, subject to a final in-game B-62 check.
- The current OMP multiclass merge implementation combines two leagues at a time; it does not yet provide the requested three-way Hypercar/LMP2/GT3 merge.
- The current custom-room documentation says its roster does not set the multiclass class bit. Custom rooms therefore need an integration change before they can produce the requested three-class HUD/roster behavior.
- The isolated `rr3_motorsport.py` state machine is not yet connected to the PRR multiplayer packet handlers.
- RR3 Motorsport Alpha 0.1 is a standalone configuration prototype. It does not create a PRR room or modify the game.

Relevant source:
- `tools/rr3_mp_server.py`: ROOM_MAX, grid seats, OMP merge and roster class handling.
- `docs/details/custom-rooms-details.md`: admin custom-room and player-room size rules.
- `docs/custom-rooms.md`: current custom-room behavior and in-game tests.
- `docs/omp-class-position.md`: class number carried by the multiplayer roster.
- `tables/track-grid-spots.csv`: Bathurst grid seats.

## 3. Required implementation before inviting 24 testers

### Client / Android
- Produce one patched PRR B-62 Android client build for all invited testers.
- Preserve the existing package identity and installation/update path where technically possible; verify signing and backup/restore behavior before distribution.
- Add or expose the Motorsport room flow: private-room entry, class selection, qualifying phase, grid phase, race phase and results.
- Include the client changes required to display class positions and to consume the server's phase and roster data.
- Verify the build on at least two physical Android devices before wider distribution.

### Multiplayer server
- Create a private, administrator-managed room with a 24-driver target.
- Extend room/session state to support one shared room with three classes, not three separate rooms.
- Extend the current two-league merge path to a deterministic three-class roster, or implement an equivalent server-authoritative room builder.
- Set the correct class value for each roster slot; validate car ID against the selected class on the server.
- Keep qualifying timing, best-lap validation, grid ordering, phase changes and race results server-authoritative.
- Add reconnect handling and idempotent phase transitions.
- Log room membership, class/car assignments, phase changes, lap validation, disconnects and finish order.

### Car catalogue
- Build an explicit allow-list from the B-62 car catalogue.
- Manually review every car-to-class assignment; do not infer a car's category from its display name alone.
- Begin with a small approved subset per class, then expand after the first successful event.

## 4. Staged test programme

### Stage A — two-device smoke test
Participants: 2 Android phones.

Checks:
- Both devices run the exact same patched client build.
- Both can authenticate, find and join the same private room.
- Server sees exactly two unique roster entries.
- Each car is accepted only in its assigned class.
- Both devices load the same circuit and start the race.
- No crash when entering or leaving the room.

Pass gate: two phones complete a private race and the server records both results.

### Stage B — class and phase test
Participants: 6 Android phones, two per class.

Checks:
- All three classes appear in one room and one roster.
- Qualifying clock is synchronized.
- Invalid laps are ignored; each driver keeps their best valid lap.
- Grid order is Hypercar -> LMP2 -> GT3, with lap-time order within each class.
- The same room advances exactly once from Qualifying to Grid Formation to Race.
- Overall and per-class results are correct.

Pass gate: all six phones complete the full session without a class mix-up or duplicate start.

### Stage C — capacity ramp
Increase the live roster in steps: 8, 12, 16, 20, then 24.

At each step record:
- Successful joins / attempted joins
- Time to fill and lock the room
- Server CPU and memory
- Median and worst observed latency
- Disconnects, reconnects and crashes
- Missing or duplicated roster slots
- Cars rejected or accepted incorrectly

Do not advance to the next size until the current size passes the same-room and stability checks. If a step fails, stop, preserve logs and diagnose before adding more phones.

### Stage D — 24-driver private shakedown
Target roster: 24 drivers, 8 per class.

Proposed first event:
- Track: Bathurst (candidate; confirm layout availability in the exact B-62 client)
- Qualifying: 10 minutes
- Grid formation: 30-second staging window, adjustable after testing
- Race: 10 laps
- Room: private, administrator-created
- All drivers: Android, same patched APK, same PRR B-62 base build

Pass criteria:
- 24 unique drivers appear in one room and one race roster.
- All three classes are present with the correct car allow-lists.
- Grid blocks and within-class lap ordering are correct.
- No unexpected room split or overflow.
- Every client receives the same phase transition.
- No duplicate race start.
- Server records one overall result and one result table per class.
- No reproducible client crash or unexplained mass disconnect.

### Stage E — endurance validation
Only after Stage D passes:
- Qualifying: 15 or 20 minutes.
- Race: 30 laps or 30 minutes.
- Test reconnects, a driver leaving, late join rejection, server restart/recovery policy, and results after mixed finish states.
- Expand car allow-lists only after validating each model.

## 5. Test group and roles

- 1 event administrator (room creation, start authorization and incident log).
- 24 invited drivers, ideally 8 per class.
- 1 backup driver per class is optional; backups do not join a live session after qualifying begins.
- Each tester records: PRR build label, Android version, phone model, network type (Wi-Fi/mobile), selected class/car, and any error screenshot.
- Use unique game accounts. Do not share account credentials or server secrets.
- Distribute the patched client only through a private tester channel after its hash and signing identity are verified.

## 6. What the organiser should prepare

Before the Beta APK exists:
1. Make a list of 24 drivers and assign a provisional class (8/8/8).
2. Collect each tester's Android phone model and Android version.
3. Ask testers to keep their current PRR B-62 installation and save data intact until an install/rollback procedure is approved.
4. Choose a time when all testers can join the same short test window.
5. Do not distribute RR3 Motorsport Alpha 0.1 as the game mod: it is only a standalone session configurator.

No tester needs to install, replace or patch the game yet.

## 7. Release gates

- Gate 1: two-device private race.
- Gate 2: six-device three-class race.
- Gate 3: capacity ramp through 20.
- Gate 4: 24-driver shakedown.
- Gate 5: 24-driver endurance race.

A failed gate blocks the next one. The Beta is not considered ready just because an APK installs; it must pass the in-game and server checks above.

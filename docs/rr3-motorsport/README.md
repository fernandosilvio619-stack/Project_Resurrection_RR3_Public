# RR3 Motorsport — technical foundation

Status: specification only; no game or server behavior has been changed yet.

Target client supplied for analysis: Project Resurrection B-62 Android APK.
Requested mode: one continuous multiplayer room with Qualifying followed by Race.

## Race weekend

1. Lobby: organizer configures track, roster size, allowed cars and classes.
2. Qualifying: timed session, selectable duration 10, 15 or 20 minutes.
3. Grid: group by class in this order: Hypercar, LMP2, GT3. Within each class sort by best valid qualifying lap ascending. Drivers without a valid lap are placed after timed drivers in their class.
4. Race: start from the generated grid without requiring drivers to leave the room.
5. Results: overall classification and separate classification for each class.

## Race formats

- Lap-limited race: configurable lap count.
- Time-limited race: configurable duration; server-authoritative finish handling is required.

## Car eligibility

Each room needs explicit allow-lists for Hypercar, LMP2 and GT3. A driver may select only a car assigned to one of the enabled classes. The server must validate eligibility; hiding disallowed cars in a UI alone is not sufficient.

## Required implementation layers

- Android client integration: lobby/session controls and phase display.
- Multiplayer server: room state, session clock, qualifying lap validation, grid generation and phase transition.
- Car/class metadata: authoritative car-id to class mapping.
- Timing/results: per-driver best qualifying lap and overall/class race results.
- Compatibility: retain the existing PRR B-62 protocol behavior for clients that do not use RR3 Motorsport.

## State machine

`LOBBY -> QUALIFYING -> GRID_FORMATION -> RACE -> RESULTS`

The server is authoritative for phase changes and timestamps. A reconnecting client must receive the current phase and remaining time. Phase transitions must be idempotent so a retry cannot start a second race.

## Important technical constraints

- The supplied APK contains both `armeabi-v7a` and `arm64-v8a` native libraries, including `libRealRacing3.so`.
- A server-side extension alone cannot add a new in-game UI or guarantee that the stock client will accept a Qualifying-to-Race transition. The client protocol and native game behavior must be reverse-engineered and tested.
- The uploaded APK is a test input, not a modified build. No APK has been produced by this specification.
- Before distributing a build, verify signing, package identity, installation/upgrade behavior, online compatibility and two-device tests.

## First engineering milestone

Build a testable server-side session model and unit tests for:
- class allow-lists and car eligibility;
- 10/15/20-minute qualifying clock;
- best-lap ordering within each class;
- Hypercar, LMP2, GT3 block ordering;
- no-time drivers;
- one-time Qualifying -> Grid -> Race transition;
- timed and lap-limited race completion.

Only after the protocol and client integration are proven should an Android APK be assembled.

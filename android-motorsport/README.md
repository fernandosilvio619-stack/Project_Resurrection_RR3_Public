# RR3 Motorsport Alpha — Android companion prototype

This is the first standalone Android prototype for configuring an RR3 Motorsport session.

## Current scope
- Local-only session configuration.
- Hypercar, LMP2 and GT3 class toggles.
- 10/15/20-minute qualifying selection.
- Lap-limited or time-limited race configuration.
- Class-block grid order in the exported JSON.
- Copy session JSON to clipboard.

## Not implemented in this Alpha
- It does not modify or replace the Real Racing 3 APK.
- It does not connect to Project Resurrection servers.
- It does not create an online room.
- It does not read the game's car catalogue or validate real in-game car IDs.
- It does not run a race or change the game's qualifying/race phases.

This companion app is a UI/configuration prototype while the game protocol and server integration are investigated.

## Build
From this directory with JDK 17, Android SDK 35 and Gradle 8.9:
`gradle :app:assembleDebug`

APK output:
`app/build/outputs/apk/debug/app-debug.apk`

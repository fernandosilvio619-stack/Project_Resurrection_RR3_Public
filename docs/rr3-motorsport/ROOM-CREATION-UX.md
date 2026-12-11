# RR3 Motorsport — in-game room creation UX

This document specifies the host-facing, F1-style room-creation wizard. It is a product and engineering specification, not an implemented feature or a claim that the current Alpha can create online rooms.

## Lobby creation flow — F1-style setup

The host should configure the event in one in-game wizard. The external Alpha configurator is only a temporary prototype and is not the intended user experience.

### Screen 1 — Create room
- Event / room name.
- Public or private room.
- Optional password for private rooms.
- Maximum driver count (subject to the track's actual grid capacity and the validated server/client limit).
- Create / continue.

### Screen 2 — Select circuit
- Show only circuits/layouts present in the installed PRR build.
- Show the circuit name and a representative preview.
- Validate the selected layout's available grid spots before allowing the host to continue.
- Do not assume every circuit supports the target roster size.

### Screen 3 — Race format
The host chooses exactly one race limit:
- **Laps:** enter/select the lap count.
- **Time:** select/enter race duration in minutes.

The server must own the finish condition. For timed races, it must define a consistent end-of-session rule (e.g. finish the current lap after the clock expires) and deliver the same state to every client. The precise rule must be validated against RR3's supported race behavior before release.

### Screen 4 — Qualifying
- No qualifying, or a timed qualifying session.
- Initial supported presets: 10, 15 or 20 minutes.
- The selected qualifying duration is displayed in the lobby and synchronized from the server.
- When the timer expires, the server closes qualifying and generates the grid once.

### Screen 5 — Cars and classes
- Enable one or more classes: Hypercar, LMP2, GT3.
- For every enabled class, select the allowed car models from the actual installed PRR car catalogue.
- The host may allow all approved cars in a class or choose a restricted list.
- A driver selects one eligible car after joining the lobby.
- The server validates car ID and class; client-side hiding alone is not security or eligibility enforcement.
- Do not infer car classes from display names. Maintain a reviewed car-ID-to-class allow-list.

### Screen 6 — Review and create
Show a summary before publishing:
- Room name and privacy.
- Circuit/layout.
- Race limit (laps or minutes).
- Qualifying duration.
- Enabled classes and allowed cars.
- Maximum drivers.

The host presses **Create room**. The room is then published to the PRR room list / private invite flow. The host and invited drivers join the same in-game lobby.

### In-session flow
`LOBBY -> QUALIFYING -> GRID_FORMATION -> RACE -> RESULTS`

- If qualifying is disabled, the host/server proceeds to grid formation using the defined fallback grid rule.
- With qualifying enabled, drivers set valid laps in the same room.
- Grid order is Hypercar, then LMP2, then GT3; within each class, best valid lap first. Drivers without a valid lap go to the back of their own class.
- When qualifying ends, the server publishes the grid and advances the existing room to Race. Drivers must not leave and rejoin.
- The server broadcasts phase, remaining time, grid and results to all clients.

### Future advanced options
Keep the first version focused on settings that PRR can actually enforce. Additional F1-style options (assists, collisions, damage, weather, tyre/fuel rules, safety car, etc.) must only be exposed after confirming that the installed RR3 build and multiplayer protocol support them. Do not display non-functional toggles.

### Host and joiner permissions
- Host: create, configure, close room, and (if enabled in a later version) start/cancel the event.
- Joiner: view event rules, join, select an allowed car, and ready up.
- Once qualifying starts, lock event settings and reject late joins unless a later spec explicitly allows them.
- A reconnecting driver returns to the current session phase; no duplicate qualifying or race start.

### Release acceptance
- A host can complete the entire wizard inside the game without the external configurator.
- All drivers enter one shared room and see the same event configuration.
- Each selected car is validated against its class.
- Qualifying and race format match the host's settings.
- Qualifying-to-race transition occurs in the same room and exactly once.
- Unsupported options are hidden, not simulated in the UI.

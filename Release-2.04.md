# Fleet Doctrine 2.04

The existing X4 formation selector now guides Battle Line, Follow screens, airborne holding positions and artillery spacing. Configure the geometry under [Battle positions](Player-guide.md#battle-positions). The selector retains the chosen shape between native formation movements.

Existing saves import Escort defaults. No save conversion or group reassignment is required. Only doctrine-owned posts may be repositioned. Explicit player orders, docking, service, rescue, boarding and weapon safety take priority.

Offline checks cover all 25 non-dummy shape IDs, selector callbacks, save inputs, slot ownership and the stock and merged script schemas. Actual movement and UI rendering still require an in-game check.

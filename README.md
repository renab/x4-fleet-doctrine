# Renab - Fleet Doctrine

X4: Foundations · Renab · 2.24

[Download Fleet Doctrine 2.24](https://github.com/renab/x4-fleet-doctrine/raw/refs/heads/main/Fleet-Doctrine-2.24.zip) · [Release notes](Release-2.24.md) · [Player guide](Player-guide.md) · [Group configuration](Profiles.md)

**Replace Losses** now confirms the acting commander has rejoined the replacement flagship in the intended role and group. Pending orders survive a temporary fleet split.

**Combat Resupply** lets capitals take partial ammunition loads, prioritizes repairs and requests missing ingredients at stationary Rear Echelon tenders.

**[Aggressive engagement](Player-guide.md#aggressive-engagement)** lets fighter and bomber wings operate through capital and station fire. Standard CAP defends the fleet within 15 km of each responding commander.

**[Close CAP](Player-guide.md#close-cap-capital-strikes)** releases up to 75% of each eligible group for capital strikes. Exposed reserves can return fire. Interception and Rescue CAP come first.

**Replace Losses** immediately queues eligible losses and sends ready ships into active battles. The 15-second purchase stagger and credit reserve still apply.

**[Battle positions](Player-guide.md#battle-positions)** uses the native X4 Formation choice to guide safe doctrine positions. Set spacing, depth, tolerance and facing in Loadout.

**[Rear Echelon](Player-guide.md#rear-echelon)** keeps Supply Fleet auxiliaries behind the line, with configurable combat spacing, withdrawal distances and station gun clearance.

**[Fleet Templates](Player-guide.md#fleet-templates)** saves a command tree and builds missing ships around a flagship you own. Preview costs, reuse idle ships, set priorities and track deliveries from Loadout. Projects share the Replace losses credit reserve.

**[Rescue CAP](Player-guide.md#rescue-cap)** lets fighters on different carriers protect returning Strike wings. Rescue flights stay within 20 km of their own carrier and leave at least half the available CAP for local defense.

**[Field Repair](Player-guide.md#field-repair)** lets laser-equipped Follow ships repair the fleet while their auxiliary continues Supply Fleet. Each ship checks its actual weapon groups. No saved roster is required.

**[Siege Station](Player-guide.md#siege-station)** appears beside Attack when you select a single capital and right-click an enemy station. The commander and each battery check clearance from individual working guns. Artillery spreads across the firing line, CAP covers the fleet and spare fighters and bombers attack the designated station as local resistance falls. Rescue CAP and player orders take priority.

**[Replace losses](Player-guide.md#replace-losses)** records equipped ships by group and can commission exact replacements at player or allied yards. Set Commander + fleet once on the flagship to cover nested groups. Individual groups can override the policy or opt out. The Loadout page now puts each dropdown on its own line.

**Supply Construction** sends a freighter and its Follow group to supply player build storage. It matches loads to available holds, dispatches travelling followers, protects station reserves and can buy missing materials against construction bids while protecting your credit reserve. See the [setup guide](Player-guide.md#supply-construction).

**Capture Ships** now shares target reservations across your fleets. A second fleet that encounters an existing pursuit looks for another eligible target. Existing Capture Ships and Replenish Crew orders carry over when you reload.

Select a role on the direct commander's Loadout page to assign a standing order. Tune escort, line, artillery, interception and strike behavior. Fleet Doctrine includes Sector Authority and Privateers. Disable the standalone version before enabling Fleet Doctrine.

For a rear carrier, put its bombers on **Strike Reserve → Fleet target**. Choose a 10, 25 or 50 km strike radius in the bomber group's Limits. [Compare the four release options](Player-guide.md#choose-automatic-or-manual-bomber-release).

See [range evidence and limits](Range-evidence.md), [narrow menu controls](Release-1.64.md), [panel performance and removal](Release-1.63.md), [mixed carrier groups and inherited limits](Release-1.62.md) and [fleet coordination](Release-1.61.md).

## Installation

Copy the `fleet_doctrine` directory into X4’s `extensions` directory. The file `extensions/fleet_doctrine/content.xml` should be directly inside the mod directory. Check dependencies in the manifest and enable the mod in Extensions. Restart X4. Back up your saves first.

Development tools may require a local X4 installation, extracted schemas or external test fixtures. Game files, other mods, saves and local logs are excluded.

## Package and verify a checkout

From a clean checkout with Python 3.11 or newer, run these commands in order.

```text
python -B tools/package_preview.py
python -B tools/test_install.py
python -B tools/test_saved_orders.py
python -B tools/test_formations.py
python -B tools/test_rolling_replacements.py
python -B tools/test_authority.py
python -B tests/radar.py
```

The packager verifies all 45 files against the source and rejects injected test drivers. It leaves an existing ZIP untouched and fails if its contents differ. The fresh-install tests use temporary directories. They do not change your game.

PowerShell 7 users with locally extracted X4 8.00 schemas and audited scripts can also run `./tools/build.ps1 -Libraries <audit>/base/08.dat/libraries -SkipArchive`. This checks stock and merged script selectors using the matching `<audit>/merged/aiscripts` directory. The portable packager does not perform this in-game compatibility audit.

With Python and lxml installed, run `python tools/check_native_fire.py <stock-aiscripts> <SWI-aiscripts>` using the extracted game scripts and SWI patch directory. This checks the native firing and wait sequence with SWI and Fleet Doctrine only. It does not measure live cooldowns. For the optional LuaJIT panel benchmark, run `luajit -e "JFD_PANEL_BENCH=true" tests/map.lua` from the checkout root.

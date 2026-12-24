# Renab - Fleet Doctrine

X4: Foundations · Renab · 1.65 verification branch

Includes Sector Authority and Privateers. Disable the standalone Privateers extension. Opt in by group. Per-ship escort, line, artillery, interception and strike policies. Lab preview.

Unreleased. See the [1.65 verification results](https://github.com/renab/x4-fleet-doctrine-test-range/blob/main/Regroup-165.md) and [1.64 A-G comparison](https://github.com/renab/x4-fleet-doctrine-test-range/blob/main/A-G-review.md). Use a disposable profile. Disable standalone Sector Authority & Privateers before enabling this integrated version. See the [player guide](Player-guide.md) and [group configuration](Profiles.md).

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
python -B tools/test_authority.py
python -B tests/radar.py
```

The packager verifies all 42 files against the source and rejects injected test drivers. It leaves an existing ZIP untouched and fails if its contents differ. The fresh-install tests use temporary directories. They do not change your game.

PowerShell 7 users with locally extracted X4 8.00 schemas and audited scripts can also run `./tools/build.ps1 -Libraries <audit>/base/08.dat/libraries -SkipArchive`. This checks stock and merged script selectors using the matching `<audit>/merged/aiscripts` directory. The portable packager does not perform this in-game compatibility audit.

With Python and lxml installed, run `python tools/check_native_fire.py <stock-aiscripts> <SWI-aiscripts>` using the extracted game scripts and SWI patch directory. This checks the native firing and wait sequence with SWI and Fleet Doctrine only. It does not measure live cooldowns. For the optional LuaJIT panel benchmark, run `luajit -e "JFD_PANEL_BENCH=true" tests/map.lua` from the checkout root.

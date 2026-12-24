# Fleet Doctrine 1.63 preview

[Download the package](Fleet-Doctrine-1.63.zip) · [Player guide](Player-guide.md)

## Map performance

Missing display values are now cached during one panel build. Inline selectors share a separate short-lived cache. Native callbacks and later commands read live data.

In a LuaJIT simulation with ten groups, missing optional fields and 10, 100 or 300 ships, detailed construction fell from 542 blackboard reads to 14. Inline plus detailed construction fell from 615 to 24. Each native assignment and launch pair retained both handlers. The 32-read test budget covers the simulated builds.

In the isolated X4 trial, 10, 100 and 300 ships cycled from native to active and back. The largest wave split into groups of 256 and 44. One pilot kept its personal order and 299 held station. Every active slot cleared. All twelve detailed samples used 13 reads idle or 15 active. The separate single-group inline probe used seven reads each time. These are simulated rows backed by the actual game registry. The test does not measure click-to-frame latency.

In a separate visible map check, Alpha retained Follow and Launched. The new inline row changed Screen to Reserve and back without activating pilots. Both changes appeared in the detailed panel. At the small range resolution the two Registry toggles both began with the same clipped text.

## Removal

In the 1.62 mixed fleet trial, reloading with the extension enabled cleared all ten slots and retained four plans plus inherited restrictions. Disabling it before loading left the original native Follow order active after 320 seconds. Eight MoveWait orders cleared between 218 and 239 seconds. Stop groups before removal. See the [read-only order checker](tools/check_saved_orders.py). Combat scripts are unchanged in 1.63.

## Native weapons

The offline check applied 34 combat selectors to X4 8.00 with the SWI 0.91 patches. All four attack scripts retained their native shot and damage application counts and timing instruction sequence. Permission and subsystem selection can still change. Per-weapon cooldown continuity through attention changes remains unverified.

Archive SHA-256 `2aa8e819695ca3628984890740fc7b4a2d63fa7fb688cbb4e3e43d1633ab0bee`.

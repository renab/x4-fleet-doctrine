# Range evidence and limits

For 1.68 see the [strike release and radius checks](https://github.com/renab/x4-fleet-doctrine-test-range/blob/main/Strike-168.md). For 1.67 see the [standing doctrine and deck checks](https://github.com/renab/x4-fleet-doctrine-test-range/blob/main/Standing-167.md). For 1.66 see the [withdrawal, counterattack and cleanup checks](https://github.com/renab/x4-fleet-doctrine-test-range/blob/main/Regroup-166.md). Earlier results below apply to the builds named.

The test range is a synthetic scenario. This record identifies which conclusions came from earlier builds and which were checked in the current release. The [test range](https://github.com/renab/x4-fleet-doctrine-test-range) and the two compatibility extensions ship separately.

## Map and role selection

The 1.64 narrow-window test used a commander with two direct Alpha followers. The Actions menu displayed both Named profiles and Inline doctrine. Enabling the latter added one Screen selector below Alpha's original Follow and Launched pair. The Preview profile scrollbar remained inside the right panel. At this resolution some long choices still abbreviate. In [1.63](Release-1.63.md), changing the inline choice to Reserve and back updated both plan displays without starting combat. These checks used a mouse. Controller navigation, other display scales and click-to-frame latency remain unmeasured.

## Fleet trials

| Scenario | Recorded result | What it establishes |
|---|---|---|
| Two groups, 300 ships, 1.63 | 255 of 256 and 44 of 44 active, then zero. One personal order survived. | Activation and release across the full roster |
| Mixed carriers, [1.62](Release-1.62.md) | One line ship, two rear ships, a bomber and seven interceptors. The bomber held under inherited limits and attacked after those limits were removed. | Distinct policies within one command chain |
| Reload, 1.62 | Four saved plans retained. Ten control slots cleared. The bomber returned to native control. | Plans survive reload. Restart the groups you want active. |
| Direct removal, 1.62 | One Follow persisted through 320 seconds. | **Failed** for unattended removal. Stop groups first and follow the [rollback instructions](Player-guide.md#saving-and-removing-fleet-doctrine). |
| Transfer, 0.92 | Six patrols reattached after both transfers in each attention mode. The seventh pilot kept Wait. | Same-sector transfer with the carrier on its default Escort |
| Optional UI stack, 0.94 | Automatic and manual trials issued 19 and 17 bomber attacks with UI Extensions, Reactive Docking, AI Tweaks and Mod Support APIs. No rounds were spent before handoff. | Historical command compatibility only. An Attack order alone cannot establish weapon contribution. |

### Time from accepted commands to observed orders

The earlier 1.58 synthetic run recorded six cycles on two groups of 256 and 44. Across 329 paired snapshots, one pilot retained a personal order, the active count matched the slot count and the queued count stayed at zero. Each first Start claimed 255 slots by the next sample. Each second Start brought the total to 299 by the next sample. Some pilots took longer to show a hold order.

| Cycle | Holds at first sample after second Start | Seconds until all 299 holds observed |
|---|---:|---:|
| 1 | 298 | 6.0 |
| 2 | 285 | 8.0 |
| 3 | 287 | 8.0 |
| 4 | 290 | 8.0 |
| 5 | 286 | 8.0 |
| 6 | 287 | 8.0 |

Each first Release left 44 holds and the second left zero by the next sample. The median time to observe all holds was 8.0 simulation seconds. These are upper bounds at roughly two-second sampling intervals. To reproduce, subtract the range clock start from the accepted command timestamp for each revision in the script log. Subtract that relative time from the first matching range sample time. This measures simulation state after acceptance. It excludes mouse input and UI redraw time.

A separate three-cycle save test used the same 300 ship identities throughout. The three combat registries referenced 3 lists before activation, 605 during both measured active cycles and 3 after release. The compressed save grew from 593.5 to 597.1 KiB between the first and last idle snapshots. The entire simulation contributes to that difference. Longer sessions remain unverified.

## Screen versus Follow

[Twenty historical range engagements](https://github.com/renab/x4-fleet-doctrine-test-range/blob/main/Screen-trials.md) used an unarmed commander and twelve escorts, one on manual Wait, against twelve fighters. Five paired runs per attention level alternated which plan went first. No rounds were excluded.

Nearby, the commander had a smaller sampled shield deficit with Screen in four pairs and a larger one in the fifth. The median paired reduction was 579 shield points. Median enemy survivors at the end of the short observation window were 12 with Screen and 11 with Follow. Remotely, neither plan registered a sampled commander shield deficit. Both registered fighter hull damage attributable to escorts. These encounters establish that native damage is possible in both modes. The results do not demonstrate a general survival advantage.

The audited capital script limits targets considered per volley to the smallest of five, the operational turret count and the available target count. It samples a one-to-four-second wait parameter. That parameter alone does not determine shot cadence. Fleet Doctrine preserves both settings. This native target count places no limit on ships assigned a role.

## Heading and attention

In the 1.43 heading trial, two ships without turrets provided cleaner evidence than the hybrids. The table gives initial heading error in degrees and native bullet-hit notifications while on Attack. Each pair is angle / hits. The angles were sampled after setup and are not firing arc limits.

| Fixed mounts | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| Six | 63° / 0 | 44° / 49 | 121° / 60 |
| One | 6° / 12 | 80° / 9 | 174° / 3 |

Both fixed-gun ships returned to Follow on withdrawal in all three runs. Hit notifications do not measure damage. In 1.44 the observer moved 450 km away and back. Both marked capitals aimed nearby and the remote controllers permitted forward fire. The pilot with a personal Wait retained it. A shared missile magazine cannot identify individual launcher cooldowns.

### Attention change observations

The [attention checker](https://github.com/renab/x4-fleet-doctrine-test-range/blob/main/tools/check_attention.py) separates the two intervals that straddle changes from the stable samples. Each recording has 44 fleet snapshots with six assigned ships and a seventh under a personal Wait. All ships retained their commander and none had duplicate control slots at a sample. The manual pilot never entered control.

| Recording | Nearby bullet events | Remote bullet events | Nearby again | Other attackers excluded |
|---|---:|---:|---:|---:|
| Gun alignment | 5 | 0 | 18 | 72 |
| Ion battery | 5 | 0 | 42 | 45 |
| Mixed battery | 3 | 0 | 21 | 15 |

No attributed events fell inside the uncertain intervals. Remote simulation can apply native strength without a bullet notification. The zeroes therefore cannot establish zero remote damage. These are separate loadouts. Do not pool their event counts to estimate the effect of changing attention.

## Reproducing the script check

Extract your own X4 8.00 and SWI 0.91 scripts. Apply SWI before Fleet Doctrine. The [script check](tools/check_native_fire.py) evaluates the complete fighter, medium, capital and big-target combat diffs. The medium hook depends on SWI's surface-element test. Running against stock files alone misses this prerequisite. The check excludes third-party patches. See the [build instructions](README.md) for the separate merged-stack checks.

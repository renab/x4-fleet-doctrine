# Fleet Doctrine 1.58 preview

## Patrol and radar

A pilot reuses its scanner's contact list for the current combat review. Docked interceptors can share the carrier's list. Airborne pilots use their own radar. Each pilot still computes engagement limits, cover and clearance separately. A new review discards the snapshot.

Combat tracing records `capleash` when a direct attacker is outside a watching pilot's patrol boundary and there is no eligible contact inside. See the [player guide](Player-guide.md).

## Evidence and limits

* In two live isolated waves, the same pursuit fixture placed an attacker about 3.6 km away. At eight seconds, the short setting assigned zero pilots and the long setting assigned eleven. Both groups intercepted once the attacker moved inside. All eleven available pilots in each group rejoined on withdrawal. The runs reported no runtime errors.
* The end-of-implementation checks covered 137 recorded scenarios. Only the pursuit recording in that set used 1.58. Earlier recordings describe their respective builds. The map harness needed an update to locate commands by ID after adding compact controls.
* The installed preview matched the 42-file package after removing the temporary driver. The [AL bridge](https://github.com/renab/x4-al-subsystem-compatibility) 0.02 passed its 16 selector checks against X4 8.00. Disposable full-stack evidence is from Fleet Doctrine 1.52 with bridge 0.01. The original AL extension may still report its obsolete selectors.
* Controller navigation, precise per-weapon cooldown continuity and long-term campaign stability remain unverified. Use a disposable profile. The [player guide](Player-guide.md) includes rollback steps.

Archive SHA-256 `eb98acb41b180e19b6650bf8b659f8aa6a395839dd10bf281f24ab60d7b19408`

## Six activation cycles with 300 ships

A separate live 1.58 run lasted 657.6 simulation seconds with zero reported runtime errors. All 299 eligible ships settled before the 32-second deadline in every cycle. Some ships were late at the first sample. All recovered without intervention. The manual Wait stayed intact and each release cleared the doctrine orders. The two-second sampling interval limits timing precision.

Median private memory during active windows stayed within 6,123–6,124 MiB. This short run showed no sustained increase. It cannot isolate the radar cache from other X4 allocations.

Two native rosters of 256 and 44 kept the same ships for all cycles. One ship had manual Wait. Native and released samples include the loaded extension. Whole-process counters include rendering and background simulation. They cannot establish per-script cost or rule out slow leaks. Memory columns show medians in MiB.

| Cycle | Phase | Samples | Simulation s | Wall s | CPU cores | Working MiB | Private MiB |
|---|---|---|---|---|---|---|---|
| 1 | Native | 5 | 8.0 | 8.0 | 0.67 | 3647 | 6154 |
| 1 | Active | 31 | 60.2 | 60.3 | 0.61 | 3617 | 6124 |
| 1 | Released | 4 | 6.0 | 6.0 | 0.68 | 3617 | 6123 |
| 2 | Native | 5 | 8.0 | 8.0 | 0.66 | 3617 | 6124 |
| 2 | Active | 31 | 60.1 | 59.3 | 0.62 | 3617 | 6124 |
| 2 | Released | 4 | 6.0 | 6.0 | 0.73 | 3617 | 6123 |
| 3 | Native | 5 | 8.0 | 8.0 | 0.60 | 3617 | 6123 |
| 3 | Active | 31 | 60.1 | 60.4 | 0.65 | 3617 | 6123 |
| 3 | Released | 4 | 6.0 | 6.0 | 0.56 | 3617 | 6123 |
| 4 | Native | 5 | 8.0 | 8.1 | 0.63 | 3617 | 6123 |
| 4 | Active | 31 | 60.1 | 60.4 | 0.61 | 3617 | 6123 |
| 4 | Released | 4 | 6.0 | 5.0 | 0.76 | 3550 | 6056 |
| 5 | Native | 5 | 8.0 | 8.0 | 0.65 | 3550 | 6056 |
| 5 | Active | 31 | 60.1 | 60.4 | 0.63 | 3617 | 6123 |
| 5 | Released | 4 | 6.0 | 6.0 | 0.59 | 3617 | 6123 |
| 6 | Native | 5 | 8.0 | 8.1 | 0.61 | 3617 | 6123 |
| 6 | Active | 31 | 60.3 | 60.4 | 0.63 | 3617 | 6123 |
| 6 | Released | 4 | 6.0 | 6.0 | 0.59 | 3617 | 6124 |

## Time to settle

The first Start goes out at 16 seconds and the second at 18. The initial target is 299 holds at 22 seconds. A late cycle records its shortfall and must recover before 32 seconds. The Active counter window begins at 32 seconds. The two groups receive Release at 94 and 96 seconds. Times are relative to each 110-second cycle.

| Cycle | Holds at first sample from 22 s | All holding from | All released by |
|---|---:|---:|---:|
| 1 | 298 | 24.1 s | 98.3 s |
| 2 | 285 | 26.4 s | 98.5 s |
| 3 | 287 | 26.6 s | 98.7 s |
| 4 | 290 | 26.8 s | 99.0 s |
| 5 | 286 | 27.1 s | 99.2 s |
| 6 | 287 | 27.3 s | 99.6 s |

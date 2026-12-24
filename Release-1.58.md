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

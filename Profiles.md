# Fleet Doctrine sample setups

These are manual configurations for the experimental build. Each row is a separate native group on its immediate commander. Use as many ships as you need. The examples assume deployed ships and leave native docking, turret modes and automatic resupply in your hands.

Open the immediate commander's Loadout in Map Information. Set the native assignment and choose a doctrine. Check the active count against the roster. Ships resume automatically as they finish other work.

## Read the property tree

Expand a fleet in Property Owned. A bracketed role after the native group name belongs to that row’s immediate commander. **Fwd** means Forward Screen, **Heavy** means Heavy Escort, **Support** means Siege Support and **Arty** means Stand-off Artillery. The label shows the plan. Confirm activity and current orders in Loadout. A nested group with the same letter has independent settings.

## Check what ships are doing

**Check live orders** also counts two kinds of subsystem targeting on ships currently running Attack. **Hardpoint** counts the exact privateer job with a functional component on that target. **AL preference** counts other attacking pilots with a Subsystem Targeting Orders preference. A preference does not prove the ship is firing or that the selected part was hit. Zero counters are hidden.

In a group menu select **Check live orders**. This takes a snapshot. The header reports the number of ships currently on Attack, split between Fleet Doctrine and other orders. FD includes the recorded Attack from an integrated mission when the same order is still running. Other includes player orders, X4 and other scripts. Dock counts current DockAt and DockAndWait orders. A queued order, shots in flight and a turret firing under Follow do not count as an active Attack. Select the action again to refresh.

## Keep a group under native control

**Vanilla (skip profiles)** leaves a group under its native assignment and marks it **Opted out**. Profile previews show **Keep Vanilla** even if the parent uses a tree profile. This choice is separate from an unconfigured group. **No doctrine** clears the opt-out, or you can choose a specific plan directly. Fleet-wide restore and Disable all still clear the affected settings.

## Apply a profile

Select a commander in Map → Information → Loadout. In Fleet Doctrine use **Preview profile** beside Registry. The local options affect the selected commander’s direct groups. Options marked **tree** walk down that commander’s branch, including each occupied group once. Review each commander ID, group, count and proposed change. Mixed indicates more than one ship size. Applying the preview assigns the roles immediately.

| Native assignment | Imperial Siege Group | Carrier Defense |
|---|---|---|
| Follow | Siege Support | Screen |
| Attack | Battle Line | Battle Line |
| Defence | Battle Line | Close CAP |
| Intercept | Close CAP | Close CAP |
| Bombard | Artillery | Strike Reserve with manual release |

Choose **Apply doctrines now** to replace matching plans and settings. Unmatched and opted-out groups stay unchanged. If the roster changes, preview again. **Reset local groups** clears matching plans on this commander. **Cancel preview** discards only the proposal.

**Save my profile** records one reusable template in this save, from the selected commander’s direct groups. It matches by group number and native assignment. Replacing it requires confirmation. It copies launch policy and other settings, leaving live orders, targets and release permission behind. Disable all and clear settings also clears this template.

## Pursuit

Outside Strike Reserve, the second selector in **Limits** scales the ship’s pursuit distance. 100% preserves the original calculation. 60% tightens the perimeter. 150% gives combat ships more room. A short limit passed down the chain takes precedence. Check effective limits to see whether a parent is restricting the wing. A Follow group can pass its restriction on while retaining its normal screening position. Strike Reserve uses a separate 10, 25 or 50 km carrier-centered radius. The same inherited short or standard caps constrain this to 10 or 25 km. Radar and exposure limits still apply. Pod coverage remains centered on the boarding operation. [Rescue CAP](Player-guide.md#rescue-cap) can extend a verified interception to 20 km during a Strike withdrawal. Short pursuit and Direct protection keep fighters local.

## Formation spacing

Follow groups can choose Close, Auto or Wide alongside Transit. Close requests 75% of the ship’s normal spread. Wide requests 125%. Physical size, peer clearance, route safety, commander coverage and the 3.1 km spread cap still constrain the slot. This changes the initial preferred position and subsequent returns to that position. It does not force a ship into a blocked waypoint.

## Targets and risk

Battle Line and Artillery default to **Commander target**. During a ship engagement, **Local threats** favors nearby attackers of this group and its commander. **Fighters first** prefers non-capital ships. **Capitals first** prefers capital ships. **Defensive only** restricts selection to direct attackers during the engagement. **No Attack order** leaves firing to native weapons while the group maintains position. These settings never change turret modes or grant strike permission. Bombardment remains restricted to capital ships. Alternative targeting does not redirect privateer attacks.

**Balanced** uses the full requested firing band. **Conservative** raises its lower bound by 45% of the band width. **Aggressive** lowers the upper bound by the same amount. The role’s original safety checks still apply. These are positioning preferences, not damage or casualty forecasts.

## Battery range

Battle Line and Artillery offer these settings. Range refers to native Attack order parameters. X4 still controls final positioning, orientation, weapon arcs and firing. An order in range does not prove a hit.

| Mode | Requested range | Reference |
|---|---|---|
| Role default | Line 62–86%, Artillery 82–94% | Longest reported combat reach |
| Maximum range | 84–96% | Longest reported combat reach |
| Main battery | Role band | Primary fixed guns, then secondary fixed guns, operational turrets, then loaded missile weapons |
| Full broadside range | Role band | Shortest positive range of operational turrets outside mining mode, limited by ship reach |
| Siege | 88–96% | Longest reported combat reach |
| Aggressive approach | 40–70% | Longest reported combat reach |

Siege is the only option that permits a station target. Assign Attack or Defence. Use [Siege Station](Player-guide.md#siege-station) on the immediate commander for a controlled approach, or a direct Attack for native commander movement. Bombardment remains ship-only. Under plain Attack an escort must already be within firing range. Siege Station can move an eligible escort into range. Both require clearance from working hostile guns. Each emplacement must be farther from the ship than its reach plus the group buffer, 1 km and the movement allowance. A distant gun on the opposite side can leave a safe firing position. Other ships are checked independently. Move the commander to withdraw. Stop alone returns ships to their native assignments.

## Carrier holding outside the battle

Keep the carrier on Wait. This setup lets you designate a hostile capital without moving the carrier toward it.

| Group | Native assignment | Plan | Clearance | Out / back |
|---|---|---|---|---|
| Local fighters | Interception | Close CAP | 1.5 km | 55 / 90% |
| Bombers | Bombardment | Strike Reserve | 2.5 km | 55 / 90% |
| Turret escorts | Follow | Screen | 1.5 km | 40 / 85% |

For automatic flagship support, select Fleet target on the bomber group and set its radius under Limits. Keep Reserve on the carrier. For explicit control of the bombers choose Manual, Pick target, Commander only and New release. If the carrier cannot supply the bombers, use Fleet suppliers with an eligible supplier in the same hierarchy or Stay with fleet. Check the automatic resupply setting before expecting a reload.

Mark the target by ID and confirm its position. Send releases the participating wave. Ships joining later need Send held. Clear target cancels the designation while keeping the plan active. **Stop hands control back to X4. Native Bombardment can immediately attack.**

## Advancing battle line with local protection

Put the attack groups on the flagship. Open each line ship's own Loadout to configure its escorts. A fighter protecting a line ship uses that ship as its local anchor.

| Commander | Native assignment | Plan | Clearance | Out / back |
|---|---|---|---|---|
| Flagship | Attack | Battle Line | 1.5 km | 40 / 85% |
| Flagship | Attack | Stand-off / Siege Artillery | 4 km | 55 / 90% |
| Line ship | Follow | Heavy Escort | 1.5 km | 40 / 85% |
| Line ship | Interception | Close CAP | 1.5 km | 55 / 90% |

To hold the artillery ship’s own escorts to its 4 km margin, choose **Include subordinate wings** on the flagship’s artillery group. For escorts operating under their own limits leave the Attack group at **Default (local)**.

Issue Attack against a hostile ship. A short-range artillery member may hold while a longer-range member engages. A Move and Wait on the immediate commander recalls combat wings. Check local commanders separately when withdrawing a nested fleet.

## Rear guard near hostile stations

| Group | Native assignment | Plan | Clearance | Out / back |
|---|---|---|---|---|
| Forward pickets | Follow | Forward Screen | 2.5 km | 55 / 90% |
| Rear coverage | Follow | Siege Support | 4 km | 55 / 90% |
| Trailing escorts | Follow | Reserve | 4 km | 70 / 95% |

Screen, Forward Screen, Siege Support and Reserve use native turret fire. Heavy Escort also issues a local Attack when a small or medium ship directly attacks the escort or commander. A commander-designated ship is eligible only inside the escort’s current firing band with room beyond enemy reach. The escort uses 90% of fixed gun reach for direct threats in that band. Beyond that band it can use the longer of the main battery and operational turret ranges. It excludes protected prizes and checks nearby station guns. The default local radius is 4.8 km, scaled by pursuit and capped at the 5 km formation boundary. A movement order, lost contact or exceeded limit ends the temporary attack and allows regrouping. Turrets may continue firing.

A larger clearance increases the margin used for planning. It cannot guarantee protection. A screen may choose a less exposed position while still inside a weapon envelope. Reserve trails its commander by default. Choose Cover nearby ships on Reserve or Siege Support for a limited shift toward an attacked ship under the same commander.

## Lab checks

These combinations are examples, not a claim that each full fleet has passed a live exercise. See [recorded results](Range-evidence.md#fleet-trials) for selected fleet sizes and outcomes. Roles resume automatically on reload.

## Main battery steering

When Main battery is selected, a capital with primary guns can bring its bow toward the assigned target during a doctrine Attack. A different order or commander invalidates the request. Turret settings and actual firing stay with X4. See the [heading and attention results](Range-evidence.md#heading-and-attention).

## Why a ship stays out

Select **Check group readiness** after choosing a plan. The header is a snapshot. Run it again after changing membership, repairs or carrier settings.

- **Eligible** counts pilots available for duty. A readiness check only reports their current state.
- **Busy** counts ships on a different or queued order. This can include a pilot already on duty.
- **Dock hold** counts remaining ineligible ships on deck or under a group docking override. For CAP, check **Include docked on alert** and whether the ship is docked at its own immediate commander. For Strike Reserve, check **Include docked on release**. A ship in repair may still be held.
- **Away** counts other idle ships outside the commander's sector.
- **Health** identifies remaining hull and shield holds. **Other** covers unresolved checks such as equipment and pilot availability.

Each member appears once. When several conditions apply, address the first reported hold and check again. A readiness request does not change the doctrine or authorize a strike.

## Screen safety

**Blocked** counts pilots waiting for a clear route. The default order remains available during retries. A pending travel, recovery or commander move by itself does not qualify. **Exposed** counts controlled screen destinations inside estimated hostile weapon reach at the latest assessment. The ship can continue screening while seeking a safer position. The number describes exposure, not hits or a prediction of survival.

Hover over status for the explanation. When a mission or turret notice takes priority the hover still includes the safety details. These indicators apply to individual pilots and leave turret modes unchanged.

The two-minute group log adds a sampleclearance entry for an active Screen pilot. blockedUntil is the game time of its next clearance retry. endMargin is estimated spare distance in metres at the assessed destination, with negative values indicating exposure. A null value means no applicable reading. Each review samples at most 16 members and rotates through larger groups.

## Compact group controls

Choose **Hide group settings** in the group's doctrine list. **Show group settings** restores the full controls. Registry → Actions can hide or show every group on the selected commander. A nested commander keeps its own layout. Current status and Strike Reserve launch controls stay available. These display choices last for the session and never change assignments, settings or orders.

Hover over a blocked or exposed group to see which pilot is next to retry and whose destination is deepest inside estimated weapon range. The distance is the estimated clearance shortfall at that destination. It does not measure hits or distance from the ship’s present position.

## Balance by fitted strength

Close CAP offers this optional alternative to **Cover local threats**. The first available pilots cover reachable contacts before adding support. Further pilots favor the contact with the least assigned strength relative to its own. A heavy interceptor can count more than a light fighter. Direct threats and shorter travel break ties, with a small preference for keeping the current target.

Both sides use the same estimate. Start with one point, add one per operational weapon or turret, add two for loaded missile capability, and add one each at 10,000, 25,000 and 100,000 combined maximum hull and shield points. These are adjustable design assumptions about equipment and durability, not measured damage per second. Safety checks, range limits, recall, manual orders and protection of a boarding target still apply. There is no pilot limit.

## Coordinated protection and adaptive range

Close CAP shares coverage across groups of one immediate commander. After covering open threats, give extra support to a nearby group under attack, especially a recovering ship or a bomber on a sortie. Pilots still need local radar and a reachable target. Direct-only and boarding patrols retain their own priorities. Committed patrols can defend a nearby wingmate under fire when the same battery already covers the commander.

For Battle Line or Artillery choose **Adapt to local strength** under Targets. Balanced remains the default. The adaptive setting compares fitted strength and reach with nearby active support. Outmatched pilots prefer more distance. A badly damaged or depleted pilot that is also substantially outmatched can disengage. Line ships with a clear advantage can close in. Artillery still requires a safe firing band.

**Split capital hardpoints** keeps capital attackers on the commander's ship target. It shares reachable external turrets, engines and shields between attackers, favors threatening guns and excludes integrated mounts. Explicit AL preferences take precedence. If no part qualifies, the native attack continues.

**Coordinate strike wave** is an optional Strike Reserve exposure setting. Each group chooses a common arrival time eight seconds after eligibility. Ships needing longer approaches may depart up to five seconds earlier. This is an estimate. It never grants launch permission, and native pilots can take longer to get into position. The clock is discarded if the target, command, release generation or active plan changes.

## Field Repair

Select [Field Repair](Player-guide.md#field-repair) on the Follow group belonging to a Supply Fleet auxiliary. Assign it explicitly. The role discovers compatible repair banks and fleet clients at runtime, and uses the Range selector for its service radius. The auxiliary itself remains on native Supply Fleet.

# Fleet Doctrine · Player guide

## Reconnecting a lost command branch

Leave Replace Losses enabled. Every 30 game seconds Fleet Doctrine checks existing combat requests whose commander was destroyed. An active commander build takes priority. When the yard cannot supply the design, a verified acting deputy can receive the wing in a free group. The original commander request stays queued. If no successor remains, an inherited branch can use a free group on the original flagship.

The general logbook records the old and new groups under **Fleet replacement branch restored**. This moves requests only. Ships on explicit orders keep them. A missing order history, conflicting roles or an unverified commander can leave requests on hold. **No exact yard** still requires an eligible supplier for the recorded equipment.

## Flagship succession

**Awaiting succession** means the replacement exists and the command transfer is still unconfirmed. Check the acting commander for queued orders and check that surviving branches are still with the fleet. Finish any orders you want to keep. Fleet Doctrine retries without buying another flagship. A detached branch with pending jobs holds its queue until it rejoins the original fleet.

## Combat Resupply

Enable Fleet Doctrine and assign a tender to **Supply Fleet**. Leave Rear Echelon enabled to advertise extra buy offers at a safe holding position. Keep automatic resupply enabled for ships that should request ammunition. Existing fleets use their current assignments after restart.

- A capital can take a partial refill from an idle fleet tender. The game checks the combined ammunition and drone request against onboard stock. A recent hit to either ship defers the ammunition stop for 30 seconds. A pending repair takes priority.
- Every ten seconds the fleet checks temporary automatic capital restocks. Better queue position, fewer missing materials or another 100 m of approach counts as progress. After 60 seconds without progress in the same sector outside travel drive, the ship leaves the stalled queue. A pending repair skips that wait. Automatic ammunition requests then pause for two minutes. X4 decides when to retry.
- The tender remembers each pilot's latest ammunition request for ten minutes and subtracts rounds already aboard. Forecasts use default ware recipes. The builder checks actual material availability before admission. Existing queued jobs can supply their own bill of materials.
- Supplemental buy offers are for player traders at average price. They share free hold space and account for visible buy offers and reservations. Assign traders directly to the tender with **Trade for Commander**. They may deliver in restricted sectors and cross travel blacklists when no permitted route exists. Pickup sectors must still pass activity and travel restrictions. Native supplier, faction and price rules remain in force. Other traders retain normal route restrictions. The tender stays on station. Actual deliveries depend on X4 trading. During a commander attack, a safe hold with outstanding demand also lets X4 resume its native offers.
- Explicit equipment orders, active builds, repair orders and manual docking commands stay under X4 control. Search the debug log for `[JFD] Combat Resupply` to see releases and requests.

## Line Carriers

On a player carrier leading a fleet, open **Loadout → Fleet Doctrine → Flagship posture**. The choice is saved per ship. Select **Battle Line** to reset it.

- **Battle Line** is the default for armed combat carriers. It uses the destroyer movement routine and weapon ranges. Below 70% hull or 15% shields on a shielded ship, the override yields to native movement.
- **Carrier** leaves movement to X4, including its active wing checks.
- **Rear Echelon** uses 60–90% of the smaller of radar range and pursuit distance even with docked wings. This is distance from the target. Supply tenders use their own positioning behind the commander.

Flagship positioning applies during autonomous ship combat under Sector Defense, Patrol, Protect Position, Protect Station or Protect Ship. It does not select targets or create orders. Queued orders, player control or presence aboard, boarding, docking, mission ships and station attacks keep native movement. Changes take effect on the next eligible movement pass.

For an armed carrier under another ship, use Attack or Defence assignment and select **Battle Line** on the carrier's group. The carrier uses destroyer positioning during Fleet Doctrine attacks. Set fighter and bomber roles on the carrier separately. This setting does not launch, dock or reassign its wings.

Leave the standalone Line Carriers extension off. Its global override would also affect ships outside Battle Line. Supply Fleet / Rear Echelon, Stand-off Artillery, manually ordered ships and the ship you occupy keep their existing behavior. The override does not extend to a flagship you order to attack directly.

## Fleet Templates

Open a player ship's **Information → Loadout → Fleet Templates → View**. The panel also appears on a ship with no subordinates. Fleet Doctrine must be enabled. Designs, associations and projects live in the campaign save.

### New template and Edit template

1. Select a commander. Click **New template**, enter a name, then click **Save template**. Enter alone does not save or spend credits. The design includes that ship and its subordinate tree. You can save a carrier inside a larger fleet separately.
2. Open **Edit template** and choose a template, then a numbered branch. Each captured hull has its own line so different equipment fits stay separate. **Copies** is per parent and includes the entire subordinate branch. Set zero to omit a branch or one to bring it back. The flagship always has one copy.
3. **Add child** adds the current ship's design under the selected line in the group you choose. An assigned exemplar supplies its native assignment and doctrine. An independent exemplar uses Follow. **Copy wings** copies a different saved template's children, preserving their group numbers and descendants. This is a snapshot. Later changes to the source wing leave the copy intact.
4. **Revise → Use … as selected hull and equipment** substitutes the ship whose Loadout is open. Keep a compatible hull for the assignment. **Replace entire design** captures the open ship's tree again, replacing edits. Save another named copy first if you want to keep the old design.
5. **Custom** assigns priority 1 through 9, highest first. Edits increment the version. Fleets retain their approved versions until you choose to reconcile them.

### Preview and build

Acquire an independent flagship. Select **Reconcile fleet** and choose a template. The same workflow works for a bare flagship and a partially populated fleet. Open **Build settings** to change the following options.

| Option | Effect |
|---|---|
| Balanced | Rotate among ready parent ships so different branches grow together. |
| Capitals first | Order available capital hulls before smaller ships. |
| Economy first | Prefer lower equipped values and penalize yard queue premiums within supplier preferences. |
| Custom | Use the branch priorities. A parent must be assigned before its children can be ordered. |
| Use eligible idle ships first | Look for unassigned Wait ships with matching hulls and equipment ware sets. The preview shows their IDs. Existing ships keep their actual equipment, consumable quantities and crew. |
| Yards | Use saved group preferences or choose player yards, allied yards or a dynamically discovered supplier preference. Saved groups without a preference try player yards first. Preferred suppliers allow fallback. |
| Losses | Restore saved policies, keep only current policies, or enable automatic replacement for all groups and the flagship on completion. Existing policies take precedence. |

Choose **Procure → Preview missing ships**. This spends nothing and assigns nothing. The actual flagship fills the root even if its hull differs. Assigned ships match by immediate parent, group, assignment and hull. Check the branch list before substituting hulls. Reconciliation buys missing designs and leaves extra ships and existing fits alone. No ships are sold, stripped or removed. Conflicting native group roles, native fleet replacement or an expanded fleet over 512 hulls prevent confirmation.

**Procure → Commission** authorizes the displayed project. Preview again after five game minutes, a design or options change, a reload or a reserve change. Each project uses the live empire-wide credit floor under **Replace losses**. The estimate uses recorded hull and equipment values plus crew. It is not a price cap. Allied yards can charge queue premiums. Player yards consume production resources. The scheduler retries shortages as funds and eligible yards become available. Set a different reserve at any time.

New orders submit the saved loadout including its ammunition, drones and software to the same yard checks as Replace losses. At delivery the controller tries to hire the saved service and marine complement from available workforce while the ship is docked at the builder. It logs shortfalls for a crew shuttle. Existing people, skills, ship names, inventory, cargo, equipment modifications, orders and active combat targets are never copied. Existing group policies win. New doctrine groups enter the normal admission checks when ships join. Assign the flagship's operating orders yourself.

### Projects

View commissioned fleets, applied versions, assigned and ordered counts, yard deliveries, blocked orders and actual spending. Open a particular flagship to **Pause**, **Resume**, **Stop** or log a per-ship report. One scheduler advances one active fleet every ten game seconds in rotation. A blocked line normally retries after a minute. Check the group and supplier if a line stalls.

Pause suspends new work and handoffs. Paid orders continue building. Stop ends automatic handoff for remaining ships and leaves paid builds at their yards. Review outstanding orders before starting another project. A lost parent, an interrupted order or an assignment change can require manual review. Stop and preview again when ready. Completed projects never synchronize new template revisions automatically. To update selected fleets, open each flagship in turn, select the revised design, preview and confirm.

## Replace losses

If a yard releases a capital before Fleet Doctrine sees the completion, it checks the original yard zone and recorded build times. Leave a replacement idle while it is being identified. Manual orders take precedence. The script checks existing paid and internal deliveries before authorizing another purchase.

After multiple command losses, the surviving acting commander must be idle for handback. A persistent **Move and Wait** order can hold the transfer. The logbook identifies the ship when this happens. Clear the order only when ready to transfer command. A subordinate waiting for its own parent replacement keeps its claim while that commander is rebuilt.

Open the flagship's **Loadout → Replace losses** and choose a yard policy under **Commander + fleet**. It covers the flagship and all levels of subordinates. The mod checks for new groups every ten game seconds. Each replacement returns to the original immediate commander and group. Native replacement and the shared credit reserve still apply.

* **Inherit from fleet commander** follows the flagship's yard preference. Without an active flagship policy the group has no inherited coverage.
* **Off / exclude group** opts that group out. Groups below it still follow the flagship unless individually excluded. A specific group yard choice overrides the fleet default.
* Turning off **Commander + fleet** stops inherited coverage. Independently configured groups keep their own policies. The global disable command clears all policies and exclusions.
* On upgrade, existing commander policies extend to unset groups automatically. Earlier versions stored Off and unset identically. Review any groups you previously intended to exclude. Only future losses are covered.

* **Player yards only** uses your own blueprints and shipyard resources. **Player first, then allies** permits purchases if no suitable player yard exists. **Allied yards only** requires a known yard at +20 or better.
* **Prefer [faction]** lists the owners of known operational yards that can build for you at +20 or better. The list refreshes on load and every two game minutes. Fleet Doctrine tries the chosen ally first, then your own yards and other allies. Within a tier, a closer compatible yard wins. If that ally becomes unavailable, fallback remains authorized.
* **Yard access** checks the ship's travel, activity and station restrictions and the civilian supply restrictions, including for lost flagships. A promoted commander supplies the route origin when available. Otherwise the search uses the loss sector and a surviving player ship for blacklist checks. Without a live ship, procurement waits.
* **Existing blocked flagship orders** stay queued until another accessible yard passes the original equipment, policy and reserve checks. Only unstarted, manually paid Fleet Doctrine flagship replacements qualify. Watch the log for redirect, refund and new order entries. The alternative quote can use the original payment toward affordability. Only the same order receives this allowance. A confirmed partial refund reduces the amount due. An uncertain payment or a legacy pending refund displays Verify refund and stops further automatic transfers. Check the logbook before intervening. The final purchase checks actual cash against the reserve again. Cancelling the order yourself still interrupts replacement.
* **Flagship succession** keeps monitoring existing escorts under a verified acting commander. The replacement uses the original group. An escort already assigned elsewhere stays there.
* **Shipyard delivery** tracks the actual start of construction. After exact matches, a five-second grace period on either side of the observed start can identify a unique hull at the original yard. Conflicting matches remain pending for review. The grace period does not delay confirmed deliveries.
* **Check delivery** retries every 30 game seconds for documented group losses with a recorded yard start. A queued notification closes the preceding spawn window. For simultaneous starts from one queue check, the original group can also take a complete batch of unclaimed idle ships if every delivery has room. A single matching idle hull at the original yard can fill its original group if the slot is still open. Existing assignments, builds, pending joins and manual orders take priority. No new ship is ordered by this check.
* **Fleet reserve** protects a shared personal balance of 10M Cr by default. This is a shared minimum account balance. There is no cumulative spending cap or reset period. Zero removes this floor. The mod checks the balance before each external order. An accepted allied build costs the recorded equipped ship value (at least its hull average and resource value) plus any yard markup above par. This is a scripted price and can differ from the ship dealer. A player yard consumes materials without a credit transfer.
* **Log all queued replacements** lists outstanding jobs in the general log. Orders, deliveries and interrupted builds are logged separately. **Off** drops unpaid jobs for that group. Already ordered hulls finish and wait for your orders. A cancelled or lost build is not purchased again automatically.
* Each eligible loss enters the replacement queue immediately. Losing a carrier and its docked fighters creates separate jobs without delaying other reinforcements.
* Replace Losses submits at most one successful build every 15 game seconds across all sectors. An unavailable yard, a protected balance or a blocked group can delay a job. Fleet Templates keeps its own ordering schedule.
* Combat and recent hits no longer block replacement procurement or delivery. An operational yard must still satisfy equipment and blacklist checks. Dependent groups wait for a valid commander after a flagship loss.
* Fighters and capitals can join a fleet under fire. Reinforcements can be intercepted on the way. The mod waits for a captain and an idle ship, respects player orders, and checks ownership, boarding status and group assignment.

The order uses the recorded hull macro and equipment loadout. A missing exact build stays queued. Inventory, cargo, experienced pilots and equipment modifications are not cloned. Working ships are sampled periodically. Recent damage can delay a refit snapshot. No attempt is made to replace losses from before enrollment. Check the general log for **Fleet replacement queued**. A confirmed destruction can use a group snapshot up to 12 seconds old if the ship has already lost its assignment. Earlier unrecorded losses require manual replacement.

When construction finishes, the job keeps the exact paid hull and checks for a captain and a free order queue every ten game seconds while enabled. **Awaiting idle ship** means the delivery is waiting for native shipyard activity or other orders to finish. Keep the ship on its normal Wait default. **Awaiting succession** means the controller is checking the promoted commander or waiting for command transfer. **Joining commander** waits for a group assignment to take effect. These checks never buy another ship. A ship you assigned elsewhere will be left alone. Use **Log all queued replacements** to review the current state.

Fleet Doctrine restores group assignments and its own six custom default behaviours. It does not replay transient attack orders, old targets or launch clearances. On delivery, the replacement tries to reclaim command from the promoted ship. Keep the acting commander independent and idle with its Wait default. Busy survivors can remain attached to it. A manual change, combat orders or an ambiguous handover can prevent transfer. Check the general log before reconciling. Wait for outstanding replacements to arrive so a template does not buy the same losses twice. Keep other replacement systems off for the same ships.

**Supply Fleet** keeps native resupply and defaults to [Rear Echelon](#rear-echelon). Use **Supply Fleet (skip combat profiles)** to opt out of combat profiles independently. Use **Intercept** for Close CAP and **Bombardment** for Strike Reserve.

## Start with one group

1. Use a disposable save with X4 8.00 and SW Interworlds 0.91. Keep **Sector Authority & Privateers** disabled when enabling Fleet Doctrine. Both supply the same default behaviors. Leave the Test Range off outside the lab. Restart X4 after changing extensions.
2. Select the ship that **directly commands** the group. Open **Map → Information → Loadout → Fleet Doctrine**. Leave native assignments in place. For a first trial, use a Follow group and choose Screen.
3. Choose the role. It applies immediately to the group. Ships take up their tasks on the next review. Hover the group name for the assignment guide. Changing a native assignment refreshes the available choices.
4. Give the commander a move order. Its screen should stay with it or regroup. Use **Check live orders** to see which Attack orders belong to Fleet Doctrine. Turrets can still fire while a ship follows or holds position.

**The order belongs to the direct commander and group letter.** A destroyer’s Alpha and its flagship’s Alpha are independent. A replacement in the same group inherits its role, even if the group was empty. An incompatible assignment suspends the role until you select a compatible one. Use **No doctrine** to clear a choice or **Vanilla (skip profiles)** to protect the group from bulk changes.

**Check group readiness** is diagnostic. A pilot finishing another order, repairs or resupply can rejoin without a click. The commander can be player-flown. Fleet Doctrine does not take over the player's own ship. Hull damage below 80% invokes the group’s native-order or regroup response. Shield recovery still follows the selected thresholds.

New Close CAP and Strike Reserve groups include ships docked at their immediate commander. With Reactive Docking, leave the native group on Reactive. Forced Docked keeps ships on board. For existing settings, check **Launch → Include docked on alert** on CAP and **Standby → Include docked on release** on Strike Reserve. Choose **Already flying only** to exclude docked ships.

For several groups, use **Registry → Preview profile** and review the list, especially any descendants. **Apply doctrines now** also replaces matching active plans. See [sample fleets and settings](Profiles.md).

## Pick a role

| What the group should do | Native assignment | Plan |
|---|---|---|
| Stay near the commander and use its own turrets | Follow | Screen |
| Respond locally or cover the approach | Follow | Heavy Escort or Forward Screen |
| Guard the rear or reinforce nearby ships | Follow | Siege Support or Reserve |
| Fight with the commander | Attack or Defence | Battle Line |
| Maintain a firing band | Attack, Defence or Bombardment | Stand-off Artillery |
| Intercept local threats | Intercept or Defence | Close CAP |
| Control bomber launches | Bombardment | Strike Reserve |

Ships assess their own equipment. A mixed group can have pilots holding and attacking at the same time. Capital station attacks need a compatible assignment, the Siege battery setting and an explicit Attack or Siege Station order on the immediate commander. Fleet Doctrine leaves turret modes to you.

## Coordinate several groups

## Aggressive engagement

Close CAP and Strike Reserve now default to **Aggressive** under **Engagement**. This change applies to existing groups and templates. Earlier versions stored the default and a manually selected Guard Wing identically. Select **Conservative / avoid batteries** to restore that behavior for a group. Inherited **Safe only** still takes precedence.

* Standard aggressive CAP prioritizes fighters attacking any member of the fleet within 15 km of the responding wing's immediate commander. Long pursuit uses the same 15 km combat limit. Short pursuit and direct protection stay local. Rescue CAP retains its 20 km limit and half-fleet reserve.
* Wings share confirmed intercept orders. They aim for two interceptors per active attacker and one per other eligible local contact before releasing spare pilots for opportunistic capital strikes. The default offensive ceiling remains 75% per group.
* Aggressive pilots can fly through capital and station fire. They can launch while their commander holds a verified doctrine position or regroups. A player movement order still takes precedence. Forced docking, radar, attack permissions, boarding protection, withdrawal and service rules still apply.
* Released bombers coordinate waves by default. The release setting still controls when they launch. Siege sorties require a live Siege Station order. Enemy ships, recent hits and losses still influence the number released. Station guns alone cannot ground an aggressive wing.
* Battle Line ships can keep firing on the commander's target during formation adjustments. Artillery and the siege commander still respect weapon standoff distances. Rear Echelon and Field Repair retain their original protections.

Use **Split capital hardpoints** for capital ships attacking the commander's designated ship. Pilots spread fire across exposed components. An explicit AL subsystem preference takes priority. This setting leaves privateer capture targeting alone.

## Close CAP capital strikes

In the Close CAP group settings, open **Capital strikes**. Existing groups and templates default to **Opportunistic strikes (75%)**. Eight eligible fighters can send six on offensive runs. Eleven can send eight. Fractions round down per group. **Full commitment (100%)** frees every eligible fighter. **Fighters only** disables these capital orders.

A group can engage a nearby hostile capital covering the wing with its guns or fighting the fleet. Conservative pilots can respond inside the enemy's reach but avoid overlapping batteries and station fire.

**Safe only** blocks a fresh approach to an armed capital. A pilot already in flight can answer the capital that attacked it within the last six seconds while that ship remains in laser range. This includes reserves even when all offensive slots are taken. The pilot asks for a firing position at 90-100% of laser range. X4 controls aiming and firing. A withdrawal or recovery takes priority.

Passes last up to 45 seconds, shortened to 12 seconds from the first review in laser range. After doctrine recalls a pass, the fighter takes a 12-second break from capital runs and remains available for interception. Exposed reserves can reposition near their commander when a safe route exists.

## Rescue CAP

Use **Close CAP** on Intercept or Defence groups and **Strike Reserve** on Bombardment groups. Rescue CAP works automatically during ordinary operations and Siege Station. Existing groups keep their settings. Direct protection and short pursuit settings keep a group local. Leave Alert Deck enabled if docked fighters should respond.

A returning bomber can draw help from another carrier in the same fleet and sector. The bomber must be on a managed regroup, siege docking or internal resupply order. A fighter or its launch deck must see a hostile S or M ship actively attacking that bomber. A nearby ship flying the same course is insufficient.

* Both bomber and pursuer must be within 20 km of the responding fighter's immediate commander. The fighter must stay inside that radius. Local patrols keep their usual range.
* The fleet reserves at least half of available CAP in each sector for defense, rounding up. Five eligible fighters can send two. A lone fighter stays home. Pilots still returning from distant interceptions occupy rescue capacity.
* Damaged bombers take priority. Nearby responders cover separate pursuers before doubling up, with at most two rescue pilots per pursuer. Ordinary local protection can also engage.
* The next review rechecks radar, attack target, readiness and orders. A broken chase, loss of contact or a docking bomber ends the extra pursuit permission. Local CAP can still defend against the same enemy. Conservative pilots also check gun coverage.
* Player orders, forced docking, boarding cover and existing safety limits take priority. Enable detailed tracing to see rescue launches in JFD-Combat.log.

## Command a mixed carrier force

Put a combat carrier such as an Imperial II in an Attack group and select Battle Line. Put a rear carrier such as a Quasar in a separate Follow group and select Reserve with Rear only. Even an unarmed ship can take this rear position. Select each carrier separately to assign its own CAP and Strike Reserve. Hangars never determine the ship's combat role. Native orders and turrets remain independent.

On the superior's group, open **Limits → Include subordinate wings**. Reopen the same dropdown to add or remove each restriction. S blocks doctrine siege attacks, M holds automatic bomber runs until the wing is set to Manual and explicitly released, and R enforces conservative risk and disables committed exposure and strike travel. An explicit 100% pursuit ceiling also constrains a child set to 150%. Restriction settings travel with saved profiles. Check the child's effective limits after applying the plan.

**This group only** stops exporting that group's restrictions. A stricter rule higher up still applies. Removing a restriction can allow the existing automatic policy to resume. The limits affect doctrine orders only. They never change turret modes or prevent native X4 behavior after release.

## Optional display and performance settings

Use **Registry → Actions → Inline doctrine on / off** for a role selector below each supported assignment and launch pair. It applies to this commander for this session. Use the full panel to change detailed settings.

The tactical overview reports reduced sampling after a delayed review or with 96 or more active ships. There is no ship limit. Routine posture reviews slow from eight seconds to sixteen and the optional observer rotates through four pilots per sample instead of sixteen. Emergency checks still run every review. Normal scheduling resumes after eight seconds without either trigger.

## Choose automatic or manual bomber release

Set the bomber group on its direct commander to **Bombardment → Strike Reserve**. Choose **Strike release** for that group. Use **Include docked on release** for bombers waiting aboard their own commander.

| Strike release | What sends the bombers |
| --- | --- |
| **Manual** (default) | You send the wave against the immediate commander's Attack target or a capital you pick. |
| **Carrier target** | The immediate commander has an Attack order against a hostile capital. This preserves the old automatic setting. |
| **Fleet target** | The top ship in the command chain has an Attack order against a hostile capital in the same sector. The carrier can stay on Follow or hold a Reserve station. |
| **Autonomous** | The wing selects the nearest eligible hostile capital on the immediate commander’s radar. Neither commander needs an Attack order. |

For a rear carrier, choose **Follow → Reserve → Rear only** on its superior. On the carrier, give the bombers **Fleet target**. Under **Limits**, choose **Strike 10 km**, **Strike 25 km** (standard) or **Strike 50 km**. This measures the target and each pilot from the carrier. Changing it never sends the carrier forward. Saved short, standard and long pursuit settings map to these distances. Check the effective limit for restrictions inherited from higher groups.

The radius sets a maximum. It cannot extend radar or missile reach. Pilots still check contact, ammunition and protected boarding targets. **Conservative / avoid batteries** holds against armed capitals. For a long approach to an armed target, select **Enter with travel drive** if you accept exposure to that target. **Aggressive / independent runs** permits exposure without authorizing travel. A fleet manual-only restriction blocks automatic launches. Losing the source order in Carrier or Fleet mode retires the wing's attack. A player move takes precedence over a Reserve station.

Choose **Manual**, **Pick target** and **New release**. Check the target ID before using **Send**. A new pilot joining an existing wave stays held until a subsequent authorization. Use **Send held** to include those pilots. Use **Clear target** to end a designation without returning the group to native bombardment. The commander Attack and repeat options allow additional automation.

**Aggressive / coordinated wave** staggers departures using each pilot's speed and weapon reach. It aims for similar arrival times. It grants no release and cannot guarantee simultaneous impacts.

**Vanilla hands control back to X4.** X4 may issue a native attack immediately after taking back an Intercept or Bombardment group. Use the game's own recall or hold-fire controls when you need weapons silent.

## Use a fleet default behavior

Set the commander's Privateer, Enforcement, Sector Defense or Sector Logistics behavior in the usual place. The behavior selects work. Doctrine governs eligible members while the assignment is active. Personal orders, repairs and service can make a ship unavailable. A privateer can use several ship types against components. During boarding, CAP can cover the pods and then protect the prize from standoff or regroup after breach. A difficult target can still force withdrawal.

## Read the warnings

**Blocked** means a pilot lacks a clear route and will try again. **Exposed** means a screen destination lies inside estimated enemy reach. Hover for the next retrying pilot and the most exposed ship. Check turret warnings separately. The group menu can log a rotating sample for two minutes. Use the log for troubleshooting rather than leaving detailed tracing on.

## Tactical overview

Hover the Fleet Doctrine header in a commander's Loadout panel for counts by active group. A ship can be repairing and damaged at the same time. The attacking count requires an active doctrine Attack order. A turret firing under Follow does not count. A roster shortfall is a prompt to check for losses or transfers. Replacement purchases remain manual.

## Named profiles

From Registry choose **Actions → Named profiles on / off**. Enter a name under **Save as** and review the preview. Confirm to save or replace that name. Use up to 32 ASCII letters, digits, spaces, hyphens or underscores with at least one letter or digit. The saved settings belong to this game. Choose a local or tree entry under Preview to reuse a plan. Match the native group assignment and slot on the destination fleet. Review skipped groups before applying.

Applying a profile changes group roles without copying attack targets, manual releases or service orders. To edit a profile, apply it, adjust settings and save under the same name.

## Repair and resupply

**Rotate for repair and rearm** is optional on Strike Reserve. Pair it with **Regroup** for hull damage. The ship must remain under doctrine control and have native resupply enabled. A damaged pilot can request repair while close to its commander, with no nearby immediate threat. Supplier choice considers distance and other pending service requests. The native service job decides whether the supplier has the necessary resources. Stay with fleet remains the default.

## Return control

**No doctrine** clears the group choice. **Restore fleet to vanilla** affects the fleet. **Disable all and clear settings** also removes the saved template and all named profiles. Allow service to finish and check temporary orders before quitting. To roll back, restore the previous extension folders and enabled choices, then load the untouched pre-test save.

## Saving and removing Fleet Doctrine

On reload, saved roles and limits resume automatically. Review any old idle plans before upgrading. Existing deck and launch settings are preserved. A previous Manual strike release does not carry over to a new session.

Before disabling the extension, clear your group doctrines with Fleet Doctrine still loaded. Let ships finish service, replace any integrated default behaviors you no longer intend to use, then make a separate save. Keep the original backup. Disabling the extension first prevents it from cleaning up its orders. New regroup orders use Fly and Wait. If Fleet Doctrine stops renewing one, the ship finishes flying to its last destination and waits up to 45 seconds there. Travel time is extra. Older saves may still have an indefinite Follow order. If you already disabled the mod, remove only the leftover temporary order after checking the ship’s commander and assignment. Leave the native default assignment in place.

To check combat orders locally from the repository, run `python -B tools/check_saved_orders.py "path/to/save_015.xml.gz"` with your own save path. The tool reads compressed or plain XML and prints ship codes, commanders and referenced orders. It does not write the save or contact a server. Exit status 1 means review outstanding slots or transfers. Status 2 means the check could not establish the state. Status 0 covers combat slots and transit tickets only. Check integrated missions, native queues and service work separately.

If you already disabled the extension with active groups, restore the previous configuration and load a copy of the save with the extension enabled. Check orders and save to a new slot after cleanup. Avoid clearing an entire queue based on a ship code alone.

## Optional companions

[AL compatibility](https://github.com/renab/x4-al-subsystem-compatibility) requires Subsystem Targeting Orders. [KUDA Target Guard](https://github.com/renab/x4-kuda-target-guard) is a separate companion for AI Tweaks. Both are optional. Neither is a replacement for its upstream mod.

## Diagnosing a patrol that stays on watch

With combat tracing enabled, look for `capleash` in `JFD-Combat.log`. It identifies the pilot, commander and nearest visible light ship attacking the commander beyond the patrol boundary, with distance and leash. It appears when the pilot stays on watch with no eligible contact inside the boundary. Repeated reviews of the same hold are suppressed. A longer pursuit setting can bring that contact into range. Other safety rules still apply.

## Replenish crew

Restart X4 and load your existing save. Assign **Replenish crew** as the default behaviour of an independent shuttle with a captain and more than five personnel berths. Fleet-bound privateer shuttles keep their existing orders.

### Set up a route

- Leave Service sectors empty for empire-wide coverage, or select any number of delivery sectors. Excluded sectors block deliveries and hiring even when selected for service. Empty exclusion lists block nothing. Use civilian travel blacklists to restrict transit. Hiring can take place outside the delivery area.
- Open Exclude ships and subordinates to check any number of ships and their current subordinate trees. Use Clear ships to remove all selections. You can also turn off civilian or combat deliveries. Ships with a fighting purpose use the combat settings. Freighters and miners use civilian settings.
- Choose a target marine percentage for each group. Defaults are 50% for combat and 0% for civilian ships. For example, set civilian marines to 25% if you also want to replenish boarding crews on freighters. Vacancies go to missing marines first, then service crew. Current recipients keep their existing personnel and roles. A full ship will not be rebalanced.
- The shuttle retains its captain and five service crew, converting available marines aboard the shuttle if necessary. It delivers available surplus before recruiting. Busy personnel and scheduled transfers stay put.
- Paid hiring uses a rolling 60 game minutes per shuttle. Each charge expires independently. The default budget of **1,000** allows **1 million Cr per hour**. The player credit reserve of **5,000** protects **5 million Cr** from this shuttle's purchases. Both settings use thousands of credits. Hiring resumes automatically as charges expire or your balance recovers.
- **Unlimited hiring** bypasses the hourly cap while respecting the player reserve. Recent hires still count if you re-enable the cap. With Unlimited off, zero blocks paid hiring. Your own yards supply workforce for free. Switch recruitment off to use only existing personnel.
- Existing saves retain their configured limit as the hourly budget. The previous lifetime total clears once on upgrade. Subsequent charges survive reloads and order changes. The recruitment log reports rolling expenditure.
- Eligible known wharves and shipyards must have workforce and support the shuttle class. Other factions charge the average crew price per person actually hired. New hires start in service and can fill marine roles on delivery.

### What to expect

The shuttle picks a reachable ship by fewest gates. It checks vacancies again on arrival. Handoff requires both ships in the same sector, out of travel and within 5 km. It skips recent combat, boarding, pending boarder returns, ships you occupy, docked recipients, other empire shuttles and privateer fleets with a dedicated Follow shuttle. Only temporary orders created by this behaviour can be cancelled by it.

Check the general logbook for **Replenish crew - recruitment** and **Replenish crew - delivery**.

## Supply Construction

Set **Supply Construction** as the default behaviour of an independent freighter with a pilot. Assign additional empty freighters directly to it with **Follow**. The commander can haul too. Leave the sector list empty for all player projects. Exclusions apply to both suppliers and destinations. Choose an optional player station for standby.

The fleet checks build storage every 10 seconds and can start four trips per scan. It prefers your stations' advertised surplus, protects per-ware reserves and accounts for outstanding orders. Within each source type it favours stalled projects and materials for the next module. Only one trip per ware and build storage runs at a time across fleets. See **Supply Construction - dispatched** in the general logbook.

For each material, the dispatcher compares how many units each eligible ship can actually collect. If several can carry the same quantity, the smallest suitable hold wins, then the shortest route. A large freighter can still carry a small load when it is the only option. A shuttle can take a partial load if no larger ship is available.

An empty follower can take a pickup while charging or travelling under its native Follow behaviour. A return to standby issued by this version can yield to a pickup if it is the sole order and safe to interrupt. Explicit commands, queued orders, active trips and docking safety checks still take precedence.

External purchases use the build storage buy offer and its remaining quantity. Suppliers must be within both the project bid and your price ceiling (default 100% of average). X4 handles payment through the normal trade orders. The player reserve defaults to 5 million credits, entered as 5000 in thousands. Outstanding pickups count against available cash across fleets. There is no hourly cap. Disable external purchases for internal supply only. Unfunded projects can still receive your surplus.

With Kaelith Station Management 0.21, construction priority lets ordinary cashless routes yield a review for matching wares. Manufacturing inputs with less than one hour left bypass the delay. Switch priority off to share stock normally. Pricing and reserve settings stay unchanged.

Existing saves need no conversion. The order leaves queued commands, explicit dock orders and unrelated assignments alone. Let active deliveries finish before reassigning a freighter. Empty leftover cargo manually if you interrupt a pickup.

## Siege Station

1. Assign artillery directly to an AI-piloted L or XL commander with Defence or Attack. Enable Fleet Doctrine for the group. Select **Stand-off / Siege Artillery**, **Siege (allow station)** and commander targeting. Check inherited No siege limits. Bombardment stays ship-only.
2. Stage outside weapon range with the hostile station on local radar. Select just the commander on the map, right-click the station and choose **Siege Station** beside **Attack**. Finish any existing orders first. You can also use Add Order in the advanced Behaviour queue. The default commander standoff is 20 km.
3. The commander approaches in short steps and holds at least 6 km beyond known station gun range when clear. Lost radar, a dangerous capital, low shields or uncertain gun range can suspend movement. The order requires an existing enemy and never declares war.
4. Siege batteries use 88–96% of reported reach. Conservative raises the inner position to 91.6%. A 19 km battery aims for 17.40–18.24 km from the station hull on Conservative. Each working emplacement must clear its own range plus the group buffer, 1 km and the greater of 500 m or five seconds of maximum speed. With a 1.5 km buffer, an 18 km gun needs more than 21 km of gun-to-hull separation, more for faster ships. If blocked, stage on a different side or disable the gun. Turret settings, line of sight and inertia still matter.
5. Siege-enabled Battle Line ships can join after all station guns go offline. If they cannot reach, lower the commander distance only when safe. Stay within each group's pursuit limit, normally about 5 km for long-range capitals. CAP gives extra weight to attackers threatening the siege fleet after covering eligible contacts. Direct-only protection, local radar, pursuit, exposure and deck restrictions still apply.
6. Artillery forms a line across the approach once in range. A pair aims for opposite sides with roughly 2 km separation or more for large hulls, subject to the pursuit limit. Each lateral move needs clearance and pauses fire. If blocked, a ship can fire from an otherwise safe position. Watch for friendly ships crossing the line of fire.
7. Use **CAP** for screening and **Strike Reserve** for bombers. During Siege Station, local defense and Rescue CAP take priority. Eligible pilots can attack only the designated station. For bombers on subordinate carriers choose **Fleet target** or **Autonomous**. **Carrier target** requires the carrier itself to lead the siege. **Manual** stays manual. Enable **Alert Deck** for docked groups. Direct CAP stays on protection. No Siege, dock overrides, personal orders, repair and ammunition needs still take priority.

   Each review uses nearby radar contacts, weapon and shield strength, capital support, recent hits and losses. Percentages are ceilings for eligible wings. Conservative pilots also need a clear approach.

   | Local situation | CAP ceiling | Strike ceiling |
   | --- | ---: | ---: |
   | Outmatched | 0% | 0% |
   | Contested | 25% | 0% |
   | Advantage | 50% | 25% |
   | Strong advantage | 75% | 50% |
   | No measured pressure | 90% | 75% |

   CAP rounds down, keeping at least one fighter home. A positive Strike limit permits at least one armed bomber. During bomber recovery, station duty and rescue loans together get at most half the available CAP. As resistance grows, excess attackers regroup. Bombers return to compatible docks when safe. Station sorties use the group's 10/25/50 km limit. Ordinary interception and 20 km rescue limits stay separate.
8. To withdraw, give the commander a movement order. A queued follow-up ends Siege Station on its next check. Destruction or loss of hostility ends the order. Individual ship orders and dock overrides take priority. A normal Attack still uses native commander movement.

Detailed tracing writes siegecheck, standoff and batteryorder to JFD-Combat.log.

## Field Repair

1. Leave the auxiliary assigned to **Supply Fleet**. Assign repair pilots to **Follow** that auxiliary in their own group. Traders can stay on Trade for Commander.
2. Fit each S or M pilot with at least one primary or secondary weapon group containing only repair lasers. At least one laser must work. Mixed weapon groups cannot fire on friendly ships under this doctrine.
3. Open the **auxiliary's** Map → Information → Loadout page. Enable Fleet Doctrine and choose **Field Repair** on the Follow group. The group status counts assigned pilots and current dispatches. The general log identifies the pilot, target and type of repair.
4. Choose a service radius of 15, 25 (default) or 37.5 km. Both the pilot and the auxiliary must be within this distance of the client in the same sector. Inherited pursuit limits can reduce it. Explicit dock overrides prevent dispatch.

The group follows normally between calls. Pilots check the current commander's entire fleet, including ships beneath other escorts. Ships without any working engine take priority. Next come damaged capitals at 25 m/s or slower, prioritizing lower hull. Each client gets one pilot across both Field Repair and Sector Logistics. Ship type names, faction and a replacement roster play no part in selection.

The fleet must be available for service. A quiet Sector Defense patrol can accept repairs. During Siege Station, the commander must have current clearance and the route must be outside hostile weapons range. Stationary, verified doctrine positions and siege attacks can continue. The technician never pauses the client or replaces its orders. Travel, combat, reassignment, a new order, or an unsafe approach ends the sortie. Recently attacked ships need at least one quiet minute. Repair pilots must have at least 90% hull and pass the group's shield checks.

A ship under another direct combat order may need to finish it first. Leave **Sector Logistics** on independent auxiliaries. The two systems use the same repair worker and per-client reservation.

## Battle positions

Choose a commander on the map and use **Behaviour > Formation** or the native formation context menu. The engine controls which choices the captain can use. The Behaviour row shows the remembered preference while that commander has active doctrine ships. It describes the requested shape. It does not report that every ship has reached its slot.

For a forward chevron, choose **V-Shape**, put the heavy escorts on **Battle Line** under that commander and use **Screen** for the shoulders. Inverse V puts the tips ahead. A captain commanding a nested group has a separate shape. Battle Line ranks use maximum hull plus shield capacity within the role, with roster order breaking ties.

In **Loadout > Fleet Doctrine > Battle positions**, the four controls apply to the selected commander.

- **Slot spacing** scales normal spacing or requests a pitch from 1 to 4 km in 500 m steps. Hull clearance, weapon coverage and leash limits take priority.
- **Rank depth** scales the forward and aft separation from 50% to 200%.
- **Position tolerance** sets the correction threshold for ordinary holding positions. Smaller values trigger more frequent corrections. It does not extend pursuit authority.
- **Face** aligns the shape with the flagship, its local travel direction or the horizontal bearing to its current primary order target. Without a usable target or movement direction, ships use the flagship heading.

On an existing save, the most common native Escort default shape for each commander is imported first. In a tie, the shape that reaches the winning count first is retained. The live shape is a fallback when no saved Escort choice exists. Use the native selector to change the remembered choice. Confirmed replacements inherit the lost commander's saved settings if the new ship has none.

The shape guides safe holding positions. Follow screens keep their coverage and threat reactions. Artillery trails the line and uses lateral spacing during siege without changing weapon standoff. Airborne patrols use their role's positions when idle. Attack runs, rescues, repairs, regrouping, travel, docking and rear tenders retain their own movement rules. Changing formation never launches a docked wing. Allow several unpaused reviews for a large reposition. Normal watch reviews are staggered by 8 to 10 seconds, or 16 to 18 seconds under reduced sampling.

The geometry approximates X4's shapes inside the doctrine safety envelope. Crowded ranks can stagger vertically or hold their previous positions. Random and rotating IDs use stable scatter and ring positions if encountered in save data. Unsupported choices are not added to the native menu. Unknown shapes keep the previous positioning behaviour.

## Rear Echelon

On the commanding ship, open **Information → Loadout → Fleet Doctrine** and find the Supply Fleet group. **Positioning** selects **Rear Echelon** or **Native formation** for that group. Existing Vanilla rows still skip combat profiles. Positioning is separate and defaults to Rear Echelon, including in existing saves. The five distance controls apply to all Rear Echelon groups in this save.

| Setting | Default | Purpose |
|---|---:|---|
| Cruise trail | 10 km | Follow behind the commander's heading in the same sector. |
| Combat trail | 30 km | Establish a supply point on the far side of the commander from the most threatening contact. |
| Enemy clearance | 25 km | Begin backing away before a detected threat reaches this margin. Long-range weapons can require more space. |
| Emergency retreat | 15 km | Prioritize the closest intruder and shorten the movement interval. |
| Gun margin | 20 km | Add to each detected operational station gun's firing range, including the Siege Station target. |

A tender holds its post as the line advances, through up to 30 seconds of lost contact. It can reposition if the threat moves behind it. The controller tests the direct segment and holds if the route would cut through another danger zone. Distances are planning targets. Radar coverage, pathfinding, speed and threats from multiple directions can prevent a safe withdrawal.

Only the player's same-sector, untimed default Supply Fleet order qualifies. Native navigation handles transit. Queued orders, explicit docking, player control, boarding and missions take precedence. Tender traders, Field Repair pilots, turrets, ammunition and native trade offers retain their own logic. A reserved tender farther away may take longer to reach for service.

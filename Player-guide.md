# Fleet Doctrine · Player guide

## Start with one group

1. Use a disposable save with X4 8.00 and SW Interworlds 0.91. Keep **Sector Authority & Privateers** disabled when enabling Fleet Doctrine. Both supply the same default behaviors. Leave the Test Range off outside the lab. Restart X4 after changing extensions.
2. Select the ship that **directly commands** the group. Open **Map → Information → Loadout → Fleet Doctrine**. Leave native assignments in place. For a first trial, use a Follow group and choose Screen.
3. Select **Check group readiness**. Docked, damaged or busy ships may stay out. Review the clearance and shield settings, then choose **Start Screen**. An idle plan by itself issues no orders.
4. Give the commander a move order. Its screen should stay with it or regroup. Use **Check live orders** to see which Attack orders belong to Fleet Doctrine. Turrets can still fire while a ship follows or holds position.

A destroyer’s Alpha and its flagship’s Alpha are independent. For several groups, use **Registry → Preview profile**. Review the list, especially any descendants, then apply and start the desired groups. Choose **Vanilla (skip profiles)** to protect a group from bulk changes. See [sample fleets and settings](Profiles.md).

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

Ships assess their own equipment. A mixed group can have pilots holding and attacking at the same time. Station attacks need a compatible assignment, Siege battery setting and explicit commander Attack. Fleet Doctrine leaves turret modes to you.

## Keep bombers in reserve

Choose **Manual**, **Pick target** and **New release**. Check the target ID before using **Send**. A new pilot joining an existing wave stays held until a subsequent authorization. Use **Send held** to include those pilots. Use **Clear target** to end a designation without returning the group to native bombardment. The commander Attack and repeat options allow additional automation.

**Stop is not a ceasefire.** X4 may issue a native attack immediately after taking back an Intercept or Bombardment group. Use the game's own recall or hold-fire controls when you need weapons silent.

## Use a fleet default behavior

Set the commander's Privateer, Enforcement, Sector Defense or Sector Logistics behavior in the usual place. The behavior selects work. Doctrine governs eligible members while the assignment is active. Personal orders, repairs and service can make a ship unavailable. A privateer can use several ship types against components. During boarding, CAP can cover the pods and then protect the prize from standoff or regroup after breach. A difficult target can still force withdrawal.

## Read the warnings

**Blocked** means a pilot lacks a clear route and will try again. **Exposed** means a screen destination lies inside estimated enemy reach. Hover for the next retrying pilot and the most exposed ship. Check turret warnings separately. The group menu can log a rotating sample for two minutes. Use the log for troubleshooting rather than leaving detailed tracing on.

## Return control

**Stop** keeps the plan. **Release group** clears the group choice. **Restore fleet to vanilla** affects the fleet. **Disable all and clear settings** also removes the saved template. Allow service to finish and check temporary orders before quitting. To roll back, restore the previous extension folders and enabled choices, then load the untouched pre-test save.

## Optional companions

[AL compatibility](https://github.com/renab/x4-al-subsystem-compatibility) requires Subsystem Targeting Orders. [KUDA Target Guard](https://github.com/renab/x4-kuda-target-guard) is a separate companion for AI Tweaks. Both are optional. Neither is a replacement for its upstream mod.

## Diagnosing a patrol that stays on watch

With combat tracing enabled, look for `capleash` in `JFD-Combat.log`. It identifies the pilot, commander and nearest visible light ship attacking the commander beyond the patrol boundary, with distance and leash. It appears when the pilot stays on watch with no eligible contact inside the boundary. Repeated reviews of the same hold are suppressed. A longer pursuit setting can bring that contact into range. Other safety rules still apply.

# Fleet Doctrine 1.76

When the crew abandons a ship or its true owner becomes ownerless, each privateering pilot stops shooting and cancels its own current Attack order for that prize. Engine and turret suppression use the parent ship as the primary target, so they respond to the same event. Privateer cover attacks carry a separate marker to distinguish them from other security orders.

The handler requires the exact player-owned NPC pilot, active privateering order and matching target. Manual attacks, boarding operations, other fleet orders and fire authorization settings are unchanged. Existing recovery and claim checks still run.

Start X4 with the update and load the existing save. Old failed-order messages remain in the history. Cover orders issued before this update lack the new marker and keep their previous cleanup behaviour until replaced. Offline checks cover the AHA-125 scenario, authorization logic and order isolation. Live event timing still needs confirmation.

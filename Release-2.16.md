# Fleet Doctrine 2.16

Replace Losses now listens for the player's ship-built and build-finished events alongside yard notifications. It matches the exact task or the recorded hull. A missing task gets a 60-second grace period even if no hull was visible during construction.

Confirmed cancellations remain final. Delivery still waits for the usual ownership, command, idle order and safety checks. No duplicate purchases or automatic search for unassigned ships. Existing pending orders are supported. Jobs already removed require separate reconciliation.

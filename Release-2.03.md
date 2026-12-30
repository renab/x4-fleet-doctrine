# Fleet Doctrine 2.03

Replace Losses retains completed builds while the captain arrives and the shipyard releases the ship. Delivery runs every ten game seconds while enabled. Each retry uses the original paid ship. Idle adoption in Fleet Templates skips pending replacement hulls.

Group delivery checks the actual commander, role and slot. Flagship delivery waits for the promoted commander to join before restoring the commander's policies and releasing dependent jobs. Busy survivors keep their orders. The general log and replacement queue show delivery status.

Disabled policies, unavailable ships and player orders never authorize a new purchase. A destroyed or sold replacement ends its delivery job. Previously discarded jobs cannot be inferred from an idle ship alone.

Offline checks cover delivery guards, promotion recovery, the merged game schemas, save replay and package contents. Live shipyard timing and handover require in-game verification.

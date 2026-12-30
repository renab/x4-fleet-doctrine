# Fleet Doctrine 1.99

This patch corrects two errors reported by X4 during a campaign load with 1.98.

* Rescue CAP now sets a flag when a returning Strike ship qualifies. The controller previously attempted to read a count from a keyed table on every CAP review.
* Replace Losses now checks that the ship exists and that its code is absent from the queue before processing a loss. The engine rejected two early returns in the shared handler.

Restart X4 to load the patch. It preserves existing policies and orders. No save conversion or retrospective purchases are involved. Offline regression checks cover both changes. Live verification is pending.

# Fleet Doctrine 2.29

Combat screening once again checks the type, timeout and flags of its own movement orders before acting. An edited or unrelated order fails that check and stays with the player.

Combat Resupply and fleet traders now share a dedicated table of tender buy offers. Refreshing the combat panel no longer overwrites those records. The table persists across reloads and initializes automatically on older saves. Existing untracked buy offers remain outside Fleet Doctrine's control. Visible offers and incoming reservations still reduce the amount requested.

Restart X4 and load your save normally. Leave existing Supply Fleet assignments and explicit orders in place.

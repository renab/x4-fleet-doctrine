# Fleet Doctrine 1.89

## Capture Ships

The first fleet to reserve an eligible target gets the pursuit. Other fleets keep scanning for alternatives. If two fleets are already chasing the same ship in a saved game, the first to recheck the target keeps it. The other releases its own pursuit orders and resumes patrol. Survey mode makes no reservations.

The reservation follows the target through launch, pursuit and combat. Active capital boarding operations keep their targets reserved while the supervisor manages them. Leaving pursuit releases the reservation. If a controller disappears, the next review discards invalid reservations. An unrenewed reservation expires after 30 game seconds.

Target evaluation, combat checks and shield support may each run four times at the same simulation timestamp. A fifth pass returns to a timed wait or releases the approach and rescans. Advancing game time resets the counter. Normal capture recovery has no deadline. Existing hull protection, firing limits, missile restrictions, laser range checks and explicit dock orders still apply.

## Replenish Crew

The shuttle reports its order synchronization point during registration when its default order is active. The standard police inspection handler now has its debug setting on fresh and resumed orders. Crew targets, recruitment budgets and the credit reserve are unchanged.

## Upgrading

Restart X4 and load your save. Keep the existing orders. The order parameters and saved wait positions are unchanged. Debug logs identify pursuit acquisitions, conflicts and retry limits with the `[JFD]` prefix.

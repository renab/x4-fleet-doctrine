# Fleet Doctrine 1.72

Privateer pilots compare reachable positions along a moving target's course. They allow time to charge and brake, stagger their arrival points, face the inbound target and replot when the lane changes. The estimates use current velocity. A change of course or an imminent gate crossing can still defeat the intercept.

During an active privateer attack pass, a pilot who reaches fitted laser range can interrupt a travelling or charging prize for five seconds. This applies to any eligible ship size. The simulated shot adds no damage, boost penalty or artificial hit record. It requires the exact attack order, target and pilot, a fresh safety check and local visibility. A later pass can interrupt a new charge. The logbook records the simulated effect under Privateers - travel disruption.

A confirmed collision with the current prize no longer counts as recent weapons fire if the two last-attacker records still match the collision. The normal damage, station, other attacker and risk checks remain in force.

Restart X4 and load the existing save. No reassignment is needed. The AI cannot reconstruct collision events that happened before the update. Schema checks and offline regressions passed. In-game timing and the travel effect still need verification.

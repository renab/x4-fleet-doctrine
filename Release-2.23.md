# Fleet Doctrine 2.23

## Replacement delivery and succession

- Recovery checks the original yard zone for released capitals. A free hull needs the right owner, design and unique birth time in a verified build window. Another capable yard in that zone blocks inference for an undocked capital.
- Staggered starts split batches into separate timing windows even across groups. A start on the next ship’s birth frame belongs to the next window. Tied starts and competing claims do not justify guessing individual assignments.
- Command handback follows recorded promotions through multiple losses. A surviving peer must confirm the promoted branch. A ship with outstanding orders keeps them. If the acting commander has a persistent Move and Wait order, release that order when ready for handback.
- Previously purchased ships can follow a surviving group through a documented promotion and group renumbering. This requires a matching peer, a vacancy and no competing policy or pending parent replacement. It grants no new spending authority.
- An escort temporarily occupying its former commander's slot is identified from the promotion record and the original roster. It can return to the new commander only after a confirmed join and an idle-order check.
- Existing contracts, delivery claims and filled groups block duplicate purchases. Paid redirects still use the existing refund, blacklist and reserve checks.

No save conversion is required. Tested offline with schema validation, replacement regressions and save inspection. Live assignment and handback remain to be verified after restarting X4.

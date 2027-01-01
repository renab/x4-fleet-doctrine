# Fleet Doctrine 2.13

Fleet Doctrine now queries blacklist and travel rules with a live player-owned ship. If the original commander is gone, it tries the acting commander, surviving escorts, the player's ship and then another operational player ship. The loss sector remains the route origin when a fallback supplies the policy. Without a valid reference the order waits.

A blocked flagship order counts its own refundable payment when comparing alternative quotes. For example, a 20M order can move to another 20M yard with 10M in cash and a 10M reserve. An extra 1M in price requires an extra 1M in cash. The dispatcher still verifies the exact queued build, cancellation and full refund before a fresh purchase. It rechecks the reserve using settled cash.

Restart X4 and load the existing save. Leave the order queued. No changes to player blacklists are required.

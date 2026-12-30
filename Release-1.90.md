# Fleet Doctrine 1.90

## Supply Construction

Set **Supply Construction** as the default behaviour of an independent freighter with a pilot. Assign additional empty freighters directly to it with **Follow**. The commander can haul too. Leave the sector list empty for all player projects. Exclusions apply to both suppliers and destinations. Choose an optional player station for standby.

The fleet checks build storage every 10 seconds and can start four trips per scan. It prefers your stations' advertised surplus, protects per-ware reserves and accounts for outstanding orders. Within each source type it favours stalled projects and materials for the next module. Only one trip per ware and build storage runs at a time across fleets. See **Supply Construction - dispatched** in the general logbook.

External purchases use the build storage buy offer and its remaining quantity. Suppliers must be within both the project bid and your price ceiling (default 100% of average). X4 handles payment through the normal trade orders. The player reserve defaults to 5 million credits, entered as 5000 in thousands. Outstanding pickups count against available cash across fleets. There is no hourly cap. Disable external purchases for internal supply only. Unfunded projects can still receive your surplus.

With Kaelith Station Management 0.21, construction priority lets ordinary cashless routes yield a review for matching wares. Manufacturing inputs with less than one hour left bypass the delay. Switch priority off to share stock normally. Pricing and reserve settings stay unchanged.

Existing saves need no conversion. The order leaves queued commands, explicit dock orders and unrelated assignments alone. Let active deliveries finish before reassigning a freighter. Empty leftover cargo manually if you interrupt a pickup.

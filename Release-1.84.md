# Fleet Doctrine 1.84

## Replenish crew

Restart X4 and load your existing save. Assign **Replenish crew** as the default behaviour of an independent shuttle with a captain and more than five personnel berths. Fleet-bound privateer shuttles keep their existing orders.

### Set up a route

- Leave all three service sectors empty for empire-wide coverage, or select up to three delivery sectors. An excluded sector blocks deliveries and hiring there. Use civilian travel blacklists to restrict transit. Hiring can take place outside the delivery area.
- Exclude up to two ships and their subordinate trees. You can also turn off civilian or combat deliveries. Ships with a fighting purpose use the combat settings. Freighters and miners use civilian settings.
- Choose a target marine percentage for each group. Defaults are 50% for combat and 0% for civilian ships. For example, set civilian marines to 25% if you also want to replenish boarding crews on freighters. Vacancies go to missing marines first, then service crew. Current recipients keep their existing personnel and roles. A full ship will not be rebalanced.
- The shuttle retains its captain and five service crew, converting available marines aboard the shuttle if necessary. It delivers available surplus before recruiting. Busy personnel and scheduled transfers stay put.
- Hiring is enabled by default. The paid hiring limit starts at zero. Enter **500** for a total of **500,000 Cr** on this shuttle's current default order. The limit persists across trips and saves. Replacing the order starts a fresh allowance. Hiring from your own yards uses their workforce for zero credits even with a zero limit. Switch recruitment off to use only existing personnel.
- Eligible known wharves and shipyards must have workforce and support the shuttle class. Other factions charge the average crew price per person actually hired. New hires start in service and can fill marine roles on delivery.

### What to expect

The shuttle picks a reachable ship by fewest gates. It checks vacancies again on arrival. Handoff requires both ships in the same sector, out of travel and within 5 km. It skips recent combat, boarding, pending boarder returns, ships you occupy, docked recipients, other empire shuttles and privateer fleets with a dedicated Follow shuttle. Only temporary orders created by this behaviour can be cancelled by it.

Check the general logbook for **Replenish crew - recruitment** and **Replenish crew - delivery**. Offline tests cover selection, role allocation, spending guards and order registration. In-game routing, hiring and menu presentation still need live verification.

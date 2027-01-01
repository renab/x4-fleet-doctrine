# Fleet Doctrine 2.22

## Combat Resupply

Enable Fleet Doctrine and assign a tender to **Supply Fleet**. Leave Rear Echelon enabled to advertise extra buy offers at a safe holding position. Keep automatic resupply enabled for ships that should request ammunition. Existing fleets use their current assignments after restart.

- A capital can take a partial refill from an idle fleet tender. The game checks the combined ammunition and drone request against onboard stock. A recent hit to either ship defers the ammunition stop for 30 seconds. A pending repair takes priority.
- Every ten seconds the fleet checks temporary automatic capital restocks. Better queue position, fewer missing materials or another 100 m of approach counts as progress. After 60 seconds without progress in the same sector outside travel drive, the ship leaves the stalled queue. A pending repair skips that wait. Automatic ammunition requests then pause for two minutes. X4 decides when to retry.
- The tender remembers each pilot's latest ammunition request for ten minutes and subtracts rounds already aboard. Forecasts use default ware recipes. The builder checks actual material availability before admission. Existing queued jobs can supply their own bill of materials.
- Supplemental buy offers are for player traders at average price. They share free hold space and account for visible buy offers and reservations. Assign traders directly to the tender with **Trade for Commander**. They may deliver in restricted sectors and cross travel blacklists when no permitted route exists. Pickup sectors must still pass activity and travel restrictions. Native supplier, faction and price rules remain in force. Other traders retain normal route restrictions. The tender stays on station. Actual deliveries depend on X4 trading. During a commander attack, a safe hold with outstanding demand also lets X4 resume its native offers.
- Explicit equipment orders, active builds, repair orders and manual docking commands stay under X4 control. Search the debug log for `[JFD] Combat Resupply` to see releases and requests.

Validated offline against the X4 schemas and native AI scripts. Live delivery and docking behaviour remain unverified.

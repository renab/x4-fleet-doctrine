# Fleet Doctrine 1.61

## Changes since 1.58

Close CAP can now intercept ships attacking other groups under the same commander. Pilots still respect pursuit limits and commander movement. Battle Line and Stand-off Artillery can adjust to local strength and divide a designated capital's surface elements between attackers. An explicit AL subsystem preference takes priority.

Strike Reserve can coordinate departures. Pilots estimate time to weapons range from their own equipment and speed. Manual permission remains separate. Optional fleet service lets damaged bombers rotate for repair near a stationary commander. Supply selection considers distance and existing requests. X4 handles docking and repair.

Save named group configurations through the registry and preview changes before applying them. Hover over the doctrine header for group activity, exposure, service, ammunition and roster counts. The roster comparison is advisory. It never orders replacements.

See the [player guide](Player-guide.md) for menu choices and restrictions.

## Range evidence

In the isolated in-sector service trial one eligible bomber recovered from 75% hull to 100%. Neither pilot with resupply disabled directly or through inheritance received a doctrine service order. The trial saved two named plans, released the group, restored one plan without activation and canceled a preview of the other. The range drove the menu requests programmatically. Text entry and tooltip formatting were checked in a Lua harness.

The low-attention encounter recorded six CAP pilots protecting the commander and assistance to three other groups. The fleet made 115 strength assessments, assigned six distinct hardpoints and staged 16 strike pilots against a shared arrival time. CAP stopped doctrine-owned attack orders during withdrawal. All doctrine slots cleared on release. Neither trial logged a Fleet Doctrine runtime error.

These observations cover orders and targeting decisions. They do not establish in-sector hit rates or simultaneous missile impacts. Older campaign-copy results concern earlier builds.

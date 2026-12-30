# Fleet Doctrine 1.91

## Supply Construction

For each material, the dispatcher compares how many units each eligible ship can actually collect. If several can carry the same quantity, the smallest suitable hold wins, then the shortest route. A large freighter can still carry a small load when it is the only option. A shuttle can take a partial load if no larger ship is available.

An empty follower can take a pickup while charging or travelling under its native Follow behaviour. A return to standby issued by this version can yield to a pickup if it is the sole order and safe to interrupt. Explicit commands, queued orders, active trips and docking safety checks still take precedence.

Restart X4 and load an existing save. Leave current deliveries in place. Matching applies to new trips. Older standby orders without a recorded owner finish normally. No Station Management update is required.

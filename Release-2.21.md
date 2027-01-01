# Fleet Doctrine 2.21

* Fixed a delivery mismatch when a yard reports one queued start on the frame that the next ship appears.
* Check delivery can reconcile a complete batch from the same yard, queue observation, ship model, group and role. Existing orders and group capacity still take priority. No additional purchases are made by reconciliation.
* Removed two temporary list allocations when counting replacement roster entries.
* Existing saves upgrade on load. Pending checks run every 30 game seconds.

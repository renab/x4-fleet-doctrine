# Fleet Doctrine 2.18

Replace Losses stores the original yard and task creation time. When a construction reference is missing, it checks docked ships in the yard's zone for a live reverse link to that exact build. After release, the fallback requires a unique player ship of the ordered model docked at the original yard with exactly the same spawn timestamp as the order. Conflicts stay pending.

A task reporting cancellation during cleanup no longer drops a replacement on its own. An explicit player build cancellation still blocks automatic adoption. Conflicting evidence of a completed ship is logged for manual review. All matched ships use the existing delivery checks. No purchase, refund, reserve, blacklist or player order rules change.

Live builds can recover their timestamps on load. Orders that already lost their task without recording this information need separate verification. Ships whose construction starts later need an exact build link or completion event.

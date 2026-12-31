role: reviewer
applies_when: A message, e-mail or report is assembled from parts or rendered for several channels.
does_not_apply_when: A test compares the complete final text for every channel.
status: hypothesis
weight: high
tags: messages, tests, channels

Render the final result for each channel and read it whole, as the recipient sees it. Look for a title or signature repeated because the channel adds its own, a promise of an attachment the channel does not carry, and markup shown as text. Tests that only check that a line is present pass on duplicates. Ask for one assertion on the full message per channel, or at least on the count of the repeated parts.

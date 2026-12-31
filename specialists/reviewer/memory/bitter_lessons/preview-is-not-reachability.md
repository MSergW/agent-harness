role: reviewer
applies_when: The feature contacts real hosts, such as monitoring, remote checks or deploy targets, but acceptance runs on a local preview or a copied database.
does_not_apply_when: The brief limits acceptance to rendering and says live behaviour stays unchecked.
status: confirmed
weight: high
tags: network, preview, deploy, acceptance

Leave every criterion about real hosts not checked with that reason, even when the preview renders correctly. For monitoring, accept by stopping each monitored component and observing its reason appear within the stated time. For messages, ask for a test send from the deployed server through the real channel and look at what arrived: mocks show neither blocked outgoing traffic nor how the channel renders the text.

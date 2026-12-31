role: reviewer
applies_when: A feature reads data from somewhere and can honestly show nothing found or nothing recorded.
does_not_apply_when: The criterion is the empty state itself and the test data is known to be empty.
status: confirmed
weight: critical
tags: pipeline, empty-state, verification, acceptance

Check at least one target where data is known to exist and confirm the values appear. An empty message on a stand that cannot reach real targets proves nothing: report the criterion as not checked, never as met.

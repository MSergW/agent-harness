role: reviewer
applies_when: A list or map crosses a boundary: an API response, a stored record or an argument that another function writes to.
does_not_apply_when: The type system or a schema check at the boundary guarantees an empty collection.
status: hypothesis
weight: normal
tags: api, serialization, null

Run the path with nothing to report and with no input. Check that the producer emits an empty collection, not null, and that a function which writes into a map it receives creates one when it is missing. Look at stored records too: rows saved before the fix still hold null, so readers must accept both.

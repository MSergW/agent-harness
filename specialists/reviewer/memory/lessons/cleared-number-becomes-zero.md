role: reviewer
applies_when: A form or API reads a number that a person can clear, and zero has its own meaning such as unlimited, off or never.
does_not_apply_when: Empty input is rejected or stored as a distinct unset value on both the client and the server.
status: hypothesis
weight: high
tags: forms, validation, settings

Clear the field and save. Many conversions turn an empty string into zero without an error. The form must refuse with the allowed range, or store unset, and the server must do the same when called directly. Try spaces and a non-number as well. When one form has the defect, search for every other use of the same conversion.

role: reviewer
applies_when: A key, prefix or wildcard is built from parts such as a code and a kind, and is used to look up, filter, restart or delete.
does_not_apply_when: The parts are stored in separate fields, or the separator cannot occur in any part and the end of the match is anchored.
status: hypothesis
weight: high
tags: keys, patterns, scope

Take two real names where one begins with the other, or where a part contains the separator. With an underscore, "a_b" plus "c" equals "a" plus "b_c". A wildcard after a service name also matches its neighbours with a longer name, and an explicit list may start a unit that was disabled on purpose. List what the pattern matches on a real host or data set, and ask for a test with such a pair.

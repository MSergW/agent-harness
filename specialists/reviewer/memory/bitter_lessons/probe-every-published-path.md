role: reviewer
applies_when: A change publishes an application under a proxy sub-path or a new host name, and the run report says success.
does_not_apply_when: The change adds no route, proxy rule or name.
status: confirmed
weight: high
tags: proxy, routing, deploy, acceptance

Request every advertised address, sub-paths included, from outside the host, with the clients' own resolver. Expect the real page, not an error or a default page. A wildcard record can send a new name to an unrelated host.

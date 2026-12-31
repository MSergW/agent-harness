role: reviewer
applies_when: A certificate, key or other artifact is renewed or replaced and a service references it by fingerprint, path or version.
does_not_apply_when: The service reads the artifact on every use and nothing caches the reference.
status: confirmed
weight: high
tags: tls, secrets, rotation, acceptance

Check the result at the consumer: what the service actually serves, for example the certificate in a TLS handshake, not what is in the store.

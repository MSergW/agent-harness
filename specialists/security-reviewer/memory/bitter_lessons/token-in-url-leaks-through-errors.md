role: security-reviewer
applies_when: An external API takes its token in the URL path or query, and errors or requests are logged, stored or shown.
does_not_apply_when: The token travels only in a header, and neither the client library nor its exceptions print that header.
status: hypothesis
weight: high
tags: secrets, logging, api

Follow the exception text of the HTTP client to every place it lands: logs, a stored last error, the interface, a chained traceback. Check the request log of the library itself too. The token must be masked before the text leaves the client module, and the original exception must not be chained. Require tests for a 5xx answer and for a failed connection, asserting that the token is absent and the useful reason is still present.

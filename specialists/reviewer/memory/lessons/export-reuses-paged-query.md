role: reviewer
applies_when: An export, report or total is built from a query written for a list on a page.
does_not_apply_when: The query has no limit, or the export walks all pages and checks the total.
status: hypothesis
weight: high
tags: export, pagination, reports

Open the query and look for a limit, a default page size or a filter meant for the screen. Test with more rows than the largest page. A cut export looks complete, so require that its row count and totals match an independent count. Check that ordering is stable if pages are walked while data changes.

role: reviewer
applies_when: A change moves, renames or regenerates a file that is handed to an external tool as an inventory, config or input argument.
does_not_apply_when: The tool receives every dependency through explicit absolute paths.
status: confirmed
weight: high
tags: files, config, cli

Find what the tool loads relative to that file's directory, such as sibling variable folders, includes or default config next to it. Require one run of the real tool from the new location showing the sibling data is still loaded. Without it, hosts or jobs silently lose their settings and secrets.

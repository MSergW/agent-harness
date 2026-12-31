# Native Windows and three-platform CI

Goal: run the same global checkout from Git Bash and PowerShell without WSL, admin rights or changes to shell policy. Keep the existing macOS and Linux interface.

2.0 uses a Bash dispatcher, POSIX locks, mode bits and symbolic links. A wrapper alone would still leave generated commands calling python3 and fail on ordinary Windows accounts.

1. [deep] Share dispatch between launchers. Exercise installation with denied symlink privileges, repeated installation, generated commands and a path with spaces.
2. [deep] Protect session files with owner and ACL checks, reject redirected storage, coordinate log rotation and test provider arguments and PowerShell paths.
3. [deep] Run offline tests on Linux, macOS and Windows. Smoke-test both shells on Windows, review security and code changes and require green CI before tagging 2.1.0.

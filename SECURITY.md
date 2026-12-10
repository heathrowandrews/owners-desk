# Security and privacy

The desk listens on the local computer by default. It checks the host header and the origin of browser writes. Keep it on a trusted computer.
Each installed piece can run Python with your account's rights. Review a piece before you add it.

Notes, requests, and connection settings stay in the local data folder. A demo uses a separate temporary folder.
The T3 Code bridge connects to a loopback address. Its connection link can contain a token. Keep that link private.

## Diagnostics

The server keeps no access log by default. Start it with `--verbose` to print HTTP status codes and a short failure notice.
The health screen shows a label for a custom data folder. The Inbox helper prints a receipt without the card text.

## Check a release

Run `python3 -B -m unittest discover -s tests -v` in the release folder. The privacy test checks source, hidden files, filenames, and PNG metadata.
To scan for names known to your team, set `OWNERS_DESK_PRIVATE_TERMS` to the path of a private text file outside the project.
Put one term on each line. Keep that file outside Git. Review screenshots before release.

Report a security problem through the repository's private security report form. Use sample data when you describe it.

Before release, run `python3 scripts/check_privacy.py --history` in the local repository.
This checks file contents and author details in every commit on the current branch.

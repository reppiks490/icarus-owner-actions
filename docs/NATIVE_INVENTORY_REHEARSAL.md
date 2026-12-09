# Offline native Icarus II inventory rehearsal

Run from an Owner Actions checkout with Git and Python 3.11. On Windows, use the Python installation that already has Icarus Core’s `tzdata` dependency. The rehearsal reads those timezone data files and installs nothing. Acquire the Divine inventory ZIP and its GitHub artifact metadata before going offline. The input is [artifact 16190802518](https://github.com/reppiks490/divine-providence/actions/runs/48112040645/artifacts/16190802518) from Divine run `48112040645`, attempt `1`. Its verified SHA-256 is `ca7a08d219a7cc912af7b0bd0518f73fec7da9e7649e068ef7debb6cf6765ac2`.

Keep a local Icarus repository containing [revision 792bc028](https://github.com/reppiks490/Icarus/commit/792bc0281b8aa6dbc94b0d7b2039edf70b7de393) and its `icarus_engine` Git objects. The command extracts the pinned source to temporary storage with Git network protocols disabled. Your current Icarus checkout can be on another branch. For a partial clone, run `git -C PATH_TO_ICARUS archive --format=zip -o pinned-icarus.zip 792bc0281b8aa6dbc94b0d7b2039edf70b7de393 icarus_engine` once while connected to populate any remaining Git objects. The rehearsal can then read them offline.

```powershell
py -3 -m coordination_fabric.native_inventory_rehearsal .\divine.zip .\divine.json --icarus-root C:\path\to\Icarus
```

The command verifies the archive identity, imports it into temporary SQLite, generates a versioned operator report, starts the pinned native listener with background workers disabled, and writes one stable JSON receipt to stdout. The listener binds to an ephemeral IPv4 loopback port. Its child process receives an isolated home and state directory, a local file-feed configuration and no inherited provider configuration.

The receipt records the input and catalog digests, the bounded owner projection digest and the responses for anonymous access, viewer denial, owner success, a missing report and malformed JSON. A test report checks exact and changed PR head behavior. Compare receipts from repeated runs with identical inputs. The synthetic CI fixture exercises this path on Windows and Linux. A receipt created by your laptop remains distinct from either hosted result.

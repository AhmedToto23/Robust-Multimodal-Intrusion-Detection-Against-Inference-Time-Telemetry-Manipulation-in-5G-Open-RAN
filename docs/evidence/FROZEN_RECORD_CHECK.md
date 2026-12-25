# Frozen record of notebook 05 (issue R2)

Checked on 2026-12-25 with `python tools/check_frozen_record.py`. Files were only read.

| | SHA-256 |
|---|---|
| Stored in `configuration_used.json` and all 18 checkpoint files | `8ba5d12b6ce0a0c55f7078e21a0bca0fdecc5ee44eb2908feb7d24386223b1fe` |
| Rebuilt from the checkpoints, configuration and split | `8ba5d12b6ce0a0c55f7078e21a0bca0fdecc5ee44eb2908feb7d24386223b1fe` |

**Result: match.** The committed weights of all 90 runs, their best epochs and validation losses, the primary seeds, the configuration, the class weight and the split are the ones in the stored record.

**What this does not show.** The cell that freezes the choices (18a) has no execution number or output in the committed notebook, and a matching checksum cannot show when it was run. The next cell (18b) creates the record itself if it is missing, and prints a message when it does. That message is not in the saved output, so the record already existed in memory when the saved run of 18b started. The selection rule uses validation loss only, and the rebuilt primary seeds follow it.

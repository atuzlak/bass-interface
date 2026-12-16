# Design history

`inputs_first_run.csv` lists everything the author typed into Claude Code during the first design run, the one that produced the earlier version `premium-v1` (git tag in this repository), from its start on 12 November 2026 to the end on 20 November 2026. The last row is the first start of the second run, which was stopped after 3 seconds and started again 24 minutes later; the second run's inputs are in `data/design_process/inputs_18.csv`.

Columns: `number`, `time_utc` (minute of the input, UTC), `type`, `text` (as typed), `note`.

Types:
- **start of a stage**: the message that starts a run
- **continue**: a request to go on after an interruption, for example after a usage limit was reached
- **command**: a Claude Code command (`/exit`); it is run by Claude Code itself and does not reach the model as a request
- **shell command**: a command the author ran in the shell from inside Claude Code (`!` prefix); the command and its output were added to the context
- **prompt**: text sent to the model as a request

The rows come from the session logs of Claude Code, from the same extraction as the 18 inputs of the second run. The conversations themselves are not published.

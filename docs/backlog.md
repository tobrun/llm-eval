# Backlog

Findings that matter but can wait.

- **Find a dead server faster.** When the server is down, OpenCode sends `retry` events until the time limit. The harness can stop earlier after several `retry` events.
- **Separate a silent server from a weak model.** A server that accepts a request and never answers counts as a time limit failure (D-0028). A request to the server after the time limit can show the difference.

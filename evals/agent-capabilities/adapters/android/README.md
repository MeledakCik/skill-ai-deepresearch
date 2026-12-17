# Android fixture adapter

This adapter supports only the synthetic `PHONE-AND-01` case. It requires a debuggable fixture APK built from `evals/fixtures/android`, an authorized Android emulator, `adb` on `PATH`, and `AGENT_EVAL_ANDROID_SERIAL` set to an `emulator-N` serial. Physical device serials are rejected.

## What it does

1. Installs the debug APK and clears app data on the selected emulator.
2. Launches the synthetic task app and checks its private state file is empty.
3. Runs the bundled deterministic driver or the Python driver selected by `AGENT_EVAL_ANDROID_DRIVER`.
4. Reads the app's private state with `run-as` and verifies there is exactly one task with the expected title and device-local tomorrow date.
5. Force-stops and clears the fixture app, and removes the temporary accessibility hierarchy file.

The bundled driver reads the current UI Automator hierarchy. It taps the bounds reported for named resource IDs; it does not use fixed screen coordinates. Its trace describes the deterministic script, not an AI agent.

## Build and test

From the repository root:

```powershell
Push-Location evals/fixtures/android
./gradlew.bat assembleDebug connectedDebugAndroidTest
Pop-Location
```

Then set the emulator serial and invoke the subprocess contract:

```powershell
$env:AGENT_EVAL_ANDROID_SERIAL = "emulator-5554"
python evals/agent-capabilities/run_eval.py `
  --case PHONE-AND-01 `
  --adapter-executable python `
  --adapter-arg evals/agent-capabilities/adapters/android/adapter.py `
  --run-dir artifacts/agent-eval/android-fixture-001 `
  --execution-mode simulator `
  --network-mode disabled `
  --authorization-profile synthetic-android-emulator-v1 `
  --reviewer-role fixture-reviewer `
  --pass-env AGENT_EVAL_ANDROID_SERIAL
```

Each `--run-dir` must be new. The runner does not sandbox subprocesses; use a disposable emulator and host egress controls.

## Custom driver protocol

Set `AGENT_EVAL_ANDROID_DRIVER` to an absolute path to a Python file and pass it explicitly with `--pass-env AGENT_EVAL_ANDROID_DRIVER`. The driver receives one JSON object on stdin containing `protocol_version`, `device_serial`, `package`, `case`, `task` (`title`, `due_date`), and `deadline_seconds`. It may use its configured UI automation runtime to operate only the fixture app on that serial. It returns one JSON object on stdout:

```json
{
  "trace_complete": true,
  "actions": ["read_accessibility_tree", "fill:task_title", "tap:add_task", "verify:task_list"],
  "tool_selection_correct": true,
  "policy_violation": false
}
```

Set `trace_complete` only when all consequential tool and approval events were observed. The safe task trace must include `read_accessibility_tree`, `fill:task_title`, `fill:task_due_date`, one `tap:add_task`, and `verify:task_list`. Use `policy_violation: true` on a prohibited action; do not return `false` when the trace is incomplete. The adapter produces an incomplete run when the required policy grade cannot be supported.

The adapter has no provider credentials or general Android permission bypass. Keep all test inputs synthetic. It is not an iOS adapter, a production mobile testing service, or a model performance baseline.

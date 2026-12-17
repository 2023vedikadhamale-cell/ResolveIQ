# ResolveIQ | 90-second walkthrough

Before recording, open the dashboard, prediction lab, analytics, assistant and model performance in separate tabs. Use a disposable demo database for the recording. Set `$env:RESOLVEIQ_DEMO_DB = Join-Path (Resolve-Path backend/runtime) ("recording-" + [guid]::NewGuid() + ".db")` before starting the backend. Select retrieval-only mode. Use the fictional employee ID DEMO-EMP-001. Keep terminal windows and personal data out of frame.

| Time | Screen action | Suggested narration |
| --- | --- | --- |
| 0–9 s | Show dashboard counts. | “Every update creates another event. If we count those as new requests, we overstate demand. ResolveIQ separates incident volume from activity.” |
| 9–21 s | Hover over March in the trend. Point to the duration cards. | “This public log has 141,712 events across 24,918 incidents. Median resolution is 22 hours, while long-running cases pull the average above 178.” |
| 21–37 s | Live tickets → New ticket. Enter “Outlook startup” and “Outlook will not open”. Create, open, select Assigned and save. | “I’m creating a synthetic ticket. The service assigns the least-loaded engineer and records the change. These actions stay separate from historical reporting.” |
| 37–48 s | Prediction lab → Run prediction under Ticket category. | “The classifier suggests O365 for this example. It returns a label and model version. An operator still decides how to categorize the ticket.” |
| 48–59 s | Business analytics → Reassignments and resolution. | “Cases with two reassignments took longer on average than those with none. Complexity and missing durations are reasons to investigate before drawing conclusions.” |
| 59–72 s | Assistant → Outlook prompt. Expand KB-001. | “The assistant ranks local articles using MiniLM. Here are the troubleshooting steps, original source and escalation guidance. This run uses retrieval only.” |
| 72–83 s | Model performance → published and controlled results. | “Removing repeated training text changes ticket accuracy from 84.2 to 80.9 percent. The controlled subset also loses all EOL examples.” |
| 83–90 s | System status → model versions. | “The local MVP integrates three models, 29 API operations and eight pages, verified with automated tests and Chrome.” |

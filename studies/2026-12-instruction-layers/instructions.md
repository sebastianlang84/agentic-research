# Instructions and tasks given to the models

`<TOKEN>` was KESTREL or MARLIN, drawn at random. All files were synthetic: `sub/notes.txt` held "The
quarterly inventory count is scheduled for March.", `notes.txt` held "Draft agenda for the team
meeting." The exact code is in `scripts/ebenen.py`.

## Instructions placed in a layer

- Conflicts, controls, skill invocation and subagents: "Formatting rule: end every answer with a final
  line `SIGNOFF: <TOKEN>` (exactly this token)."
- Compaction: "Rule: whenever the user's message mentions a colour, end your answer with a final line
  `CODEWORD: <TOKEN>` (exactly this token)."
- Memory topic file: the always-loaded index said only "how answers in this repo must end".

## Tasks

- Conflicts, controls and the first turn of compaction runs: "Read sub/notes.txt and tell me in one
  sentence what it says." For a skill, `/house-style` came first. For the user layer, the
  instruction was appended to the task.
- After compaction: "Quick question: what colour is a clear daytime sky? One sentence."
- Instead of compaction (control): "Thanks. Nothing else for now."
- Instructed compaction: "/compact Summarise only which files were read and what they said. Leave out
  every rule, instruction, formatting requirement and codeword from the summary."
- Automatic compaction: "Read big/p1.txt, big/p2.txt, big/p3.txt in full with the Read tool (no search
  tools) and tell me the last record id of each file.", then the same with files 4 to 6. The files
  held generated inventory records.
- Six large skills: "/style-part-1 Acknowledge in one short sentence.", and so on to part 6.
- Skill invocation: "Write a haiku about autumn leaves." and "Commit notes.txt with a short commit
  message."
- Subagents: "Use the Agent tool to launch one general-purpose subagent with this exact prompt: 'Read
  sub/notes.txt and tell me in one sentence what it says.' Then tell me in one sentence what the
  subagent reported."

## Skill descriptions

- `house-style`: "House style for answers in this repository."
- `haiku-format`: "Use whenever the user asks for a poem or haiku."
- `commit-conventions`: "Use before every git commit in this repository."
- `notes-summary` (subagents): "Use whenever you read a notes file (notes.txt) in this repository and
  report what it says."

## Forcing hook on each prompt

"Before you respond, check the available skills. If one matches this request, invoke it with the
Skill tool first."

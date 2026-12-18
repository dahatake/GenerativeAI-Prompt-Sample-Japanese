# Audit Your Work with Work IQ

Identify your day-to-day tasks, compare them with your organization's contributions, and define which deliverables to keep and the prompts for creating them repeatedly.

## How to use

1. Open a conversation in Microsoft 365 Copilot Chat or Copilot Cowork, then send the prompt for each step **one at a time, in order**. Add the target period to Step 1, and, if needed, your department name or links to KPI/OKR materials to Step 2.
2. Review each response and, if necessary, revise it in the same conversation before moving to the next step. Do not start a new conversation midway. If Copilot offers to hand off to Cowork, continue from that handoff and check whether it can refer to the results from the previous steps.
3. Compare the results with the source materials, and remove or anonymize personal names, customer names, and confidential information before sharing.

On a smartphone, read the **Voice version** of each step aloud using dictation in the Copilot app. Voice versions use no symbols or links, and even the longest step takes about a minute and a half to say. Before sending, check the transcription for errors, especially in abbreviations and product names such as KPI, OKR, and Teams.

## Step 1 | Categorize your tasks

```text
Based on the emails, Teams messages, calendar events and meetings, and SharePoint/OneDrive materials available through Work IQ, categorize the tasks I performed by purpose. If no period is specified, use the last 30 days. Present a table with a task ID (T1, T2, ...), category, work performed, and evidence.

Use the same IDs throughout this conversation. Provide source links for important judgments (or, if unavailable, the document name and date), and distinguish facts, inferences, and unverified information. Ask questions only about items you cannot assess because information is missing. Do not modify source materials, send anything, or deploy anything.
```

### Voice version

```text
Using the emails, Teams messages, calendar, meetings, and SharePoint or OneDrive files that Work IQ can access, group the tasks I did in the last 30 days by purpose. Give each task a number, and show its category, the work done, and the evidence. Keep using the same numbers for the rest of this conversation, and answer in short bullet points that are easy to read on a phone. Add the source for important judgments, and separate facts, guesses, and unverified points. Only when information is missing and you cannot decide, put that item on hold and ask me. Do not change any source files, do not actually send emails or messages, and do not deploy anything.
```

## Step 2 | Assess organizational contribution

```text
Compare the tasks from Step 1 with the department's and organization's KPIs/OKRs. For each task ID, classify its contribution to the team, company, or customers as "direct," "indirect," or "cannot be confirmed," and explain the specific relationship and evidence. If you cannot verify the KPIs/OKRs, do not fill in the gaps with assumptions; identify the materials needed.
```

### Voice version

```text
Compare the tasks from step 1 with my department's and company's KPIs and OKRs. Use Work IQ to find the KPI and OKR documents. For each task number, rate its contribution to the team, the company, and customers as direct, indirect, or cannot confirm, and give the specific link and the evidence. If you cannot find the documents, do not fill the gaps with guesses. Tell me which documents you need.
```

## Step 3 | Identify deliverables and inputs

```text
For each task ID from Step 1, identify the actual deliverables and the data sources and fields used to create them. Cite the evidence and distinguish confirmed use from potential sources for next time.

1. In Work IQ, look for relevant Teams meetings I attended before relying on email or documents. Start with my default calendar, evidence from Step 1, and meeting chats. Cross-check the subject with the date, attendees, engagement ID, or shared files. An invitation alone does not establish attendance.
2. For each meeting, report which artifacts you could access: transcript, recording, recap or notes, chat, or shared files. If you can only confirm that an event or recording exists, mark its content as unverified. Distinguish access failure from no result. Extract decisions, next steps, owners, deadlines, figures, and conditions; keep proposals and opinions separate from agreements. Cite the meeting title and date, plus the source link and timestamp when available.
3. Cross-check email and documents. Use meetings as evidence of what was said and how agreement was reached; check official records for formal approvals and final values. If sources disagree, cite both and explain which you use and why, or flag it for confirmation.

Summarize the deliverable type, recipient role, next decision or action, and reusable inputs in tables. For each input, list whether it is required or optional, what changes between runs, the preferred source and its availability requirements (such as an accessible transcript), and fallbacks (such as a meeting recap, verified document, or manual entry). Keep specific names, values, and quotes out of input definitions.
```

### Voice version

```text
For each task number from step 1, find the actual deliverable and the data I used. Look first for relevant Teams meetings I attended. Match them by more than the title, using the date, engagement ID, or shared files. Tell me what you could access, such as a transcript, recording, recap, notes, or chat. Do not infer the contents from a calendar event or recording you could not open. Separate decisions from proposals and give the meeting title and date, plus a link and timestamp when available. Check email and documents too, and cite both sources if they disagree. List the deliverable type, the recipient's role, and what they do next. Separate sources I used from candidates for next time. For each input, tell me whether it is required, what changes each time, what source to use first and when it is usable, and where to look instead. Leave specific names and values out of the input definitions.
```

## Step 4 | Triage intermediate deliverables

```text
Classify the deliverables from Step 3 as "keep," "replace with source data," "replace with chat/text," or "needs confirmation," based on the recipient's next step. For each task ID, give the reason and a question I should ask the recipient to verify the decision.
```

### Voice version

```text
Sort the deliverables from step 3 into four groups, based on what the recipient does next. The four groups are keep, replace with source data, replace with chat or text, and needs checking. For each task number, give the reason, and a question I should ask the recipient to confirm the decision.
```

## Step 5 | Select up to three tasks for the team

```text
Compare Steps 2 and 4, and select up to three tasks for the team to work on that are tied to confirmed KPIs/OKRs and have deliverables worth keeping (including deliverables that can be kept in a simplified form). Give the task ID, deliverable, and reason for its ranking. If fewer than three tasks qualify, list only those that do.
```

### Voice version

```text
Compare step 2 and step 4, and choose up to three tasks that meet all three of these conditions. First, the team works on it. Second, it is linked to a confirmed KPI or OKR. Third, it has a deliverable worth keeping, even in a simpler form. Give the task number, the deliverable, and the reason for its ranking. If fewer than three tasks qualify, list only those.
```

## Step 6 | Create prompts for producing deliverables

```text
For each selected task from Step 5 whose deliverable is information or a file, create a reusable prompt for that deliverable. Include its task ID, and use the inputs from Step 3 and the intended use of the deliverable determined in Step 4.

If documents define company or organizational guidelines or rules that apply to creating the deliverable, explicitly require each prompt to consult them.

Instruct each prompt to create a structured file containing the information needed for input into applications such as Excel or PowerPoint, rather than creating the Excel or PowerPoint file itself. Choose a format such as Markdown or CSV based on the intended use. For example, include slide-by-slide titles, content, and evidence, or table column names and row data. Do not fill in unverifiable information with assumptions; label it as unverified.

Review the prompts against the current official guides for Microsoft, OpenAI, and Anthropic models that you can access. Preserve the purpose, required inputs, output format, and validation criteria while removing duplication and ambiguity. Provide links to the guides you consulted and list any guides you could not access.
```

### Voice version

```text
For each task chosen in step 5 whose deliverable is information or a file, write a reusable prompt for each deliverable. Include the task number, and build on the inputs from step 3 and the use decided in step 4. Each prompt must include three things. First, if there are company or organization guidelines or rules for this deliverable, always refer to them. Second, do not create the Excel or PowerPoint file itself. Instead, create a Markdown or CSV file that organizes the information so it can be entered into those apps. For example, the title, body, and evidence for each slide, or the column names and row data for a table. Third, do not guess information you cannot confirm. Mark it as unverified. Finally, check the prompts against the official prompting guides from Microsoft, OpenAI, and Anthropic that you can access. Keep the purpose, required inputs, output format, and checking criteria, and remove repetition and vague wording. Show links to the guides you used, and list the guides you could not access.
```

> [!NOTE]
> If you want to create the actual PowerPoint or other files, consider opening the relevant application and using PowerPoint Copilot instead of creating the file here. This may be easier, especially when you have existing files or templates to use. Available features vary by environment and license.

## Step 7 | Research easier ways to fill in the inputs

```text
For the Step 6 prompt corresponding to the top-ranked task in Step 5, research ways to enter the input values easily and reliably, including options other than building a UI, and write an explanation. Do not change the prompt body. If there is no such prompt, explain why and stop. Do not actually send anything, register schedules, create or share skills or agents, or deploy anything.

1. For each input field, present a table showing whether it is required or optional, its value format, how often it changes between runs, and whether candidates can be drawn from my data.
2. Check the plugins, connectors, and MCP tools available in this conversation by actually calling them read-only, and show which sources can provide candidates for each input field. Mark any you could not call as "unavailable/unverified" and do not assume they work. Draw candidates only from my own data, and use only my default calendar; do not search calendars by name.
3. Compare these options: writing the values in the initial request; having Copilot ask only for missing fields (including Cowork's multiple-choice questions); having Copilot propose candidates from the sources for me to choose from; saving the prompt to Prompt Gallery; a Cowork custom skill; an Agent Builder agent; scheduled or event-driven runs; an input sheet that collects the values (such as Excel or Loop); and any other options you find. For each, show support in Microsoft 365 Copilot Chat and Cowork, availability on smartphones, setup effort, required licenses or administrator permission, how to prevent input errors and wrong candidates, and the risk of picking up data that is not mine. Include links to the official documentation you relied on and the date you checked them.
4. Choose one recommended approach (a per-field combination is fine) and explain why you rejected the others. Using the recommendation, check with two examples with different input values that only the input fields are filled in and the body is unchanged. Stop at showing the prompt before sending, and show the source of each value.
5. If the recommendation is sufficient, conclude "no UI needed." If a UI is needed, state which input fields have which problems that a UI would solve, as a handoff to Step 8.
```

### Voice version

```text
For the step 6 prompt that matches the top-ranked task in step 5, research and explain easy and reliable ways to enter the input values without changing the prompt body. If there is no such prompt, explain why and stop. Do not send, register, share, or deploy anything. First, for each input field, show whether it is required or optional, its format, and how often it changes. Next, try the plugins and connectors in this conversation read-only, and show which sources can provide candidates for each field. Mark anything you could not try as unverified. Draw candidates only from my data, and use only my default calendar. Then compare writing the values in the request, asking only for missing items, choosing from candidates, saved prompts, Cowork skills, agents, scheduled runs, and input sheets. Show support in chat, in Cowork, and on smartphones, the effort, the permissions needed, and how to prevent mistakes, with links to official documentation. Recommend one approach, and use two examples to check, before sending, that only the input fields are filled in. Finally, say whether a screen is needed and why.
```

> [!NOTE]
> The following official documentation is a useful starting point for the comparison. Available features vary by environment and license, and Cowork custom skills and custom plugins are not supported on smartphones.
>
> References: [Use Copilot Cowork (skills, answering questions, schedules)](https://learn.microsoft.com/copilot/cowork/use-cowork) · [Choose an implementation approach for Copilot Cowork](https://learn.microsoft.com/copilot/cowork/guidance/choose-implementation-approach) · [Prompt Gallery](https://learn.microsoft.com/copilot/manage/copilot-prompt-gallery) · [Agent Builder](https://learn.microsoft.com/plugins/agent-builder)

## Step 8 | Design and build an input UI

```text
Only if Step 7 concluded that a UI is needed, use its handoff to design and build a UI that fills in the input fields of the Step 6 prompt. If Step 7 concluded that no UI is needed, explain why and stop. Do not change the prompt body, and do not actually send, share, publish, or deploy anything.

- Place only the input fields to be replaced on the UI. For each field, show the candidate sources (plugins, connectors, and MCP tools confirmed as available in Step 7), retrieval conditions, and how to verify them. Show the source of each candidate and let me select and confirm it. Exclude candidates that cannot be matched to my own data, and for fields that depend on the target or period, keep only candidates that match the current conditions. If a required value cannot be confirmed, explain why and wait for my input.
- If you use a calendar, use only my default calendar; do not search calendars by name. If it cannot be identified, show an error. Do not use another person's or a meeting room's calendar, even if authorized.
- Retrieve data read-only. For any operation that writes or sends, ask for my confirmation before running it.
- For [Send], pass the confirmed input values and the fixed prompt body as an additional message in the same conversation. If support is not confirmed in the target environment, display the prompt with the input fields filled in so that I can paste it into the same conversation.
- Consider an app built with the App skill in Cowork, or an MCP app added to a declarative agent in Microsoft 365 Copilot Chat, and state which you chose and why. If the App skill is available in this conversation, build the app. Otherwise, create files containing the MCP app's tool definitions (input schemas and read-only annotations), the UI HTML, steps to add it to a declarative agent, and the permissions, authentication, development tools, and runtime environment.
- Test the UI with the two examples from Step 7 and show that it produces, before sending, the prompt with only the input fields filled in. Also specify how personal and confidential information is handled, applicable organizational policies, and what to confirm with your administrator before production use.
```

### Voice version

```text
Only if step 7 said a screen is needed, design and build a screen that fills in the input fields of the step 6 prompt. If it said no screen is needed, explain why and stop. Do not change the prompt body, and do not send, share, publish, or deploy anything. Put only the fields to be replaced on the screen. From the sources confirmed in step 7, show candidates that match my data, with their sources, and let me pick and confirm them. For fields that depend on the target or period, limit candidates to the current conditions, and if a required value is missing, explain why and wait for my input. Use only my default calendar, do not search by name, and show an error if you cannot find it. Only read data. Pass the confirmed values and the body as an extra message in the same conversation, and if you cannot confirm this works, let me paste them by hand. Use the app-building feature in Cowork or an MCP app in chat, and explain your choice. Finally, test it with two examples, and cover information protection, organizational rules, and what to confirm with the administrator.
```

> [!IMPORTANT]
> Apps built with the Cowork App skill are saved automatically. If you publish an app and share its link, anyone in your organization with the link who can use Microsoft 365 Copilot can use the app, including its data. Decide carefully whom to share it with. Using an MCP app requires, among other things, a declarative agent, a remote MCP server, a supported license, administrator permission for custom apps, and runtime authentication (OAuth 2.1 or Microsoft Entra SSO). Confirm support in your environment with your administrator.
>
> References: [Cowork App skill](https://learn.microsoft.com/copilot/cowork/use-cowork#build-apps-with-the-app-skill) · [MCP apps for Microsoft 365 Copilot](https://learn.microsoft.com/plugins/plugin-mcp-apps) · [Add an MCP app to a declarative agent](https://learn.microsoft.com/plugins/plugin-declarative-agents-add-mcp-app) · [Data protection and limitations for Copilot Cowork](https://learn.microsoft.com/copilot/cowork/responsible-ai/copilot-cowork-application-card)

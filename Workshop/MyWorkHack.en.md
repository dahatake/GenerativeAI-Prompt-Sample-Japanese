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
For each task ID from Step 1, identify the actual deliverables, recipients, purposes, and the data sources and data fields used to create them. Summarize the findings in a table.
```

### Voice version

```text
For each task number from step 1, find the actual deliverables I made, who received them, and how they were used. Also list the data sources and data fields I used to make them.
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

## Step 7 | Design ways to reduce manual input

```text
Design a way to minimize manual input for the Step 6 prompt corresponding to the top-ranked task in Step 5. If there is no such task, explain why and stop. Do not actually send or deploy anything.

- If there is a simpler, more reliable alternative, present it first with the reason, before proposing a UI.
- For a UI proposal, collect only the necessary fields from Outlook, Teams, meetings, SharePoint/OneDrive, and available integrations, and let the user select and confirm source-linked candidates. Use only the user's default calendar; do not search calendars by name. If the user's default calendar cannot be identified, show an error. Do not use another person's or a meeting room's calendar, even if authorized. Exclude candidates that cannot be matched to the user's own data.
- For the [Send] design, pass the confirmed inputs and prompt as an additional message in the same conversation. If support is not confirmed in the target environment, offer manually pasting the generated instructions into that same conversation as an alternative.
- For an MCP app proposal, include how to add it to a declarative agent, permissions, authentication, development tools, and runtime environment. Also specify how personal and confidential information should be handled, applicable organizational policies, and what must be confirmed before implementation.
```

### Voice version

```text
For the step 6 prompt that matches the top-ranked task in step 5, design a way to keep manual input to a minimum. If there is no such task, explain why and stop. Only design it. Do not actually send or deploy anything. First, if there is a simpler and more reliable method, present it with the reason before any screen design. Next, the screen design. Collect only the needed items from Outlook, Teams, meetings, SharePoint, OneDrive, and other available connections, and let me pick and confirm candidates that show their sources. For the calendar, do not search by name. Use only my default calendar, and show an error if you cannot find it. Do not use other people's or meeting rooms' calendars, even with permission, and leave out candidates that cannot be matched to my own data. For the send button, pass the confirmed inputs and prompt as an extra message in the same conversation. If you cannot confirm this works, show how to paste them into the same conversation by hand. Finally, for an MCP app design, cover how to add it to a declarative agent, permissions, authentication, development tools, runtime environment, handling of personal and confidential information, organizational rules, and what to confirm before building it.
```

> [!IMPORTANT]
> Step 7 is design only. Using an MCP app in practice requires, among other things, a declarative agent, a remote MCP server, a supported license, administrator permission for custom apps, and runtime authentication (OAuth 2.1 or Microsoft Entra SSO). Confirm support in your environment with your administrator.
>
> References: [MCP apps for Microsoft 365 Copilot](https://learn.microsoft.com/ja-jp/plugins/plugin-mcp-apps) · [Add an MCP app to a declarative agent](https://learn.microsoft.com/ja-jp/plugins/plugin-declarative-agents-add-mcp-app) · [Data protection and limitations for Copilot Cowork](https://learn.microsoft.com/ja-jp/copilot/cowork/responsible-ai/copilot-cowork-application-card)

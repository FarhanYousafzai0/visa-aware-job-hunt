# Visa-aware job hunt

An AI agent skill for job seekers. Give it your CV and it:

- finds jobs in the **US, UK, Ireland, Germany and the Netherlands** that fit you
- checks each job for **visa sponsorship**, language needs, remote limits and scam signs
- writes a **tailored CV and cover letter** for each job, using only facts from your CV
- fills in applications in your browser (you press Submit) and keeps a **tracker**
- checks your email for replies, drafts follow-ups and helps you prepare for interviews

## Install with one command

You need [Node.js](https://nodejs.org) installed. Then run:

```bash
npx skills add FarhanYousafzai0/visa-aware-job-hunt
```

This works with Claude Code, Cursor, GitHub Copilot, Gemini CLI, Codex and other agents that read `SKILL.md` skills.

Then open your agent next to your CV and say:

> Use the visa-aware-job-hunt skill. My CV is in this folder. Set up my profile, then find me the 5 best jobs I can realistically apply to.

## Other ways to install

- **Claude app:** download this repo as a ZIP (green **Code** button, then **Download ZIP**), and upload the
  `skills/visa-aware-job-hunt` folder, zipped, as a skill in Claude's settings.
- **Manual:** copy `skills/visa-aware-job-hunt` into your agent's skills folder, for example `~/.claude/skills/`.

Step-by-step help with copy-paste prompts is in [START-HERE.txt](START-HERE.txt).

## Prompts you can use any day

- Find me new jobs.
- Make a CV and cover letter for jobs 1 and 3.
- Help me apply to job 1. I will press Submit myself.
- Check my email for job replies and update my tracker.
- Prepare me for my interview with [company].

## Optional

- **Python 3.9+** runs the job scoring and CV checks.
- **Claude in Chrome** (or another browser extension) lets the agent fill in forms.
- **Google Sheets** and **Gmail** connections keep the tracker online and check replies.

## Good to know

- It never invents experience. Still, read every CV before you send it.
- You press Submit yourself, unless you turn on auto-apply and approve each job.
- It does not automate LinkedIn or Facebook. Paste those job posts into the chat instead.
- Visa notes are information, not legal advice. Rules change every year, so check the official links it gives.
- Your CV and profile hold personal details. Don't commit them to a public repo.

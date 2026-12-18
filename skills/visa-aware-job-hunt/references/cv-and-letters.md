# Tailored CVs and letters

## CV method
1. Copy the job's must-haves. For each, find the line in the user's CV that proves it. No line means a gap.
2. Reorder: put the proven must-haves in the summary, the skills list and the first bullets of the newest job.
3. Rewrite bullets as action, what was built or done, result. Keep every number exactly as the user gave it.
4. Use the post's own words only where they describe the same thing. "REST APIs" may become "RESTful API design".
   "Docker" may not become "Kubernetes".
5. Cut what doesn't help this job. Never change job titles, employers, dates, degrees or grades.
6. Ask about strong but vague lines ("improved speed") at most three times per run. Save confirmed facts in
   `confirmed_facts.txt`, so the checker accepts them.

## Format the parser and the recruiter can read
One column, standard headings (Summary, Skills, Experience, Education), no tables, icons, text boxes or skill bars.
Contact details in the body, not the page header. Markdown for `md_to_docx.py`: `# Name`, a contact line, `## Section`,
`### Role, Company | 03/2022 - present`, `- bullet`, `**bold**`.

## Cover letter (180 to 250 words)
- First line: the job and the strongest matching proof. Not "I am writing to apply".
- Middle: two proofs tied to two must-haves.
- One honest line on the biggest gap if the post calls it essential.
- If sponsorship is needed, one plain sentence saying so. Don't hide it or open with it.
- Close with availability. No flattery, no claims about the company you haven't read on its own site.

## Form answers
Answer the question asked in the first sentence, in the user's voice, inside the limit. If the form says not to use AI,
write nothing for it: tell the user to answer it themselves.

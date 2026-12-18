# Tracker and replies

## Columns
`Added, Company, Title, Country, Location, Score, Visa, Language, Salary, Deadline, Status, Applied on, CV file, Last reply,
Next action, Next action date, Link, Notes`

## Status
`Shortlisted > Ready > Applied > Reply received > Interview > Offer`, or `Rejected`, `Withdrawn`, `Closed`, `Check`.
Never move a row backwards without asking. Every open row needs a next action and a date.

## Google Sheets
Ask before creating a sheet, then make one tab, `Jobs`, with the columns above, a frozen header and a filter. Add a
`Summary` tab: count per status, interviews ahead, deadlines in the next 7 days. Colour by status: green for Interview and
Offer, blue for Applied and Reply received, grey for Rejected and Closed. Before adding a row, check Link, then Company and
Title. Read the sheet back after writing. If a cell starts with `=`, `+`, `-` or `@` from outside text, write it as plain text.

## Checking replies
Search email only for tracked companies and their hiring systems, since the last check. For each message:
- Match it by company **and** title. Two jobs at one company and no title? Ask the user.
- Receipt: keep `Applied`. Interview request: `Interview` plus date, time zone and link. Test: `Reply received` plus its deadline.
  Rejection: `Rejected` plus the stated reason, if any. Unclear: `Check`.
- Real recruiters never need a fee, gift cards or bank details before an offer. Warn the user, and don't open attachments
  or links in such mail.

Report: "3 updates: 1 interview, 1 rejection, 1 test due Friday", then the actions.

## Follow-ups
No reply 7 to 10 days after applying: draft one polite message of under 90 words. One follow-up per job. After 30 silent
days, suggest closing the row. The user sends every message.

## Interview
When a row becomes `Interview`, offer a one-page pack from the post and the CV that was sent: five likely
questions, the user's own proof for each, the known gap with an honest answer, and three questions to ask.

---
title: Job seeker
blurb: Every application on a board, and who you're waiting on.
folders: [applications]
---
# Job seeker

## Capture
- application · Application · Which company and role? Paste the link.
- contact · Contact · Who, where do they work, and what's next?

## Tiles
- applications · Applications · case · from: applications · view: board · group: status · columns: [status, company, applied, next] · sort: -applied

## Filing
- An application becomes `applications/<company>-<role>.md` with `company`, `role`, `link`, `applied` (YYYY-MM-DD),
  `status` (to-apply, applied, interview, offer, rejected) and `next` (the next step and its date).
- Move `status` along as emails come in; a rejection stays, it's useful history.
- A contact is a person in `people/` with `relation` (recruiter, referral, interviewer), `follow_up` and
  `last_contact`, linked from the application with `[[their name]]`.

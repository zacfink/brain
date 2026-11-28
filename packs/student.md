---
title: Student
blurb: Courses, deadlines and grades in one place.
folders: [courses, deadlines]
---
# Student

## Capture
- exam · Exam · Which exam or quiz, and when? · match exam|quiz|midterm|final|test
- assignment · Assignment · What's due, and when? · match due|assignment|homework|lab|essay|problem set|workshop

## Tiles
- deadlines · Deadlines · cal · from: deadlines · view: table · columns: [course, due, weight, status] · sort: due · where: status!=done
- courses · Courses · doc · from: courses · view: table · columns: [code, term, grade] · sort: code · where: code!=

## Filing
- An assignment or exam becomes `deadlines/<due date>-<short-name>.md` with frontmatter `course`, `due` (YYYY-MM-DD),
  `weight` (like 20%) and `status: open`. Mark it `status: done` once it's handed in or written.
- Each course is one note in `courses/` with `code`, `term` and `grade` (fill the grade in as marks come back).
- Something due within two weeks also goes in `nudges.md` so Up next shows it.

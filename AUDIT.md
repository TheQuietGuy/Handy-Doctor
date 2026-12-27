# HandyDoctor audit

Done on 26 December 2026, on the code as it was in `HandyDoctor.zip`. Line numbers point to that original code.
Each finding says whether it is now fixed. Fixed ones have a test in `handydoctor-auth/tests/test_regressions.py` unless noted.

**What this repo does:** People in the UK describe a symptom, answer a few questions and are told how quickly to
get help: home, pharmacist, GP, today, or 999. It also keeps a symptom journal, sends follow-up emails and has an
admin page. I assumed a public website with many users, run by two server processes, as the deploy files set up.

## Must fix

1. **Emergencies were missed or hidden** (`handydoctor-auth/app/chat/ai/redflags.py`): **fixed**
   - **What this is:** Fixed rules look for danger signs and set the lowest safe level of advice.
   - **Problem:** A "no" near a symptom could switch off the wrong rule. Some danger signs had no rule. Short
     words matched inside longer ones, such as "wee" in "week".
   - **Fix:** Match whole words, tie "no" to the right symptom, and add the missing rules.
   - **If we skip it:** Someone who needs 999 can be told to stay at home.

2. **Child rules were skipped without an age** (`redflags.py:175`): **fixed**
   - **What this is:** Some rules only apply to babies and children.
   - **Problem:** "My baby is floppy" with no age given skipped every one of them.
   - **Fix:** Use the age in the text, or guess a young age when the words say baby or child.
   - **If we skip it:** The youngest patients get adult advice.

3. **"Feeling better" cancelled a 999 answer** (`service.py:211`): **fixed**
   - **What this is:** A follow-up asks how the person is now and updates the advice.
   - **Problem:** After stroke signs, "better" changed the advice to self-care. Stroke signs can fade and still need 999.
   - **Fix:** An emergency stays an emergency until the person has been seen.
   - **If we skip it:** The app tells someone having a stroke that they are fine.

4. **Unknown symptoms got unrelated advice** (`retrieval.py:260`): **fixed**
   - **What this is:** The app picks the guide that best fits the words typed.
   - **Problem:** When nothing fitted, it still showed some guide.
   - **Fix:** With no fitting guide, say so and round up to a pharmacist or GP.
   - **If we skip it:** People follow advice for a problem they don't have.

5. **Deleting an account left the health data behind** (`gdpr/worker.py:133`): **fixed**
   - **What this is:** 14 days after a request, a job wipes the account.
   - **Problem:** Chats, journal entries and email logs stayed in the database. The code relied on an automatic
     clean-up that only runs when the user row is deleted, and it never is.
   - **Fix:** Delete each of those tables by name.
   - **If we skip it:** You keep health data you promised to delete. That breaks UK data law (GDPR).

6. **The data export was incomplete** (`gdpr/worker.py:219`): **fixed**
   - **What this is:** Users can ask for everything you hold on them.
   - **Problem:** Symptom checks were missing, and the file was cut short and not attached.
   - **Fix:** Include the checks and attach the full file.
   - **If we skip it:** You can't meet a legal request properly.

7. **Someone could prepare a trap account** (`accounts.py:485`): **fixed**
   - **What this is:** Signing in with Google links to an account with the same email.
   - **Problem:** An attacker could register your email first with their own password. When you later used Google,
     their password still worked and showed your health data.
   - **Fix:** If the email was never verified, drop the old password and sessions when Google proves who owns it.
   - **If we skip it:** Strangers can read private symptom checks.

8. **Signing out did not sign out** (`accounts.py:130`): **fixed**
   - **What this is:** A cookie keeps you signed in for 7 days. Signing out should cancel it on the server.
   - **Problem:** The browser never sent that cookie to the sign-out address, so nothing was cancelled.
   - **Fix:** Widen the cookie path to `/api/accounts`.
   - **If we skip it:** A copied cookie keeps working after sign-out.

9. **Two user actions crashed** (`accounts.py`, `schemas.py:24`): **fixed**
   - **What this is:** Users can set a gender, and can ask to delete, cancel, then ask again.
   - **Problem:** An unknown gender value and a second deletion request both gave a server error.
   - **Fix:** Check gender against the allowed list. Reuse the old deletion row.
   - **If we skip it:** Users see "something went wrong" and can't delete their account.

10. **The live server could not start as written** (`nginx/nginx.conf`, `docker-compose.prod.yml`, `scripts/setup.sh`): **changed, not run**
    - **What this is:** These files set up the public website.
    - **Problem:** The web server config was invalid, a health check was wrong, the app could not reach the
      internet to send email, and the certificate step failed.
    - **Fix:** Corrected all four. I had no Docker here, so try it on a test server first.
    - **If we skip it:** The first launch fails.

11. **Old packages with known security holes** (`requirements.txt`): **fixed**
    - **What this is:** The app builds on other people's packages.
    - **Problem:** Several had published security problems, including the one that checks sign-in tokens.
    - **Fix:** Upgraded, and swapped `python-jose` for `PyJWT`. A scan now finds none.
    - **If we skip it:** Attackers can use public instructions against you.

## Should fix

12. **Emails were sent twice, or never** (`gdpr/scheduler.py:34`, `notifications/worker.py:44`): **fixed**
    - **What this is:** Background jobs send summaries and reminders.
    - **Problem:** Both server processes ran every job. Also, once 50 finished checks filled the list, newer ones
      never got their turn.
    - **Fix:** A shared lock lets one process run each round. Finished checks are left out of the list.
    - **If we skip it:** Users get duplicate emails, then none.

13. **Names went into emails unchecked** (`email/sender.py:82`): **fixed**
    - **What this is:** Emails greet the user by name.
    - **Problem:** A name containing web code was put into the email as code, so it could show a fake link.
    - **Fix:** Turn special characters into plain text.
    - **If we skip it:** Your emails can be used for scams.

14. **Sign-in speed gave away who has an account** (`accounts.py:348`): **fixed**
    - **What this is:** Checking a password takes about 0.2 seconds on purpose.
    - **Problem:** The check was skipped for unknown emails, so they answered faster. It also blocked other users.
    - **Fix:** Always do the check, in the background.
    - **If we skip it:** Attackers can test which emails use a health app.

15. **The admin list ran extra queries for every user** (`admin.py:217`): **fixed**
    - **What this is:** The admin page lists users with their number of checks.
    - **Problem:** It asked the database again for each row.
    - **Fix:** One query for the whole page.
    - **If we skip it:** The page slows down as you grow.

16. **"Try again" lost the interview answers** (`handydoc_frontend.html:2220`): **fixed, checked in the browser**
    - **What this is:** If sending fails, a button sends the message again.
    - **Problem:** It sent the text without the age and warning-sign answers.
    - **Fix:** The new page keeps and resends everything.
    - **If we skip it:** A bad connection makes the advice less safe.

17. **Dead code** (`app/chat/ai.py`, 292 lines): **fixed**
    - **What this is:** An older copy of the answer code.
    - **Problem:** Python loads the folder `ai/` instead, so this file never ran. Three packages were unused too.
    - **Fix:** Deleted.
    - **If we skip it:** Someone fixes a safety bug in the wrong file.

18. **The guideline importer is not connected** (`scripts/ingest/`, `retrieval.py:302`): **open, your decision**
    - **What this is:** About 1,100 lines, with tests, download NHS, NICE and WHO pages into a search database.
    - **Problem:** The app never uses it. It answers from a small built-in library. The README said otherwise.
    - **Fix:** I corrected the README. Delete the importer, or finish it after checking the NHS and NICE licences.
    - **If we skip it:** You maintain code that does nothing.

19. **The automatic checks on GitHub won't run** (`handydoctor-auth/.github/`): **open**
    - **What this is:** GitHub can run the tests on every change.
    - **Problem:** It only looks for `.github` in the top folder of a repository.
    - **Fix:** Make `handydoctor-auth` its own repository, or move the folder up and adjust its paths.
    - **If we skip it:** Broken triage rules can go live unnoticed.

## Nice to have

20. **Failed emails are not sent again** (`email/sender.py`): **open**
    - **What this is:** Emails go out through an outside service.
    - **Problem:** If it is down for a minute, that email is lost.
    - **Fix:** Retry two or three times before giving up.
    - **If we skip it:** A few users must ask for their link again.

Smaller ones left out: 3 (`/docs` is public on the live site, sign-in keys are read from disk on every request, and
blocked requests count towards the rate limit).

**Verdict:** Not healthy as delivered. The code problems in 1 to 9 and 11 to 17 are fixed. Try 10 on a test server
before launch.

**Lean:** -292 lines and -3 dependencies done. About -1,100 more lines possible if you delete the importer (18).

**Not checked:** Docker, nginx, the setup scripts, PostgreSQL, real Redis, real email, Google sign-in, OpenAI answers
and voice input. The medical content was not checked by a clinician.

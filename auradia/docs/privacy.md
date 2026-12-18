# Privacy

| Data | How it is stored |
| --- | --- |
| Journal text, memories | AES-256-GCM, one data key per user, wrapped by a master key outside the database |
| Email, mood, tags, topics, emotion scores, feedback | **Not encrypted** by the application |
| Passwords | Argon2 hash |

- Consent for analysis, memory and outside AI is off until you turn it on.
- Turning off analysis deletes topics and emotion scores. Turning off memory deletes memories.
- Gratitude notes and time capsules are encrypted the same way and are never analysed. The
  server hides a capsule's text until its date; your own data export includes it.
- Capsule photos and voice notes are stored encrypted. Photos are re-saved first, which drops
  location data.
- Speaking instead of typing uses the browser's speech recognition. Some browsers, including
  Chrome, send the audio to their own servers. Auradia receives only the text.
- Coach messages are not stored. Ripple checks and nudges are stored encrypted. Turning off
  analysis deletes past nudges.
- The name shown on Home is stored only in your browser.
- Deleting your account removes the key and all rows. Copies in database backups are not covered.
- Outside AI receives pattern sentences, approved memories and resource titles, never journal
  entries. Emails and phone numbers are removed. **Names are not.**
- The server can decrypt your entries while it runs. This is not end-to-end encryption.
- Adults only, by self-declaration. Not a claim of legal compliance.

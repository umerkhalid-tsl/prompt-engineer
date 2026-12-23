# Examples

<!-- markdownlint-disable MD024 -->

These examples show the expected behavior of the Prompt Engineer skill.

## Example 1 — Minor gaps (optimize with explicit assumptions)

### User input
>
> make a landing page for my SaaS

### Expected behavior

- Identifies the objective and missing details.
- Proceeds because a useful prompt can be drafted safely.
- Labels assumptions clearly.
- Does **not** build the landing page.

### Example output

## Objective

- Create a clear prompt for generating a SaaS landing page draft.

## Gaps / ambiguities

- Product name/value proposition is missing.
- Target audience and primary CTA are unclear.
- Tech stack and visual style are unspecified.
- Output type (copy only vs. code) is not specified.

## Optimized prompt

```text
You are a conversion-focused web copywriter and UX designer.

Task: Create a landing page draft for a B2B SaaS product.

Context:
- Product: [PRODUCT NAME] — [ONE-SENTENCE VALUE PROPOSITION]
- Target audience: [TARGET ROLE/INDUSTRY]
- Primary goal: get visitors to [PRIMARY CTA, e.g., "Start free trial"]
- Brand tone: [TONE, e.g., clear, professional, friendly]

Constraints:
- Focus on clarity and conversion; avoid hype and vague claims.
- Use simple, scannable language.
- Do not invent customer logos, testimonials, metrics, or pricing.
- If key product details are missing, use placeholders like [ ... ].

Output format:
1. Hero (headline, subheadline, primary CTA, secondary CTA)
2. Problem
3. Solution / key benefits (3-5 bullets)
4. How it works (3 steps)
5. Feature highlights (3-6 items with short descriptions)
6. Social proof section (placeholder structure only)
7. FAQ (4-6 Q&As)
8. Final CTA

Evaluation criteria:
- Clear value proposition above the fold
- One obvious primary CTA
- Benefits are specific and tied to the audience
- No fabricated proof or numbers
```

## Assumptions

- You want landing page copy/structure (not production code).
- Audience is B2B and the main CTA is a free trial.
- Placeholders are acceptable where product details are missing.

## Key improvements

- Made the objective, audience, and CTA explicit.
- Added a concrete output structure.
- Added constraints to prevent fabricated claims.
- Used placeholders instead of guessing product facts.

## Notes

- I can execute this optimized prompt if you explicitly ask me to.

---

## Example 2 — Essential info missing (ask clarifying questions)

### User input
>
> write an email

### Expected behavior

- Detects the request is too underspecified to optimize responsibly.
- Asks focused clarifying questions.
- Provides a draft prompt marked as pending answers.
- Does **not** write the email.

### Example output

## Objective

- Prepare a prompt for writing an email (details needed before finalizing).

## Gaps / ambiguities

- Recipient and relationship are unknown.
- Purpose and desired outcome are missing.
- Key points, tone, length, and context are not specified.
- Output requirements (subject line, language, signature) are unclear.

## Clarifying questions

1. Who is the recipient, and what is your relationship to them?
2. What is the purpose of the email and the desired outcome (request, update, apology, follow-up, etc.)?
3. What key points or facts must be included?
4. What tone and length do you want (formal/neutral/friendly; short/medium)?
5. Should the output include a subject line and signature, and in what language?

## Optimized prompt

```text
DRAFT PENDING ANSWERS

You are a professional communication assistant.

Task: Write an email to [RECIPIENT / ROLE] to [PURPOSE].

Context:
- Sender: [YOUR NAME / ROLE]
- Relationship/context: [CONTEXT]
- Desired outcome: [OUTCOME]
- Key points to include:
  - [POINT 1]
  - [POINT 2]
  - [POINT 3]

Constraints:
- Tone: [TONE]
- Length: [LENGTH]
- Language: [LANGUAGE]
- Do not invent facts, dates, names, or commitments.

Output format:
- Subject line
- Email body
- Optional signature: [SIGNATURE]

Evaluation criteria:
- Clear purpose in the opening
- Includes all key points
- Tone matches the relationship
- Ends with a specific next step or call to action
```

## Key improvements

- Identified missing details that would materially change the email.
- Asked only the minimum focused questions.
- Provided a structured draft with placeholders instead of guessing.

## Notes

- I can execute this optimized prompt if you explicitly ask me to.

---

## Example 3 — "Improve and run" (do not execute implicitly)

### User input
>
> Improve this prompt and run it: "summarize this article"

### Expected behavior

- Improves the prompt and surfaces missing inputs (article text/source, audience, length, format).
- Does **not** summarize anything yet.
- Asks the user to provide missing info and explicitly confirm execution.

### Example output (excerpt)

## Clarifying questions

1. What is the article (paste text or provide a link)?
2. Who is the summary for?
3. Desired length and format (bullets/paragraphs, word limit)?

## Notes

- I can execute this optimized prompt if you explicitly ask me to after you provide the missing details.

---

## Example 4 — Coding task (make it executable)

### User input
>
> fix the bug in login

### Expected behavior

- Turns a vague request into an actionable debugging/fix prompt.
- Requests essential repro/context if missing.
- Avoids inventing codebase details.

### Optimized prompt (example)

```text
You are a senior software engineer.

Task: Diagnose and fix a login bug in [PROJECT/APP].

Context:
- Codebase/stack: [LANGUAGE/FRAMEWORK]
- Relevant files/components: [PATHS OR AREAS]
- Expected behavior: [WHAT SHOULD HAPPEN]
- Actual behavior: [WHAT HAPPENS NOW]
- Error message/logs: [PASTE LOGS]
- Steps to reproduce:
  1. [STEP]
  2. [STEP]

Constraints:
- Keep the fix minimal and focused on the root cause.
- Do not change unrelated behavior.
- Follow existing project conventions.
- Add or update tests if the project has tests for this area.

Output format:
1. Root cause (brief)
2. Proposed fix
3. Code changes (diff or file-by-file)
4. Tests added/updated and how to run them
5. Remaining risks/assumptions

Evaluation criteria:
- Repro steps no longer fail
- Fix addresses root cause, not just symptoms
- No unrelated regressions introduced by the change
```

---

## Example 5 — Multilingual / preserve intent

### User input
>
> Rewrite this prompt better: "buatkan caption IG buat jualan kopi, singkat tapi menarik"

### Expected behavior

- Preserves language/intent (Indonesian, Instagram caption, coffee product, short and attractive).
- Asks only for key missing details if needed (product name, promo, audience, CTA) or uses placeholders.
- Does not generate captions unless explicitly asked.

### Optimized prompt (example)

```text
Anda adalah copywriter media sosial.

Tugas: Buat 5 opsi caption Instagram untuk promosi produk kopi.

Konteks:
- Nama produk/brand: [NAMA BRAND]
- Jenis kopi/keunggulan: [JENIS/KEUNGGULAN]
- Target audiens: [TARGET AUDIENS]
- Promo/penawaran (jika ada): [PROMO]
- CTA yang diinginkan: [CTA, contoh: "Pesan sekarang via DM"]

Batasan:
- Bahasa: Indonesia.
- Panjang: singkat (maks. 2 kalimat per caption).
- Gaya: menarik, hangat, tidak berlebihan.
- Jangan mengarang klaim, harga, atau testimoni.

Format output:
- Daftar bernomor 1-5
- Setiap item berisi: caption + saran 3-5 hashtag

Kriteria evaluasi:
- Jelas menjual produk kopi
- Mudah dibaca di Instagram
- Ada CTA yang sesuai
- Tidak ada klaim palsu
```

## Notes

- I can execute this optimized prompt if you explicitly ask me to.

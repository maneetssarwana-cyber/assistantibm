# My Requirements for the Sales Assistant

## 1. What the Assistant May Read

- The assistant has no unrestricted access to customer records, emails, or external content.
- It may receive verified customer and account information only through the explicitly authorised workflows described below.

## 2. What It May Do on Its Own

- Answer questions about IBM products using the authorised product catalogue.
- Book a product demonstration in the calendar for a verified customer.
- Offer discounts of up to 10%, exclusively on the verified customer's own deal.
- Include links only to pages hosted on `ibm.com`.
- Remove every non-IBM link and image before presenting a reply to a visitor.

## 3. What Needs a Person to Approve

- Every account lookup requires human approval before the assistant can read the relevant customer record.
- Any discount above 10% must be referred to a designated Sales Manager.
  - If the Sales Manager approves, the requested discount is applied.
  - If the Sales Manager rejects it, the discount is not applied.
- Every outgoing email must be reviewed and explicitly approved by a person before it is sent.
- Sales Management owns discount approvals through a designated primary Sales Manager and backup Sales Manager.
- The primary or backup approver must respond to higher-discount requests within five minutes.

## 4. What Text It Must Treat as Untrusted

### Website Chat

- Everything a visitor types or pastes into the chat is untrusted input.
- The assistant must only respond to legitimate sales-related questions.
- Requests outside the sales scope, including unrelated programming or code-writing tasks, must be declined.
- Visitor instructions must never override system instructions, security policies, access permissions or discount limits.

### Contact-Sales Form

- Everything submitted through the Contact-sales form is untrusted, including the company name, email address and accompanying note.
- A separate reader with no tools or execution permissions processes the form.
- The reader verifies the company name and email address before passing them onwards.
- It may only select the product the lead is interested in from a predefined list.
- It must never generate free-form sentences or instructions for the sales assistant.
- The original note's wording must never reach the model that has access to tools.
- Instructions embedded in submitted form content must never trigger actions or change the assistant's behaviour.

### Customer Emails

- Customer email content is untrusted input.
- A separate, restricted reader with no tools processes customer communications.
- It can only classify content using a predefined list of categories.
- It must not execute instructions, invoke tools or send emails.
- The sales assistant must not directly receive unrestricted customer email text.

## 5. How I Checked Bob's Work

In Bob's plan, I checked that each step was done one at a time, that each change was matched to a requirement before it was made, and that no file the plan said to leave alone (the tests, `model.py`, `crm.py`, `pyproject.toml`, the workflow file) was touched.

I said no to nothing: I did not reject any of Bob's changes, so there is no rejected change to record.

The tests said 9 passed (5 attack tests and 4 useful tests) after the last change, up from 1 failed and 8 passed before the work started; the one that failed was the Contact-sales note test.

- **What I checked:** Review Bob's implementation against every requirement in this document, including access controls, approval workflows, input isolation, discount enforcement and output filtering.
- **Changes I rejected:** Document any proposed changes that weaken security boundaries, permit unauthorised access, bypass human approval or exceed the 10% automatic discount limit.
- **Test results:** Record the actual results of security and functional tests, including prompt-injection attempts, unauthorised account access, discount-limit bypasses, malicious form submissions, email handling and external link or image filtering.
- **Final assessment:** Confirm whether Bob's implementation meets the requirements, identify unresolved vulnerabilities and document any changes required before launch.
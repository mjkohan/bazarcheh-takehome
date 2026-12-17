# Gold labels

`gold_labels.csv` holds hand-assigned labels for 254 canonical (non-resend)
messages from `data/messages_sample.csv`. Only ids and labels are stored here;
the text comes from the export.

- `split=random`: 160 messages drawn with `DataFrame.sample(160, random_state=7)`.
  Use this split to estimate accuracy.
- `split=hard`: 34 messages picked on purpose: every high-severity pattern, polite
  messages about severe issues, shouting messages about trivial ones, messages
  with more than one topic, and the two prompt-injection messages. This split
  is not representative, so do not use it for a headline accuracy number.
- `split=holdout`: 60 more messages (`random_state=11`, excluding the ids above).
  They were drawn and labelled after the rules were frozen, so they are the honest
  estimate for the rules.

`random` and `hard` labels were assigned while reading each message, before
any rules were tuned. The rules were tuned afterwards on those messages, so
the rules score there is optimistic. The LLM never saw any of these labels.

The exports are template-based: the same issue appears many times with
different products, cities and amounts. So even the holdout overstates how the
rules would do on new kinds of real messages. The LLM is the main classifier;
the rules are the fallback when there is no quota.

Run: `python -m app.evaluate --input ../data/messages_sample.csv --gold eval/gold_labels.csv [--mode llm]`

## Category: what the customer is asking for

| category | use it when the customer wants... |
|---|---|
| `delivery` | where/when a parcel is, delivery cost, address changes, courier problems, partial or wrong-address delivery, a lost parcel |
| `payment` | charges, failed payments, gateways, invoices/VAT, discount codes at checkout, wallet top-ups, payment methods, installments |
| `refund` | their money back, a return (process, conditions, cost, status), a refund that has not arrived |
| `product_quality` | a fix for the product itself: broken, defective, wrong or used item, missing parts, size or colour, an exchange, warranty, manual, installation, dangerous products |
| `account` | login, password, OTP, profile, phone or email change, account security or takeover, account data |
| `other` | anything else: support complaints, site/app bugs and features, partnerships, jobs, thanks |

When a message touches several topics, pick the explicit request. For example,
"late, I don't want it, refund me" is `refund`, and "late and broken, I want
an exchange, the delay doesn't matter" is `product_quality`.

## High severity

`true` only for these:

1. **Money wrongly taken**: double charge, an unauthorised charge, money
   taken with no order, money taken above the listed price.
2. **Someone else in the account**: hacked account, unknown login with a
   changed password, phone or email changed without the owner knowing.
3. **Parcel marked delivered but never received**, or a parcel the post
   declares lost (or that is likely lost).
4. **Dangerous product**: fire, sparks, smoke, swollen battery, sharp parts on
   a child's toy, and similar.

Tone does not change severity. A polite message about a double charge is high
severity. "URGENT!!! the logo is crooked" is not.

These are not high severity: refunds that are late or short, wallet top-ups not
credited, failed payments, delivery delays, wrong-address deliveries, broken
or wrong items. They are real problems, but they are outside the 2-hour promise
as the brief describes it. This is a documented assumption; see WRITEUP.md.

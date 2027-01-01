# Support Triage & Consumer Rights Compliance

- **Ticket Triage:** Scores phrase lexicons across 6 intents (`DELIVERY_DELAY`, `WRONG_OR_DAMAGED_ITEM`, `REFUND_PENDING`, `FRAUD_OR_CHARGEBACK`, `WARRANTY_CLAIM`, `ACCOUNT_OR_PAYMENT`), emitting confidence, secondary overlapping intent, urgency (`P1_CRITICAL`–`P4_LOW`), and routing queue.
- **SLA Breach Model:** Logistic risk score combining tier SLA target (`VIP 6h`, `Plus 12h`, `Standard 24h`), ticket age ratio, backlog load multiplier, historical risk, intent pressure, and order value. Flags breach (`>= 0.65`) and escalation (`>= 0.78` or fraud).
- **Consumer Rights Policy Pack:** YAML rules enforce 7-business-day refund window, defective/counterfeit non-refusal, `<= 5%` cancellation fee cap, 48h grievance acknowledgement, 30d resolution, and checkout dark-pattern detection.

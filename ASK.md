# ASK.md

Fill this in before you write any B2 code.

List up to five questions you would ask the product owner about B2 (the access check and the
cost-tagging check). Next to each one, write the assumption you'll build on until you get an
answer.

| # | Question | Assumption I'll make |
|---|---|---|
| 1 | After a property changes landlord accounts, should report access follow current or historical ownership? | we need to use current ownership rather than historical|
| 2 | Are the actor and relationship records supplied by trusted application code? | we assume this to be yes. We need to check for authentication and authorisation|
| 3 | Should whitespace-only or non-string billing-tag values be accepted? | A valid value must be a string containing at least one non-whitespace character. |
| 4 | 	How should invalid or unreadable plans behave? | Fail explicitly with a nonzero CLI exit status and a useful diagnostic, rather than report a clean plan |
| 5 | How should unresolved billing-tag values in a Terraform plan be handled? | For resources qualifying for validation, an unresolved required tag cannot establish compliance and will be reported as a violation. |

# How to write a rationale and an impact

Every check can explain itself with two short texts and a few links. Consumers show them next to a result, often to people who do not know the product well. This page keeps the texts alike, whoever writes them.

| Field | Question | Length |
|---|---|---|
| `rationale` | Why does this control exist? | 100 to 350 characters |
| `impact` | What happens, or what can an attacker do, when the check fails? | 60 to 250 characters |
| `references` | Where can I read more? | 2 to 4 links |

## Rules

1. **Say what the setting does before you say why it matters.** Many readers see the name of the setting for the first time.
2. **Write in the present tense and the active voice.** "An attacker can read the files", not "files may be able to be read".
3. **Do not repeat the rationale in the impact.** The rationale is about the control. The impact is about this tenant without it.
4. **Be exact about what fails.** Name the account, the data or the service that is at risk. Do not promise more than the check looks at.
5. **Use plain words and full sentences.** Explain a term or leave it out. No product slogans.
6. **Do not copy or rephrase CIS text.** Write from the setting and from Microsoft's documentation. You can cite a section number. `scripts/Validate-NoCisProse.py` finds typical CIS phrases, but the rule is yours to keep. [LICENSES/CIS-CONSUMER-SIDE.md](../LICENSES/CIS-CONSUMER-SIDE.md) explains the reason.
7. **Say who wrote it.** Set `contentSource`. A text from a language model is `llm-drafted` until a person has read it against the references. Then it is `llm-drafted-reviewed`.

## References

- Start with the Microsoft Learn page about the setting. The second link can be about the wider subject, or about the way to change it.
- Use addresses with `/en-us/` and without tracking parts. Open each link. `python scripts/Test-References.py data/registry.json` tests all of them.
- Give the title of the page, with the site in front: `Microsoft Learn — Manage sharing settings for SharePoint and OneDrive`.
- To cite a document without a link, use `{ "citation": "CIS Microsoft 365 Foundations Benchmark v7.0.0, section 5.1.5.1" }`.

## Two good examples

**`SPO-SHARING-001`**

> **Rationale:** SharePoint is a primary repository for sensitive organizational documents. Unrestricted external sharing allows any user to share any document with any email address, bypassing data classification controls and creating permanent unauthenticated access links.
>
> **Impact:** Sensitive documents including financial data, PII, and IP can be shared externally without audit or approval. Anonymous sharing links persist indefinitely and are discoverable by search engines if not restricted.

The rationale says what is stored there and what the setting allows. The impact names the data and the lasting effect.

**`ENTRA-SECDEFAULT-001`**

> **Rationale:** Security Defaults enforce a baseline of MFA for all users and block legacy authentication — but they are incompatible with Conditional Access and are typically disabled when CA policies are in place. A tenant with Security Defaults disabled and insufficient CA policies has no enforced authentication baseline.
>
> **Impact:** Tenants without Security Defaults and without equivalent CA policies have no enforced MFA, no legacy auth blocking, and no baseline protection. All users authenticate with passwords only unless individually configured.

The setting is not wrong in every tenant, and the text says when it is.

## What to avoid

| Do not write | Because |
|---|---|
| "This is a security best practice." | It says nothing about why |
| "Failure to configure this setting increases risk." | It fits every check |
| "Ensure that the setting is enabled." | That is the name of the check, or the remediation |
| "Attackers will take over your tenant." | It promises more than one setting can cause |
| The same sentence in both fields | The reader gets half the information |

## When you cannot write it

If no source explains the control, leave both texts out and set `contentSource` to `placeholder`. The build adds the tag `needs-authoring`. Add the references that you have, because a consumer shows those instead.

## Numbers and gates

- CI fails when the share of Critical and High checks with a rationale or impact falls by more than 0.5 points. The label `ALLOW_ENRICHMENT_DROP` on the pull request turns that into a warning.
- CI comments on a pull request that adds a broken link.
- The issue "Weekly content report" has the current numbers and all broken links.

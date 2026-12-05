# Keshthami user verification and finance plan updates

Final implementation handoff for two developers.

## Account states

1. The backend issues JWTs after successful OTP or password login. OTPs for login, password setup, and phone changes are sent through SMS.ir.
2. A user with a valid access token submits a national code, postal code and birth date to the separate `verification` app. The backend uses the mobile number already tied to the account.
3. The backend checks the mobile and national code with Finnotech Shahkar, retrieves the user's legal name, and looks up the postal address. After all required checks succeed, it saves `national_code`, `postal_code`, `birth_date`, `first_name`, `last_name`, and `address` together, sets `is_verified=true` and records `verified_at`.
4. Finance plan submission requires `is_verified=true`. Financial ranking applies to the bank-backed plan only. Its existing workflow stays in place for this release. [Current authentication models](../backend/auth_user/models.py) · [Current finance models](../backend/finance/models.py)

## Finnotech API dependencies

| Check | Official Finnotech operation | Expected result |
| --- | --- | --- |
| Mobile and national code match | `GET /facility/v2/clients/{clientId}/shahkar/verify` with `mobile` and `nationalCode` | `result.isValid` must be `true`. |
| Postal address lookup | `GET /ecity/v2/clients/{clientId}/postalCode` with `postalCode` | Use the returned `result.address` for the submitted postal code. This API resolves a postal code to an address. The published contract has no check that links the address to the user's national code or mobile number. |
| Legal name lookup | `GET /kyc/v2/clients/{clientId}/identificationInquiry` with `nationalCode` and `birthDate` | The response includes `result.firstName` and `result.lastName`. The published operation requires `birthDate`. |

**Birth date.** The verification request requires `birth_date`. The backend passes this value to the Finnotech identity inquiry as `birthDate` and stores it on `User` after all verification checks succeed.

**Background.** The published Shahkar match operation returns a boolean. Legal names and the address come from separate operations. Without a legal-name result, a successful match and postal lookup alone still leave `is_verified=false`. If the business needs evidence that the address belongs to the individual, that also requires a provider operation that supports it. [Official Finnotech OpenAPI](https://docs.finnotech.ir/openapi-public.json)

## Database changes

| Model | Change |
| --- | --- |
| `User` | Reuse `is_verified` for completed identity verification. DRF's `IsAuthenticated` checks access for signed-in users, including users who signed in with a password. |
| `User` | Add `verified_at` as a nullable date-time. The verification flow records it on successful verification. |
| `User` | Add `postal_code` as a nullable 10-character string and `address` as a blankable text field. Normalize the postal code to 10 ASCII digits and preserve leading zeros. Allow multiple users to have the same postal code. |
| `User` | Add `birth_date` as a nullable Django `DateField`. A user can have an empty value before completing the verification flow. |
| `User` | Reuse `username` for the unique mobile number and keep the existing `national_code`, `first_name`, and `last_name` columns. The onboarding flow needs no `postal_lookup_at` or per-step verification columns. |
| `OTP` | Add `phone_change` to `purpose` and an optional foreign key to `User`. A `phone_change` challenge requires the requesting user and the target number. Reuse the existing expiration, attempt limit, and hashed-code handling. Existing login and password OTPs can retain an empty user reference. |
| Finance | Reuse the current four plan models, `CreditStatus`, and `Document`. Defer `CreditAssessment` and all `BankRankCredit` schema changes. Carry `missing_documents` in the admin rejection request for the SMS template. This release needs no new table or column for that list. |

### Development rollout

The current database contains test accounts only. No legacy re-verification process or production rollout exception is needed for this release. The migration preserves existing `is_verified` values and profile and finance records. Existing accounts start with empty `birth_date` and `verified_at` values, which the new verification flow fills on success. Use a fresh test account to exercise the full flow from SMS OTP to Finnotech verification. [Current account admin](../backend/auth_user/admin.py) · [Finance permissions](../backend/finance/views.py) · [Checkout permission](../backend/shop/views.py)

## App layout

| App | Owns |
| --- | --- |
| `auth_user` (existing) | `User` and `OTP` models and their migrations, login OTP, profile (`/auth/me/`), phone change, and the SMS.ir sender in `sms.py`. |
| `verification` (new) | The Finnotech client (`finnotech.py`: token, Shahkar, identity inquiry, postal code), the identity verification endpoint, and `IdentityProgress` for successful checks awaiting final verification. |
| `finance` (existing) | Plans, plan edit, admin decisions, and the plan SMS notifications. |

Shared functions, so the two people below can work in parallel:

- `verification.finnotech.shahkar_matches(mobile, national_code) -> bool`, used by verification and by the phone change flow in `auth_user`. It raises a provider error (not `False`) on a temporary Finnotech failure.
- `auth_user.sms.send_template(mobile, template_id, params)`, used by OTP and by finance notifications.

Finnotech and SMS.ir credentials and template IDs come from `.env` and stay empty until they are issued. Tests replace the provider calls with fake responses.

## Backend endpoints

Paths marked **New** are proposed routes for the existing Django API. Request fields use snake case.

| Method and path | Change | Behavior |
| --- | --- | --- |
| `POST /auth/otp/send/` | Update | Send OTPs through SMS.ir. Accept `phone_number` and one of `login`, `password_set`, or `phone_change` as `purpose`. For `phone_change`, require a valid access token, use `phone_number` as the new target, and bind the challenge to the signed-in account and target number. |
| `POST /auth/otp/login/` | Existing | After successfully consuming a login OTP, create or load the user and return the normal token pair with the user profile. |
| `GET /auth/me/` | Update | Return the mobile number, current identity and address fields, `is_verified`, and `verified_at` for the signed-in user. |
| `POST /verification/identity/` | New (`verification` app) | Use `IsAuthenticated`. Require `national_code`, `postal_code`, and `birth_date`. Run the verification checks against the current account mobile. Reuse each successful check for up to 24 hours for the same account and check inputs. Save the verified details together, clear the stored progress, and return the updated profile after successful completion. Distinguish a mismatch from a temporary provider failure. Failed checks leave the saved profile and verification flags unchanged. |
| `PUT /auth/me/phone/` | New | Use `IsAuthenticated`. Accept `phone_number` and `code` for the signed-in account's change challenge. For a verified account, run Shahkar again for the new mobile and existing national code. Save the new number only after the required checks pass and the number is still available. Keep the existing mobile on failure. |
| `POST /finance/plans/{kind}/` | Existing | Require `is_verified=true`. Create the plan in `pending` and send the registration SMS after the write commits. Keep financial ranking in the existing bank-backed plan flow. |
| `PUT /finance/plans/{kind}/{id}/` | New | Require the verified owner and allow changes only while the plan is `pending`. Accept the editable fields for that plan type. The authenticated user cannot set the owner, status, approved credit amount, or other admin fields. |
| `POST /finance/plans/bank/{id}/documents/` | Update | Apply the same ownership and `pending` rules to adding documents to a bank-backed plan. |
| `PATCH /finance/admin/plans/{kind}/{id}/` | Update | Keep the current admin route. Allow rejection from `pending` for bank and investment plans, which currently only support approval from that state. On rejection, accept `missing_documents` as a list of missing document names or types and pass it to the rejection SMS. |

Apply the `pending` check in the same transaction as the write so an admin decision cannot race with a user edit. Before saving a verification result, confirm that it still applies to the current account mobile. [Authentication routes](../backend/auth_user/urls.py) · [Finance routes](../backend/finance/urls.py) · [Current plan transition rules](../backend/finance/views.py)

## SMS.ir notifications

| Event | Template values |
| --- | --- |
| Plan registered | User name and plan name |
| Plan approved | User name, plan name, and approved credit amount |
| Plan rejected | User name and the list of missing documents passed to the `[doc]` template value |

Use the configured SMS.ir templates. Send messages after the corresponding write commits and trigger decision messages only when the status actually changes. [SMS.ir REST documentation](https://sms.ir/rest-api/) · [Current SMS integration](../backend/auth_user/sms.py)

## Acceptance checks

- A successful OTP login returns a JWT. A newly created account remains unverified until the identity and address checks pass.
- Users with a JWT from password login can start verification or request a phone change OTP.
- Successful verification fills the legal name and address automatically and saves the submitted birth date. A mobile mismatch, failed address lookup, or missing legal-name result leaves an unverified account unverified.
- A phone change OTP cannot be used for a different account or target number. A verified account keeps its previous mobile if the new mobile fails Shahkar.
- Unverified users cannot submit finance plans. Verified owners can edit `pending` plans. Edits and document uploads after `pending` are rejected.
- An admin rejection sends the list of missing documents supplied for that plan. Repeating an update without a status change sends no second decision SMS.

## Work split (2 people)

### Person 1 · Project requester · `auth_user` and SMS

1. `User`: add `postal_code`, `address`, `birth_date`, and `verified_at` with the migrations described in [Development rollout](#development-rollout).
2. `OTP`: add `phone_change` purpose and the optional `User` foreign key, with the migration.
3. Confirm that login OTP still issues the JWT token pair.
4. `GET /auth/me/` returns the identity and address fields, `is_verified`, and `verified_at`. Submit changes to identity details through the verification endpoint.
5. `sms.py`: add `send_template(mobile, template_id, params)` and use it for the existing OTP message.
6. Request the OTP through `POST /auth/otp/send/` with `purpose=phone_change` and confirm through `PUT /auth/me/phone/`. Confirmation calls `shahkar_matches` from Person 2 for verified accounts.

### Person 2 · Collaborating developer · `verification` and `finance`

1. New `verification` app: `finnotech.py` (token, `shahkar_matches`, identity inquiry, postal code lookup) built from the official OpenAPI, with fake responses in tests.
2. `POST /verification/identity/` uses `IsAuthenticated`. Run the checks, save the birth date with the other verified fields, and set `is_verified` and `verified_at` in the same write. Separate errors for mismatch and provider failure.
3. Finance: plan edit with the `pending` check inside the same transaction; document upload only while `pending`.
4. Finance: allow rejection from `pending` for bank and investment plans; accept `missing_documents` on rejection.
5. Finance SMS: registered, approved, rejected, sent after the write commits and only on a real status change (uses `send_template` from Person 1).

### Order and handoff

- Person 1 does steps 1 and 5 first: Person 2 needs the new `User` fields and `send_template`.
- Until then, Person 2 can build `finnotech.py` and the finance steps 3 and 4, which depend on neither.
- Person 1's phone change (step 6) waits for `shahkar_matches` from Person 2.
- Each person runs the full test suite and `spectacular --validate --fail-on-warn` before merging into `develop`.

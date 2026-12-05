# Swagger UI and OpenAPI

The Keshthami backend publishes an OpenAPI schema with `drf-spectacular`. Swagger UI reads that schema and lets developers inspect request and response types and send requests to the running API. The `drf-spectacular-sidecar` package supplies the Swagger UI assets through Django static files. [Dependencies](../backend/requirements.txt) · [Django settings](../backend/config/settings.py) · [URL configuration](../backend/config/urls.py)

## Start the local backend

Start from the repository root with the backend environment configured using `backend/.env.example` as a reference. Django reads `backend/.env`, including the required `SMS_IR_API_KEY` and `SMS_IR_TEMPLATE_ID` settings. Use a working SMS provider configuration to test OTP delivery.

```bash
docker compose up -d --build backend
```

Compose starts PostgreSQL as a backend dependency. The Django entrypoint applies migrations before starting the development server. The backend is published on port 8000. [Environment example](../backend/.env.example) · [Compose configuration](../docker-compose.yml) · [Backend entrypoint](../backend/entrypoint.sh)

| Address | Use |
| --- | --- |
| [Swagger UI](http://localhost:8000/docs/) | Browse operations, view schemas, and run requests with **Try it out** |
| [OpenAPI schema](http://localhost:8000/schema/) | Download the schema for tooling or client generation |

## Test an authenticated request

1. Open `POST /auth/otp/send/` in Swagger UI, select **Try it out**, and request a login code for a mobile number that can receive the SMS.

   ```json
   {
     "phone_number": "<mobile number>",
     "purpose": "login"
   }
   ```

2. Send the same `phone_number` and the received `code` to `POST /auth/otp/login/`. The response contains `access`, `refresh`, and `user`. If Swagger still holds an expired access token, clear it in **Authorize** before calling the OTP endpoints.
3. Paste `access` into the `jwtAuth` field under **Authorize**. Run `GET /auth/me/` to confirm the authenticated account. Swagger UI sends `Authorization: Bearer <access>` on JWT-enabled requests.
4. When the access token expires, send `{"refresh": "<refresh token>"}` to `POST /auth/token/refresh/` and enter the new access token in **Authorize**. The refresh operation reads the token from the request body.

Development staff sign in at `/admin/` with their mobile number and password. Django Admin uses a browser session. [Authentication routes](../backend/auth_user/urls.py) · [Django Admin URL](../backend/config/urls.py)

To change your mobile number, call `POST /auth/otp/send/` with a bearer access token, the new `phone_number`, and `purpose` set to `phone_change`. Then send the same number and the received `code` to `PUT /auth/me/phone/` with the access token. [Phone change routes](../backend/auth_user/urls.py)

## Read access requirements

Expand an operation to read its **Access token** and **Permissions** lines. The OpenAPI `security` field records whether `jwtAuth` is required or optional. The operation description records resource rules and any conditions that depend on the request body.

| Operations | Access requirement |
| --- | --- |
| `GET /shop/products/`, `GET /shop/products/{id}/`, `POST /auth/otp/login/` | Public (`AllowAny`). |
| `POST /auth/otp/send/` | Public for `purpose=login`. A bearer access token and `IsAuthenticated` are required for `purpose=phone_change`. |
| `POST /auth/token/refresh/` | A valid refresh JWT in the `refresh` request field. No bearer access token is required. |
| `GET /auth/me/`, `PUT /auth/me/phone/`, and cart operations | Bearer JWT and `IsAuthenticated`. |
| `POST /shop/checkout/` and user finance plans, document uploads, and summary | Bearer JWT and `IsVerified` (`is_verified=True`). |
| `/finance/admin/*` | Bearer JWT and `IsAdmin` (`is_admin=True`). |
| `GET /media/finance/{path}` | Bearer JWT. Access is limited to the file owner or an account with `is_admin=True`. An unknown path or a request by another user without this role returns `404`. |

A missing token on a protected operation or an invalid token on a JWT-enabled operation returns `401`. A valid token with insufficient permissions returns `403` on role-protected operations. OTP send and login also return `403` for an inactive account in the login flow. [Schema generation](../backend/config/schema.py) · [Permission classes](../backend/auth_user/permissions.py) · [Finance file access](../backend/finance/views.py)

## Try the shop workflow

| Operation | What to send or expect |
| --- | --- |
| `GET /shop/products/` | Lists active products, 20 per page (`?page=2`); the list is in `results`. Copy a product `id` for the cart request. |
| `PUT /shop/cart/items/{product_id}/` | Send `{"quantity": 2}` to set the final quantity to two. Expect `201` for a new line or `200` for an update. |
| `GET /shop/cart/` | Shows the authenticated account's cart and quantities. |
| `DELETE /shop/cart/items/{product_id}/` | Removes the line from the cart and returns `204`. |
| `POST /shop/checkout/` | Send `{"installment_count": 3}` for three installments or `{}` for one. A successful request returns `201`, records the purchase, creates installments, and empties the cart. |

Checkout requires a verified account with enough approved credit. A missing or expired access token returns `401`. A valid token for an unverified account returns `403` at checkout. An empty cart or insufficient credit returns `400`. [Shop routes](../backend/shop/urls.py) · [Shop views](../backend/shop/views.py)

## Maintain and validate the schema

For generic DRF views, `drf-spectacular` uses `serializer_class` to infer the schema. For an `APIView` that selects serializers inside the method, annotate that method with `@extend_schema` and map status codes to their response serializers. `APISchema` adds access requirements from the view's authentication and permission settings. The checkout annotation supplies the operation's request and success response. [Checkout implementation](../backend/shop/views.py) · [Schema generation](../backend/config/schema.py)

```python
@extend_schema(
    summary='Buy the cart on credit and create installments.',
    request=CheckoutSerializer,
    responses={201: TransactionSerializer},
)
@transaction.atomic
def post(self, request):
    ...
```

Use `responses={204: None}` for an empty response. Document any conditions checked inside a view, as `SendOTPView` does for `phone_change`. For an inherited method, `TokenRefreshView` shows how to use `@extend_schema_view`. [Authentication view annotations](../backend/auth_user/views.py)

With the Docker backend running, generate and validate the schema from the repository root. The command writes the schema to `openapi.yaml` on the host and exits with an error if schema generation emits warnings.

```bash
docker compose exec -T backend python manage.py spectacular \
  --validate --fail-on-warn > openapi.yaml
```

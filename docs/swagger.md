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

1. Open `POST /auth/token/` in Swagger UI, select **Try it out**, and submit this JSON with a development account's credentials.

   ```json
   {
     "phone_number": "<development account phone number>",
     "password": "<password>"
   }
   ```

2. Copy `access` from the successful response. Select **Authorize**, paste the token into the `jwtAuth` field, and select **Authorize** again. Swagger UI adds the `Authorization: Bearer <access>` header to protected requests.
3. Run `GET /auth/me/` to confirm which account is authenticated. When the access token expires, send `{"refresh": "<refresh token>"}` to `POST /auth/token/refresh/` and enter the new access token in **Authorize**.

For a passwordless account, call `POST /auth/otp/send/` with `phone_number` and `purpose` set to `login`. Then call `POST /auth/otp/login/` with the same `phone_number` and the received `code`. The login response includes `access`, `refresh`, and `user`. [Authentication routes](../backend/auth_user/urls.py) · [Authentication views](../backend/auth_user/views.py)

To change your mobile number, call `POST /auth/otp/send/` with a bearer access token, the new `phone_number`, and `purpose` set to `phone_change`. Then send the same number and the received `code` to `PUT /auth/me/phone/` with the access token. [Phone change routes](../backend/auth_user/urls.py)

## Try the shop workflow

| Operation | What to send or expect |
| --- | --- |
| `GET /shop/products/` | Lists active products. Copy a product `id` for the cart request. |
| `PUT /shop/cart/items/{product_id}/` | Send `{"quantity": 2}` to set the final quantity to two. Expect `201` for a new line or `200` for an update. |
| `GET /shop/cart/` | Shows the authenticated account's cart and quantities. |
| `DELETE /shop/cart/items/{product_id}/` | Removes the line from the cart and returns `204`. |
| `POST /shop/checkout/` | Send `{"installment_count": 3}` for three installments or `{}` for one. A successful request returns `201`, records the purchase, creates installments, and empties the cart. |

Checkout requires a verified account with enough approved credit. A missing or expired access token returns `401`. A valid token for an unverified account returns `403` at checkout. An empty cart or insufficient credit returns `400`. [Shop routes](../backend/shop/urls.py) · [Shop views](../backend/shop/views.py)

## Maintain and validate the schema

For generic DRF views, `drf-spectacular` uses `serializer_class` to infer the schema. For an `APIView` that selects serializers inside the method, annotate that method with `@extend_schema` and map status codes to their response serializers. Checkout uses the following annotation. [Checkout implementation](../backend/shop/views.py)

```python
@extend_schema(
    description='Register a credit purchase for the current verified account.',
    request=CheckoutSerializer,
    responses={201: TransactionSerializer},
)
@transaction.atomic
def post(self, request):
    ...
```

Use `responses={204: None}` for an empty response. For an inherited method, see `PasswordLoginView`, which uses `@extend_schema_view` to describe the request and token response. [Authentication view annotations](../backend/auth_user/views.py)

With the Docker backend running, generate and validate the schema from the repository root. The command writes the schema to `openapi.yaml` on the host and exits with an error if schema generation emits warnings.

```bash
docker compose exec -T backend python manage.py spectacular \
  --validate --fail-on-warn > openapi.yaml
```

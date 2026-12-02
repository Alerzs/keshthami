from drf_spectacular.openapi import AutoSchema
from rest_framework.permissions import AllowAny, IsAuthenticated

from auth_user.permissions import IsAdmin, IsVerified


PERMISSION_DETAILS = {
    AllowAny: " (public)",
    IsAuthenticated: " (signed-in account)",
    IsAdmin: " (`is_admin=True`)",
    IsVerified: " (`is_verified=True`)",
}


class APISchema(AutoSchema):
    def get_operation(self, path, path_regex, path_prefix, method, registry):
        operation = super().get_operation(path, path_regex, path_prefix, method, registry)
        if operation is None:
            return None

        security = operation.setdefault('security', [])
        responses = operation['responses']
        access = 'No bearer access token.'
        if any('jwtAuth' in requirement for requirement in security):
            if all('jwtAuth' in requirement for requirement in security):
                access = 'Bearer JWT required.'
                unauthorized = 'A valid bearer access token is required.'
            else:
                access = 'Bearer JWT is optional unless the operation specifies a condition.'
                unauthorized = 'The supplied bearer access token is invalid or expired.'
            responses.setdefault('401', {'description': unauthorized})

        permissions = self.view.get_permissions()
        labels = [
            f'`{type(permission).__name__}`{PERMISSION_DETAILS.get(type(permission), "")}'
            for permission in permissions
        ]
        denied = [
            permission.message for permission in permissions
            if isinstance(permission, (IsAdmin, IsVerified))
        ]
        if denied:
            responses.setdefault('403', {'description': ' '.join(denied)})

        description = [
            f'**Access token** — {access}',
            f'**Permissions** — {", ".join(labels) if labels else "No DRF permission class."}',
            operation.get('description'),
        ]
        operation['description'] = '\n\n'.join(filter(None, description))
        return operation
